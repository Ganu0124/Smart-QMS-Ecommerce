from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.rdm import RDMChecklistItem, ChangeRequest, ImpactEstimation, RDMWorkflow
from app.models.requirement import Requirement
from app.models.defect import Defect
from app.models.review import Review
from app.models.test_case import TestCase
from app.models.release import Release
from app.models.capa import CAPA
from app.models.user import User
from app.core.roles import normalize_role

def get_next_best_actions(
    db: Session,
    user: Optional[User],
    role_override: Optional[str] = None
) -> Dict[str, Any]:
    """
    Computes a dynamically ranked 'Next Best Action' inbox for the active persona/role,
    identifying what is waiting for them or blocking others based on real database records.
    """
    raw_role = role_override or (user.role if user else "Developer")
    role = normalize_role(raw_role)
    username = user.username if user else "anonymous"

    actions: List[Dict[str, Any]] = []

    # Priority sort keys: URGENT (1) -> HIGH (2) -> MEDIUM (3) -> LOW (4)
    priority_weights = {"URGENT": 1, "HIGH": 2, "MEDIUM": 3, "LOW": 4}

    # -------------------------------------------------------------
    # 1. RDM Checklist Items Needing Signature
    # -------------------------------------------------------------
    if role in ("BA Team", "Quality Manager", "Project Manager", "Administrator"):
        unsigned_checklists = db.query(RDMChecklistItem).filter(
            (RDMChecklistItem.signed_at == None) | (RDMChecklistItem.signed_by_name == None)
        ).all()
        count = len(unsigned_checklists)
        if count > 0:
            actions.append({
                "id": "ACT-CHK-01",
                "priority": "HIGH",
                "title": f"{count} checklist items need your signature",
                "description": f"Verification checklist items in Stage 2 (Requirements Development) are pending Lead BA sign-off.",
                "category": "CHECKLIST",
                "entity_type": "ChecklistItem",
                "entity_id": f"{count} items",
                "route": "requirements",
                "action_label": "Sign Checklist",
            })

    # -------------------------------------------------------------
    # 2. Change Requests Waiting for CCB Vote or Decision
    # -------------------------------------------------------------
    if role in ("CCB Member", "Project Manager", "Technical Architect", "Test Manager", "Quality Manager", "Administrator"):
        pending_crs = db.query(ChangeRequest).filter(
            ChangeRequest.status == "ccb_review"
        ).all()
        for cr in pending_crs:
            cr_display_id = getattr(cr, "qms_id", None) or cr.cr_code
            actions.append({
                "id": f"ACT-CR-{cr.id}",
                "priority": "URGENT",
                "title": f"CR {cr_display_id} waits for your CCB vote",
                "description": f"Change request '{cr.title}' is in CCB review and requires your quorum vote before implementation.",
                "category": "CCB",
                "entity_type": "ChangeRequest",
                "entity_id": cr_display_id,
                "route": "requirements",
                "action_label": "Vote in CCB",
            })

    # -------------------------------------------------------------
    # 3. Estimations Needing CEO Approval
    # -------------------------------------------------------------
    if role in ("CEO", "Delivery Head", "Administrator"):
        pending_ests = db.query(ImpactEstimation).filter(
            ImpactEstimation.status == "submitted"
        ).all()
        for est in pending_ests:
            actions.append({
                "id": f"ACT-EST-{est.id}",
                "priority": "URGENT",
                "title": "Estimation needs CEO approval",
                "description": f"CDO impact assessment ({est.effort_days} effort days, ${est.cost_impact:,.0f} impact) is awaiting executive sign-off before baseline lock.",
                "category": "APPROVAL",
                "entity_type": "ImpactEstimation",
                "entity_id": f"EST-{est.id:04d}",
                "route": "requirements",
                "action_label": "Review & Approve",
            })

    # -------------------------------------------------------------
    # 4. CDO Impact Assessment Needed
    # -------------------------------------------------------------
    if role in ("CDO", "Delivery Head", "Administrator"):
        unestimated_wfs = db.query(RDMWorkflow).all()
        for wf in unestimated_wfs:
            existing_est = db.query(ImpactEstimation).filter(
                ImpactEstimation.rdm_workflow_id == wf.id
            ).first()
            if not existing_est:
                actions.append({
                    "id": f"ACT-CDO-WF-{wf.id}",
                    "priority": "HIGH",
                    "title": f"Assess impact of requirements on commitments (Workflow #{wf.id})",
                    "description": "Develop impact assessment across effort, budget, schedule, and potential commitment conflicts.",
                    "category": "PLANNING",
                    "entity_type": "RDMWorkflow",
                    "entity_id": f"WF-{wf.id}",
                    "route": "requirements",
                    "action_label": "Create Estimation",
                })

    # -------------------------------------------------------------
    # 5. Customer Approvals
    # -------------------------------------------------------------
    if role in ("Customer", "Administrator"):
        submitted_reqs = db.query(Requirement).filter(
            Requirement.status.in_(["SUBMITTED", "IN_REVIEW"])
        ).all()
        for r in submitted_reqs:
            r_display = getattr(r, "qms_id", None) or r.req_code
            actions.append({
                "id": f"ACT-CUST-REQ-{r.id}",
                "priority": "HIGH",
                "title": f"Requirement {r_display} awaits Customer approval",
                "description": f"'{r.title}' has completed stakeholder review and is waiting for formal customer sign-off.",
                "category": "APPROVAL",
                "entity_type": "Requirement",
                "entity_id": r_display,
                "route": "requirements",
                "action_label": "Review Requirement",
            })

    # -------------------------------------------------------------
    # 6. Technical Architect Design Baselining & Reviews
    # -------------------------------------------------------------
    if role in ("Technical Architect", "Administrator"):
        pending_design_reviews = db.query(Review).filter(
            Review.review_type == "design",
            Review.status.in_(["pending", "in_progress", "rework_required"])
        ).all()
        for rv in pending_design_reviews:
            rv_display = getattr(rv, "qms_id", None) or rv.review_code
            actions.append({
                "id": f"ACT-DES-{rv.id}",
                "priority": "HIGH",
                "title": f"Design review {rv_display} awaits architectural baseline",
                "description": f"'{rv.title}' must be formally verified and baselined before code generation starts.",
                "category": "REVIEW",
                "entity_type": "Review",
                "entity_id": rv_display,
                "route": "design-reviews",
                "action_label": "Conduct Review",
            })

    # -------------------------------------------------------------
    # 7. Developer Actions (Open Defects & Code Reviews)
    # -------------------------------------------------------------
    if role in ("Developer", "Administrator"):
        open_defs = db.query(Defect).filter(
            Defect.status.in_(["open", "reopened", "in_progress"])
        ).all()
        for d in open_defs:
            d_display = getattr(d, "qms_id", None) or d.defect_code
            is_crit = d.severity in ("Critical", "High")
            actions.append({
                "id": f"ACT-DEF-{d.id}",
                "priority": "URGENT" if is_crit else "HIGH",
                "title": f"Defect {d_display} ({d.severity}) requires code resolution",
                "description": f"[{d.affected_module}] '{d.title}' is halting downstream test cycles.",
                "category": "DEFECT",
                "entity_type": "Defect",
                "entity_id": d_display,
                "route": "defects",
                "action_label": "Resolve Defect",
            })

        pending_code_reviews = db.query(Review).filter(
            Review.review_type == "code",
            Review.status.in_(["pending", "in_progress"])
        ).all()
        for rv in pending_code_reviews:
            rv_display = getattr(rv, "qms_id", None) or rv.review_code
            actions.append({
                "id": f"ACT-CODE-REV-{rv.id}",
                "priority": "HIGH",
                "title": f"Code review {rv_display} requires peer verification",
                "description": f"'{rv.title}' awaiting verification (Four-Eyes Principle enforced).",
                "category": "REVIEW",
                "entity_type": "Review",
                "entity_id": rv_display,
                "route": "code-reviews",
                "action_label": "Verify Code",
            })

    # -------------------------------------------------------------
    # 8. QA Lead & Tester Actions (Re-test Resolved Defects, Mandatory Tests)
    # -------------------------------------------------------------
    if role in ("QA Lead", "Tester", "Test Manager", "Quality Manager", "Administrator"):
        resolved_defs = db.query(Defect).filter(
            Defect.status == "resolved"
        ).all()
        for d in resolved_defs:
            d_display = getattr(d, "qms_id", None) or d.defect_code
            actions.append({
                "id": f"ACT-RETEST-{d.id}",
                "priority": "HIGH",
                "title": f"Defect {d_display} resolved — awaits QA re-test verification",
                "description": f"Developer marked '{d.title}' as resolved. Conduct re-test to close or re-open.",
                "category": "DEFECT",
                "entity_type": "Defect",
                "entity_id": d_display,
                "route": "defects",
                "action_label": "Execute Re-test",
            })

        pending_tests = db.query(TestCase).filter(
            TestCase.status.in_(["DRAFT", "PENDING", "fail", "FAIL"])
        ).all()
        if pending_tests:
            actions.append({
                "id": "ACT-TST-MAND",
                "priority": "HIGH",
                "title": f"{len(pending_tests)} test cases require execution & verification",
                "description": "Smart Release Gate prohibits release candidate approval while tests remain failed or unexecuted.",
                "category": "TEST",
                "entity_type": "TestCase",
                "entity_id": f"{len(pending_tests)} tests",
                "route": "tests",
                "action_label": "Run Test Suite",
            })

    # -------------------------------------------------------------
    # 9. Test Manager & Release Gate Blockers
    # -------------------------------------------------------------
    if role in ("Test Manager", "Delivery Head", "Project Manager", "Administrator"):
        blocked_releases = db.query(Release).filter(
            Release.release_decision == "BLOCKED"
        ).all()
        for rel in blocked_releases:
            rel_display = getattr(rel, "qms_id", None) or rel.release_code
            actions.append({
                "id": f"ACT-REL-BLOCKED-{rel.id}",
                "priority": "URGENT",
                "title": f"Release {rel_display} ({rel.version_name}) is BLOCKED by quality gates",
                "description": "Inspect failed mandatory criteria, open blockers, or transaction defects.",
                "category": "RELEASE",
                "entity_type": "Release",
                "entity_id": rel_display,
                "route": "releases",
                "action_label": "Inspect Gate",
            })

        ready_releases = db.query(Release).filter(
            Release.release_decision == "READY_FOR_APPROVAL"
        ).all()
        for rel in ready_releases:
            rel_display = getattr(rel, "qms_id", None) or rel.release_code
            actions.append({
                "id": f"ACT-REL-READY-{rel.id}",
                "priority": "URGENT",
                "title": f"Release {rel_display} is READY FOR APPROVAL",
                "description": f"All gates satisfied for {rel.target_environment}. Formally sign off release passport.",
                "category": "RELEASE",
                "entity_type": "Release",
                "entity_id": rel_display,
                "route": "releases",
                "action_label": "Approve Release",
            })

    # -------------------------------------------------------------
    # 10. CAPA Actions
    # -------------------------------------------------------------
    if role in ("Quality Manager", "QA Lead", "Delivery Head", "Administrator"):
        open_capas = db.query(CAPA).filter(
            CAPA.status.in_(["open", "investigating", "action_pending"])
        ).all()
        for c in open_capas:
            c_display = getattr(c, "qms_id", None) or c.capa_code
            actions.append({
                "id": f"ACT-CAPA-{c.id}",
                "priority": "MEDIUM",
                "title": f"CAPA {c_display} requires corrective action closure",
                "description": f"Root cause investigation and preventive verification for '{c.title}'.",
                "category": "CAPA",
                "entity_type": "CAPA",
                "entity_id": c_display,
                "route": "capa",
                "action_label": "Manage CAPA",
            })

    # Sort actions by priority weight: URGENT (1) -> HIGH (2) -> MEDIUM (3) -> LOW (4)
    actions.sort(key=lambda a: priority_weights.get(a.get("priority", "LOW"), 5))

    urgent_count = len([a for a in actions if a.get("priority") == "URGENT"])

    return {
        "role": role,
        "username": username,
        "total_count": len(actions),
        "urgent_count": urgent_count,
        "actions": actions,
    }
