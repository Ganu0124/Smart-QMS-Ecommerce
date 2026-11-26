"""RDM Workflow pure-logic service (pure functions, state transitions, fully unit-testable)."""

from typing import List, Optional, Any, Dict, Tuple

STAGE_ORDER = ["A", "B", "C", "D", "E"]

CR_TRANSITIONS = {
    "submitted": ["impact_analysed"],
    "impact_analysed": ["ccb_review"],
    "ccb_review": ["approved", "rejected", "deferred"],
    "approved": ["implemented"],
    "deferred": ["submitted"],        # re-submit after deferral
    "implemented": ["verified"],
    "verified": ["closed"],
    "rejected": [],
    "closed": [],
}

ROLE_PERMISSIONS = {
    "advance_stage": ["Project Manager", "Quality Manager", "Delivery Head", "Administrator", "admin", "quality_manager"],
    "assign_lead_ba": ["Project Manager", "Delivery Head", "Administrator", "admin"],
    "create_provider": ["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
    "approve_elicitation_plan": ["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
    "approve_acceptance_criteria": ["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
    "resolve_conflict": ["Reviewer", "Technical Architect", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
    "sign_review_checklist": ["BA Team", "Developer", "Reviewer", "Technical Architect", "Tester", "Test Manager", "Customer", "Project Manager", "Quality Manager", "Administrator"],
    "create_srs_baseline": ["Customer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
    "create_analysis_flag": ["Project Manager", "Quality Manager", "Technical Architect", "Reviewer", "Administrator", "admin", "quality_manager"],
    "update_analysis_flag": ["Project Manager", "Quality Manager", "Technical Architect", "Reviewer", "Administrator", "admin", "quality_manager"],
    "create_estimation": ["CDO", "Quality Manager", "Project Manager", "quality_manager", "admin"],
    "approve_estimation": ["CEO", "Administrator", "admin"],
    "create_change_request": ["Project Manager", "Quality Manager", "BA Team", "Developer", "Administrator", "admin", "quality_manager"],
    "ccb_decision": ["CCB Member", "Project Manager", "Quality Manager", "Technical Architect", "Reviewer", "Test Manager", "Tester", "Administrator"],
    "customer_approve_cr": ["Customer", "Project Manager", "Quality Manager", "Administrator"],
    "complete_milestone_review": ["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"],
}


def _normalize_role(role: str) -> str:
    from app.core.dependencies import normalize_role
    return normalize_role(role)


def check_separation_of_duties(
    author_id: Optional[int],
    current_user_id: Optional[int],
    action_description: str = "review or sign"
) -> Tuple[bool, str]:
    """
    Separation of duties rule:
    The author of a requirement cannot review, analyse, or sign review items for it.
    """
    if author_id is not None and current_user_id is not None and author_id == current_user_id:
        return False, f"Separation of duties violation: The author of this requirement cannot {action_description} it."
    return True, ""


def can_advance_to_stage(
    workflow: Any,
    providers: List[Any],
    plans: List[Any],
    reqs: List[Any],
    baseline: Optional[Any],
    analysis_flags: List[Any],
    estimation: Optional[Any],
    milestone_reviews: Optional[List[Any]] = None,
    open_conflicts_count: int = 0,
    checklist_signed_count: int = 0,
    checklist_total_count: int = 0,
    stage_c_documents: Optional[List[Any]] = None,
) -> Tuple[bool, str]:
    """
    Returns (ok, blocking_reason).
    workflow.current_stage is the stage we ARE on; we want to advance to the next one.
    """
    current = workflow.current_stage
    idx = STAGE_ORDER.index(current) if current in STAGE_ORDER else -1
    if idx == -1:
        return False, f"Unknown stage '{current}'."
    if idx >= len(STAGE_ORDER) - 1:
        return False, "Workflow is already at the final stage (E)."

    next_stage = STAGE_ORDER[idx + 1]

    # Stage A → B: lead BA assigned, providers identified, elicitation plan and acceptance criteria approved
    if current == "A":
        if getattr(workflow, "lead_ba_id", None) is None:
            return False, "Stage A→B blocked: Lead Business Analyst has not been appointed. Project Manager or Delivery Head must appoint the Lead BA."
        if not providers:
            return False, "Stage A→B blocked: At least 1 requirement provider must be registered."
        approved_plans = [p for p in plans if getattr(p, "plan_approved_by", None) is not None]
        if not approved_plans:
            return False, "Stage A→B blocked: At least 1 elicitation plan must be approved by Project Manager."
        if getattr(workflow, "acceptance_criteria_status", "") != "approved" and getattr(workflow, "acceptance_criteria_approved_at", None) is None:
            return False, "Stage A→B blocked: Objective acceptance criteria policy must be approved by Project Manager."
        return True, ""

    # Stage B → C: SRS baseline signed, no unresolved conflicts, all review checklist items signed
    if current == "B":
        if open_conflicts_count > 0:
            return False, f"Stage B→C blocked: {open_conflicts_count} unresolved requirement conflict(s) persist. All conflicts must be resolved before advancing."
        if checklist_total_count > 0 and checklist_signed_count < checklist_total_count:
            return False, f"Stage B→C blocked: Requirement Review Checklist is incomplete ({checklist_signed_count}/{checklist_total_count} signed)."
        if baseline is None:
            return False, "Stage B→C blocked: Customer-signed immutable SRS Baseline is required."
        return True, ""

    # Stage C → D: all requirements have 4-point feasibility analysis (or reason if false); Technical Architecture Document, Design Document, and Test Plan attached; estimation CEO-approved
    if current == "C":
        if not reqs:
            return False, "Stage C→D requires at least 1 requirement in the project."

        # 1. Documents check: Technical Architecture Document, Design Document, and Test Plan must all exist
        doc_types = {getattr(d, "doc_type", "") for d in (stage_c_documents or [])}
        has_tech_arch = "tech_arch_doc" in doc_types or any(getattr(af, "tech_arch_doc_ref", None) for af in analysis_flags)
        has_design_doc = "design_doc" in doc_types or any(getattr(af, "design_doc_ref", None) for af in analysis_flags)
        has_test_plan = "test_plan" in doc_types or any(getattr(af, "test_plan_ref", None) for af in analysis_flags)

        missing_docs = []
        if not has_tech_arch:
            missing_docs.append("Technical Architecture Document (Technical Architect)")
        if not has_design_doc:
            missing_docs.append("Design Document (Technical Architect)")
        if not has_test_plan:
            missing_docs.append("Test Plan (Test Manager)")

        if missing_docs:
            return False, f"Stage C→D blocked: Missing required engineering documents: {', '.join(missing_docs)}. All three documents must be attached before Stage C can close."

        # 2. Feasibility flags check: All requirements must have all 4 booleans True OR a valid unmet_reason
        req_ids = {r.id for r in reqs}
        flagged_pass_ids = set()
        for af in analysis_flags:
            if af.requirement_id in req_ids:
                all_true = all([
                    getattr(af, "is_complete", False) is True,
                    getattr(af, "is_feasible", False) is True,
                    getattr(af, "is_realizable", False) is True,
                    getattr(af, "is_testable", False) is True,
                ])
                has_reason = bool(getattr(af, "unmet_reason", None) and len(str(af.unmet_reason).strip()) >= 3)
                if all_true or has_reason:
                    flagged_pass_ids.add(af.requirement_id)

        missing = req_ids - flagged_pass_ids
        if missing:
            return False, f"Stage C→D requires all {len(reqs)} requirements to have 4-point feasibility analysis marked complete (or documented reason). Pending for {len(missing)} requirement(s)."

        # 3. Estimation check: Must exist and be approved by CEO
        if estimation is None or (getattr(estimation, "status", "") != "approved" and getattr(estimation, "ceo_decision", "") not in ["Approved", "Approved with conditions"]):
            return False, "Stage C→D blocked: Impact Estimation must be assessed by CDO and approved by CEO."

        return True, ""

    # Stage D → E: at least 1 milestone review completed
    if current == "D":
        completed_reviews = [mr for mr in (milestone_reviews or []) if getattr(mr, "status", "") == "completed"]
        if not completed_reviews:
            return False, "Stage D→E requires at least 1 completed Milestone Review verifying RTM consistency."
        return True, ""

    return False, f"Cannot advance from stage '{current}' to '{next_stage}'."


def can_transition_cr(
    cr: Any,
    new_status: str,
    user_role: str,
    ccb_member_ids: Optional[List[int]] = None,
    ccb_member_roles: Optional[List[str]] = None,
) -> Tuple[bool, str]:
    """
    Validates a CR status transition.
    ccb_member_ids: list of user IDs voting in CCB.
    ccb_member_roles: normalized roles of CCB members.
    Returns (ok, reason).
    """
    current = cr.status
    allowed_next = CR_TRANSITIONS.get(current, [])
    if new_status not in allowed_next:
        return False, f"Cannot transition from '{current}' to '{new_status}'. Allowed transitions: {allowed_next}."

    # ccb_review → approved/rejected/deferred — quorum check
    if current == "ccb_review" and new_status in ("approved", "rejected", "deferred"):
        members = ccb_member_ids or []
        roles = [_normalize_role(r) for r in (ccb_member_roles or [])]
        if len(members) < 3:
            return False, "CCB quorum violation: Decision requires at least 3 distinct members voting."
        
        # CCB must include: PM, Technical Architect, and one QA / Test Manager
        has_pm = any(r in ("Project Manager", "Quality Manager", "Administrator") for r in roles)
        has_architect = any(r in ("Technical Architect", "Reviewer") for r in roles)
        has_qa = any(r in ("Test Manager", "Tester", "Quality Manager") for r in roles)

        if not has_pm:
            return False, "CCB quorum violation: Must include at least 1 Project Manager (or Quality Manager)."
        if not has_architect:
            return False, "CCB quorum violation: Must include at least 1 Technical Architect (or Reviewer)."
        if not has_qa:
            return False, "CCB quorum violation: Must include at least 1 Test Manager / QA."
        return True, ""

    # approved → implemented: needs customer sign-off
    if current == "approved" and new_status == "implemented":
        if not (cr.customer_approved_by and cr.customer_approved_by.strip()):
            return False, "Transition to 'implemented' requires formal Customer Approval (customer_approved_by must be recorded)."
        return True, ""

    # verified → closed: all suspect flags must be False
    if current == "verified" and new_status == "closed":
        suspects = compute_suspect_artifacts(cr)
        active = {k: v for k, v in suspects.items() if v}
        if active:
            return False, f"Cannot close CR {cr.cr_code}: Suspect artifacts not yet cleared: {list(active.keys())}. All suspect artifacts must be updated before closure."
        return True, ""

    return True, ""


def compute_suspect_artifacts(cr: Any) -> Dict[str, bool]:
    """Returns dict of artifact name → bool (True = still suspect/needs clearing)."""
    return {
        "srs": bool(getattr(cr, "suspect_srs", False)) and getattr(cr, "srs_updated_at", None) is None,
        "design": bool(getattr(cr, "suspect_design", False)) and getattr(cr, "design_updated_at", None) is None,
        "code": bool(getattr(cr, "suspect_code", False)) and getattr(cr, "code_updated_at", None) is None,
        "test_plan": bool(getattr(cr, "suspect_test_plan", False)) and getattr(cr, "test_plan_updated_at", None) is None,
        "test_cases": bool(getattr(cr, "suspect_test_cases", False)) and getattr(cr, "test_cases_updated_at", None) is None,
    }


def set_suspect_flags_from_impacts(cr: Any) -> None:
    """
    When a CR moves to 'approved', set suspect flags based on impact_ fields.
    Mutates the cr object in-place.
    """
    cr.suspect_srs = bool(getattr(cr, "impact_srs", False))
    cr.suspect_design = bool(getattr(cr, "impact_design", False))
    cr.suspect_code = bool(getattr(cr, "impact_code", False))
    cr.suspect_test_plan = bool(getattr(cr, "impact_test_plan", False))
    cr.suspect_test_cases = bool(getattr(cr, "impact_test_cases", False))


def compute_baseline_coverage_warnings(
    providers: List[Any],
    sessions: List[Any],
    plans: List[Any],
    reqs: List[Any],
) -> Dict[str, Any]:
    """
    Computes pre-baseline coverage warnings:
    - Any mandatory provider that has never been consulted in an elicitation session or completed plan.
    - Any customer needs captured in elicitation sessions that have no linked active requirement.
    """
    consulted_provider_ids = set()
    for s in sessions:
        if getattr(s, "provider_id", None):
            consulted_provider_ids.add(s.provider_id)
    for p in plans:
        if getattr(p, "provider_id", None) and getattr(p, "status", "") in ("completed", "in_progress"):
            consulted_provider_ids.add(p.provider_id)

    unconsulted_mandatory = []
    for prov in providers:
        if getattr(prov, "is_mandatory", True) and prov.id not in consulted_provider_ids:
            unconsulted_mandatory.append({
                "id": prov.id,
                "qms_id": getattr(prov, "qms_id", None),
                "name": prov.name,
                "role": getattr(prov, "role", "Domain Stakeholder"),
                "organization": prov.organization,
            })

    # Trace needs to requirements
    active_req_codes = {getattr(r, "requirement_code", "") for r in reqs}
    active_qms_ids = {getattr(r, "qms_id", "") for r in reqs}
    needs_without_reqs = []
    for s in sessions:
        needs_raw = getattr(s, "needs", None)
        if needs_raw:
            try:
                import json
                items = json.loads(needs_raw) if isinstance(needs_raw, str) else needs_raw
                if isinstance(items, list):
                    for n in items:
                        if isinstance(n, dict):
                            need_text = n.get("statement") or n.get("need") or str(n)
                            linked = n.get("linked_requirement_code") or n.get("resulting_req")
                            if not linked or (linked not in active_req_codes and linked not in active_qms_ids):
                                needs_without_reqs.append({
                                    "session_id": s.id,
                                    "session_code": getattr(s, "session_code", f"SES-{s.id}"),
                                    "session_title": getattr(s, "title", ""),
                                    "need": need_text,
                                })
                        elif isinstance(n, str):
                            # String needs: check resulting_requirements of session
                            res = getattr(s, "resulting_requirements", None)
                            if not res:
                                needs_without_reqs.append({
                                    "session_id": s.id,
                                    "session_code": getattr(s, "session_code", f"SES-{s.id}"),
                                    "session_title": getattr(s, "title", ""),
                                    "need": n,
                                })
            except Exception:
                pass

    warnings = []
    if unconsulted_mandatory:
        names = ", ".join(f"{p['name']} ({p['role']})" for p in unconsulted_mandatory)
        warnings.append(
            f"Coverage Warning: {len(unconsulted_mandatory)} mandatory provider(s) have never been consulted in elicitation sessions: {names}."
        )
    if needs_without_reqs:
        warnings.append(
            f"Coverage Warning: {len(needs_without_reqs)} customer need(s) identified in elicitation sessions have not been traced to an active SRS requirement."
        )

    return {
        "unconsulted_mandatory_providers": unconsulted_mandatory,
        "needs_without_requirements": needs_without_reqs,
        "has_warnings": len(warnings) > 0,
        "warnings": warnings,
    }
