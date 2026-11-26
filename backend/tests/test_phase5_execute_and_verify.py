"""
ShopAssure QMS — Phase 5 Test Suite: EXECUTE & VERIFY
Verifies:
1. Design Baselining & 10-Point Architectural Verification Procedure (prevents TXN-STATE, TXN-FAIL, TXN-DUP, TXN-INV).
2. Peer Code Reviews & Developer Task Gating (separation of duties, no self-approval, checklist enforcement).
3. Test Case Management, Execution Recording & Payment Gateway Idempotency Simulation.
4. Transaction Defect Taxonomy (TXN-DUP, TXN-FAIL, TXN-AMT, TXN-STATE, TXN-INV), RCA & Automated Retest Reopening.
5. End-to-End Traceability Matrix Gaps & Release Gate Criteria.

Uses concepts from ISO 9001, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, and CMMI-DEV v2.0 (not formally assessed).
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.review import Review, ReviewChecklistItem, ReviewFinding
from app.models.task import DevTask
from app.models.test_case import TestCase
from app.models.defect import Defect
from app.models.audit import AuditLog
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    token = create_access_token(data={"sub": "admin@smartqms.io", "username": "admin", "role": "Administrator", "id": 1})
    return {"Authorization": f"Bearer {token}", "X-User": "admin", "X-Role": "Administrator"}

@pytest.fixture(scope="module")
def ta_headers():
    # Technical Architect / Administrator
    token = create_access_token(data={"sub": "carlos_ta@smartqms.io", "username": "carlos_ta", "role": "Technical Architect", "id": 10})
    return {"Authorization": f"Bearer {token}", "X-User": "Carlos Mendez", "X-Role": "Technical Architect"}

@pytest.fixture(scope="module")
def dev_headers():
    # Developer user (ID 3 in seeded DB)
    token = create_access_token(data={"sub": "developer@smartqms.io", "username": "developer", "role": "Developer", "id": 3})
    return {"Authorization": f"Bearer {token}", "X-User": "developer", "X-Role": "Developer"}

@pytest.fixture(scope="module")
def tester_headers():
    # Tester user (ID 4 in seeded DB)
    token = create_access_token(data={"sub": "tester@smartqms.io", "username": "tester", "role": "Tester", "id": 4})
    return {"Authorization": f"Bearer {token}", "X-User": "tester", "X-Role": "Tester"}

@pytest.fixture(scope="module")
def qm_headers():
    # Quality Manager / QA Lead (ID 2 in seeded DB)
    token = create_access_token(data={"sub": "qamanager@smartqms.io", "username": "qamanager", "role": "QA Lead", "id": 2})
    return {"Authorization": f"Bearer {token}", "X-User": "qamanager", "X-Role": "QA Lead"}


# ═══════════════════════════════════════════════════════════════════════════
# 1. Design Baselining & 10-Point Architectural Verification Procedure
# ═══════════════════════════════════════════════════════════════════════════

def test_design_review_creates_10_point_architectural_checklist(admin_headers):
    """Creating a design review initializes all 10 standard architectural checklist items."""
    payload = {
        "project_id": 1,
        "review_type": "design",
        "title": "Phase 5 Architectural Verification Test",
        "target_ref": "DES-ECOM-P5-TEST",
        "artifact_version": "v1.0"
    }
    res = client.post("/api/reviews", json=payload, headers=admin_headers)
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    data = res.json()
    assert data["review_type"] == "design"
    assert data["is_baselined"] is False
    assert data["is_closed"] is False
    assert len(data["checklist_items"]) == 10
    
    categories = [ci["category"] for ci in data["checklist_items"]]
    assert "database" in categories            # Prevents TXN-STATE
    assert "transaction" in categories         # Prevents TXN-FAIL
    assert "payment_idempotency" in categories # Prevents TXN-DUP
    assert "inventory" in categories           # Prevents TXN-INV
    assert "security" in categories
    assert "architecture" in categories


def test_design_review_baselining_blocked_if_mandatory_checklist_unresolved(admin_headers, ta_headers):
    """Attempting to baseline a design review while mandatory items are unresolved returns HTTP 400."""
    res = client.post("/api/reviews", json={
        "project_id": 1,
        "review_type": "design",
        "title": "Design Baseline Mandatory Item Block Test",
        "target_ref": "DES-ECOM-BLOCK-01"
    }, headers=admin_headers)
    assert res.status_code == 201
    rev_id = res.json()["id"]

    # Attempt to baseline immediately without passing items
    res_baseline = client.put(f"/api/reviews/{rev_id}", json={
        "is_baselined": True,
        "status": "passed",
        "outcome": "approved"
    }, headers=ta_headers)
    assert res_baseline.status_code == 400
    assert "Mandatory checklist items remain unresolved or failed" in res_baseline.json()["detail"]


def test_design_review_baselining_blocked_if_open_major_findings_exist(admin_headers, ta_headers):
    """Attempting to baseline a design review with an open Major finding returns HTTP 400."""
    res = client.post("/api/reviews", json={
        "project_id": 1,
        "review_type": "design",
        "title": "Design Baseline Major Finding Block Test",
        "target_ref": "DES-ECOM-BLOCK-02"
    }, headers=admin_headers)
    assert res.status_code == 201
    rev = res.json()
    rev_id = rev["id"]

    # Pass all 10 checklist items
    for item in rev["checklist_items"]:
        client.put(f"/api/reviews/checklist-items/{item['id']}", json={"result": "pass"}, headers=admin_headers)

    # Log an open Major finding
    fnd_res = client.post(f"/api/reviews/{rev_id}/findings", json={
        "location": "Section 4.1 Payment Gateway",
        "description": "Missing transaction idempotency key on refund webhooks",
        "severity": "Major",
        "category": "conflict",
        "owner": "carlos_ta"
    }, headers=admin_headers)
    assert fnd_res.status_code == 201

    # Attempt to baseline
    res_baseline = client.put(f"/api/reviews/{rev_id}", json={
        "is_baselined": True,
        "status": "passed",
        "decision": "Accepted"
    }, headers=ta_headers)
    assert res_baseline.status_code == 400
    assert "open Major finding(s) must be resolved and verified first" in res_baseline.json()["detail"]


def test_design_review_author_cannot_approve_own_artifact(admin_headers):
    """Separation of duties: artifact author is forbidden from approving or baselining own review."""
    res = client.post("/api/reviews", json={
        "project_id": 1,
        "review_type": "design",
        "title": "Author Self-Approval Test",
        "target_ref": "DES-ECOM-AUTHOR-01",
        "author_name": "carlos_ta"
    }, headers=admin_headers)
    assert res.status_code == 201
    rev_id = res.json()["id"]

    # Carlos TA attempts to approve
    author_headers = {
        "Authorization": admin_headers["Authorization"],
        "X-User": "carlos_ta",
        "X-Role": "Technical Architect"
    }
    res_approve = client.put(f"/api/reviews/{rev_id}", json={
        "is_baselined": True,
        "status": "passed",
        "decision": "Accepted"
    }, headers=author_headers)
    assert res_approve.status_code == 403
    assert "Author cannot be the sole reviewer or approve their own artifact" in res_approve.json()["detail"]


def test_design_review_successful_baselining_and_immutability(admin_headers, qm_headers):
    """When all mandatory items pass and findings are clear, baselining succeeds and freezes review immutably."""
    res = client.post("/api/reviews", json={
        "project_id": 1,
        "review_type": "design",
        "title": "Successful Design Baseline Test",
        "target_ref": "DES-ECOM-SUCCESS-01",
        "author_name": "carlos_ta"
    }, headers=admin_headers)
    assert res.status_code == 201
    rev = res.json()
    rev_id = rev["id"]

    # Pass all 10 checklist items
    for item in rev["checklist_items"]:
        client.put(f"/api/reviews/checklist-items/{item['id']}", json={"result": "pass"}, headers=admin_headers)

    # Independent Quality Manager baselines the review
    res_baseline = client.put(f"/api/reviews/{rev_id}", json={
        "is_baselined": True,
        "status": "passed",
        "decision": "Accepted",
        "outcome_notes": "Architectural verification passed; transaction state machine confirmed."
    }, headers=qm_headers)
    assert res_baseline.status_code == 200
    baselined_data = res_baseline.json()
    assert baselined_data["is_baselined"] is True
    assert baselined_data["is_closed"] is True
    assert baselined_data["decision"] == "Accepted"

    # Subsequent modification attempts must be rejected as immutable
    res_modify = client.put(f"/api/reviews/{rev_id}", json={
        "status": "in_progress"
    }, headers=qm_headers)
    assert res_modify.status_code == 400
    assert "Closed reviews are immutable" in res_modify.json()["detail"]


# ═══════════════════════════════════════════════════════════════════════════
# 2. Peer Code Reviews & Developer Task Gating Procedure
# ═══════════════════════════════════════════════════════════════════════════

def test_dev_task_request_code_review_spawns_10_point_checklist(admin_headers, dev_headers):
    """Requesting a code review on a dev task creates a code review with 10 standard items."""
    task_res = client.post("/api/tasks", json={
        "project_id": 1,
        "title": "Implement Idempotent Payment Webhook Handler",
        "description": "Handles Stripe/PayPal webhook callbacks with idempotency check",
        "priority": "high",
        "code_reference": "PR #108 on branch feature/payment-idempotency"
    }, headers=admin_headers)
    assert task_res.status_code == 201
    task = task_res.json()
    task_id = task["id"]

    # Developer requests code review
    req_res = client.post(f"/api/tasks/{task_id}/request-review?notes=Ready+for+review", headers=dev_headers)
    assert req_res.status_code == 200
    updated_task = req_res.json()
    assert updated_task["status"] == "code_review"
    assert updated_task["review_id"] is not None

    # Inspect created code review
    rev_res = client.get(f"/api/reviews/{updated_task['review_id']}", headers=admin_headers)
    assert rev_res.status_code == 200
    rev = rev_res.json()
    assert rev["review_type"] == "code"
    assert len(rev["checklist_items"]) == 10
    categories = [ci["category"] for ci in rev["checklist_items"]]
    assert "correctness" in categories
    assert "transaction" in categories
    assert "duplicate_prevention" in categories
    assert "test_coverage" in categories


def test_code_review_developer_forbidden_from_self_approval(admin_headers, dev_headers):
    """Developer role and assigned developer are strictly forbidden from approving code reviews."""
    # Create task assigned to developer id 3 (seeded developer)
    task_res = client.post("/api/tasks", json={
        "project_id": 1,
        "title": "Payment Gateway Adapter",
        "developer_id": 3
    }, headers=admin_headers)
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # Request review
    req_res = client.post(f"/api/tasks/{task_id}/request-review", headers=admin_headers)
    rev_id = req_res.json()["review_id"]

    # Developer attempts to approve
    res_approve = client.put(f"/api/reviews/{rev_id}", json={
        "status": "passed",
        "outcome": "approved"
    }, headers=dev_headers)
    assert res_approve.status_code == 403
    assert "strictly prohibited from self-approval" in res_approve.json()["detail"]


def test_task_completion_blocked_without_passed_code_review(admin_headers):
    """Task status cannot transition to completed without an approved code review."""
    task_res = client.post("/api/tasks", json={
        "project_id": 1,
        "title": "Cart State Management Task"
    }, headers=admin_headers)
    task_id = task_res.json()["id"]

    # Attempt to complete task immediately
    res_comp = client.put(f"/api/tasks/{task_id}", json={"status": "completed"}, headers=admin_headers)
    assert res_comp.status_code == 400
    assert "Task cannot be completed without a linked code review record" in res_comp.json()["detail"]


def test_code_review_re_review_cycle_generation(admin_headers, qm_headers):
    """Decision 'Re-review required' auto-generates linked next review cycle with carried forward items."""
    res = client.post("/api/reviews", json={
        "project_id": 1,
        "review_type": "code",
        "title": "Peer Review with Rework Needed",
        "target_ref": "CODE-REV-REWORK-01"
    }, headers=admin_headers)
    assert res.status_code == 201
    rev = res.json()
    rev_id = rev["id"]

    # Fail one item
    client.put(f"/api/reviews/checklist-items/{rev['checklist_items'][0]['id']}", json={
        "result": "fail",
        "comments": "Unit test coverage for retry logic is missing"
    }, headers=admin_headers)

    # QM records decision 'Re-review required'
    res_dec = client.put(f"/api/reviews/{rev_id}", json={
        "decision": "Re-review required",
        "comments": "Fix retry unit tests and resubmit for review"
    }, headers=qm_headers)
    assert res_dec.status_code == 200
    data = res_dec.json()
    assert data["decision"] == "Re-review required"
    assert data["is_closed"] is True

    # Confirm child review cycle was generated in DB
    db = SessionLocal()
    child_rev = db.query(Review).filter(Review.parent_review_id == rev_id).first()
    assert child_rev is not None
    assert child_rev.version == 2
    assert "Re-review Cycle 2" in child_rev.title
    assert child_rev.is_closed is False
    assert len(child_rev.checklist_items) == 10
    db.close()


# ═══════════════════════════════════════════════════════════════════════════
# 3. Test Case Management, Execution & Idempotency Simulation
# ═══════════════════════════════════════════════════════════════════════════

def test_test_case_creation_and_canonical_id(admin_headers):
    """Test case creation allocates sequential canonical QMS ID with format AMS-ECOM-TST-XXXX."""
    res = client.post("/api/tests", json={
        "project_id": 1,
        "scenario_title": "Verify Checkout Idempotency under Network Retries",
        "scenario_category": "transaction",
        "preconditions": "Cart initialized with 1 item; mock payment gateway active",
        "test_steps": "1. Submit checkout request\n2. Simulate timeout\n3. Resubmit same request",
        "expected_result": "Single payment authorization created; zero duplicate orders",
        "is_mandatory": True
    }, headers=admin_headers)
    assert res.status_code == 200
    tc = res.json()
    assert tc["tc_code"].startswith("TC-")
    assert tc["qms_id"] is not None
    assert "-TST-" in tc["qms_id"]
    assert tc["status"] == "not_run"


def test_test_execution_recording_and_audit(tester_headers):
    """Tester executes test case, recording outcome, evidence notes, and audit entry."""
    tcs = client.get("/api/tests?project_id=1", headers=tester_headers).json()
    assert len(tcs) > 0
    tc_id = tcs[0]["id"]

    res = client.post(f"/api/tests/{tc_id}/execute", json={
        "status": "pass",
        "actual_result": "Transaction succeeded with idempotency key registered in ledger",
        "evidence_notes": "Verified webhook logs in audit ledger; 0 duplicate callbacks",
        "evidence_url": "https://ci.smartqms.io/builds/881"
    }, headers=tester_headers)
    assert res.status_code == 200
    exec_tc = res.json()
    assert exec_tc["status"] == "pass"
    assert exec_tc["actual_result"] == "Transaction succeeded with idempotency key registered in ledger"
    assert exec_tc["tester_id"] is not None


def test_test_execution_non_tester_role_rejected_403(admin_headers, dev_headers):
    """Developer role is forbidden from recording formal test executions (HTTP 403)."""
    tcs = client.get("/api/tests?project_id=1", headers=admin_headers).json()
    tc_id = tcs[0]["id"]

    res = client.post(f"/api/tests/{tc_id}/execute", json={
        "status": "pass",
        "actual_result": "Developer self-test"
    }, headers=dev_headers)
    assert res.status_code == 403
    assert "Access denied" in res.json()["detail"]


def test_simulated_payment_gateway_idempotency_prevents_duplicate_charge(admin_headers):
    """Simulated payment gateway detects duplicate idempotency keys and prevents double charges."""
    import uuid
    idem_key = f"idem-p5-test-{uuid.uuid4().hex[:8]}"

    # First attempt: Charge succeeds
    res1 = client.post("/api/tests/simulate-payment-gateway", json={
        "order_id": "ORD-P5-001",
        "amount": 129.50,
        "currency": "USD",
        "idempotency_key": idem_key
    }, headers=admin_headers)
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["status"] == "PROCESSED_SUCCESSFULLY"
    assert data1.get("is_duplicate", False) is False
    assert data1.get("prevented_double_charge", False) is False

    # Second attempt with same idempotency key: Duplicate callback caught
    res2 = client.post("/api/tests/simulate-payment-gateway", json={
        "order_id": "ORD-P5-001",
        "amount": 129.50,
        "currency": "USD",
        "idempotency_key": idem_key
    }, headers=admin_headers)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["status"] == "DUPLICATE_CALLBACK_PREVENTED"
    assert data2["is_duplicate"] is True
    assert data2["prevented_double_charge"] is True


# ═══════════════════════════════════════════════════════════════════════════
# 4. Transaction Defect Taxonomy, Retest Lifecycle & Root Cause Analysis
# ═══════════════════════════════════════════════════════════════════════════

def test_transaction_defect_taxonomy_validation(admin_headers):
    """Transaction defects strictly require valid sub-types; invalid sub-types return 422."""
    # Missing sub_type
    res_missing = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Transaction error without sub-type",
        "description": "Error in payment processing",
        "category": "transaction",
        "severity": "high",
        "priority": "high",
        "affected_module": "Payment Gateway",
        "steps_to_reproduce": "1. Add to cart\n2. Click checkout",
        "expected_result": "Payment processes cleanly",
        "actual_result": "Fails without sub_type"
    }, headers=admin_headers)
    assert res_missing.status_code == 422
    assert "sub-type code" in str(res_missing.json()["detail"])

    # Invalid sub_type
    res_invalid = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Invalid sub-type defect",
        "description": "Payment failed",
        "category": "transaction",
        "sub_type": "TXN-BOGUS",
        "severity": "high",
        "priority": "high",
        "affected_module": "Payment Gateway",
        "steps_to_reproduce": "1. Add to cart\n2. Click checkout",
        "expected_result": "Payment processes cleanly",
        "actual_result": "Fails with invalid sub_type"
    }, headers=admin_headers)
    assert res_invalid.status_code == 422
    assert "Must be one of" in str(res_invalid.json()["detail"])

    # Valid TXN-DUP creation
    res_valid = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Duplicate charge on payment timeout retry",
        "description": "Customer charged twice when retry triggered before gateway confirmation",
        "category": "transaction",
        "sub_type": "TXN-DUP",
        "severity": "critical",
        "priority": "critical",
        "affected_module": "Payment Gateway",
        "steps_to_reproduce": "1. Submit payment\n2. Trigger retry",
        "expected_result": "Single payment authorization",
        "actual_result": "Duplicate payment authorizations logged",
        "phase_injected": "Design",
        "phase_detected": "Test"
    }, headers=admin_headers)
    assert res_valid.status_code == 200
    defect = res_valid.json()
    assert defect["category"] == "transaction"
    assert defect["sub_type"] == "TXN-DUP"
    assert defect["qms_id"] is not None
    assert "-DEF-" in defect["qms_id"]


def test_defect_retest_failure_automatically_reopens_defect(admin_headers):
    """When a defect is in retest and retest_result='failed', it automatically reopens to 'open'."""
    res = client.post("/api/defects", json={
        "project_id": 1,
        "title": "Amount rounding discrepancy in checkout",
        "description": "Tax calculated as 10.05 instead of 10.04",
        "category": "transaction",
        "sub_type": "TXN-AMT",
        "severity": "medium",
        "priority": "medium",
        "affected_module": "Checkout Engine",
        "steps_to_reproduce": "1. Add tax-eligible item\n2. View total",
        "expected_result": "Tax is 10.04",
        "actual_result": "Tax calculated as 10.05"
    }, headers=admin_headers)
    assert res.status_code == 200
    def_id = res.json()["id"]

    # Transition to fixed
    client.put(f"/api/defects/{def_id}/status", json={"new_status": "fixed"}, headers=admin_headers)

    # Retest fails -> Defect automatically reopened
    res_retest = client.put(f"/api/defects/{def_id}/status", json={
        "new_status": "retest",
        "retest_result": "failed",
        "comments": "Discrepancy still reproduced on JPY currency checkout"
    }, headers=admin_headers)
    assert res_retest.status_code == 200
    data = res_retest.json()
    assert data["status"] == "open"
    assert data["retest_result"] == "failed"


def test_defect_root_cause_analysis_and_capa_ranking(admin_headers):
    """Defect updates persist RCA fields, and capa-ranking returns severity-weighted items."""
    defects = client.get("/api/defects?project_id=1", headers=admin_headers).json()
    def_id = defects[0]["id"]

    res_rca = client.put(f"/api/defects/{def_id}/status", json={
        "new_status": "in_progress",
        "root_cause": "Race condition between webhook ingestion and user redirect",
        "corrective_action": "Implement distributed lock on payment_intent_id",
        "preventive_action": "Add webhook idempotency test case to regression suite",
        "resolution_notes": "Implemented Redis-backed mutex with 10s TTL"
    }, headers=admin_headers)
    assert res_rca.status_code == 200
    updated = res_rca.json()
    assert updated["root_cause"] == "Race condition between webhook ingestion and user redirect"
    assert updated["corrective_action"] == "Implement distributed lock on payment_intent_id"

    # Inspect CAPA ranking endpoint
    res_capa = client.get("/api/defects/capa-ranking?project_id=1")
    assert res_capa.status_code == 200
    rankings = res_capa.json()
    assert isinstance(rankings, list)
    if rankings:
        assert "sub_type" in rankings[0]
        assert "severity_weighted_score" in rankings[0]
        assert "corrective_action" in rankings[0]
        assert "preventive_action" in rankings[0]


# ═══════════════════════════════════════════════════════════════════════════
# 5. End-to-End Traceability Matrix Gaps & Release Gate Integration
# ═══════════════════════════════════════════════════════════════════════════

def test_traceability_matrix_identifies_engineering_gaps(admin_headers):
    """Traceability matrix links QO -> REQ -> DES -> CODE -> TST and highlights gaps."""
    res = client.get("/api/traceability/matrix?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    assert "matrix" in data
    assert data["total_requirements"] > 0

    # Ensure items have coverage gaps list
    for item in data["matrix"]:
        assert "coverage_gaps" in item
        assert isinstance(item["coverage_gaps"], list)


def test_release_gate_evaluates_execute_and_verify_criteria(admin_headers):
    """Release Gate engine evaluates critical defect clearance and design review baselining."""
    res = client.post("/api/releases/1/evaluate", headers=admin_headers)
    assert res.status_code == 200
    rel = res.json()
    assert "gate_results" in rel
    check_codes = [g["check_code"] for g in rel["gate_results"]]
    assert "GATE-DEFECT" in check_codes
    assert "GATE-DESIGN" in check_codes
    assert "GATE-CODE" in check_codes
    assert "GATE-TEST" in check_codes
