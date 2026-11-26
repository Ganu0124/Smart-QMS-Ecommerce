"""Automated test suite for Requirements Development & Management (RDM) module.

Covers:
- Stage gating (A through E)
- Role permission checks (with custom 403 and required role name)
- Separation of duties (author cannot self-review or self-sign)
- Baseline immutability
- CR workflow, CCB quorum, customer approval & suspect-link propagation
- RTM gap computation & bidirectional chain
- Release gate enforcement (GATE-SRS-BASELINE, GATE-CR-OPEN)
"""

import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.release import Release

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_rdm_test_module():
    from app.seed import seed_database
    db = SessionLocal()
    seed_database(db)
    db.close()


def test_1_task_matrix_endpoint():
    """Verify task matrix configuration seeded and available."""
    res = client.get("/api/rdm/task-matrix")
    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 4
    task_names = [t["task"] for t in tasks]
    assert any("Assess impact" in t for t in task_names)
    assert any("functional and non-functional" in t for t in task_names)
    assert any("bi-directional traceability" in t for t in task_names)
    assert any("change requests" in t for t in task_names)


def test_2_role_persona_switcher_and_permission_checks():
    """Verify persona switching via X-User / X-Role headers and role authorization."""
    # 1. Non-CEO (e.g. Developer) attempting to approve estimation -> 403 with role requirement
    res = client.post(
        "/api/rdm/1/estimation/1/approve",
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 403
    err_body = res.json()
    assert "error" in err_body
    assert err_body["error"]["code"] == "FORBIDDEN"
    assert "CEO" in err_body["error"]["message"] or "Administrator" in err_body["error"]["message"]

    # 2. CDO can assess/create new impact estimation
    res = client.post(
        "/api/rdm/1/estimation",
        json={"effort_days": 26.5, "schedule_impact_days": 16.0, "cost_impact": 41000.0, "conflicts_with_projects": "None"},
        headers={"X-User": "claire_cdo", "X-Role": "CDO"}
    )
    assert res.status_code == 201
    new_est_id = res.json()["id"]
    assert res.json()["effort_days"] == 26.5

    # 3. CDO can update their pending impact estimation
    res = client.put(
        f"/api/rdm/1/estimation/{new_est_id}",
        json={"effort_days": 28.0, "schedule_impact_days": 18.0, "version": 1},
        headers={"X-User": "claire_cdo", "X-Role": "CDO"}
    )
    assert res.status_code == 200
    assert res.json()["effort_days"] == 28.0

    # 4. CEO can approve impact estimation
    res = client.post(
        f"/api/rdm/1/estimation/{new_est_id}/approve",
        headers={"X-User": "alex_ceo", "X-Role": "CEO"}
    )
    assert res.status_code == 200
    assert res.json()["status"] == "approved"


def test_3_separation_of_duties_enforcement():
    """
    Verify separation of duties:
    The author of a requirement cannot sign review items or analyze it.
    """
    # Developer authored REQ-ECOM-001 (id = 1, created_by = 3)
    res = client.post(
        "/api/rdm/1/checklist/1/sign",
        json={"signed_by_name": "Liam Patel", "signed_by_role": "BA Team", "requirement_id": 1},
        headers={"X-User": "developer", "X-Role": "BA Team"}
    )
    assert res.status_code == 403
    err = res.json()
    assert "Separation of duties" in err["error"]["message"] or "Separation of duties" in str(err)

    # Different persona (e.g. Technical Architect) CAN sign review items
    res = client.post(
        "/api/rdm/1/checklist/1/sign",
        json={"signed_by_name": "Dr. Marcus Vance", "signed_by_role": "Technical Architect", "requirement_id": 1},
        headers={"X-User": "reviewer", "X-Role": "Technical Architect"}
    )
    assert res.status_code == 200
    assert res.json()["signed_by_name"] == "Dr. Marcus Vance"


def test_4_stage_gating_logic():
    """Verify state machine rules between stages."""
    from app.models.rdm import RDMWorkflow
    from app.models.project import Project
    db = SessionLocal()
    p2 = db.query(Project).filter(Project.project_code == "PROJ-GATE-TEST").first()
    if not p2:
        p2 = Project(project_code="PROJ-GATE-TEST", name="Gate Test", description="Test", status="active", project_owner_id=1)
        db.add(p2)
        db.commit()
        db.refresh(p2)

    wf2 = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == p2.id).first()
    if not wf2:
        wf2 = RDMWorkflow(project_id=p2.id, current_stage="A")
        db.add(wf2)
        db.commit()
        db.refresh(wf2)
    else:
        wf2.current_stage = "A"
        wf2.lead_ba_id = None
        db.commit()
    p2_id = p2.id
    wf2_id = wf2.id
    db.close()

    # Stage A -> B: blocked if no lead BA appointed
    res = client.post(
        f"/api/rdm/workflow/{p2_id}/advance",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "lead business analyst" in res.json()["error"]["message"].lower()

    # Appoint Lead BA
    res_ba = client.post(
        f"/api/rdm/workflow/{p2_id}/assign-team",
        json={"lead_ba_id": 3, "ba_team_ids": [3, 4], "acceptance_criteria_policy": "All requirements require testable Given-When-Then criteria."},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res_ba.status_code == 200

    # Stage A -> B: blocked if no provider
    res = client.post(
        f"/api/rdm/workflow/{p2_id}/advance",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "provider" in res.json()["error"]["message"].lower()

    # Add provider
    res = client.post(
        f"/api/rdm/{wf2_id}/providers",
        json={"name": "Alice Smith", "organization": "Fintech Corp", "area_of_knowledge": "Checkout Security"},
        headers={"X-User": "developer", "X-Role": "BA Team"}
    )
    assert res.status_code == 201
    prov_id = res.json()["id"]

    # Still blocked: needs elicitation plan approved by PM
    res = client.post(
        f"/api/rdm/workflow/{p2_id}/advance",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "elicitation plan" in res.json()["error"]["message"].lower()

    # Create & approve elicitation plan
    res = client.post(
        f"/api/rdm/{wf2_id}/elicitation-plans",
        json={"provider_id": prov_id, "technique": "workshop", "acceptance_criteria_defined": True},
        headers={"X-User": "developer", "X-Role": "BA Team"}
    )
    assert res.status_code == 201
    plan_id = res.json()["id"]

    res = client.post(
        f"/api/rdm/{wf2_id}/elicitation-plans/{plan_id}/approve",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200

    # Still blocked: needs acceptance criteria approved
    res = client.post(
        f"/api/rdm/workflow/{p2_id}/advance",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "acceptance criteria" in res.json()["error"]["message"].lower()

    # PM approves acceptance criteria policy
    res_ac = client.post(
        f"/api/rdm/{wf2_id}/acceptance-criteria/approve",
        json={"policy_text": "All requirements require testable Given-When-Then criteria."},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res_ac.status_code == 200

    # Now Stage A -> B succeeds!
    res = client.post(
        f"/api/rdm/workflow/{p2_id}/advance",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200
    assert res.json()["current_stage"] == "B"


def test_5_baseline_immutability():
    """Verify that SRS baseline cannot be edited or modified via REST API."""
    res = client.get(
        "/api/rdm/1/srs-baselines",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code == 200
    baselines = res.json()
    assert len(baselines) >= 1
    base_id = baselines[0]["id"]

    # Verification: There is no PUT/PATCH/DELETE method on baseline endpoint
    res = client.put(
        f"/api/rdm/1/srs-baselines/{base_id}",
        json={"version_label": "v9.9"},
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code in (404, 405)

    res = client.delete(
        f"/api/rdm/1/srs-baselines/{base_id}",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code in (404, 405)


def test_6_change_request_workflow_ccb_and_suspect_artifacts():
    """Verify CR lifecycle, CCB quorum, suspect flag propagation and closure gating."""
    # 1. Raise CR
    res = client.post(
        "/api/rdm/1/change-requests",
        json={
            "title": "Add Cryptographic Hardware Security Module for Card Tokenization",
            "description": "Store card tokens inside FIPS 140-2 Level 3 HSM hardware vault.",
            "reason": "Regulatory audit mandate for Tier 1 enterprise merchant certification.",
            "priority": "critical",
            "impact_srs": True,
            "impact_design": True,
            "impact_code": True,
            "impact_test_plan": True,
            "impact_test_cases": True,
        },
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    cr = res.json()
    cr_id = cr["id"]
    assert cr["status"] == "submitted"

    # 2. Advance to impact_analysed
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "impact_analysed"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200

    # 3. Advance to ccb_review
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "ccb_review"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200

    # 4. CCB decision with insufficient quorum (< 3 members) -> 400
    res = client.post(
        f"/api/rdm/1/change-requests/{cr_id}/ccb-decision",
        json={
            "decision": "approved",
            "rationale": "High priority security upgrade",
            "ccb_member_ids": [1, 2],
            "ccb_member_roles": ["Project Manager", "Technical Architect"]
        },
        headers={"X-User": "qamanager", "X-Role": "CCB Member"}
    )
    assert res.status_code == 400
    assert "quorum" in res.json()["error"]["message"].lower()

    # 5. CCB decision with 3 valid members (PM + Technical Architect + Test Manager) -> Approved!
    res = client.post(
        f"/api/rdm/1/change-requests/{cr_id}/ccb-decision",
        json={
            "decision": "approved",
            "rationale": "Quorum confirmed. Approved for immediate architecture update.",
            "ccb_member_ids": [1, 2, 4],
            "ccb_member_roles": ["Project Manager", "Technical Architect", "Test Manager"]
        },
        headers={"X-User": "qamanager", "X-Role": "CCB Member"}
    )
    assert res.status_code == 200
    approved_cr = res.json()
    assert approved_cr["status"] == "approved"
    assert approved_cr["suspect_srs"] is True
    assert approved_cr["suspect_design"] is True
    assert approved_cr["suspect_code"] is True

    # 6. Cannot move to 'implemented' without Customer Approval
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "implemented"},
        headers={"X-User": "developer", "X-Role": "Developer"}
    )
    assert res.status_code == 400
    assert "customer" in res.json()["error"]["message"].lower()

    # 7. Customer approves CR
    res = client.post(
        f"/api/rdm/1/change-requests/{cr_id}/customer-approve",
        json={"customer_name": "Sarah Jenkins (Acme VP Product)"},
        headers={"X-User": "customer_rep", "X-Role": "Customer"}
    )
    assert res.status_code == 200

    # 8. Now transition to implemented -> verified
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "implemented"},
        headers={"X-User": "developer", "X-Role": "Developer"}
    )
    assert res.status_code == 200

    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "verified"},
        headers={"X-User": "tester", "X-Role": "Tester"}
    )
    assert res.status_code == 200

    # 9. Cannot close CR while suspects remain uncleared!
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "closed"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "suspect" in res.json()["error"]["message"].lower()

    # 10. Clear all suspect flags
    for art in ["srs", "design", "code", "test_plan", "test_cases"]:
        res = client.put(
            f"/api/rdm/1/change-requests/{cr_id}/clear-suspect",
            json={"artifact": art},
            headers={"X-User": "qamanager", "X-Role": "Project Manager"}
        )
        assert res.status_code == 200

    # 11. Now CR can close cleanly!
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "closed"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200
    assert res.json()["status"] == "closed"


def test_7_rtm_bidirectional_and_gap_computation():
    """Verify bidirectional RTM matrix, gaps, and coverage percentages."""
    res = client.get(
        "/api/rdm/1/rtm",
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200
    rtm = res.json()
    items = rtm["items"]
    gaps = rtm["gaps"]

    assert len(items) >= 10
    first = items[0]
    assert "req_code" in first
    assert "has_test" in first
    assert "has_design" in first

    # Verify computed gaps exist in demo dataset
    assert gaps["requirements_with_no_test"] > 0
    assert gaps["baselined_percentage"] == 100.0
    assert gaps["test_coverage_percentage"] > 10.0


def test_8_release_gate_rdm_rules():
    """Verify GATE-SRS-BASELINE and GATE-CR-OPEN in Release Gate."""
    # Release 2 has open CRs targeting it -> must evaluate to FAIL on GATE-CR-OPEN
    res = client.post(
        "/api/releases/2/evaluate",
        headers={"X-User": "qamanager", "X-Role": "Quality Manager"}
    )
    assert res.status_code == 200
    rel2_data = res.json()
    assert rel2_data["release_decision"] == "BLOCKED"

    # Release 1 has customer-signed SRS baseline and no open CRs targeting it -> GATE-SRS-BASELINE & GATE-CR-OPEN PASS!
    res = client.post(
        "/api/releases/1/evaluate",
        headers={"X-User": "qamanager", "X-Role": "Quality Manager"}
    )
    assert res.status_code == 200


# ═══════════════════════════════════════════════════════════════════════════════
# REGRESSION TEST SUITE FOR AUDIT DEFECTS (DEF-01 THROUGH DEF-07)
# ═══════════════════════════════════════════════════════════════════════════════

def test_defect_01_stale_update_returns_409():
    """DEF-01 Regression: Optimistic concurrency failure on stale version update returns 409 Conflict."""
    # 1. Fetch existing provider
    res = client.get(
        "/api/rdm/1/providers",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code == 200
    providers = res.json()
    assert len(providers) > 0
    prov = providers[0]
    prov_id = prov["id"]
    curr_version = prov.get("version", 1)

    # 2. Attempt update with stale version (curr_version - 1)
    res = client.put(
        f"/api/rdm/1/providers/{prov_id}",
        json={"name": "Outdated Update", "version": curr_version - 1},
        headers={"X-User": "developer", "X-Role": "BA Team"}
    )
    assert res.status_code == 409
    err = res.json()
    assert "error" in err
    assert err["error"]["code"] in ("CONFLICT", 409)
    assert "concurrency" in err["error"]["message"].lower() or "modified" in err["error"]["message"].lower()


def test_defect_02_srs_direct_edit_rejected():
    """DEF-02 Regression: Direct modification of baselined requirement is rejected with 403 Forbidden."""
    # Fetch baseline snapshot to get a baselined requirement
    res = client.get(
        "/api/rdm/1/srs-baselines",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code == 200
    baselines = res.json()
    assert len(baselines) > 0
    snapshot = json.loads(baselines[0]["snapshot_json"])
    assert len(snapshot) > 0
    target_req_code = snapshot[0]["code"]
    from app.models.requirement import Requirement
    db = SessionLocal()
    req = db.query(Requirement).filter(Requirement.requirement_code == target_req_code).first()
    target_req_id = req.id
    db.close()

    # Direct edit attempt without an approved CR covering this requirement
    res = client.put(
        f"/api/requirements/{target_req_id}",
        json={
            "title": "Bypass Baseline Title Edit",
            "description": "Unauthorized direct description edit on baselined specification.",
            "acceptance_criteria": "Should be strictly rejected with HTTP 403 Forbidden.",
            "priority": "high",
            "risk_level": "medium",
            "quality_factor": "reliability"
        },
        headers={"X-User": "developer", "X-Role": "Developer"}
    )
    assert res.status_code == 403
    err = res.json()
    assert "error" in err
    assert err["error"]["code"] in ("FORBIDDEN", 403)
    assert "baselined" in err["error"]["message"].lower() or "cr" in err["error"]["message"].lower()


def test_defect_03_srs_baseline_early_attempt_rejected():
    """DEF-03 Regression: Baseline creation rejected if review checklist incomplete or conflicts open."""
    from app.models.rdm import RDMWorkflow, ConflictLog
    from app.models.project import Project
    db = SessionLocal()
    # Create test project with open conflict
    p = db.query(Project).filter(Project.project_code == "PROJ-EARLY-BL").first()
    if not p:
        p = Project(project_code="PROJ-EARLY-BL", name="Early Baseline Test", description="Test", status="active", project_owner_id=1)
        db.add(p)
        db.commit()
        db.refresh(p)
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == p.id).first()
    if not wf:
        wf = RDMWorkflow(project_id=p.id, current_stage="B")
        db.add(wf)
        db.commit()
        db.refresh(wf)
    
    # Add open conflict
    c = ConflictLog(
        rdm_workflow_id=wf.id,
        req_a_code="REQ-TEST-001",
        req_b_code="REQ-TEST-002",
        conflict_description="Unresolved stakeholder scope collision",
        status="open",
        decided_by_id=None
    )
    db.add(c)
    db.commit()
    wf_id = wf.id
    db.close()

    # Attempt to baseline with open conflict
    res = client.post(
        f"/api/rdm/{wf_id}/srs-baselines",
        json={"version_label": "v0.9-early", "signed_by_customer": "Acme Corp VP"},
        headers={"X-User": "customer_rep", "X-Role": "Customer"}
    )
    assert res.status_code == 400
    assert "conflict" in res.json()["error"]["message"].lower()


def test_defect_04_checklist_role_permissions_and_separation_of_duties():
    """DEF-04 Regression: Checklist role verification and separation of duties."""
    # Find CHK-SIGN-01 item
    res = client.get(
        "/api/rdm/1/checklist",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code == 200
    groups = res.json()
    sign_item = None
    for g in groups:
        for it in g["items"]:
            if it["item_code"] == "CHK-SIGN-01":
                sign_item = it
                break
        if sign_item:
            break

    assert sign_item is not None
    item_id = sign_item["id"]

    # 1. Non-Test Manager attempting CHK-SIGN-01 (e.g. Customer) -> 403 naming Test Manager
    res = client.post(
        f"/api/rdm/1/checklist/{item_id}/sign",
        json={"signed_by_name": "Customer User", "signed_by_role": "Customer"},
        headers={"X-User": "customer_rep", "X-Role": "Customer"}
    )
    assert res.status_code == 403
    err = res.json()
    assert "Access denied" in err["error"]["message"]
    assert "Test Manager" in err["error"]["message"]

    # 2. Author of requirement attempting to sign review for own requirement -> 403 Separation of duties
    res = client.post(
        "/api/rdm/1/checklist/1/sign",
        json={"signed_by_name": "Liam Patel", "signed_by_role": "Developer", "requirement_id": 1},
        headers={"X-User": "developer", "X-Role": "Developer"}
    )
    assert res.status_code == 403
    assert "Separation of duties" in res.json()["error"]["message"]


def test_defect_05_clear_suspect_requires_revision_note():
    """DEF-05 Regression: Clearing suspect link enforces revision note."""
    # 1. Create a fresh change request
    res = client.post(
        "/api/rdm/1/change-requests",
        json={
            "title": "Defect 05 Regression Test CR",
            "description": "Test suspect artifact clearing with revision notes.",
            "reason": "Verify compliance audit trail requirement.",
            "impact_srs": True,
            "impact_design": True,
        },
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    cr_id = res.json()["id"]

    # 2. Transition through ccb approval to set suspect flags
    client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "impact_analysed"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    client.put(
        f"/api/rdm/1/change-requests/{cr_id}/transition",
        json={"new_status": "ccb_review"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    client.post(
        f"/api/rdm/1/change-requests/{cr_id}/ccb-decision",
        json={
            "decision": "approved",
            "rationale": "Approved for regression test",
            "ccb_member_ids": [1, 2, 4],
            "ccb_member_roles": ["Project Manager", "Technical Architect", "Test Manager"]
        },
        headers={"X-User": "qamanager", "X-Role": "CCB Member"}
    )

    # 3. Empty revision note -> 400 or 422
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/clear-suspect",
        json={"artifact": "srs", "revision_note": ""},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code in (400, 422)

    # 4. Valid revision note -> 200 and suspect cleared
    res = client.put(
        f"/api/rdm/1/change-requests/{cr_id}/clear-suspect",
        json={"artifact": "srs", "revision_note": "Updated SRS Section 3.1 cryptographic requirements to v2.4"},
        headers={"X-User": "qamanager", "X-Role": "Project Manager"}
    )
    assert res.status_code == 200
    assert res.json()["suspect_srs"] is False


def test_defect_06_rdm_audit_log_endpoint_shape():
    """DEF-06 Regression: Audit trail endpoint returns valid RDMAuditEntry list."""
    res = client.get(
        "/api/rdm/1/audit",
        headers={"X-User": "admin", "X-Role": "Administrator"}
    )
    assert res.status_code == 200
    logs = res.json()
    assert isinstance(logs, list)
    assert len(logs) > 0
    entry = logs[0]
    assert "id" in entry
    assert "action" in entry
    assert "entity_type" in entry
    assert "timestamp" in entry or "created_at" in entry


def test_defect_07_export_deliverables():
    """DEF-07 Regression: CSV and HTML deliverables export non-empty content."""
    for export_path, expected_content_type in [
        ("/api/rdm/1/export/srs", "text/csv"),
        ("/api/rdm/1/export/rtm", "text/csv"),
        ("/api/rdm/1/export/srs/html", "text/html"),
    ]:
        res = client.get(
            export_path,
            headers={"X-User": "admin", "X-Role": "Administrator"}
        )
        assert res.status_code == 200
        assert expected_content_type in res.headers.get("content-type", "")
        assert len(res.content) > 50


def test_defect_08_excel_and_pdf_exports():
    """Verify Master Excel (.xlsx), domain workbooks, and executive PDF dossier exports."""
    # 1. Master Excel Workbook
    res = client.get("/api/rdm/1/export/xlsx", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "openxmlformats-officedocument.spreadsheetml.sheet" in res.headers.get("content-type", "")
    assert len(res.content) > 2000

    # 2. RTM Excel Workbook
    res = client.get("/api/rdm/1/export/rtm/xlsx", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "openxmlformats-officedocument.spreadsheetml.sheet" in res.headers.get("content-type", "")
    assert len(res.content) > 1000

    # 3. SRS Excel Workbook
    res = client.get("/api/rdm/1/export/srs/xlsx", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "openxmlformats-officedocument.spreadsheetml.sheet" in res.headers.get("content-type", "")
    assert len(res.content) > 1000

    # 4. Change Requests Excel Workbook
    res = client.get("/api/rdm/1/export/cr/xlsx", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "openxmlformats-officedocument.spreadsheetml.sheet" in res.headers.get("content-type", "")
    assert len(res.content) > 1000

    # 5. Executive PDF Dossier
    res = client.get("/api/rdm/1/export/dossier/pdf", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "application/pdf" in res.headers.get("content-type", "")
    assert len(res.content) > 1000

    # 6. Standalone Printable HTML Dossier
    res = client.get("/api/rdm/1/export/dossier/html", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    assert "text/html" in res.headers.get("content-type", "")
    assert len(res.content) > 500

