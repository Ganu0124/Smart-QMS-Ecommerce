"""
ShopAssure QMS — RDM Stage D & E Test Suite
Verifies:
1. Stage D: Bi-Directional Requirement Traceability Matrix (RTM):
   - Forward & backward linkage (Objective <-> Requirement <-> Design <-> Code <-> Test <-> Defect).
   - Dynamic engineering gap computation (missing design, missing code, missing tests, failing tests, orphan tests).
   - Formatted Excel exports (.xlsx) for RTM and consolidated project dossiers.
2. Stage E: Change Request (CR) & Change Control Board (CCB) Governance:
   - Canonical QMS IDs (AMS-ECOM-CR-XXXX).
   - Server-enforced 3-member CCB quorum voting (PM + Technical Architect + Test Manager).
   - Automatic suspect artifact flag propagation and engineering task creation upon approval.
   - Mandatory Customer Approval gate before implementation.
   - Suspect clearance gating: CR cannot close while suspect flags remain uncleared.
   - Release Gate integration: open CRs targeting a release block release via GATE-CR-OPEN.

Uses concepts from ISO 9001, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, and CMMI-DEV v2.0 (not formally assessed).
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.database.connection import SessionLocal
from app.models.rdm import RDMWorkflow, ChangeRequest, SRSBaseline
from app.models.task import DevTask
from app.models.release import Release

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    token = create_access_token(data={"sub": "admin@smartqms.io", "username": "admin", "role": "Administrator", "id": 1})
    return {"Authorization": f"Bearer {token}", "X-User": "admin", "X-Role": "Administrator"}

@pytest.fixture(scope="module")
def pm_headers():
    token = create_access_token(data={"sub": "pm@smartqms.io", "username": "diana_pm", "role": "Project Manager", "id": 2})
    return {"Authorization": f"Bearer {token}", "X-User": "diana_pm", "X-Role": "Project Manager"}

@pytest.fixture(scope="module")
def dev_headers():
    token = create_access_token(data={"sub": "developer@smartqms.io", "username": "developer", "role": "Developer", "id": 3})
    return {"Authorization": f"Bearer {token}", "X-User": "developer", "X-Role": "Developer"}

@pytest.fixture(scope="module")
def tester_headers():
    token = create_access_token(data={"sub": "tester@smartqms.io", "username": "tester", "role": "Tester", "id": 4})
    return {"Authorization": f"Bearer {token}", "X-User": "tester", "X-Role": "Tester"}

@pytest.fixture(scope="module")
def customer_headers():
    token = create_access_token(data={"sub": "customer@acme.com", "username": "harold_customer", "role": "Customer", "id": 7})
    return {"Authorization": f"Bearer {token}", "X-User": "harold_customer", "X-Role": "Customer"}


# ═══════════════════════════════════════════════════════════════════════════
# 1. Stage D: Bi-Directional Requirement Traceability Matrix (RTM)
# ═══════════════════════════════════════════════════════════════════════════

def test_stage_d_rtm_matrix_bidirectional_structure(pm_headers):
    """GET /api/rdm/1/rtm returns full bidirectional traceability chains and engineering gaps."""
    res = client.get("/api/rdm/1/rtm", headers=pm_headers)
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "gaps" in data
    items = data["items"]
    gaps = data["gaps"]

    assert len(items) > 0
    first_item = items[0]
    assert "req_code" in first_item
    assert "title" in first_item
    assert "priority" in first_item
    assert "design_reviews" in first_item
    assert "dev_tasks" in first_item
    assert "test_cases" in first_item
    assert "defects" in first_item

    # Verify gap indicators structure
    assert "requirements_with_no_design" in gaps
    assert "requirements_with_no_code" in gaps
    assert "requirements_with_no_test" in gaps
    assert "requirements_with_failing_test" in gaps
    assert "orphan_tests_count" in gaps
    assert "test_coverage_percentage" in gaps
    assert "traceability_completeness_percentage" in gaps
    assert gaps["test_coverage_percentage"] >= 0.0


def test_stage_d_rtm_excel_export_format(admin_headers):
    """GET /api/rdm/1/export/rtm/xlsx returns styled Excel document with PK ZIP magic bytes."""
    res = client.get("/api/rdm/1/export/rtm/xlsx", headers=admin_headers)
    assert res.status_code == 200
    assert "spreadsheetml" in res.headers["content-type"]
    assert res.content.startswith(b"PK\x03\x04")


def test_stage_d_consolidated_dossier_excel_export(admin_headers):
    """GET /api/rdm/1/export/xlsx returns consolidated multi-sheet project workbook."""
    res = client.get("/api/rdm/1/export/xlsx", headers=admin_headers)
    assert res.status_code == 200
    assert "spreadsheetml" in res.headers["content-type"]
    assert res.content.startswith(b"PK\x03\x04")


def test_stage_d_cr_excel_export(admin_headers):
    """GET /api/rdm/1/export/cr/xlsx returns Change Requests register spreadsheet."""
    res = client.get("/api/rdm/1/export/cr/xlsx", headers=admin_headers)
    assert res.status_code == 200
    assert "spreadsheetml" in res.headers["content-type"]
    assert res.content.startswith(b"PK\x03\x04")


# ═══════════════════════════════════════════════════════════════════════════
# 2. Stage E: Change Request (CR) & CCB Governance Lifecycle
# ═══════════════════════════════════════════════════════════════════════════

def test_stage_e_cr_creation_allocates_canonical_id(pm_headers):
    """CR creation allocates sequential canonical QMS ID format AMS-ECOM-CR-XXXX."""
    res = client.post("/api/rdm/1/change-requests", json={
        "title": "Migrate Payment Gateway to Stripe Elements v3",
        "description": "Upgrade SDK to support 3D Secure 2.2 biometric authentication",
        "reason": "Payment card network mandate for reduced fraud liability",
        "priority": "high",
        "impact_srs": True,
        "impact_design": True,
        "impact_code": True,
        "impact_test_plan": True,
        "impact_test_cases": True
    }, headers=pm_headers)
    assert res.status_code == 201
    cr = res.json()
    assert cr["cr_code"].startswith("CR-")
    assert cr["qms_id"] is not None
    assert "-CR-" in cr["qms_id"]
    assert cr["status"] == "submitted"


def test_stage_e_cr_creation_unauthorized_role_rejected_403(customer_headers):
    """Customer role is forbidden from directly authoring internal engineering CRs (HTTP 403)."""
    res = client.post("/api/rdm/1/change-requests", json={
        "title": "Customer Unauthorized CR",
        "description": "Direct injection attempt",
        "reason": "Invalid role test",
        "priority": "low"
    }, headers=customer_headers)
    assert res.status_code == 403
    assert "Access denied" in res.json()["detail"]


def test_stage_e_ccb_decision_requires_quorum_voting_rejection(pm_headers):
    """Recording a CCB decision on a CR without 3-member quorum returns HTTP 400."""
    # 1. Create CR
    cr_res = client.post("/api/rdm/1/change-requests", json={
        "title": "Quorum Validation Test CR",
        "description": "Test quorum enforcement",
        "reason": "QMS compliance verification",
        "priority": "medium"
    }, headers=pm_headers)
    assert cr_res.status_code == 201
    cr_id = cr_res.json()["id"]

    # 2. Advance to impact_analysed -> ccb_review
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "impact_analysed"}, headers=pm_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "ccb_review"}, headers=pm_headers)

    # 3. Attempt decision with only 2 members (< 3 quorum) -> 400
    ccb_res = client.post(f"/api/rdm/1/change-requests/{cr_id}/ccb-decision", json={
        "decision": "approved",
        "rationale": "Premature approval attempt",
        "ccb_member_ids": [1, 2],
        "ccb_member_roles": ["Project Manager", "Technical Architect"]
    }, headers=pm_headers)
    assert ccb_res.status_code == 400
    assert "quorum" in ccb_res.json()["detail"].lower() or "quorum" in str(ccb_res.json()).lower()


def test_stage_e_ccb_approval_propagates_suspect_flags_and_creates_tasks(pm_headers):
    """CCB approval with 3-member quorum activates suspect flags and spawns update tasks."""
    cr_res = client.post("/api/rdm/1/change-requests", json={
        "title": "Implement Webhook Mutex Lock CR",
        "description": "Distributed locking to prevent duplicate charge callbacks",
        "reason": "TXN-DUP mitigation",
        "priority": "critical",
        "impact_srs": True,
        "impact_design": True,
        "impact_code": True,
        "impact_test_plan": True,
        "impact_test_cases": True
    }, headers=pm_headers)
    cr_id = cr_res.json()["id"]

    # Advance to ccb_review
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "impact_analysed"}, headers=pm_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "ccb_review"}, headers=pm_headers)

    # CCB quorum vote (PM, Technical Architect, Test Manager)
    ccb_res = client.post(f"/api/rdm/1/change-requests/{cr_id}/ccb-decision", json={
        "decision": "approved",
        "rationale": "Quorum confirmed. Approved for immediate architecture & test updates.",
        "ccb_member_ids": [1, 2, 4],
        "ccb_member_roles": ["Project Manager", "Technical Architect", "Test Manager"]
    }, headers=pm_headers)
    assert ccb_res.status_code == 200
    cr_data = ccb_res.json()
    assert cr_data["status"] == "approved"
    assert cr_data["suspect_srs"] is True
    assert cr_data["suspect_design"] is True
    assert cr_data["suspect_code"] is True
    assert cr_data["suspect_test_plan"] is True
    assert cr_data["suspect_test_cases"] is True

    # Verify engineering tasks were generated
    db = SessionLocal()
    tasks = db.query(DevTask).filter(DevTask.title.contains(cr_data["cr_code"])).all()
    assert len(tasks) >= 3
    db.close()


def test_stage_e_customer_approval_gate_before_implementation(pm_headers, dev_headers, customer_headers):
    """CR cannot move to 'implemented' before Customer Approval is formally recorded."""
    cr_res = client.post("/api/rdm/1/change-requests", json={
        "title": "Customer Approval Gate CR Test",
        "description": "Test customer approval requirement",
        "reason": "Stage E governance",
        "priority": "medium",
        "impact_code": True
    }, headers=pm_headers)
    cr_id = cr_res.json()["id"]

    # Move to ccb_review and approve with quorum
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "impact_analysed"}, headers=pm_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "ccb_review"}, headers=pm_headers)
    client.post(f"/api/rdm/1/change-requests/{cr_id}/ccb-decision", json={
        "decision": "approved",
        "rationale": "Approved by CCB",
        "ccb_member_ids": [1, 2, 4],
        "ccb_member_roles": ["Project Manager", "Technical Architect", "Test Manager"]
    }, headers=pm_headers)

    # Attempt to transition directly to 'implemented' -> Blocked!
    res_imp = client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={
        "new_status": "implemented"
    }, headers=dev_headers)
    assert res_imp.status_code == 400
    assert "customer" in str(res_imp.json()).lower()

    # Customer formally signs off
    res_cust = client.post(f"/api/rdm/1/change-requests/{cr_id}/customer-approve", json={
        "customer_name": "Harold Finch (Acme Corp)"
    }, headers=customer_headers)
    assert res_cust.status_code == 200
    assert res_cust.json()["customer_approved_by"] == "Harold Finch (Acme Corp)"

    # Now implementation succeeds
    res_imp_ok = client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={
        "new_status": "implemented"
    }, headers=dev_headers)
    assert res_imp_ok.status_code == 200


def test_stage_e_suspect_clearance_gate_before_closure(pm_headers, dev_headers, tester_headers, customer_headers):
    """CR cannot transition to 'closed' while suspect artifact flags remain uncleared."""
    cr_res = client.post("/api/rdm/1/change-requests", json={
        "title": "Suspect Clearance Gate CR Test",
        "description": "Verify that uncleared suspects block closure",
        "reason": "Closed-loop traceability compliance",
        "priority": "high",
        "impact_srs": True,
        "impact_code": True
    }, headers=pm_headers)
    cr_id = cr_res.json()["id"]

    # Advance, approve, customer sign, implement, verify
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "impact_analysed"}, headers=pm_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "ccb_review"}, headers=pm_headers)
    client.post(f"/api/rdm/1/change-requests/{cr_id}/ccb-decision", json={
        "decision": "approved",
        "rationale": "CCB Quorum Approved",
        "ccb_member_ids": [1, 2, 4],
        "ccb_member_roles": ["Project Manager", "Technical Architect", "Test Manager"]
    }, headers=pm_headers)
    client.post(f"/api/rdm/1/change-requests/{cr_id}/customer-approve", json={"customer_name": "Harold Finch"}, headers=customer_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "implemented"}, headers=dev_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "verified"}, headers=tester_headers)

    # Attempt to close while suspects are active -> Blocked!
    res_close = client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "closed"}, headers=pm_headers)
    assert res_close.status_code == 400
    assert "suspect" in str(res_close.json()).lower()

    # Clear suspects
    client.put(f"/api/rdm/1/change-requests/{cr_id}/clear-suspect", json={"artifact": "srs"}, headers=pm_headers)
    client.put(f"/api/rdm/1/change-requests/{cr_id}/clear-suspect", json={"artifact": "code"}, headers=pm_headers)

    # Now close succeeds!
    res_close_ok = client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={"new_status": "closed"}, headers=pm_headers)
    assert res_close_ok.status_code == 200
    assert res_close_ok.json()["status"] == "closed"


def test_stage_e_optimistic_concurrency_stale_update_returns_409(pm_headers):
    """Updating a CR with an outdated version token returns HTTP 409 Conflict."""
    cr_res = client.post("/api/rdm/1/change-requests", json={
        "title": "CR Optimistic Concurrency Test",
        "description": "Test version mismatch detection",
        "reason": "Integrity check",
        "priority": "low"
    }, headers=pm_headers)
    cr_id = cr_res.json()["id"]

    # Attempt transition with stale version 99
    res_stale = client.put(f"/api/rdm/1/change-requests/{cr_id}/transition", json={
        "new_status": "impact_analysed",
        "version": 99
    }, headers=pm_headers)
    assert res_stale.status_code == 409
    assert "concurrency" in str(res_stale.json()).lower() or "version" in str(res_stale.json()).lower()


def test_stage_e_release_gate_blocks_on_open_change_requests(pm_headers):
    """Release Gate rule GATE-CR-OPEN blocks release candidate when unresolved CRs target it."""
    # Release 2 has open CRs targeting it in seed data
    res = client.post("/api/releases/2/evaluate", headers=pm_headers)
    assert res.status_code == 200
    rel = res.json()
    assert rel["release_decision"] == "BLOCKED"
    gate_codes = [g["check_code"] for g in rel["gate_results"]]
    assert "GATE-CR-OPEN" in gate_codes
    cr_gate = next(g for g in rel["gate_results"] if g["check_code"] == "GATE-CR-OPEN")
    assert cr_gate["status"] == "FAIL"
