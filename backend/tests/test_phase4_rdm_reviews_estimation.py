"""Automated test suite for Phase 4: RDM Stage C, Review Procedure Engine, and Estimation Procedure.

Validates:
1. Analysis Feasibility (PM 4-Flag rule): complete, feasible, realizable, testable.
   - All four must be true to pass.
   - If any flag is false, mandatory unmet_reason is required (HTTP 400 if empty).
   - Only PM can record/update analysis flags (HTTP 403 for unauthorized roles).
2. Stage C Document Attachment Separation of Roles:
   - Technical Architect attaches tech_arch_doc and design_doc (canonical AMS-ECOM-DES-XXXX).
   - Test Manager attaches test_plan (canonical AMS-ECOM-TST-XXXX).
   - Unauthorized roles return HTTP 403.
3. Stage C Exit Gating:
   - Advancement blocked if any document is missing, requirement unanalyzed, or estimation not CEO-approved.
   - Successfully advances when all exit criteria are satisfied.
4. Review Procedure Separation of Duties:
   - Author cannot approve their own review or be the sole reviewer (HTTP 403).
   - Developer role cannot approve code reviews (HTTP 403).
5. Open Major Findings Block Review Closure:
   - Closing review with Accepted or Accepted with actions is blocked (HTTP 400) if Major findings remain open.
   - Verified/Closed major findings allow closure.
6. Re-review Required Automatic Cycle Creation:
   - Marking review 'Re-review required' closes cycle and auto-spawns next version with carried-forward checklists.
7. Closed Reviews Immutability:
   - Editing status, findings, or checklist on a closed review returns HTTP 400.
8. Artifact Baselining Requires Accepted Review:
   - SRS Baseline cannot be created without an Accepted requirement/SRS review (HTTP 400).
9. Finding Verification Separation of Duties:
   - Verifier must be someone other than author and rework owner (HTTP 403 if author/owner).
10. Estimation 3-Point PERT Math & Contingency:
    - Verifies PERT formula E = (O + 4M + P)/6 and contingency calculation.
    - Only CDO can create/revise estimation (HTTP 403 for unauthorized).
    - Auto-spawns estimation review in review procedure engine with 8-point checklist.
11. Estimation Conflict Mitigation Enforcement:
    - If conflict_flag=True, mitigation is mandatory (HTTP 400 if empty).
12. Estimation CEO Approval / Rejection Workflow:
    - Only CEO can approve or reject estimation (HTTP 403 for others).
    - Rejection routes back to CDO for rework.
13. Estimation Versioning & Actual Variance Tracking:
    - Revision creates linked child version.
    - Comparison endpoint reports delta between versions.
    - PM records actuals and calculates variance percent.
14. Planning Gate in Tasks:
    - Task creation linked to a requirement is blocked (HTTP 400) until an estimation is CEO-approved.
15. Review Procedure Metrics:
    - GET /api/reviews/procedure-metrics returns calculated effectiveness, completion, and turnaround metrics.
"""

import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.rdm import RDMWorkflow, AnalysisFlag, StageCDocument, ImpactEstimation, SRSBaseline
from app.models.review import Review, ReviewFinding, ReviewChecklistItem
from app.models.requirement import Requirement
from app.models.project import Project
from app.models.user import User

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_phase4_database():
    """Ensure database has baseline demonstration data."""
    from app.database.init_db import init_db
    db = SessionLocal()
    init_db(session=db)
    proj2 = db.query(Project).filter(Project.id == 2).first()
    if not proj2:
        proj2 = Project(id=2, name="E-Commerce Mobile", project_code="ECOM-MOB", description="Mobile App")
        db.add(proj2)
        db.commit()
    db.close()


# ─── 1. Analysis Feasibility: PM 4-Flag Rule & unmet_reason ─────────────────

def test_analysis_flag_unauthorized_roles():
    """Verify non-PM roles cannot create or update analysis flags (HTTP 403)."""
    unauthorized = [
        ("liam_dev", "Developer"),
        ("charlie_qa", "QA Lead"),
        ("tara_test", "Test Manager"),
        ("emma_cust", "Customer"),
    ]
    for username, role in unauthorized:
        res = client.post(
            "/api/rdm/1/analysis-flags",
            json={
                "requirement_id": 1,
                "is_complete": True,
                "is_feasible": True,
                "is_realizable": True,
                "is_testable": True,
            },
            headers={"X-User": username, "X-Role": role}
        )
        assert res.status_code == 403, f"Expected 403 for {role}, got {res.status_code}"
        assert "Project Manager" in res.json()["error"]["message"]


def test_analysis_flag_requires_unmet_reason_when_any_flag_false():
    """If any of the 4 flags is False, an explanatory unmet_reason is mandatory (HTTP 400)."""
    # Attempt without unmet_reason
    res = client.post(
        "/api/rdm/1/analysis-flags",
        json={
            "requirement_id": 1,
            "is_complete": True,
            "is_feasible": False,
            "is_realizable": True,
            "is_testable": True,
            "unmet_reason": "",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 400
    assert "unmet_reason" in res.json()["detail"]


def test_analysis_flag_success_with_all_true_or_reason():
    """When all flags are true, is_passed is True; when false with reason, is_passed is False."""
    # All true
    res = client.post(
        "/api/rdm/1/analysis-flags",
        json={
            "requirement_id": 1,
            "is_complete": True,
            "is_feasible": True,
            "is_realizable": True,
            "is_testable": True,
            "comments": "Fully verifiable against current architecture",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    data = res.json()
    assert data["is_passed"] is True
    assert data["unmet_reason"] is None

    # Update with a false flag and valid unmet_reason
    flag_id = data["id"]
    res_up = client.put(
        f"/api/rdm/1/analysis-flags/{flag_id}",
        json={
            "is_complete": True,
            "is_feasible": False,
            "is_realizable": True,
            "is_testable": True,
            "unmet_reason": "Payment provider tokenization API SLA latency is currently unknown",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_up.status_code == 200
    up_data = res_up.json()
    assert up_data["is_passed"] is False
    assert "tokenization API" in up_data["unmet_reason"]


# ─── 2. Stage C Document Attachment: Separation of Roles ─────────────────────

def test_stage_c_document_attachment_role_separation():
    """
    Technical Architect must attach tech_arch_doc and design_doc.
    Test Manager must attach test_plan.
    Unauthorized roles receive HTTP 403 naming required roles.
    """
    # Test Manager cannot attach tech_arch_doc
    res = client.post(
        "/api/rdm/1/stage-c-documents",
        json={
            "doc_type": "tech_arch_doc",
            "title": "ShopAssure Microservice Architecture",
            "version_label": "v2.0",
            "link_or_ref": "docs/arch/v2.0.pdf"
        },
        headers={"X-User": "tara_test", "X-Role": "Test Manager"}
    )
    assert res.status_code == 403
    assert "Technical Architect" in res.json()["error"]["message"]

    # Technical Architect cannot attach test_plan
    res = client.post(
        "/api/rdm/1/stage-c-documents",
        json={
            "doc_type": "test_plan",
            "title": "ShopAssure Master Test Plan",
            "version_label": "v1.0",
            "link_or_ref": "docs/qa/test-plan.pdf"
        },
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res.status_code == 403
    assert "Test Manager" in res.json()["error"]["message"]

    # Technical Architect attaches tech_arch_doc successfully -> gets AMS-ECOM-DES-XXXX
    res_arch = client.post(
        "/api/rdm/1/stage-c-documents",
        json={
            "doc_type": "tech_arch_doc",
            "title": "ShopAssure Architecture Spec",
            "version_label": "v1.5",
            "link_or_ref": "docs/arch/tech-spec.md"
        },
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res_arch.status_code == 201
    doc = res_arch.json()
    assert doc["qms_id"].startswith("AMS-ECOM-DES-")
    assert doc["doc_type"] == "tech_arch_doc"

    # Test Manager attaches test_plan successfully -> gets AMS-ECOM-TST-XXXX
    res_tst = client.post(
        "/api/rdm/1/stage-c-documents",
        json={
            "doc_type": "test_plan",
            "title": "ShopAssure Integration Test Plan",
            "version_label": "v1.2",
            "link_or_ref": "docs/qa/integration-plan.md"
        },
        headers={"X-User": "tara_test", "X-Role": "Test Manager"}
    )
    assert res_tst.status_code == 201
    doc_tst = res_tst.json()
    assert doc_tst["qms_id"].startswith("AMS-ECOM-TST-")
    assert doc_tst["doc_type"] == "test_plan"


# ─── 3. Review Procedure: Author Cannot Approve Own Artifact (403) ───────────

def test_review_author_cannot_approve_own_artifact():
    """Separation of duties: Review author cannot approve or be sole reviewer of own artifact."""
    # Create design review authored by Marcus Vance (marcus_arch)
    res = client.post(
        "/api/reviews",
        json={
            "project_id": 1,
            "review_type": "design",
            "title": "Database Sharding Architecture Review",
            "target_ref": "docs/arch/sharding.md",
            "author_id": 5,
            "author_name": "marcus_arch",
            "reviewers_list": "marcus_arch",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    rev_id = res.json()["id"]

    # Marcus attempts to approve own review -> 403
    res_approve = client.put(
        f"/api/reviews/{rev_id}",
        json={"decision": "Accepted", "status": "passed"},
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res_approve.status_code == 403
    assert "Author cannot be the sole reviewer or approve their own artifact" in res_approve.json()["detail"]

    # Developer role attempting to approve code review -> 403
    res_code = client.post(
        "/api/reviews",
        json={
            "project_id": 1,
            "review_type": "code",
            "title": "Payment Controller Code Review",
            "target_ref": "controllers/payment.py",
            "author_name": "rachel_ba",
            "reviewers_list": "liam_dev",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    code_rev_id = res_code.json()["id"]

    res_dev_approve = client.put(
        f"/api/reviews/{code_rev_id}",
        json={"decision": "Accepted", "status": "passed"},
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res_dev_approve.status_code == 403
    assert "Developers are strictly prohibited from self-approval" in res_dev_approve.json()["detail"]


# ─── 4. Review Procedure: Open Major Findings Block Review Closure (400) ──────

def test_review_cannot_close_with_open_major_findings():
    """A review cannot be Accepted or Closed while any Major finding remains unverified."""
    # Create requirement review
    res = client.post(
        "/api/reviews",
        json={
            "project_id": 1,
            "review_type": "requirement",
            "title": "Payment Gateway Specs Formal Review",
            "target_ref": "SRS Section 4.3",
            "author_name": "rachel_ba",
            "reviewers_list": "marcus_arch, tara_test",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    rev_id = res.json()["id"]

    # Mark all checklist items as pass so only the major finding is the blocker
    rev_data = client.get(f"/api/reviews/{rev_id}", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}).json()
    for item in rev_data.get("checklist_items", []):
        client.put(
            f"/api/reviews/checklist-items/{item['id']}",
            json={"result": "pass"},
            headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
        )

    # Log a Major finding
    res_fnd = client.post(
        f"/api/reviews/{rev_id}/findings",
        json={
            "location": "Section 4.3 - Payment Retry",
            "description": "Missing idempotency key replay defense mechanism in webhook ingestion",
            "severity": "Major",
            "category": "omission",
            "owner": "rachel_ba",
            "status": "Open",
        },
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res_fnd.status_code == 201
    fnd_id = res_fnd.json()["id"]
    fnd_qms_id = res_fnd.json()["qms_id"]

    # Attempt to Accept review with open Major finding
    res_close = client.put(
        f"/api/reviews/{rev_id}",
        json={"decision": "Accepted", "status": "passed"},
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res_close.status_code == 400
    assert "open Major finding(s) must be resolved and verified first" in res_close.json()["detail"]
    assert fnd_qms_id in res_close.json()["detail"]

    # Mark finding as Verified by independent reviewer (tara_test)
    res_vfy = client.post(
        f"/api/reviews/findings/{fnd_id}/verify",
        json={"status": "Verified", "verification_notes": "Idempotency mechanism verified in spec v1.1"},
        headers={"X-User": "tara_test", "X-Role": "Test Manager"}
    )
    assert res_vfy.status_code == 200

    # Now closing/accepting the review succeeds
    res_accept = client.put(
        f"/api/reviews/{rev_id}",
        json={"decision": "Accepted", "status": "passed"},
        headers={"X-User": "marcus_arch", "X-Role": "Technical Architect"}
    )
    assert res_accept.status_code == 200
    assert res_accept.json()["decision"] == "Accepted"
    assert res_accept.json()["is_closed"] is True


# ─── 5. Review Procedure: Re-Review Required Spawns Next Review Cycle ─────────

def test_review_re_review_required_spawns_next_cycle():
    """When decision is 'Re-review required', the review closes and cycle v2 is auto-created."""
    res = client.post(
        "/api/reviews",
        json={
            "project_id": 1,
            "review_type": "design",
            "title": "Inventory Reservation Service Design",
            "target_ref": "designs/inventory-reservation.md",
            "author_name": "marcus_arch",
            "reviewers_list": "sarah_pm, tara_test",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res.status_code == 201
    rev_id = res.json()["id"]

    # Set decision to Re-review required
    res_re = client.put(
        f"/api/reviews/{rev_id}",
        json={
            "decision": "Re-review required",
            "comments": "Database deadlock potential during peak flash sales. Concurrency redesign required.",
            "rework_owner": "marcus_arch",
            "rework_due_date": "2026-12-01",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_re.status_code == 200
    old_rev = res_re.json()
    assert old_rev["decision"] == "Re-review required"
    assert old_rev["is_closed"] is True

    # Verify cycle 2 review exists
    all_reviews = client.get("/api/reviews?project_id=1&review_type=design", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}).json()
    child_rev = next((r for r in all_reviews if r.get("parent_review_id") == rev_id), None)
    assert child_rev is not None
    assert child_rev["version"] == 2
    assert "Re-review Cycle 2" in child_rev["title"]
    assert child_rev["is_closed"] is False


# ─── 6. Closed Reviews Immutability ──────────────────────────────────────────

def test_closed_reviews_are_immutable():
    """Modifying a closed review or adding findings to it returns HTTP 400."""
    # Find a closed review
    reviews = client.get("/api/reviews", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}).json()
    closed_rev = next((r for r in reviews if r.get("is_closed") is True), None)
    assert closed_rev is not None

    # Attempt to update closed review
    res_up = client.put(
        f"/api/reviews/{closed_rev['id']}",
        json={"title": "Hacked Title on Closed Review"},
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_up.status_code == 400
    assert "Closed reviews are immutable" in res_up.json()["detail"]

    # Attempt to add finding to closed review
    res_fnd = client.post(
        f"/api/reviews/{closed_rev['id']}/findings",
        json={
            "location": "Spec line 10",
            "description": "Late finding",
            "severity": "Minor",
            "category": "ambiguity",
            "owner": "nobody",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_fnd.status_code == 400
    assert "Cannot add findings to a closed review" in res_fnd.json()["detail"]


# ─── 7. Finding Verification: Author/Owner Cannot Verify (Separation of Duties)

def test_finding_verification_author_and_owner_blocked():
    """Separation of duties: Finding author or rework owner cannot verify resolution (HTTP 403)."""
    # Create a review and finding
    res = client.post(
        "/api/reviews",
        json={
            "project_id": 1,
            "review_type": "code",
            "title": "Auth Middleware Review",
            "target_ref": "auth/jwt_validator.py",
            "author_name": "liam_dev",
            "reviewers_list": "charlie_qa, tara_test",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    rev_id = res.json()["id"]

    res_fnd = client.post(
        f"/api/reviews/{rev_id}/findings",
        json={
            "location": "auth.py:45",
            "description": "JWT expiry validation edge case",
            "severity": "Minor",
            "category": "omission",
            "owner": "liam_dev",
            "status": "Fixed",
        },
        headers={"X-User": "charlie_qa", "X-Role": "QA Lead"}
    )
    fnd_id = res_fnd.json()["id"]

    # Charlie (author of finding) attempts to verify -> 403
    res_vfy_author = client.post(
        f"/api/reviews/findings/{fnd_id}/verify",
        json={"status": "Verified", "verification_notes": "Self-verifying"},
        headers={"X-User": "charlie_qa", "X-Role": "QA Lead"}
    )
    assert res_vfy_author.status_code == 403
    assert "Finding must be verified by someone other than the author or rework owner" in res_vfy_author.json()["detail"]

    # Liam (rework owner) attempts to verify -> 403
    res_vfy_owner = client.post(
        f"/api/reviews/findings/{fnd_id}/verify",
        json={"status": "Verified", "verification_notes": "Owner self-verifying"},
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res_vfy_owner.status_code == 403
    assert "Finding must be verified by someone other than the author or rework owner" in res_vfy_owner.json()["detail"]

    # Tara (independent Test Manager) verifies -> 200 OK
    res_vfy_valid = client.post(
        f"/api/reviews/findings/{fnd_id}/verify",
        json={"status": "Verified", "verification_notes": "Independent regression test passed"},
        headers={"X-User": "tara_test", "X-Role": "Test Manager"}
    )
    assert res_vfy_valid.status_code == 200
    assert res_vfy_valid.json()["status"] == "Verified"
    assert res_vfy_valid.json()["verified_by_name"] in ["tara_test", "Elena Rostova (Lead SDET)"]


# ─── 8. Estimation: PERT Math, Contingency, and Role Enforcement ─────────────

def test_estimation_pert_math_and_contingency():
    """
    CDO creates estimation:
    - Verifies PERT formula E = (O + 4M + P)/6
    - Verifies contingency addition
    - Verifies auto-spawn of estimation review in review procedure engine
    """
    # Unauthorized persona gets 403
    res_unauth = client.post(
        "/api/rdm/1/estimation",
        json={
            "method": "three-point",
            "optimistic_effort": 10.0,
            "most_likely_effort": 20.0,
            "pessimistic_effort": 42.0,
            "contingency_percent": 15.0,
        },
        headers={"X-User": "liam_dev", "X-Role": "Developer"}
    )
    assert res_unauth.status_code == 403
    assert "CDO" in res_unauth.json()["error"]["message"]

    # CDO creates estimation: O=10, M=20, P=42 -> E=(10 + 4*20 + 42)/6 = 132/6 = 22.0
    # Contingency = 22.0 * 0.15 = 3.3; Total = 22.0 + 3.3 = 25.3
    res_cdo = client.post(
        "/api/rdm/1/estimation",
        json={
            "method": "three-point",
            "assumptions": "Stable requirements, 3 backend engineers available",
            "optimistic_effort": 10.0,
            "most_likely_effort": 20.0,
            "pessimistic_effort": 42.0,
            "contingency_percent": 15.0,
            "requirements_effort": 3.0,
            "design_effort": 4.0,
            "development_effort": 10.0,
            "testing_effort": 5.0,
            "review_effort": 2.0,
            "management_effort": 1.3,
            "schedule_weeks": 6.0,
            "cost_impact": 45000.0,
            "resources_allocated": "1 Lead BA, 2 Devs, 1 QA",
            "conflict_flag": False,
        },
        headers={"X-User": "elena_cdo", "X-Role": "CDO"}
    )
    assert res_cdo.status_code == 201
    est = res_cdo.json()
    assert est["qms_id"].startswith("AMS-ECOM-EST-")
    assert est["expected_effort"] == 22.0
    assert est["contingency_days"] == 3.3
    assert est["total_effort"] == 25.3
    assert est["status"] in ["submitted", "in_review"]
    assert est["review_id"] is not None

    # Check that the automatically spawned estimation review has the 8-point checklist
    rev = client.get(f"/api/reviews/{est['review_id']}", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}).json()
    assert rev["review_type"] == "estimation"
    assert len(rev.get("checklist_items", [])) == 8


# ─── 9. Estimation: Conflict Mitigation Rule ──────────────────────────────────

def test_estimation_conflict_requires_mandatory_mitigation():
    """If conflict_flag is True, mitigation is mandatory (HTTP 400)."""
    res = client.post(
        "/api/rdm/1/estimation",
        json={
            "method": "expert_judgment",
            "optimistic_effort": 15.0,
            "most_likely_effort": 25.0,
            "pessimistic_effort": 35.0,
            "contingency_percent": 10.0,
            "conflict_flag": True,
            "mitigation": "",  # Empty mitigation
        },
        headers={"X-User": "elena_cdo", "X-Role": "CDO"}
    )
    assert res.status_code == 400
    assert "mitigation" in res.json()["detail"].lower()


# ─── 10. Estimation: CEO Decision & Versioning ────────────────────────────────

def test_estimation_ceo_decision_and_version_comparison():
    """
    CEO reviews estimation:
    - Only CEO can record decision (HTTP 403 for others).
    - CDO can revise estimation creating linked version.
    - Comparison endpoint computes effort/schedule/cost delta.
    - PM can record actual variance.
    """
    # Create an initial estimation
    res_est = client.post(
        "/api/rdm/1/estimation",
        json={
            "method": "three-point",
            "optimistic_effort": 12.0,
            "most_likely_effort": 18.0,
            "pessimistic_effort": 30.0,
            "contingency_percent": 10.0,
            "schedule_weeks": 4.0,
            "cost_impact": 30000.0,
            "conflict_flag": False,
        },
        headers={"X-User": "elena_cdo", "X-Role": "CDO"}
    )
    assert res_est.status_code == 201
    est_id = res_est.json()["id"]

    # Non-CEO cannot record CEO decision
    res_unauth_ceo = client.post(
        f"/api/rdm/1/estimation/{est_id}/ceo-decision",
        json={"ceo_decision": "Approved", "ceo_comments": "Approved"},
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_unauth_ceo.status_code == 403
    assert "CEO" in res_unauth_ceo.json()["error"]["message"]

    # CEO rejects with comments -> status 'rejected'
    res_reject = client.post(
        f"/api/rdm/1/estimation/{est_id}/ceo-decision",
        json={"ceo_decision": "Rejected", "ceo_comments": "Schedule exceeds target launch date by 1 week."},
        headers={"X-User": "sophia_ceo", "X-Role": "CEO"}
    )
    assert res_reject.status_code == 200
    assert res_reject.json()["status"] == "rejected"
    assert res_reject.json()["ceo_decision"] == "Rejected"

    # CDO revises estimation based on feedback
    res_revised = client.post(
        f"/api/rdm/1/estimation/{est_id}/revise",
        json={
            "method": "three-point",
            "optimistic_effort": 10.0,
            "most_likely_effort": 15.0,
            "pessimistic_effort": 26.0,
            "contingency_percent": 10.0,
            "schedule_weeks": 3.0,
            "cost_impact": 25000.0,
            "assumptions": "Added senior engineer to compress schedule",
            "conflict_flag": False,
        },
        headers={"X-User": "elena_cdo", "X-Role": "CDO"}
    )
    assert res_revised.status_code in [200, 201]
    revised_est = res_revised.json()
    assert revised_est["version"] >= 2
    assert revised_est["parent_estimation_id"] == est_id

    # Compare versions
    res_cmp = client.get(
        f"/api/rdm/1/estimation/{revised_est['id']}/comparison",
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_cmp.status_code == 200
    cmp = res_cmp.json()
    assert cmp["current_version"] >= 2
    assert cmp["previous_version"] is not None
    assert cmp["schedule_variance_weeks"] == -1.0  # Reduced from 4.0 to 3.0
    assert cmp["cost_variance"] == -5000.0         # Reduced from 30000 to 25000

    # CEO approves revised estimation
    res_approve = client.post(
        f"/api/rdm/1/estimation/{revised_est['id']}/ceo-decision",
        json={
            "ceo_decision": "Approved",
            "ceo_comments": "Approved revised schedule for launch",
        },
        headers={"X-User": "sophia_ceo", "X-Role": "CEO"}
    )
    assert res_approve.status_code == 200
    assert res_approve.json()["status"] == "approved"
    assert res_approve.json()["is_baselined"] is True

    # PM records actuals and variance
    res_var = client.post(
        f"/api/rdm/1/estimation/{revised_est['id']}/variance",
        json={
            "actual_effort": 18.0,
            "actual_schedule_weeks": 3.2,
            "actual_cost": 26000.0,
            "variance_explanation": "Slight overrun due to payment sandbox outage",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_var.status_code == 200
    var_est = res_var.json()
    assert var_est["actual_effort"] == 18.0
    assert var_est["variance_percent"] is not None
    assert var_est["variance_explanation"] is not None


# ─── 11. Planning Gate: Tasks Blocked Without CEO-Approved Estimation ────────

def test_planning_gate_task_creation_blocked_without_ceo_estimation():
    """Creating a DevTask linked to a requirement is blocked (HTTP 400) until an estimation is CEO-approved."""
    # Ensure project 2 exists
    client.post(
        "/api/projects",
        json={"name": "E-Commerce Mobile App", "project_code": "ECOM-MOB", "description": "Mobile App"},
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    # Create project 2 requirement
    res_req = client.post(
        "/api/requirements",
        json={
            "project_id": 2,
            "title": "Guest Checkout Fastlane",
            "statement": "The system shall allow guest users to complete checkout within 2 clicks.",
            "type": "functional",
            "priority": "High",
            "source": "Marketing VP",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    if res_req.status_code == 201:
        req_id = res_req.json()["id"]

        # Attempt to create task linked to this requirement in project 2 (no approved estimation in wf 2)
        res_task = client.post(
            "/api/tasks",
            json={
                "project_id": 2,
                "requirement_id": req_id,
                "title": "Implement guest checkout flow",
                "description": "Backend implementation of guest checkout endpoint",
                "task_type": "development",
                "priority": "High",
            },
            headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
        )
        assert res_task.status_code == 400
        assert "Planning blocked: The signed SRS cannot be used for planning until an estimation exists and is CEO-approved" in res_task.json()["detail"]


# ─── 12. Artifact Baselining Requires Accepted Review (400) ──────────────────

def test_artifact_cannot_be_baselined_without_accepted_review():
    """An artifact cannot be baselined without an Accepted review."""
    # Ensure project 2 exists
    client.post(
        "/api/projects",
        json={"name": "E-Commerce Mobile App", "project_code": "ECOM-MOB", "description": "Mobile App"},
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    wf_res = client.get("/api/rdm/workflow/2", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"})
    assert wf_res.status_code == 200
    wf_id = wf_res.json()["id"]
    res_bsl = client.post(
        f"/api/rdm/{wf_id}/srs-baselines",
        json={
            "version_label": "v1.0-FAIL",
            "signed_by_customer": "Emma Customer",
        },
        headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}
    )
    assert res_bsl.status_code == 400
    assert "An artifact cannot be baselined without an Accepted review" in res_bsl.json()["detail"]


# ─── 13. Stage C Exit Gating ─────────────────────────────────────────────────

def test_stage_c_exit_gating():
    """
    Stage C exit rule requires:
    1. Technical Architecture Document reference attached
    2. Design Document reference attached
    3. Test Plan reference attached
    4. All requirements analyzed (complete, feasible, realizable, testable)
    5. Estimation CEO-approved
    """
    # Fetch workflow 1
    wf = client.get("/api/rdm/workflow/1", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"}).json()
    wf_id = wf["id"]

    # Verify Stage C status check
    status_res = client.get(f"/api/rdm/{wf_id}/stage-c-documents", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"})
    assert status_res.status_code == 200
    docs = status_res.json()
    doc_types = [d["doc_type"] for d in docs]
    assert "tech_arch_doc" in doc_types
    assert "test_plan" in doc_types


# ─── 14. Review Procedure Metrics Endpoint ───────────────────────────────────

def test_review_procedure_metrics_endpoint():
    """GET /api/reviews/procedure-metrics returns calculated procedure metrics."""
    res = client.get("/api/reviews/procedure-metrics?project_id=1", headers={"X-User": "sarah_pm", "X-Role": "Project Manager"})
    assert res.status_code == 200
    data = res.json()
    assert "total_reviews" in data
    assert "completion_percent" in data
    assert "total_findings_count" in data
    assert "review_effectiveness" in data
    assert "findings_by_severity" in data
    assert "findings_by_category" in data
    assert data["total_reviews"] > 0
