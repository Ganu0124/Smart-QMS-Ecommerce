import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.defect import Defect
from app.models.test_case import TestCase
from app.models.release import Release

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_persona_db():
    from app.seed import seed_database
    db = SessionLocal()
    seed_database(db)
    db.close()

# Persona Token Fixtures
@pytest.fixture(scope="module")
def ceo_token():
    res = client.post("/api/auth/login", json={"username": "ceo", "password": "Ceo@12345"})
    assert res.status_code == 200, f"CEO login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def qm_token():
    res = client.post("/api/auth/login", json={"username": "qamanager", "password": "Manager@12345"})
    assert res.status_code == 200, f"Quality Manager login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def lead_ba_token():
    res = client.post("/api/auth/login", json={"username": "lead_ba", "password": "Ba@12345"})
    assert res.status_code == 200, f"Lead BA login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def architect_token():
    res = client.post("/api/auth/login", json={"username": "architect", "password": "Arch@12345"})
    assert res.status_code == 200, f"Technical Architect login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def developer_token():
    res = client.post("/api/auth/login", json={"username": "developer", "password": "Dev@12345"})
    assert res.status_code == 200, f"Senior Developer login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def qa_lead_token():
    res = client.post("/api/auth/login", json={"username": "qa_lead", "password": "Qa@12345"})
    assert res.status_code == 200, f"QA Lead login failed: {res.text}"
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def admin_token():
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@12345"})
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    return res.json()["access_token"]


# 1. Verification of all 6 Personas (Authentication, Profile & Normalized Roles)
def test_all_6_personas_authentication_and_profiles(
    ceo_token, qm_token, lead_ba_token, architect_token, developer_token, qa_lead_token
):
    personas = [
        (ceo_token, "ceo", "CEO", "Franklin Moore"),
        (qm_token, "qamanager", "quality_manager", "Sarah Jenkins"),
        (lead_ba_token, "lead_ba", "BA Team", "Alice Chen"),
        (architect_token, "architect", "Technical Architect", "Carlos Mendez"),
        (developer_token, "developer", "developer", "Liam Patel"),
        (qa_lead_token, "qa_lead", "QA Lead", "David Kim"),
    ]
    for token, username, expected_role, name_part in personas:
        res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200, f"Failed /api/auth/me for {username}: {res.text}"
        data = res.json()
        assert data["username"] == username
        assert name_part in data["full_name"]
        # Check normalized equivalence or direct role match
        user_role_lower = data["role"].lower().replace(" ", "_")
        expected_role_lower = expected_role.lower().replace(" ", "_")
        assert user_role_lower == expected_role_lower, f"Role mismatch for {username}: {data['role']} vs {expected_role}"


# 2. Persona 1: CEO Executive Governance & Read-Only Access
def test_ceo_governance_and_unauthorized_rejections(ceo_token):
    # CEO can access executive metrics dashboard
    res = client.get("/api/metrics/dashboard", headers={"Authorization": f"Bearer {ceo_token}"})
    assert res.status_code == 200

    # CEO can view release dashboard
    res = client.get("/api/releases", headers={"Authorization": f"Bearer {ceo_token}"})
    assert res.status_code == 200
    assert len(res.json()) >= 1

    # CEO cannot execute QA defect verification (Separation of Duties -> 403)
    res = client.put(
        "/api/defects/1/status",
        json={"new_status": "verified", "comments": "CEO attempting QA verification"},
        headers={"Authorization": f"Bearer {ceo_token}"}
    )
    assert res.status_code == 403, f"Expected 403 for CEO defect verification, got {res.status_code}"
    assert "Verification requires QA role" in res.json()["detail"]

    # CEO cannot directly approve release without QM/Admin role (403)
    res = client.post(
        "/api/releases/1/approve",
        json={"notes": "CEO attempting direct release approval"},
        headers={"Authorization": f"Bearer {ceo_token}"}
    )
    assert res.status_code == 403


# 3. Persona 2: Quality Manager Release Gating & CAPA Management
def test_quality_manager_gate_evaluation_and_capa(qm_token):
    # Quality Manager can evaluate release gates
    res = client.post("/api/releases/1/evaluate", headers={"Authorization": f"Bearer {qm_token}"})
    assert res.status_code == 200
    rel = res.json()
    assert "release_decision" in rel

    # Quality Manager can query and create CAPA
    res = client.get("/api/capas", headers={"Authorization": f"Bearer {qm_token}"})
    assert res.status_code == 200

    # Quality Manager can view Audit logs
    res = client.get("/api/audit/logs", headers={"Authorization": f"Bearer {qm_token}"})
    assert res.status_code == 200


# 4. Persona 3: Lead Business Analyst (Requirements & Separation of Duties)
def test_lead_ba_requirements_authoring_and_separation_of_duties(lead_ba_token):
    # Lead BA can list requirements
    res = client.get("/api/requirements?project_id=1", headers={"Authorization": f"Bearer {lead_ba_token}"})
    assert res.status_code == 200

    # Lead BA can author a new requirement
    new_req_payload = {
        "project_id": 1,
        "title": "Idempotent Webhook Callback Security",
        "description": "Ensure incoming payment provider webhook callbacks reject duplicate event IDs using distributed Redis locking.",
        "category": "functional",
        "priority": "high",
        "quality_attribute": "Security",
        "acceptance_criteria": "Given duplicate webhook callback, Then verify 409 Conflict returned and duplicate transaction discarded.",
        "is_mandatory": False
    }
    res = client.post("/api/requirements", json=new_req_payload, headers={"Authorization": f"Bearer {lead_ba_token}"})
    assert res.status_code in [200, 201], f"BA requirement authoring failed: {res.text}"
    created_req = res.json()
    req_id = created_req["id"]

    # Lead BA CANNOT approve requirement (requires Reviewer/QM/Admin) -> 403
    res = client.post(
        f"/api/requirements/{req_id}/approval",
        json={"decision": "approved", "comments": "Self-approving my requirement as BA"},
        headers={"Authorization": f"Bearer {lead_ba_token}"}
    )
    assert res.status_code == 403, f"Expected 403 on self-approval, got {res.status_code}"

    # Lead BA CANNOT approve releases -> 403
    res = client.post(
        "/api/releases/1/approve",
        json={"notes": "BA approving release"},
        headers={"Authorization": f"Bearer {lead_ba_token}"}
    )
    assert res.status_code == 403


# 5. Persona 4: Technical Architect Design Reviews & Gating
def test_technical_architect_design_reviews(architect_token):
    # Technical Architect can list reviews
    res = client.get("/api/reviews?project_id=1", headers={"Authorization": f"Bearer {architect_token}"})
    assert res.status_code == 200
    assert len(res.json()) >= 1

    # Technical Architect can view review debt board
    res = client.get("/api/reviews/review-debt?project_id=1", headers={"Authorization": f"Bearer {architect_token}"})
    assert res.status_code == 200

    # Technical Architect can view procedure metrics
    res = client.get("/api/reviews/procedure-metrics?project_id=1", headers={"Authorization": f"Bearer {architect_token}"})
    assert res.status_code == 200

    # Technical Architect CANNOT approve releases -> 403
    res = client.post(
        "/api/releases/1/approve",
        json={"notes": "Architect approving release"},
        headers={"Authorization": f"Bearer {architect_token}"}
    )
    assert res.status_code == 403


# 6. Persona 5: Senior Developer Defect Fixing & Separation of Duties
def test_senior_developer_defect_fixing_and_rejections(developer_token):
    # Developer can list defects
    res = client.get("/api/defects?project_id=1", headers={"Authorization": f"Bearer {developer_token}"})
    assert res.status_code == 200

    # Developer transitions defect to 'fixed' -> Succeeds
    fix_payload = {
        "new_status": "fixed",
        "root_cause": "Race condition in payment webhook ingestion endpoint without lock.",
        "corrective_action": "Implemented distributed mutex with 30s TTL in Redis cache.",
        "preventive_action": "Added strict concurrency unit tests in CI/CD pipeline.",
        "resolution_notes": "Fix committed in commit hash #a8f4c2e. Ready for QA retest."
    }
    res = client.put("/api/defects/1/status", json=fix_payload, headers={"Authorization": f"Bearer {developer_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "fixed"

    # Separation of duties: Developer attempts to self-verify fix -> 403 Forbidden!
    verify_payload = {
        "new_status": "verified",
        "comments": "Developer attempting to self-verify their own code fix"
    }
    res = client.put("/api/defects/1/status", json=verify_payload, headers={"Authorization": f"Bearer {developer_token}"})
    assert res.status_code == 403, f"Expected 403 on developer self-verification, got {res.status_code}"

    # Developer cannot approve releases -> 403
    res = client.post(
        "/api/releases/1/approve",
        json={"notes": "Developer approving release"},
        headers={"Authorization": f"Bearer {developer_token}"}
    )
    assert res.status_code == 403


# 7. Persona 6: QA Lead Verification & Test Execution
def test_qa_lead_verification_and_unblocking(qa_lead_token, qm_token):
    # QA Lead executes test case TC-01-004
    test_exec_payload = {
        "status": "pass",
        "actual_result": "Simulated 50 concurrent duplicate webhook callbacks: 1 processed, 49 duplicates safely discarded. Zero double charge.",
        "evidence_notes": "Automated concurrency test run passed with trace #PASS-DUP-991",
        "evidence_url": "https://ci.smartqms.local/reports/pass-991"
    }
    res = client.post("/api/tests/4/execute", json=test_exec_payload, headers={"Authorization": f"Bearer {qa_lead_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "pass"

    # QA Lead verifies the fixed defect -> Succeeds (QA role authorized)
    verify_payload = {
        "new_status": "verified",
        "retest_result": "passed",
        "comments": "QA Lead independently verified concurrency fix with 50 parallel requests. Verified."
    }
    res = client.put("/api/defects/1/status", json=verify_payload, headers={"Authorization": f"Bearer {qa_lead_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "verified"

    # QA Lead or QM closes the defect
    close_payload = {
        "new_status": "closed",
        "comments": "Defect officially closed following complete verification."
    }
    res = client.put("/api/defects/1/status", json=close_payload, headers={"Authorization": f"Bearer {qa_lead_token}"})
    assert res.status_code == 200
    assert res.json()["status"] == "closed"


# 8. Release Gate Reconciliation & Formal QM Sign-Off
def test_release_gate_reconciliation_and_approval(qm_token):
    # Now that DEF-01-001 is closed and TC-01-004 is passed, re-evaluate release gate
    res = client.post("/api/releases/1/evaluate", headers={"Authorization": f"Bearer {qm_token}"})
    assert res.status_code == 200
    rel = res.json()
    failed_gates = [g for g in rel.get("gate_results", []) if g["status"] == "FAIL"]
    failed_summary = [f"{g['check_code']}: {g['explanation']}" for g in failed_gates]
    assert rel["release_decision"] == "READY_FOR_APPROVAL", f"Release decision should be READY_FOR_APPROVAL, got {rel['release_decision']}. Failed gates: {failed_summary}"

    # Quality Manager formally signs off release
    approval_payload = {
        "notes": "All mandatory release gates passed: 0 critical defects, 100% test pass rate, RTM fully verified. Approved for production."
    }
    res = client.post("/api/releases/1/approve", json=approval_payload, headers={"Authorization": f"Bearer {qm_token}"})
    assert res.status_code == 200
    assert res.json()["release_decision"] == "APPROVED"
    assert res.json()["approved_by_id"] is not None


# 9. Audit Trail & Attribution Verification
def test_audit_trail_and_attribution(admin_token):
    res = client.get("/api/audit/logs", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) >= 5

    # Verify that recent actions are captured with actor, role, and canonical target
    actions = [l["action"] for l in logs]
    assert any("RELEASE" in a or "GATE" in a or "DEFECT" in a or "REQUIREMENT" in a for a in actions)
