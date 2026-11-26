"""
ShopAssure QMS — Phase 7 Test Suite: DEFECTS, IMPROVE & SIGNATURE ADD-ON 7
Verifies:
1. Complete Defect Taxonomy & Sub-types: 10 sub-types (TXN-DUP, TXN-FAIL, TXN-AMT, TXN-STATE, TXN-INV, DAT-PROD, DLV, REQ, SEC, UX), 422 validations, keyword suggestions.
2. Defect Lifecycle & Strict Separation of Duties: developer blocked from verifying own fix (403), non-QA blocked (403), QA verifies, retest failure auto-reopening.
3. Injected vs Detected Phase Matrix & Containment (Signature Add-on 7.1): 6x6 matrix, escape distance distribution, phase containment %.
4. Cost of Delay (Signature Add-on 7.2): relative multipliers per phase, late detection extra effort, illustrative assumptions label.
5. Pattern Miner (Signature Add-on 7.3): systemic root cause ranking, clustering, proposed checklist items.
6. Non-Conformance Records: full lifecycle, optimistic locking (409), QA verification enforcement.
7. Structured RCA & Closed-Loop Checklist Versioning: 5 Whys / Fishbone RCA, NC linkage, automatic GovernanceChecklist versioning upon CAPA closure.
8. Closed-Loop Effectiveness Check (Signature Add-on 7.4): pre/post closure defect rate comparison with "insufficient_data" state.
9. Review Effectiveness: (findings caught in review) / (caught + escaped) * 100.
10. Carry-over Features: Milestone Review RTM prefill & PM signature, Release verification tracker matrix, Payment sandbox simulation modes.

Uses concepts from ISO 9001, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, and CMMI-DEV v2.0 (not formally assessed).
"""

import datetime
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.models.defect import Defect
from app.models.non_conformance import NonConformance
from app.models.capa import CAPA
from app.models.review import Review, GovernanceChecklist
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    token = create_access_token(data={"sub": "admin@smartqms.io", "username": "admin", "role": "Administrator", "id": 1})
    return {"Authorization": f"Bearer {token}", "X-User": "admin", "X-Role": "Administrator"}

@pytest.fixture(scope="module")
def qm_headers():
    token = create_access_token(data={"sub": "qamanager@smartqms.io", "username": "qamanager", "role": "QA Lead", "id": 2})
    return {"Authorization": f"Bearer {token}", "X-User": "qamanager", "X-Role": "QA Lead"}

@pytest.fixture(scope="module")
def dev_headers():
    token = create_access_token(data={"sub": "developer@smartqms.io", "username": "developer", "role": "Developer", "id": 3})
    return {"Authorization": f"Bearer {token}", "X-User": "developer", "X-Role": "Developer"}

@pytest.fixture(scope="module")
def tester_headers():
    token = create_access_token(data={"sub": "tester@smartqms.io", "username": "tester", "role": "Tester", "id": 4})
    return {"Authorization": f"Bearer {token}", "X-User": "tester", "X-Role": "Tester"}

@pytest.fixture(scope="module")
def pm_headers():
    token = create_access_token(data={"sub": "pm@smartqms.io", "username": "pm", "role": "Project Manager", "id": 5})
    return {"Authorization": f"Bearer {token}", "X-User": "pm", "X-Role": "Project Manager"}


# ═══════════════════════════════════════════════════════════════════════════
# 1. Defect Taxonomy, 10 Sub-types, Validation & Suggestions
# ═══════════════════════════════════════════════════════════════════════════

def test_defect_taxonomy_endpoint_returns_all_10_subtypes():
    """Confirms central taxonomy contains all 10 sub-types including REQ, SEC, UX."""
    res = client.get("/api/defects/taxonomy")
    assert res.status_code == 200
    data = res.json()
    sub_codes = {st["code"] for st in data["sub_types"]}
    expected = {"TXN-DUP", "TXN-FAIL", "TXN-AMT", "TXN-STATE", "TXN-INV", "DAT-PROD", "DLV", "REQ", "SEC", "UX"}
    assert expected.issubset(sub_codes)
    assert len(data["severities"]) == 4


def test_transaction_defect_validation_rejects_invalid_subtype(tester_headers):
    """Transaction defect requires a valid sub-type; rejects garbage with HTTP 422."""
    payload = {
        "project_id": 1,
        "title": "Invalid sub-type test",
        "description": "Attempting invalid sub-type",
        "category": "transaction",
        "sub_type": "INVALID-XYZ",
        "severity": "Major",
        "priority": "High",
        "affected_module": "payment",
        "steps_to_reproduce": "1. Charge card",
        "expected_result": "Success",
        "actual_result": "Error"
    }
    res = client.post("/api/defects", json=payload, headers=tester_headers)
    assert res.status_code == 422


def test_create_valid_non_transaction_defects(tester_headers):
    """Can log defects under REQ, SEC, UX, DAT-PROD, and DLV."""
    for sub in ["REQ", "SEC", "UX", "DAT-PROD", "DLV"]:
        payload = {
            "project_id": 1,
            "title": f"Phase 7 Sub-type Test: {sub}",
            "description": f"Testing creation for sub-type {sub}",
            "category": "data" if sub == "DAT-PROD" else ("functional" if sub in ["REQ", "UX"] else "security"),
            "sub_type": sub,
            "severity": "Minor",
            "priority": "Medium",
            "affected_module": "catalog" if sub == "DAT-PROD" else ("checkout" if sub in ["REQ", "UX"] else "auth"),
            "steps_to_reproduce": "1. Navigate to screen 2. Inspect field",
            "expected_result": "Correct field value and state",
            "actual_result": "Inconsistent value observed",
            "phase_injected": "Design" if sub == "REQ" else "Code",
            "phase_detected": "Test"
        }
        res = client.post("/api/defects", json=payload, headers=tester_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["sub_type"] == sub
        assert data["status"] == "open"


def test_defect_keyword_suggestions():
    """Keyword suggest helper maps terms like duplicate payment and checkout to TXN-DUP."""
    res = client.get("/api/defects/suggest?text=double+charge+and+duplicate+submit")
    assert res.status_code == 200
    data = res.json()
    assert len(data["suggestions"]) > 0
    top_code = data["suggestions"][0]["code"]
    assert top_code == "TXN-DUP"


# ═══════════════════════════════════════════════════════════════════════════
# 2. Defect Lifecycle, Separation of Duties & Retest Auto-Reopening
# ═══════════════════════════════════════════════════════════════════════════

def test_developer_blocked_from_verifying_defect(dev_headers, tester_headers):
    """Developer role cannot verify or close a defect (HTTP 403)."""
    # 1. Create a test defect
    res = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Role verification block test",
        "description": "Checking developer cannot verify",
        "category": "transaction",
        "sub_type": "TXN-FAIL",
        "severity": "Minor",
        "priority": "Low",
        "affected_module": "payment",
        "steps_to_reproduce": "1. Charge card",
        "expected_result": "Success",
        "actual_result": "Failed"
    }, headers=tester_headers)
    assert res.status_code == 200
    defect_id = res.json()["id"]

    # 2. Developer tries to verify -> 403 Forbidden
    verify_res = client.put(f"/api/defects/{defect_id}/status", json={
        "new_status": "verified",
        "comments": "Developer trying to self-verify"
    }, headers=dev_headers)
    assert verify_res.status_code == 403
    assert "Verification requires QA role" in verify_res.json()["detail"]


def test_developer_fixer_separation_of_duties(tester_headers):
    """The developer assigned to/fixing the defect cannot verify it even with QA header."""
    # Create defect
    res = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Separation of duties fixer test",
        "description": "Checking fixer cannot self-verify",
        "category": "transaction",
        "sub_type": "TXN-AMT",
        "severity": "Major",
        "priority": "High",
        "affected_module": "payment",
        "steps_to_reproduce": "1. Apply promotion",
        "expected_result": "Proper amount",
        "actual_result": "Incorrect round"
    }, headers=tester_headers)
    defect_id = res.json()["id"]

    db = SessionLocal()
    d = db.query(Defect).filter(Defect.id == defect_id).first()
    # Assign tester user (ID 4) as the fixing developer
    d.assigned_developer_id = 4
    db.commit()
    db.close()

    # Tester user (ID 4) tries to verify defect they fixed -> 403 Forbidden
    verify_res = client.put(f"/api/defects/{defect_id}/status", json={
        "new_status": "verified",
        "comments": "Fixer self-verification attempt"
    }, headers=tester_headers)
    assert verify_res.status_code == 403
    assert "cannot self-verify" in verify_res.json()["detail"]


def test_retest_failure_automatically_reopens_defect(qm_headers, tester_headers):
    """When QA reports retest_result='failed', defect status is forced back to 'open'."""
    res = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Retest auto-reopen verification",
        "description": "Testing automatic reopening on failed retest",
        "category": "transaction",
        "sub_type": "TXN-STATE",
        "severity": "Critical",
        "priority": "High",
        "affected_module": "fulfillment",
        "steps_to_reproduce": "1. Trigger dispatch",
        "expected_result": "Dispatch blocked if unpaid",
        "actual_result": "Dispatched anyway"
    }, headers=tester_headers)
    defect_id = res.json()["id"]

    # QA marks retest failed
    retest_res = client.put(f"/api/defects/{defect_id}/status", json={
        "new_status": "closed",
        "retest_result": "failed",
        "comments": "Payment edge case still reproduces on retry"
    }, headers=qm_headers)
    assert retest_res.status_code == 200
    data = retest_res.json()
    assert data["status"] == "open"
    assert data["retest_result"] == "failed"


# ═══════════════════════════════════════════════════════════════════════════
# 3. Signature Add-on 7: Phase Containment, Cost of Delay, Pattern Miner & Closed-Loop
# ═══════════════════════════════════════════════════════════════════════════

def test_signature_addon_7_1_phase_containment_and_escape_distance():
    """Signature Add-on 7.1: Returns phase containment %, escape distance distribution, and matrix."""
    res = client.get("/api/defects/phase-containment?project_id=1")
    assert res.status_code == 200
    data = res.json()
    assert "by_phase" in data or "phase_metrics" in data
    assert "escape_distance_distribution" in data
    assert "overall_containment_pct" in data
    assert len(data["phases"]) == 6 # 6 phases: Requirements, Architecture, Design, Code, Test, Production

    matrix_res = client.get("/api/defects/matrix?project_id=1")
    assert matrix_res.status_code == 200
    m_data = matrix_res.json()
    assert "matrix" in m_data
    assert "total_defects" in m_data


def test_signature_addon_7_2_cost_of_delay_multipliers():
    """Signature Add-on 7.2: Returns standard relative multipliers with illustrative assumptions label."""
    res = client.get("/api/defects/cost-of-delay?project_id=1")
    assert res.status_code == 200
    data = res.json()
    assert "illustrative_assumptions_label" in data
    assert "total_relative_effort_units" in data
    assert "extra_effort_from_escapes" in data
    assert data["multipliers"]["Production"] >= 100


def test_signature_addon_7_3_pattern_miner_and_systemic_causes():
    """Signature Add-on 7.3: Clusters defects by root cause, ranks systemic causes, proposes checklist items."""
    res = client.get("/api/defects/pattern-miner?project_id=1")
    assert res.status_code == 200
    data = res.json()
    assert "systemic_causes_ranked" in data
    assert "clusters" in data
    assert "proposed_preventive_actions" in data
    assert len(data["proposed_preventive_actions"]) > 0
    first_prop = data["proposed_preventive_actions"][0]
    assert "recommended_checklist_item" in first_prop


def test_signature_addon_7_4_closed_loop_effectiveness_and_insufficient_data(admin_headers):
    """Signature Add-on 7.4: Closed-loop effectiveness check returns insufficient_data when observations < threshold."""
    import uuid
    uid = uuid.uuid4().hex[:6]
    # Create and close a new CAPA today to test insufficient_data state
    db = SessionLocal()
    new_capa = CAPA(
        capa_code=f"CAPA-TEST-74-{uid}",
        qms_id=f"AMS-ECOM-CAPA-99{uid}",
        project_id=1,
        title="Immediate post-closure effectiveness test",
        root_cause_analysis="Post-closure threshold verification test",
        immediate_correction="Immediate containment applied",
        corrective_action="Corrective remediation deployed",
        preventive_action="Preventive safeguards implemented",
        due_date=datetime.datetime.now(datetime.timezone.utc),
        status="closed",
        closed_at=datetime.datetime.now(datetime.timezone.utc),
        version=1
    )
    db.add(new_capa)
    db.commit()
    capa_id = new_capa.id
    db.close()

    res = client.get(f"/api/capas/{capa_id}/effectiveness-comparison", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_data"
    assert data["has_sufficient_data"] is False
    assert "Not enough operational data" in data["message"]


# ═══════════════════════════════════════════════════════════════════════════
# 4. Non-Conformance (NC) Records & Lifecycle Management
# ═══════════════════════════════════════════════════════════════════════════

def test_non_conformance_lifecycle_and_optimistic_locking(admin_headers, dev_headers, qm_headers):
    """Tests NC creation, 409 optimistic locking on conflict, and QA verification."""
    # 1. Create NC
    nc_res = client.post("/api/non-conformances", json={
        "project_id": 1,
        "title": "Missing Peer Review on Cart Checkout Commit",
        "description": "Code was merged without 2-peer approval checklist",
        "deviation_type": "process_deviation",
        "severity": "Major",
        "root_cause": "Emergency hotfix merged directly to main"
    }, headers=admin_headers)
    assert nc_res.status_code == 201
    nc = nc_res.json()
    nc_id = nc["id"]
    version = nc["version"]
    assert nc["status"] == "open"
    assert nc["qms_id"].startswith("AMS-ECOM-NC-")

    # 2. Update with wrong version triggers 409 Conflict
    conflict_res = client.put(f"/api/non-conformances/{nc_id}/status", json={
        "new_status": "under_investigation",
        "version": version + 99,
        "comments": "Should fail with 409"
    }, headers=admin_headers)
    assert conflict_res.status_code == 409

    # 3. Transition to remediation_assigned with correct version
    rem_res = client.put(f"/api/non-conformances/{nc_id}/status", json={
        "new_status": "remediation_assigned",
        "version": version,
        "remediation_action": "Reinforce branch protection rules on main",
        "assigned_to_id": 3
    }, headers=admin_headers)
    assert rem_res.status_code == 200
    assert rem_res.json()["status"] == "remediation_assigned"
    new_version = rem_res.json()["version"]

    # 4. Developer blocked from verifying NC (requires QA role)
    dev_verify = client.put(f"/api/non-conformances/{nc_id}/status", json={
        "new_status": "verified",
        "version": new_version
    }, headers=dev_headers)
    assert dev_verify.status_code == 403

    # 5. QA verifies and closes NC
    qa_verify = client.put(f"/api/non-conformances/{nc_id}/status", json={
        "new_status": "verified",
        "version": new_version,
        "verification_notes": "Branch protection rules verified active and tested"
    }, headers=qm_headers)
    assert qa_verify.status_code == 200
    assert qa_verify.json()["status"] == "verified"


# ═══════════════════════════════════════════════════════════════════════════
# 5. Structured RCA & Closed-Loop Checklist Versioning
# ═══════════════════════════════════════════════════════════════════════════

def test_capa_structured_rca_and_nc_linkage(admin_headers):
    """CAPA supports 5 Whys and Fishbone structured RCA and links to NonConformance."""
    nc = client.get("/api/non-conformances?project_id=1", headers=admin_headers).json()[0]
    
    payload = {
        "project_id": 1,
        "title": "CAPA for Unreviewed Merge Deviation",
        "description": "Implement automated branch gate to prevent direct commits",
        "non_conformance_id": nc["id"],
        "rca_method": "5_whys",
        "rca_details": {
            "why_1": "Emergency fix required immediately",
            "why_2": "Release was blocked in staging",
            "why_3": "No hotfix bypass procedure documented",
            "why_4": "Lack of branch rule enforcement",
            "why_5": "Repository permissions configured with admin bypass enabled"
        },
        "checklist_action": "Add mandatory branch protection audit check to release readiness checklist"
    }
    res = client.post("/api/capas", json=payload, headers=admin_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["non_conformance_id"] == nc["id"]
    assert data["rca_method"] == "5_whys"
    assert "why_5" in data["rca_details"]


def test_closed_capa_creates_new_governance_checklist_version(admin_headers):
    """Closing a CAPA with a checklist action automatically versions GovernanceChecklist."""
    # 1. Create CAPA with checklist_action
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "CAPA requiring checklist enhancement",
        "description": "Adding webhook idempotency check to design checklist",
        "checklist_action": "Add webhook replay idempotency check to Stage 6 verification checklist"
    }, headers=admin_headers)
    capa_id = res.json()["id"]

    # 2. Close CAPA (fulfilling mandatory closed-loop requirements)
    close_res = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed",
        "verification_evidence": "Automated regression tests passed with 100% duplicate submit rejection",
        "effectiveness_review": "Zero webhook replay duplicate orders in 30 days",
        "is_effective": True
    }, headers=admin_headers)
    assert close_res.status_code == 200

    # 3. Check that GovernanceChecklist received a new version
    db = SessionLocal()
    checklists = db.query(GovernanceChecklist).filter(GovernanceChecklist.created_from_capa_id == capa_id).all()
    assert len(checklists) >= 1
    latest = checklists[-1]
    assert "webhook" in latest.items_json.lower()
    db.close()


# ═══════════════════════════════════════════════════════════════════════════
# 6. Review Effectiveness & Carry-Over Features (Phases 5 & 6)
# ═══════════════════════════════════════════════════════════════════════════

def test_review_effectiveness_endpoint(admin_headers):
    """GET /api/reviews/{id}/effectiveness returns ratio of findings to (findings + escaped defects)."""
    rev = client.get("/api/reviews?project_id=1", headers=admin_headers).json()[0]
    res = client.get(f"/api/reviews/{rev['id']}/effectiveness", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "review_effectiveness_percentage" in data
    assert "status" in data
    assert data["status"] in ["effective", "needs_improvement"]


def test_milestone_review_rtm_prefill_and_pm_signature(pm_headers):
    """Milestone review creation auto-calculates RTM completeness; completing enforces PM signature."""
    # 1. Create Milestone Review
    create_res = client.post("/api/rdm/workflows/1/milestone-reviews", json={
        "milestone_name": "Stage B Requirements Completion Review",
        "entry_criteria_checked": True
    }, headers=pm_headers)
    assert create_res.status_code == 201
    mr = create_res.json()
    assert mr["rtm_completeness_pct"] is not None
    assert mr["status"] == "pending"

    # 2. Complete Milestone Review with PM signature
    comp_res = client.put(f"/api/rdm/workflows/1/milestone-reviews/{mr['id']}/complete", json={
        "pm_signature": "Approved by Lead PM - Requirements Fully Verified"
    }, headers=pm_headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"
    assert comp_res.json()["pm_signature"] == "Approved by Lead PM - Requirements Fully Verified"


def test_release_verification_matrix_endpoint(admin_headers):
    """GET /api/releases/{id}/verification-matrix returns required review & test tracker rows with IDs."""
    res = client.get("/api/releases/1/verification-matrix", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "release_id" in data
    assert "summary" in data
    assert "required_reviews" in data
    assert "required_tests" in data
    assert len(data["required_reviews"]) > 0
    assert len(data["required_tests"]) > 0
    # Every row has status and record reference
    assert "status" in data["required_reviews"][0]
    assert "reference" in data["required_reviews"][0]


def test_payment_sandbox_simulation_modes(admin_headers):
    """Payment simulation supports timeout, retry, duplicate_submit, and webhook_replay modes."""
    modes = ["timeout", "retry", "duplicate_submit", "webhook_replay"]
    for mode in modes:
        res = client.post("/api/tests/payment-simulate", json={
            "amount": 149.99,
            "currency": "USD",
            "idempotency_key": f"IDEM-TEST-MODE-{mode.upper()}",
            "order_id": "ORD-P7-TEST-001",
            "simulation_mode": mode
        }, headers=admin_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["simulation_mode"] == mode
        assert "response_code" in data
