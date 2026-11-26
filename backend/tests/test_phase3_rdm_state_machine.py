"""Automated test suite for Phase 3 Requirements Development & Management (RDM) State Machine.

Validates:
1. Stage A: Appointment of Lead BA & Team by Project Manager / Delivery Head (with role enforcement & 403s)
2. Stage A: Elicitation Technique Guidelines library endpoint (6 techniques, checklists, risks, e-commerce examples)
3. Stage A: Provider Registry with canonical QMS IDs, locations, availability, mandatory flag
4. Stage A: Customer Artifact Review Log
5. Stage A: Elicitation Plans per provider and PM approval
6. Stage A: Objective Acceptance Criteria Policy definition and PM approval
7. Stage A Exit Rule: Lead BA assigned, providers registered, plan approved, acceptance criteria approved
8. Stage B: Elicitation Sessions with structured needs (highlighting derived unstated needs)
9. Stage B: Source-Required Rule on SRS Requirements (HTTP 422 if unsourced)
10. Stage B: Conflict Log & Resolution Decided By
11. Stage B: Interactive Prototype Records with rejection open-items
12. Stage B: Separation of Duties on Requirement Review Checklist (author cannot sign review items)
13. Stage B: Assumptions & Risks Communication (PM) and Provider Acknowledgment
14. Stage B: Pre-Baseline Coverage Warnings (unconsulted mandatory providers and orphan needs)
15. Stage B: Customer Sign-off Refusal Gating (fails if checklist incomplete, conflicts open, assumptions uncommunicated, or unsourced reqs)
16. Stage B: Baseline Immutability (editing a baselined requirement returns HTTP 400) and SHA-256 hash verification
17. Stage B: Requirement Dependency Map endpoint
"""

import pytest
import json
import hashlib
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.rdm import (
    RDMWorkflow, RequirementProvider, CustomerArtifactReviewLog, ElicitationPlan,
    ElicitationSession, ConflictLog, AssumptionRisk, PrototypeRecord,
    RDMChecklistItem, SRSBaseline
)
from app.models.requirement import Requirement
from app.models.project import Project
from app.models.user import User

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase3_database():
    """Ensure database has baseline demonstration data."""
    from app.database.init_db import init_db
    db = SessionLocal()
    init_db(session=db)
    db.close()


# ─── 1. Stage A: Lead BA Appointment & Role Authorization ───────────────────

def test_stage_a_lead_ba_appointment_unauthorized_roles():
    """Verify unauthorized roles (Developer, QA Lead, Tester, Customer) get HTTP 403 naming required roles."""
    unauthorized_personas = [
        ("liam_dev", "Developer"),
        ("charlie_qa", "QA Lead"),
        ("tara_test", "Test Manager"),
        ("emma_cust", "Customer"),
    ]
    for username, role in unauthorized_personas:
        res = client.post(
            "/api/rdm/workflow/1/assign-team",
            json={"lead_ba_id": 3, "ba_team_ids": [3, 4]},
            headers={"X-User": username, "X-Role": role}
        )
        assert res.status_code == 403, f"Expected 403 for {role}, got {res.status_code}"
        err = res.json()["error"]
        assert err["code"] == "FORBIDDEN"
        assert "Project Manager" in err["message"] or "Delivery Head" in err["message"]


def test_stage_a_lead_ba_appointment_authorized_roles():
    """Verify Project Manager and Delivery Head can appoint Lead BA and assign team."""
    for username, role in [("david_pm", "Project Manager"), ("marcus_head", "Delivery Head")]:
        res = client.post(
            "/api/rdm/workflow/1/assign-team",
            json={
                "lead_ba_id": 3,
                "ba_team_ids": [3, 4],
                "acceptance_criteria_policy": "All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics."
            },
            headers={"X-User": username, "X-Role": role}
        )
        assert res.status_code == 200, f"Failed for {role}: {res.text}"
        data = res.json()
        assert data["lead_ba_id"] == 3
        assert "3" in data["ba_team_ids"]


# ─── 2. Stage A: Requirements Elicitation Guidelines Library ─────────────────

def test_stage_a_elicitation_guidelines_library():
    """Verify Guidelines module exposes all 6 techniques with e-commerce scenarios."""
    res = client.get("/api/rdm/guidelines")
    assert res.status_code == 200
    guidelines_list = res.json()
    guidelines = {g["id"]: g for g in guidelines_list}

    expected_techniques = [
        "interview", "workshop", "document_analysis",
        "prototype_walkthrough", "observation", "questionnaire"
    ]
    for tech in expected_techniques:
        assert tech in guidelines, f"Technique {tech} missing from guidelines library"
        info = guidelines[tech]
        assert "when_to_use" in info
        assert "preparation_checklist" in info and isinstance(info["preparation_checklist"], list)
        assert "recording_method" in info
        assert "risks" in info
        assert "ecommerce_example" in info
        assert "stakeholder" in info["ecommerce_example"] or "domain" in info["ecommerce_example"]


# ─── 3. Stage A: Provider Registry & Canonical QMS IDs ───────────────────────

def test_stage_a_provider_registry_crud_and_canonical_ids():
    """Verify Provider Registry enforces location, availability, is_mandatory, and issues AMS-ECOM-PRV-NNNN."""
    res = client.post(
        "/api/rdm/1/providers",
        json={
            "name": "Elena Rostova",
            "organization": "OmniChannel Fraud Defense Labs",
            "role": "Chief Fraud Analytics Director",
            "area_of_knowledge": "Chargeback Defense, Card-Not-Present Fraud",
            "location": "remote",
            "availability": "Mon-Wed 14:00-18:00 UTC",
            "is_mandatory": True,
            "contact_email": "e.rostova@fraud-defense.org"
        },
        headers={"X-User": "david_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    prov = res.json()
    assert prov["name"] == "Elena Rostova"
    assert prov["location"] == "remote"
    assert prov["is_mandatory"] is True
    assert prov["qms_id"].startswith("AMS-ECOM-PRV-")

    # List providers
    res_list = client.get("/api/rdm/1/providers", headers={"X-User": "david_pm", "X-Role": "Project Manager"})
    assert res_list.status_code == 200
    providers = res_list.json()
    assert any(p["name"] == "Elena Rostova" for p in providers)


# ─── 4. Stage A: Customer Artifact Review Logs ───────────────────────────────

def test_stage_a_customer_artifact_review_log():
    """Verify logging and retrieval of customer artifacts inspected during Stage A."""
    res = client.post(
        "/api/rdm/1/artifact-reviews",
        json={
            "artifact_received": "Carrier Reverse-Logistics API v3.2 Specification",
            "findings": "Specifies 14-day RMA window and automatic barcode label generation contract.",
            "providers_or_requirements_revealed": "David Kim (Customer Support), REQ-ECOM-019"
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    art = res.json()
    assert art["artifact_received"] == "Carrier Reverse-Logistics API v3.2 Specification"
    assert art["qms_id"].startswith("AMS-ECOM-ELI-")

    # Verify list
    res_list = client.get("/api/rdm/1/artifact-reviews", headers={"X-User": "david_pm", "X-Role": "Project Manager"})
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 1


# ─── 5. Stage A: Objective Acceptance Criteria Policy Approval ───────────────

def test_stage_a_acceptance_criteria_policy_approval():
    """Verify Project Manager approves objective acceptance criteria policy."""
    # Non-PM fails
    res_fail = client.post(
        "/api/rdm/1/acceptance-criteria/approve",
        json={"policy_text": "Updated Given-When-Then strict policy"},
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res_fail.status_code == 403

    # PM succeeds
    res_ok = client.post(
        "/api/rdm/1/acceptance-criteria/approve",
        json={"policy_text": "All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics."},
        headers={"X-User": "david_pm", "X-Role": "Project Manager"}
    )
    assert res_ok.status_code == 200
    wf = res_ok.json()
    assert wf["acceptance_criteria_status"] == "approved"
    assert wf["acceptance_criteria_approved_at"] is not None


# ─── 6. Stage A: Exit Rule Gating Logic ─────────────────────────────────────

def test_stage_a_exit_rule_gating_logic():
    """Verify can_advance_to_stage enforces all 4 Stage A exit prerequisites."""
    from app.services.rdm_workflow import can_advance_to_stage

    wf = RDMWorkflow(id=1, project_id=1, current_stage="A")

    # 1. No lead BA -> False
    ok, reason = can_advance_to_stage(wf, [], [], [], None, [], None, [], 0, 0, 0)
    assert not ok
    assert "Lead Business Analyst" in reason

    # 2. Add lead BA, but no providers -> False
    wf.lead_ba_id = 3
    ok, reason = can_advance_to_stage(wf, [], [], [], None, [], None, [], 0, 0, 0)
    assert not ok
    assert "requirement provider" in reason.lower()

    # 3. Add provider, but no approved elicitation plan -> False
    prov = RequirementProvider(id=1, rdm_workflow_id=wf.id, name="Test Provider", organization="Org", area_of_knowledge="Area")
    ok, reason = can_advance_to_stage(wf, [prov], [], [], None, [], None, [], 0, 0, 0)
    assert not ok
    assert "elicitation plan" in reason.lower()

    # 4. Add approved plan, but acceptance criteria policy unapproved -> False
    plan = ElicitationPlan(id=1, rdm_workflow_id=wf.id, provider_id=prov.id, technique="interview", plan_approved_by=1)
    ok, reason = can_advance_to_stage(wf, [prov], [plan], [], None, [], None, [], 0, 0, 0)
    assert not ok
    assert "acceptance criteria" in reason.lower()

    # 5. Approve acceptance criteria policy -> True (Stage A exit rule satisfied!)
    wf.acceptance_criteria_status = "approved"
    ok, reason = can_advance_to_stage(wf, [prov], [plan], [], None, [], None, [], 0, 0, 0)
    assert ok
    assert not reason


# ─── 7. Stage B: Elicitation Sessions & Derived Unstated Needs ──────────────

def test_stage_b_elicitation_sessions_with_unstated_needs():
    """Verify recording elicitation sessions with structured needs flagging unstated needs."""
    res = client.post(
        "/api/rdm/1/elicitation-sessions",
        json={
            "session_code": "SES-RDM-TEST-01",
            "title": "International Multi-Currency & Real-Time FX Discovery",
            "provider_id": 1,
            "participants": "Sarah Jenkins (VP Product), Lead BA, FX Specialist",
            "needs": json.dumps([
                {"need": "Display product prices in shopper's local currency", "unstated": False},
                {"need": "Lock currency conversion exchange rate for 15 minutes during active checkout", "unstated": True}
            ]),
            "expectations": "Zero exchange rate variance during transaction settlement",
            "constraints": "ECB daily rates cache TTL limited to 24 hours",
            "external_interfaces": "European Central Bank FX API",
            "open_questions": "Who absorbs micro-penny conversion rounding fractions?",
            "follow_ups": "Enforce banker's round-half-to-even on foreign exchange lines.",
            "resulting_requirements": "REQ-ECOM-014"
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    sess = res.json()
    assert sess["session_code"] == "SES-RDM-TEST-01"
    assert sess["qms_id"].startswith("AMS-ECOM-ELI-")

    # Verify sessions list
    res_list = client.get("/api/rdm/1/elicitation-sessions", headers={"X-User": "david_pm", "X-Role": "Project Manager"})
    assert res_list.status_code == 200
    assert any(s["session_code"] == "SES-RDM-TEST-01" for s in res_list.json())


# ─── 8. Stage B: Source-Required Rule on SRS Requirements ───────────────────

def test_stage_b_source_required_rule_rejection():
    """Verify creating a requirement without a source provider/session returns HTTP 422."""
    res = client.post(
        "/api/rdm/1/requirements",
        json={
            "project_id": 1,
            "title": "Un-sourced Rogue Requirement",
            "statement": "System shall do something without customer justification.",
            "req_type": "functional",
            "priority": "Must",
            "acceptance_criteria": "Given condition When action Then outcome"
            # Missing source_reference, source_provider_id, and source_session_id!
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 422
    err_text = res.text
    assert "source" in err_text.lower()


def test_stage_b_source_required_rule_success():
    """Verify creating a requirement with a source provider/session succeeds with canonical QMS ID."""
    res = client.post(
        "/api/rdm/1/requirements",
        json={
            "title": "Automated Currency Lock During Checkout",
            "statement": "The system shall lock foreign exchange rates for 15 minutes when an international checkout is initiated.",
            "req_type": "functional",
            "priority": "Should",
            "source_reference": "SES-RDM-TEST-01 (Sarah Jenkins)",
            "rationale": "Protects customers from price swings during payment completion.",
            "acceptance_criteria": "Given foreign shopper in checkout When 15-minute timer active Then exchange rate is fixed.",
            "use_case_actors": "Shopper, FX Service",
            "use_case_main_flow": "1. Shopper opens checkout. 2. Lock acquired. 3. Payment processed.",
            "quantified_target": "Exchange lock accuracy 100%",
            "dependencies": "REQ-ECOM-014"
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    req = res.json()
    assert req["qms_id"].startswith("AMS-ECOM-REQ-")
    assert req["source_reference"] == "SES-RDM-TEST-01 (Sarah Jenkins)"
    assert req["is_baselined"] is False


# ─── 9. Stage B: Conflict Resolution Log ────────────────────────────────────

def test_stage_b_conflict_resolution_lifecycle():
    """Verify logging a requirement conflict and recording resolution with decided_by."""
    # 1. Log open conflict
    res = client.post(
        "/api/rdm/1/conflicts",
        json={
            "req_a_code": "REQ-TEST-A",
            "req_b_code": "REQ-TEST-B",
            "conflict_description": "Precedence conflict between loyalty point deduction and coupon code."
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    conf_id = res.json()["id"]
    assert res.json()["status"] == "open"
    assert res.json()["qms_id"].startswith("AMS-ECOM-FND-")

    # 2. Resolve conflict
    res_res = client.put(
        f"/api/rdm/1/conflicts/{conf_id}/resolve",
        json={"resolution": "Loyalty points apply after fixed coupons but before tax."},
        headers={"X-User": "david_pm", "X-Role": "Project Manager"}
    )
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "resolved"
    assert res_res.json()["resolved_at"] is not None


# ─── 10. Stage B: Prototype Rejection Open Action Item ───────────────────────

def test_stage_b_prototype_rejection_open_item():
    """Verify rejecting a prototype creates an explicit open action item."""
    res = client.post(
        "/api/rdm/1/prototypes",
        json={
            "title": "Express Mobile Drawer Prototype v0.5",
            "description_or_link": "https://prototype.local/mobile-drawer",
            "status": "rejected",
            "feedback": "Customer rejected drawer UI due to obscured security certificate badges.",
            "rejection_open_item": "Redesign mobile payment drawer to prominently display Norton/PCI compliance seals.",
            "linked_requirements": "REQ-ECOM-006, REQ-ECOM-007",
            "reviewed_by_customer": "Sarah Jenkins (VP Product)"
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    proto = res.json()
    assert proto["status"] == "rejected"
    assert "Redesign mobile payment drawer" in proto["rejection_open_item"]
    assert proto["qms_id"].startswith("AMS-ECOM-ELI-")


# ─── 11. Stage B: Separation of Duties on Requirement Review Checklist ──────

def test_stage_b_separation_of_duties_enforced_on_checklist():
    """Verify author of a requirement cannot sign review checklist items for it."""
    # Find a requirement authored by liam_dev (User #3)
    db = SessionLocal()
    req = db.query(Requirement).filter(Requirement.created_by == 3).first()
    db.close()
    assert req is not None, "Need at least one requirement authored by User #3"

    # User #3 (Developer/Author) tries to sign checklist item referencing their requirement
    res = client.post(
        "/api/rdm/1/checklist/1/sign",
        json={"notes": "Author self-signing verification"},
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 403
    err = res.json()["error"]
    assert err["code"] == "FORBIDDEN"
    assert "Separation of duties" in err["message"] or "Author" in err["message"] or "role" in err["message"].lower()


# ─── 12. Stage B: Assumptions & Risks Communication and Acknowledgment ──────

def test_stage_b_assumptions_and_risks_lifecycle():
    """Verify assumptions and risks are communicated by PM to provider and acknowledged."""
    # 1. Create assumption
    res = client.post(
        "/api/rdm/1/assumptions-risks",
        json={
            "record_type": "assumption",
            "description": "Tax calculation service maintains 99.9% uptime with 50ms p99 latency.",
            "impact": "Prevent checkout timeout errors",
            "mitigation": "Deploy client-side fallback tax estimate tables",
            "communicated_to_provider_id": 1
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 201
    rec_id = res.json()["id"]

    # 2. PM communicates to provider
    res_comm = client.post(
        f"/api/rdm/1/assumptions-risks/{rec_id}/communicate",
        json={"provider_id": 1},
        headers={"X-User": "david_pm", "X-Role": "Project Manager"}
    )
    assert res_comm.status_code == 200
    assert res_comm.json()["communicated_on"] is not None

    # 3. Provider acknowledges
    res_ack = client.post(
        f"/api/rdm/1/assumptions-risks/{rec_id}/acknowledge",
        headers={"X-User": "emma_cust", "X-Role": "Customer"}
    )
    assert res_ack.status_code == 200
    assert res_ack.json()["acknowledged_at"] is not None


# ─── 13. Stage B: Pre-Baseline Coverage Warnings ────────────────────────────

def test_stage_b_pre_baseline_coverage_warnings():
    """Verify coverage warnings endpoint detects unconsulted providers and orphan needs."""
    res = client.get("/api/rdm/1/baseline-coverage-warnings", headers={"X-User": "david_pm", "X-Role": "Project Manager"})
    assert res.status_code == 200
    data = res.json()
    assert "unconsulted_mandatory_providers" in data
    assert "needs_without_requirements" in data
    assert "warnings" in data
    assert isinstance(data["warnings"], list)


# ─── 14. Stage B: Customer Sign-off Refusal Gating ──────────────────────────

def test_stage_b_customer_sign_off_refusal_when_conflict_open():
    """Verify customer sign-off is refused when open conflicts exist."""
    db = SessionLocal()
    # Temporarily open a conflict
    conf = db.query(ConflictLog).filter(ConflictLog.rdm_workflow_id == 1).first()
    if conf:
        conf.status = "open"
        db.commit()
    db.close()

    res = client.post(
        "/api/rdm/1/srs-baselines",
        json={"version_label": "v-blocked", "signed_by_customer": "Sarah Jenkins"},
        headers={"X-User": "emma_cust", "X-Role": "Customer"}
    )
    assert res.status_code == 400
    err = res.json()["error"]
    assert "conflict" in err["message"].lower()

    # Restore conflict to resolved
    db = SessionLocal()
    conf = db.query(ConflictLog).filter(ConflictLog.rdm_workflow_id == 1).first()
    if conf:
        conf.status = "resolved"
        db.commit()
    db.close()


def test_stage_b_customer_sign_off_success_creates_immutable_baseline():
    """Verify customer sign-off creates immutable baseline with SHA-256 hash snapshot."""
    # Ensure all checklist items are signed, conflicts resolved, and assumptions communicated
    db = SessionLocal()
    # Resolve all open conflicts
    open_confs = db.query(ConflictLog).filter(ConflictLog.rdm_workflow_id == 1, ConflictLog.status == "open").all()
    for c in open_confs:
        c.status = "resolved"
        c.resolution = "Resolved prior to test baseline sign-off"

    # Ensure all checklist items are signed for this test
    items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == 1).all()
    for item in items:
        if not item.signed_at:
            item.signed_at = item.created_at
            item.signed_by_name = "Sarah Jenkins"
            item.signed_by_role = "Project Manager"

    # Ensure all assumptions/risks are communicated
    uncomm = db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == 1, AssumptionRisk.communicated_on == None).all()
    for ar in uncomm:
        ar.communicated_on = ar.created_at
        ar.communicated_to_provider_id = 1

    db.commit()
    db.close()

    res = client.post(
        "/api/rdm/1/srs-baselines",
        json={"version_label": "v2.0-test", "signed_by_customer": "Sarah Jenkins (Acme VP Product)"},
        headers={"X-User": "emma_cust", "X-Role": "Customer"}
    )
    assert res.status_code == 201
    baseline = res.json()
    assert baseline["version_label"] == "v2.0-test"
    assert baseline["qms_id"].startswith("AMS-ECOM-BSL-")
    assert baseline["content_hash"] is not None
    assert len(baseline["content_hash"]) == 64  # SHA-256 hex string


# ─── 15. Stage B: Baseline Immutability Enforcement ─────────────────────────

def test_stage_b_baseline_immutability_blocks_direct_modification():
    """Verify modifying a baselined requirement directly via PUT returns HTTP 400."""
    db = SessionLocal()
    baselined_req = db.query(Requirement).filter(
        Requirement.project_id == 1,
        Requirement.is_baselined == True
    ).first()
    db.close()
    assert baselined_req is not None, "Need a baselined requirement"

    res = client.put(
        f"/api/rdm/1/requirements/{baselined_req.id}",
        json={"title": "Hacked Title Attempt", "statement": "Modified statement"},
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res.status_code == 400
    err = res.json()["error"]
    assert "locked under an immutable SRS Baseline" in err["message"]
    assert "Stage E" in err["message"]


# ─── 16. Stage B: Interactive Requirement Dependency Map ───────────────────

def test_stage_b_dependency_map_endpoint():
    """Verify dependency map endpoint returns nodes, edges, and dependencies."""
    res = client.get("/api/rdm/1/dependency-map", headers={"X-User": "david_pm", "X-Role": "Project Manager"})
    assert res.status_code == 200
    data = res.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) >= 20
    first_node = data["nodes"][0]
    assert "id" in first_node
    assert "qms_id" in first_node
    assert "priority" in first_node
    assert "req_type" in first_node
    assert len(data["edges"]) >= 1
    first_edge = data["edges"][0]
    assert "source" in first_edge
    assert "target" in first_edge
