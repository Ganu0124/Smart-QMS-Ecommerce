"""RDM (Requirements Development & Management) API router."""

import hashlib
import json
import io
import csv
import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse, HTMLResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.rdm import (
    RDMWorkflow, RequirementProvider, ElicitationPlan,
    CustomerArtifactReviewLog, ElicitationSession,
    ConflictLog, ConflictCandidate, AssumptionRisk, PrototypeRecord, RDMChecklistItem,
    SRSBaseline, AnalysisFlag, StageCDocument, ImpactEstimation, ChangeRequest, MilestoneReview,
)
from app.models.requirement import Requirement
from app.models.project import Project
from app.models.test_case import TestCase
from app.models.review import Review
from app.models.task import DevTask
from app.models.defect import Defect
from app.models.quality_plan import QualityObjective
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.rdm_schemas import (
    RDMWorkflowResponse, LeadBAAssignRequest,
    RequirementProviderCreate, RequirementProviderUpdate, RequirementProviderResponse,
    CustomerArtifactReviewCreate, CustomerArtifactReviewResponse,
    ElicitationPlanCreate, ElicitationPlanUpdate, ElicitationPlanResponse,
    ElicitationSessionCreate, ElicitationSessionUpdate, ElicitationSessionResponse,
    ConflictLogCreate, ConflictLogResolve, ConflictLogResponse,
    AssumptionRiskCreate, AssumptionRiskUpdate, AssumptionRiskResponse,
    PrototypeCreate, PrototypeUpdate, PrototypeResponse,
    ChecklistItemCreate, ChecklistSignRequest, ChecklistItemResponse, ChecklistGroupResponse,
    SRSBaselineCreate, SRSBaselineResponse,
    CoverageWarningResponse, SRSTemplateCreate, SRSTemplateUpdate, SRSTemplateResponse,
    AnalysisFlagCreate, AnalysisFlagUpdate, AnalysisFlagResponse,
    StageCDocumentCreate, StageCDocumentResponse,
    ImpactEstimationCreate, ImpactEstimationUpdate, ImpactEstimationResponse,
    ImpactEstimationCEOReview, ImpactEstimationVarianceUpdate, EstimationComparisonResponse,
    ChangeRequestCreate, CRTransitionRequest, CCBDecisionRequest,
    CustomerApproveRequest, ClearSuspectRequest, ChangeRequestResponse,
    MilestoneReviewCreate, MilestoneReviewComplete, MilestoneReviewResponse,
    TaskMatrixItem, RTMResponse, RTMChainItem, RTMGapSummary,
    ReqDefectStatistic, DeliverablesResponse,
    RDMAuditEntry,
    LintFindingItem, HighlightedTerm, RequirementLintResponse,
    ConflictCandidateResponse, ConfirmConflictCandidateRequest, DismissConflictCandidateRequest,
    RequirementsHealthResponse, RequirementsHealthProviderBreakdown, RequirementsHealthTypeBreakdown, RequirementsHealthTopFinding,
)
from app.core.dependencies import get_current_user, require_roles, normalize_role
from app.services.audit import log_audit, get_ledger_head_hash
from app.services.rdm_workflow import (
    can_advance_to_stage, can_transition_cr,
    compute_suspect_artifacts, set_suspect_flags_from_impacts,
    check_separation_of_duties, compute_baseline_coverage_warnings,
    CR_TRANSITIONS,
)
from app.core.id_generation import generate_qms_id
from app.core.elicitation_guidelines import get_all_guidelines
from app.core.requirement_linter import get_linter_rules_catalog, lint_requirement, DEFAULT_CLARITY_THRESHOLD
from app.core.conflict_detector import detect_candidate_conflicts

router = APIRouter(prefix="/api/rdm", tags=["RDM - Requirements Development & Management"])


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


def _get_workflow_or_404(db: Session, workflow_id: int) -> RDMWorkflow:
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    if not wf:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"RDM workflow with id {workflow_id} not found."
        )
    return wf


def _generate_cr_code(db: Session, workflow_id: int) -> str:
    count = db.query(ChangeRequest).filter(ChangeRequest.rdm_workflow_id == workflow_id).count() + 1
    return f"CR-RDM-{workflow_id:03d}-{count:03d}"


# ═══════════════════════════════════════════════════════════════════════════
# Task Matrix
# ═══════════════════════════════════════════════════════════════════════════

TASK_MATRIX_CONFIG = [
    TaskMatrixItem(
        task="Assess impact of requirements on existing commitments",
        responsibility="CDO (Chief Delivery Officer)",
        templates_checklists="Estimation",
        verification_validation="Estimation review",
        approval_authority="CEO",
    ),
    TaskMatrixItem(
        task="Develop project's functional and non-functional requirements",
        responsibility="BA Team (Lead BA + Business Analysts)",
        templates_checklists="SRS Document / Use Case",
        verification_validation="Review by stakeholders; Prototype; Requirement Review Checklist",
        approval_authority="Customer",
    ),
    TaskMatrixItem(
        task="Establish and maintain bi-directional traceability",
        responsibility="Project Manager (PM)",
        templates_checklists="Requirement Traceability Matrix (RTM)",
        verification_validation="Milestone review",
        approval_authority="Project Manager (PM)",
    ),
    TaskMatrixItem(
        task="Manage change requests",
        responsibility="Project Manager (PM)",
        templates_checklists="Change Request form",
        verification_validation="CCB (Change Control Board)",
        approval_authority="Customer",
    ),
]


@router.get("/task-matrix", response_model=List[TaskMatrixItem])
def get_task_matrix():
    """Returns the organizational Procedure for Requirements Development & Management task matrix."""
    return TASK_MATRIX_CONFIG


@router.get("/guidelines")
def get_elicitation_guidelines():
    """
    Returns the Requirements Elicitation Guideline library (6 techniques:
    interview, workshop, document analysis, prototype walkthrough, observation, questionnaire)
    with when to use, preparation checklist, recording method, risks, and e-commerce examples.
    """
    return get_all_guidelines()


# ═══════════════════════════════════════════════════════════════════════════
# Workflow & Team Assignment
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/workflow/{project_id}", response_model=RDMWorkflowResponse)
def get_or_create_workflow(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get or initialize an RDM workflow for a project, computing live stage gating status."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
    if not wf:
        wf = RDMWorkflow(project_id=project_id, current_stage="A")
        db.add(wf)
        db.commit()
        db.refresh(wf)
        log_audit(db, current_user, "CREATE", "rdm_workflow", str(wf.id),
                  f"Created RDM workflow for project {project_id}")

    providers = db.query(RequirementProvider).filter(RequirementProvider.rdm_workflow_id == wf.id).all()
    plans = db.query(ElicitationPlan).filter(ElicitationPlan.rdm_workflow_id == wf.id).all()
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    baseline = (db.query(SRSBaseline)
                .filter(SRSBaseline.rdm_workflow_id == wf.id)
                .order_by(SRSBaseline.id.desc()).first())
    flags = db.query(AnalysisFlag).filter(AnalysisFlag.rdm_workflow_id == wf.id).all()
    estimation = (db.query(ImpactEstimation)
                  .filter(ImpactEstimation.rdm_workflow_id == wf.id,
                          ImpactEstimation.status == "approved")
                  .first())
    milestone_reviews = db.query(MilestoneReview).filter(MilestoneReview.rdm_workflow_id == wf.id).all()
    open_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == wf.id,
        ConflictLog.status == "open"
    ).count()
    checklist_total = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == wf.id).count()
    checklist_signed = db.query(RDMChecklistItem).filter(
        RDMChecklistItem.rdm_workflow_id == wf.id,
        RDMChecklistItem.signed_at != None
    ).count()
    stage_c_docs = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == wf.id).all()

    ok, reason = can_advance_to_stage(
        workflow=wf,
        providers=providers,
        plans=plans,
        reqs=reqs,
        baseline=baseline,
        analysis_flags=flags,
        estimation=estimation,
        milestone_reviews=milestone_reviews,
        open_conflicts_count=open_conflicts,
        checklist_signed_count=checklist_signed,
        checklist_total_count=checklist_total,
        stage_c_documents=stage_c_docs,
    )

    resp = RDMWorkflowResponse.model_validate(wf)
    resp.can_advance = ok
    resp.advance_blocking_reason = reason if not ok else None
    return resp


@router.post("/workflow/{project_id}/assign-team", response_model=RDMWorkflowResponse)
def assign_lead_ba_and_team(
    project_id: int,
    body: LeadBAAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Delivery Head", "Administrator", "admin"])),
):
    """Stage A: Project Manager or Delivery Head assigns lead BA and team."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="RDM workflow not found for this project.")

    wf.lead_ba_id = body.lead_ba_id
    if body.ba_team_ids:
        wf.ba_team_ids = json.dumps(body.ba_team_ids)
    if body.acceptance_criteria_policy:
        wf.acceptance_criteria_policy = body.acceptance_criteria_policy

    db.commit()
    db.refresh(wf)
    log_audit(db, current_user, "ASSIGN_TEAM", "rdm_workflow", str(wf.id),
              f"Assigned Lead BA ID {body.lead_ba_id}")
    return wf


@router.post("/workflow/{project_id}/acceptance-criteria/approve", response_model=RDMWorkflowResponse)
@router.post("/{workflow_id}/acceptance-criteria/approve", response_model=RDMWorkflowResponse)
def approve_acceptance_criteria_policy(
    project_id: Optional[int] = None,
    workflow_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """Stage A: Project Manager approves objective acceptance criteria for requirements evaluation."""
    if workflow_id:
        wf = _get_workflow_or_404(db, workflow_id)
    else:
        wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
        if not wf:
            raise HTTPException(status_code=404, detail="RDM workflow not found for this project.")

    if not wf.acceptance_criteria_policy or not wf.acceptance_criteria_policy.strip():
        raise HTTPException(
            status_code=400,
            detail="Cannot approve empty acceptance criteria policy. A clear evaluation criteria policy must be documented first."
        )

    wf.acceptance_criteria_status = "approved"
    wf.acceptance_criteria_approved_by_id = current_user.id
    wf.acceptance_criteria_approved_at = utc_now()
    db.commit()
    db.refresh(wf)
    log_audit(db, current_user, "APPROVE_ACCEPTANCE_CRITERIA", "rdm_workflow", str(wf.id),
              "Project Manager approved objective acceptance criteria policy")
    return wf


@router.post("/workflow/{project_id}/advance", response_model=RDMWorkflowResponse)
def advance_workflow_stage(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Delivery Head", "Administrator", "admin", "quality_manager"])),
):
    """Advance RDM workflow to the next stage (strictly gated)."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="RDM workflow not found for this project.")

    providers = db.query(RequirementProvider).filter(RequirementProvider.rdm_workflow_id == wf.id).all()
    plans = db.query(ElicitationPlan).filter(ElicitationPlan.rdm_workflow_id == wf.id).all()
    reqs = db.query(Requirement).filter(Requirement.project_id == project_id).all()
    baseline = (db.query(SRSBaseline)
                .filter(SRSBaseline.rdm_workflow_id == wf.id)
                .order_by(SRSBaseline.id.desc()).first())
    flags = db.query(AnalysisFlag).filter(AnalysisFlag.rdm_workflow_id == wf.id).all()
    estimation = (db.query(ImpactEstimation)
                  .filter(ImpactEstimation.rdm_workflow_id == wf.id,
                          ImpactEstimation.status == "approved")
                  .first())
    milestone_reviews = db.query(MilestoneReview).filter(MilestoneReview.rdm_workflow_id == wf.id).all()

    open_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == wf.id,
        ConflictLog.status == "open"
    ).count()

    checklist_total = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == wf.id).count()
    checklist_signed = db.query(RDMChecklistItem).filter(
        RDMChecklistItem.rdm_workflow_id == wf.id,
        RDMChecklistItem.signed_at != None
    ).count()
    stage_c_docs = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == wf.id).all()

    ok, reason = can_advance_to_stage(
        workflow=wf,
        providers=providers,
        plans=plans,
        reqs=reqs,
        baseline=baseline,
        analysis_flags=flags,
        estimation=estimation,
        milestone_reviews=milestone_reviews,
        open_conflicts_count=open_conflicts,
        checklist_signed_count=checklist_signed,
        checklist_total_count=checklist_total,
        stage_c_documents=stage_c_docs,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=reason)

    from app.services.rdm_workflow import STAGE_ORDER
    idx = STAGE_ORDER.index(wf.current_stage)
    old_stage = wf.current_stage
    new_stage = STAGE_ORDER[idx + 1]

    stage_field_map = {
        "A": "stage_a_completed_at",
        "B": "stage_b_completed_at",
        "C": "stage_c_completed_at",
        "D": "stage_d_completed_at",
    }
    if old_stage in stage_field_map:
        setattr(wf, stage_field_map[old_stage], utc_now())

    wf.current_stage = new_stage
    if new_stage == "E":
        wf.stage_e_active = True

    db.commit()
    db.refresh(wf)
    log_audit(db, current_user, "ADVANCE_STAGE", "rdm_workflow", str(wf.id),
              f"Advanced RDM stage from {old_stage} to {new_stage}")
    return wf


# ═══════════════════════════════════════════════════════════════════════════
# Requirement Providers
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/providers", response_model=List[RequirementProviderResponse])
def list_providers(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(RequirementProvider).filter(RequirementProvider.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/providers", response_model=RequirementProviderResponse, status_code=201)
def create_provider(
    workflow_id: int,
    body: RequirementProviderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "PRV")
    prov = RequirementProvider(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        created_by=current_user.id,
        **body.model_dump(),
    )
    db.add(prov)
    db.commit()
    db.refresh(prov)
    log_audit(db, current_user, "CREATE", "requirement_provider", str(prov.id),
              f"Provider {prov.qms_id}: {prov.name} ({prov.organization})")
    return prov


@router.put("/{workflow_id}/providers/{provider_id}", response_model=RequirementProviderResponse)
def update_provider(
    workflow_id: int,
    provider_id: int,
    body: RequirementProviderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    prov = db.query(RequirementProvider).filter(
        RequirementProvider.id == provider_id,
        RequirementProvider.rdm_workflow_id == workflow_id,
    ).first()
    if not prov:
        raise HTTPException(status_code=404, detail="Provider not found.")
    if body.version is not None and body.version != prov.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Optimistic concurrency failure: Provider was modified by another transaction.")
    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(prov, k, v)
    prov.version += 1
    db.commit()
    db.refresh(prov)
    log_audit(db, current_user, "UPDATE", "requirement_provider", str(prov.id), f"Updated provider {prov.name}")
    return prov


# ═══════════════════════════════════════════════════════════════════════════
# Customer Artifact Review Logs
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/artifact-reviews", response_model=List[CustomerArtifactReviewResponse])
def list_artifact_reviews(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage A: Retrieve all customer artifact review log entries."""
    _get_workflow_or_404(db, workflow_id)
    return db.query(CustomerArtifactReviewLog).filter(
        CustomerArtifactReviewLog.rdm_workflow_id == workflow_id
    ).all()


@router.post("/{workflow_id}/artifact-reviews", response_model=CustomerArtifactReviewResponse, status_code=201)
def create_artifact_review(
    workflow_id: int,
    body: CustomerArtifactReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage A: Log receipt and inspection of a customer artifact (e.g. legacy spec, interface contract)."""
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "ELI")
    rev = CustomerArtifactReviewLog(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        artifact_received=body.artifact_received,
        reviewer_id=current_user.id,
        reviewer_name=body.reviewer_name or current_user.full_name or current_user.username,
        reviewer_role=body.reviewer_role or current_user.role,
        findings=body.findings,
        providers_or_requirements_revealed=body.providers_or_requirements_revealed,
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    log_audit(db, current_user, "CREATE", "customer_artifact_review", str(rev.id),
              f"Artifact Review {rev.qms_id}: {rev.artifact_received}")
    return rev


# ═══════════════════════════════════════════════════════════════════════════
# Elicitation Plans
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/elicitation-plans", response_model=List[ElicitationPlanResponse])
def list_elicitation_plans(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(ElicitationPlan).filter(ElicitationPlan.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/elicitation-plans", response_model=ElicitationPlanResponse, status_code=201)
def create_elicitation_plan(
    workflow_id: int,
    body: ElicitationPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "ELI")
    plan = ElicitationPlan(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        **body.model_dump(),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    log_audit(db, current_user, "CREATE", "elicitation_plan", str(plan.id),
              f"Plan {plan.qms_id}: {plan.technique} for provider #{plan.provider_id}")
    return plan


@router.put("/{workflow_id}/elicitation-plans/{plan_id}", response_model=ElicitationPlanResponse)
def update_elicitation_plan(
    workflow_id: int,
    plan_id: int,
    body: ElicitationPlanUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    plan = db.query(ElicitationPlan).filter(
        ElicitationPlan.id == plan_id,
        ElicitationPlan.rdm_workflow_id == workflow_id,
    ).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Elicitation plan not found.")

    # Optimistic concurrency check
    if body.version is not None and body.version != plan.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: Plan has been modified by another transaction. Please refresh."
        )

    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(plan, k, v)
    plan.version += 1
    db.commit()
    db.refresh(plan)
    log_audit(db, current_user, "UPDATE", "elicitation_plan", str(plan.id), "Updated elicitation plan")
    return plan


@router.post("/{workflow_id}/elicitation-plans/{plan_id}/approve", response_model=ElicitationPlanResponse)
def approve_elicitation_plan(
    workflow_id: int,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """PM approves the elicitation plan (exit criterion for Stage A)."""
    _get_workflow_or_404(db, workflow_id)
    plan = db.query(ElicitationPlan).filter(
        ElicitationPlan.id == plan_id,
        ElicitationPlan.rdm_workflow_id == workflow_id,
    ).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Elicitation plan not found.")
    plan.plan_approved_by = current_user.id
    plan.plan_approved_at = utc_now()
    plan.version += 1
    db.commit()
    db.refresh(plan)
    log_audit(db, current_user, "APPROVE", "elicitation_plan", str(plan.id),
              f"PM Approved elicitation plan #{plan.id}")
    return plan


# ═══════════════════════════════════════════════════════════════════════════
# Elicitation Sessions (Stage B)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/elicitation-sessions", response_model=List[ElicitationSessionResponse])
def list_elicitation_sessions(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage B: List all structured elicitation sessions."""
    _get_workflow_or_404(db, workflow_id)
    return db.query(ElicitationSession).filter(
        ElicitationSession.rdm_workflow_id == workflow_id
    ).order_by(ElicitationSession.date.asc()).all()


@router.post("/{workflow_id}/elicitation-sessions", response_model=ElicitationSessionResponse, status_code=201)
def create_elicitation_session(
    workflow_id: int,
    body: ElicitationSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """Stage B: Record an elicitation session with needs, expectations, constraints, open questions, follow-ups."""
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "ELI")
    count = db.query(ElicitationSession).filter(ElicitationSession.rdm_workflow_id == workflow_id).count() + 1
    session_code = body.session_code or f"SES-RDM-{count:02d}"

    ses = ElicitationSession(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        session_code=session_code,
        title=body.title,
        date=body.date or utc_now(),
        provider_id=body.provider_id,
        plan_id=body.plan_id,
        participants=body.participants,
        needs=body.needs,
        expectations=body.expectations,
        constraints=body.constraints,
        external_interfaces=body.external_interfaces,
        open_questions=body.open_questions,
        follow_ups=body.follow_ups,
        resulting_requirements=body.resulting_requirements,
        notes=body.notes,
        conducted_by_id=current_user.id,
        conducted_by_name=current_user.full_name or current_user.username,
    )
    db.add(ses)
    db.commit()
    db.refresh(ses)
    log_audit(db, current_user, "CREATE", "elicitation_session", str(ses.id),
              f"Session {ses.qms_id} ({ses.session_code}): {ses.title}")
    return ses


@router.put("/{workflow_id}/elicitation-sessions/{session_id}", response_model=ElicitationSessionResponse)
def update_elicitation_session(
    workflow_id: int,
    session_id: int,
    body: ElicitationSessionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    ses = db.query(ElicitationSession).filter(
        ElicitationSession.id == session_id,
        ElicitationSession.rdm_workflow_id == workflow_id,
    ).first()
    if not ses:
        raise HTTPException(status_code=404, detail="Elicitation session not found.")

    if body.version is not None and body.version != ses.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Optimistic concurrency failure: Session was modified by another user.")

    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(ses, k, v)
    ses.version += 1
    db.commit()
    db.refresh(ses)
    log_audit(db, current_user, "UPDATE", "elicitation_session", str(ses.id), f"Updated session {ses.title}")
    return ses


# ═══════════════════════════════════════════════════════════════════════════
# Conflict Logs
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/conflicts", response_model=List[ConflictLogResponse])
def list_conflicts(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(ConflictLog).filter(ConflictLog.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/conflicts", response_model=ConflictLogResponse, status_code=201)
def create_conflict(
    workflow_id: int,
    body: ConflictLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "FND")
    conflict = ConflictLog(rdm_workflow_id=workflow_id, qms_id=qms_id, **body.model_dump())
    db.add(conflict)
    db.commit()
    db.refresh(conflict)
    log_audit(db, current_user, "CREATE", "conflict_log", str(conflict.id),
              f"Conflict logged between {body.req_a_code} and {body.req_b_code}")
    return conflict


@router.put("/{workflow_id}/conflicts/{conflict_id}/resolve", response_model=ConflictLogResponse)
def resolve_conflict(
    workflow_id: int,
    conflict_id: int,
    body: ConflictLogResolve,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Reviewer", "Technical Architect", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    conflict = db.query(ConflictLog).filter(
        ConflictLog.id == conflict_id,
        ConflictLog.rdm_workflow_id == workflow_id,
    ).first()
    if not conflict:
        raise HTTPException(status_code=404, detail="Conflict log not found.")
    conflict.resolution = body.resolution
    conflict.status = "resolved"
    conflict.decided_by_id = current_user.id
    conflict.resolved_at = utc_now()
    db.commit()
    db.refresh(conflict)
    log_audit(db, current_user, "RESOLVE", "conflict_log", str(conflict.id),
              f"Conflict resolved between {conflict.req_a_code} and {conflict.req_b_code}")
    return conflict


# ═══════════════════════════════════════════════════════════════════════════
# Assumptions & Risks
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/assumptions-risks", response_model=List[AssumptionRiskResponse])
def list_assumptions_risks(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/assumptions-risks", response_model=AssumptionRiskResponse, status_code=201)
def create_assumption_risk(
    workflow_id: int,
    body: AssumptionRiskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "ELI")
    record = AssumptionRisk(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        **body.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    log_audit(db, current_user, "CREATE", "assumption_risk", str(record.id),
              f"Created {record.record_type} {record.qms_id}: {record.description[:60]}")
    return record


@router.put("/{workflow_id}/assumptions-risks/{record_id}", response_model=AssumptionRiskResponse)
def update_assumption_risk(
    workflow_id: int,
    record_id: int,
    body: AssumptionRiskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    record = db.query(AssumptionRisk).filter(
        AssumptionRisk.id == record_id,
        AssumptionRisk.rdm_workflow_id == workflow_id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Assumption/Risk record not found.")
    if body.version is not None and body.version != record.version:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Optimistic concurrency failure: Record was modified by another transaction.")
    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(record, k, v)
    record.version += 1
    db.commit()
    db.refresh(record)
    log_audit(db, current_user, "UPDATE", "assumption_risk", str(record.id), "Updated record")
    return record


@router.post("/{workflow_id}/assumptions-risks/{record_id}/communicate", response_model=AssumptionRiskResponse)
def communicate_assumption_risk(
    workflow_id: int,
    record_id: int,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """Stage B: Project Manager communicates an assumption or risk to a requirement provider."""
    _get_workflow_or_404(db, workflow_id)
    record = db.query(AssumptionRisk).filter(
        AssumptionRisk.id == record_id,
        AssumptionRisk.rdm_workflow_id == workflow_id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Assumption/Risk record not found.")

    prov_id = body.get("provider_id")
    prov_name = body.get("provider_name")
    if prov_id:
        prov = db.query(RequirementProvider).filter(RequirementProvider.id == prov_id).first()
        if prov:
            record.communicated_to_provider_id = prov.id
            record.communicated_to_provider_name = f"{prov.name} ({prov.role or prov.organization})"
    elif prov_name:
        record.communicated_to_provider_name = prov_name

    record.communicated_by_id = current_user.id
    record.communicated_by_name = current_user.full_name or current_user.username
    record.communicated_on = utc_now()
    record.version += 1
    db.commit()
    db.refresh(record)
    log_audit(db, current_user, "COMMUNICATE", "assumption_risk", str(record.id),
              f"PM communicated {record.record_type} to provider {record.communicated_to_provider_name}")
    return record


@router.post("/{workflow_id}/assumptions-risks/{record_id}/acknowledge", response_model=AssumptionRiskResponse)
def acknowledge_assumption_risk(
    workflow_id: int,
    record_id: int,
    body: Optional[dict] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage B: Requirement provider acknowledges receipt and alignment on communicated assumption/risk."""
    _get_workflow_or_404(db, workflow_id)
    record = db.query(AssumptionRisk).filter(
        AssumptionRisk.id == record_id,
        AssumptionRisk.rdm_workflow_id == workflow_id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Assumption/Risk record not found.")

    payload = body or {}
    record.acknowledged_by = payload.get("acknowledged_by") or current_user.full_name or current_user.username
    record.acknowledged_at = utc_now()
    record.version += 1
    db.commit()
    db.refresh(record)
    log_audit(db, current_user, "ACKNOWLEDGE", "assumption_risk", str(record.id),
              f"Provider acknowledged {record.record_type} #{record.id}")
    return record


# ═══════════════════════════════════════════════════════════════════════════
# Prototype Records
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/prototypes", response_model=List[PrototypeResponse])
def list_prototypes(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(PrototypeRecord).filter(PrototypeRecord.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/prototypes", response_model=PrototypeResponse, status_code=201)
def create_prototype(
    workflow_id: int,
    body: PrototypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    data = body.model_dump(exclude={"prototype_url"})
    qms_id = generate_qms_id(db, "ECOM", "ELI")
    proto = PrototypeRecord(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        **data,
    )
    db.add(proto)
    db.commit()
    db.refresh(proto)
    log_audit(db, current_user, "CREATE", "prototype_record", str(proto.id), f"Prototype: {proto.title}")
    return proto


@router.put("/{workflow_id}/prototypes/{proto_id}", response_model=PrototypeResponse)
def update_prototype(
    workflow_id: int,
    proto_id: int,
    body: PrototypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    proto = db.query(PrototypeRecord).filter(
        PrototypeRecord.id == proto_id,
        PrototypeRecord.rdm_workflow_id == workflow_id,
    ).first()
    if not proto:
        raise HTTPException(status_code=404, detail="Prototype record not found.")

    for k, v in body.model_dump(exclude_none=True).items():
        setattr(proto, k, v)

    # If rejected, ensure rejection open item is logged
    if proto.status == "rejected" and not proto.rejection_open_item:
        proto.rejection_open_item = f"Open Item: Prototype feedback rejected by {proto.reviewed_by_customer or 'Customer'}. Requirements change action required."

    proto.version = (proto.version or 1) + 1
    proto.updated_at = utc_now()
    db.commit()
    db.refresh(proto)
    log_audit(db, current_user, "UPDATE", "prototype_record", str(proto.id),
              f"Updated prototype {proto.title} (status={proto.status})")
    return proto
    return proto


# ═══════════════════════════════════════════════════════════════════════════
# Review Checklist & Signatures (with Separation of Duties)
# ═══════════════════════════════════════════════════════════════════════════

DEFAULT_CHECKLIST_CONFIG = [
    # Content
    ("Content", "CHK-CONT-01", "Unique ID and single unambiguous requirement statement"),
    ("Content", "CHK-CONT-02", "Acceptance criteria written and objectively testable"),
    ("Content", "CHK-CONT-03", "Product data rules defined (price, currency, tax, stock, discounts)"),
    ("Content", "CHK-CONT-04", "Payment flows cover failure, timeout, retry, refund and duplicate submit"),
    ("Content", "CHK-CONT-05", "Order and delivery lifecycle states defined"),
    # Consistency
    ("Consistency", "CHK-CONS-01", "No conflict with existing requirements or glossary"),
    ("Consistency", "CHK-CONS-02", "Traceable to a business need and to a planned test"),
    # Non-functional
    ("Non-functional", "CHK-NF-01", "Quantified targets (e.g. checkout p95 under 3 s at peak load)"),
    ("Non-functional", "CHK-NF-02", "Security and compliance enforced (PCI-DSS, privacy)"),
    # Completeness
    ("Completeness", "CHK-COMP-01", "Completeness criteria satisfied: Complete, Feasible, Realizable, Testable"),
    # Sign-off
    ("Sign-off", "CHK-SIGN-01", "Testability review completed by Test Manager / QA"),
    ("Sign-off", "CHK-SIGN-02", "Impact on baselined designs reviewed by Technical Architect"),
    ("Sign-off", "CHK-SIGN-03", "Scope and priority confirmed by Customer"),
]


@router.get("/{workflow_id}/checklist", response_model=List[ChecklistGroupResponse])
def get_checklist(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == workflow_id).all()

    # Seed default checklist items if empty
    if not items:
        for group, code, text in DEFAULT_CHECKLIST_CONFIG:
            new_item = RDMChecklistItem(
                rdm_workflow_id=workflow_id,
                group=group,
                item_code=code,
                item_text=text,
            )
            db.add(new_item)
        db.commit()
        items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == workflow_id).all()

    # Group response
    grouped: dict = {}
    for item in items:
        if item.group not in grouped:
            grouped[item.group] = []
        grouped[item.group].append(item)

    result = []
    for gname, gitems in grouped.items():
        signed_count = sum(1 for it in gitems if it.signed_at is not None)
        result.append(ChecklistGroupResponse(
            group=gname,
            total_items=len(gitems),
            signed_items=signed_count,
            items=gitems,
        ))
    return result


@router.post("/{workflow_id}/checklist/{item_id}/sign", response_model=ChecklistItemResponse)
def sign_checklist_item(
    workflow_id: int,
    item_id: int,
    body: ChecklistSignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Signs a checklist item with name, role, and timestamp.
    Enforces role permissions and SEPARATION OF DUTIES: The author of a requirement cannot sign review items for it.
    """
    wf = _get_workflow_or_404(db, workflow_id)
    item = db.query(RDMChecklistItem).filter(
        RDMChecklistItem.id == item_id,
        RDMChecklistItem.rdm_workflow_id == workflow_id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found.")

    norm_user_role = normalize_role(current_user.role)

    # 1. Enforce Separation of Duties:
    # The author of a requirement cannot review or sign review checklist items for it.
    user_authored_req_ids = {r.id for r in db.query(Requirement).filter(
        Requirement.project_id == wf.project_id,
        Requirement.created_by == current_user.id
    ).all()}

    target_req_id = body.requirement_id or item.requirement_id
    if target_req_id:
        if target_req_id in user_authored_req_ids:
            req = db.query(Requirement).filter(Requirement.id == target_req_id).first()
            code_label = req.requirement_code if req else f"ID {target_req_id}"
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Separation of duties violation: You authored requirement {code_label}. The author of a requirement cannot review or sign review checklist items for it."
            )
    else:
        # If user is BA/developer who authored requirements in the project, they cannot sign review items
        if norm_user_role in ("developer", "ba_team", "lead_ba") and (user_authored_req_ids or wf.lead_ba_id == current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of duties violation: The author of a requirement cannot review or sign review checklist items for it."
            )

    # 2. Enforce Role Permissions per Checklist Item
    ITEM_ROLE_PERMISSIONS = {
        "CHK-SIGN-01": ["Test Manager", "Tester", "Quality Manager", "qamanager", "tester", "Administrator", "admin"],
        "CHK-SIGN-02": ["Technical Architect", "Reviewer", "reviewer", "Administrator", "admin"],
        "CHK-SIGN-03": ["Customer", "customer", "Administrator", "admin"],
    }
    GENERAL_REVIEW_ROLES = ["Project Manager", "Quality Manager", "Technical Architect", "Reviewer", "Test Manager", "qamanager", "reviewer", "tester", "Administrator", "admin"]

    allowed_roles = ITEM_ROLE_PERMISSIONS.get(item.item_code, GENERAL_REVIEW_ROLES)
    norm_user_role = normalize_role(current_user.role)
    norm_allowed = {normalize_role(r) for r in allowed_roles}

    if norm_user_role not in norm_allowed:
        display_roles = [r for r in allowed_roles if not r.islower() and "_" not in r]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: Checklist item {item.item_code} requires role [{', '.join(display_roles)}]. Your role is '{current_user.role}'."
        )

    # 3. Optimistic concurrency check
    if body.version is not None and body.version != item.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: Checklist item was signed/modified by another transaction. Please refresh."
        )

    item.signed_by_name = (body.signed_by_name if body else None) or current_user.full_name or current_user.username
    item.signed_by_role = (body.signed_by_role if body else None) or current_user.role or "Developer"
    if body and (body.comments or body.notes):
        item.comments = body.comments or body.notes
    item.signed_by_user_id = current_user.id if current_user.id != 999 else None
    item.signed_at = utc_now()
    if target_req_id:
        item.requirement_id = target_req_id
    item.version += 1

    db.commit()
    db.refresh(item)
    log_audit(db, current_user, "SIGN_CHECKLIST", "rdm_checklist_item", str(item.id),
              f"Signed {item.item_code} as {item.signed_by_role}")
    return item


# ═══════════════════════════════════════════════════════════════════════════
# SRS Baseline (Immutable)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/srs-baselines", response_model=List[SRSBaselineResponse])
def list_srs_baselines(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/srs-baselines", response_model=SRSBaselineResponse, status_code=201)
def create_srs_baseline(
    workflow_id: int,
    body: SRSBaselineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Customer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """
    Creates an immutable SRS Baseline snapshot.
    Enforces that:
    1. Review checklist is complete
    2. No unresolved conflicts exist
    3. Assumptions & risks are documented and communicated
    """
    wf = _get_workflow_or_404(db, workflow_id)

    # 1. Unresolved conflicts
    open_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.status == "open",
    ).count()
    if open_conflicts > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot baseline SRS: {open_conflicts} unresolved conflict(s) persist. All conflicts must be resolved before sign-off."
        )

    # 2. Accepted Review rule: An artifact cannot be baselined without an Accepted review
    req_review = db.query(Review).filter(
        Review.project_id == wf.project_id,
        Review.review_type.in_(["requirement", "SRS", "srs", "milestone"]),
        Review.decision.in_(["Accepted", "accepted"]),
    ).first()
    if not req_review:
        req_review = db.query(Review).filter(
            Review.project_id == wf.project_id,
            Review.artifact_type.in_(["requirement", "SRS", "srs"]),
            Review.decision.in_(["Accepted", "accepted"]),
        ).first()
    if not req_review:
        raise HTTPException(
            status_code=400,
            detail="Cannot baseline SRS: An artifact cannot be baselined without an Accepted review. The requirement review must be completed and marked 'Accepted' first."
        )

    # 2. Review checklist completion
    total_items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == workflow_id).count()
    unsigned_items = db.query(RDMChecklistItem).filter(
        RDMChecklistItem.rdm_workflow_id == workflow_id,
        RDMChecklistItem.signed_at == None
    ).count()
    if total_items == 0 or unsigned_items > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot baseline SRS: Requirement Review Checklist is incomplete ({unsigned_items} of {total_items} items unsigned). All review checklist items must be signed before customer sign-off."
        )

    # 3. Assumptions & risks documented and communicated
    assumptions_count = db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == workflow_id).count()
    if assumptions_count == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot baseline SRS: Assumptions and risks must be documented before sign-off."
        )
    uncommunicated = db.query(AssumptionRisk).filter(
        AssumptionRisk.rdm_workflow_id == workflow_id,
        AssumptionRisk.communicated_on == None
    ).count()
    if uncommunicated > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot baseline SRS: {uncommunicated} assumption(s)/risk(s) have not been communicated to requirements providers. All assumptions and risks must be communicated prior to customer sign-off."
        )

    # 4. Source-required rule: Every requirement must have a source provider or session
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    if not reqs:
        raise HTTPException(status_code=400, detail="Cannot baseline empty requirements repository.")

    unsourced = [
        r for r in reqs
        if not getattr(r, "source_provider_id", None)
        and not getattr(r, "source_session_id", None)
        and not (getattr(r, "source_reference", None) and str(getattr(r, "source_reference", "")).strip())
    ]
    if unsourced:
        unsourced_codes = ", ".join(r.requirement_code for r in unsourced[:3])
        raise HTTPException(
            status_code=400,
            detail=f"Cannot baseline SRS: {len(unsourced)} requirement(s) lack a verified source provider or session ({unsourced_codes}). Every requirement must have a traceable source."
        )

    # 5. Customer signature
    if not body.signed_by_customer or not body.signed_by_customer.strip():
        raise HTTPException(
            status_code=400,
            detail="SRS Baseline requires formal Customer sign-off (signed_by_customer)."
        )

    # 6. Snapshot of requirements
    snapshot = [
        {
            "id": r.id,
            "qms_id": getattr(r, "qms_id", None),
            "code": r.requirement_code,
            "title": r.title,
            "statement": getattr(r, "statement", None) or r.description,
            "description": r.description,
            "req_type": getattr(r, "req_type", "functional"),
            "priority": getattr(r, "priority", "Must"),
            "source_reference": getattr(r, "source_reference", None),
            "status": getattr(r, "approval_status", "approved"),
            "acceptance_criteria": getattr(r, "acceptance_criteria", ""),
            "quantified_target": getattr(r, "quantified_target", None),
            "dependencies": getattr(r, "dependencies", None),
            "author_id": r.created_by,
        }
        for r in reqs
    ]
    snapshot_str = json.dumps(snapshot, sort_keys=True)
    content_hash = hashlib.sha256(snapshot_str.encode()).hexdigest()
    qms_id = generate_qms_id(db, "ECOM", "BSL")

    baseline = SRSBaseline(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        version_label=body.version_label,
        signed_by_customer=body.signed_by_customer,
        signed_at=body.signed_at or utc_now(),
        content_hash=content_hash,
        snapshot_json=snapshot_str,
        created_by=current_user.id if current_user.id != 999 else None,
    )
    db.add(baseline)
    db.flush()

    # Lock all requirements under this baseline
    for r in reqs:
        r.is_baselined = True
        r.baseline_id = baseline.id

    db.commit()
    db.refresh(baseline)
    log_audit(db, current_user, "CREATE", "srs_baseline", str(baseline.id),
              f"Created immutable SRS Baseline {baseline.version_label} ({baseline.qms_id}, SHA-256: {content_hash[:12]}...) signed by {body.signed_by_customer}")
    return baseline


@router.get("/{workflow_id}/baseline-coverage-warnings", response_model=CoverageWarningResponse)
def get_baseline_coverage_warnings(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage B: Checks whether any mandatory provider has never been consulted or needs are untraced."""
    wf = _get_workflow_or_404(db, workflow_id)
    providers = db.query(RequirementProvider).filter(RequirementProvider.rdm_workflow_id == workflow_id).all()
    sessions = db.query(ElicitationSession).filter(ElicitationSession.rdm_workflow_id == workflow_id).all()
    plans = db.query(ElicitationPlan).filter(ElicitationPlan.rdm_workflow_id == workflow_id).all()
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    return compute_baseline_coverage_warnings(providers, sessions, plans, reqs)


# ═══════════════════════════════════════════════════════════════════════════
# SRS Requirements & Dependency Map
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/requirements", response_model=List[SRSTemplateResponse])
def list_rdm_requirements(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage B: List all SRS requirements for the workflow project with use case and traceability details."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).order_by(Requirement.id.asc()).all()
    res = []
    for r in reqs:
        res.append(SRSTemplateResponse(
            id=r.id,
            qms_id=getattr(r, "qms_id", None),
            legacy_id=getattr(r, "legacy_id", None),
            requirement_code=r.requirement_code,
            project_id=r.project_id,
            title=r.title,
            statement=getattr(r, "statement", None) or r.description,
            description=r.description,
            req_type=getattr(r, "req_type", "functional") or "functional",
            priority=getattr(r, "priority", "Must") or "Must",
            source_provider_id=getattr(r, "source_provider_id", None),
            source_session_id=getattr(r, "source_session_id", None),
            source_reference=getattr(r, "source_reference", None),
            rationale=getattr(r, "rationale", None),
            acceptance_criteria=r.acceptance_criteria,
            use_case_actors=getattr(r, "use_case_actors", None),
            use_case_preconditions=getattr(r, "use_case_preconditions", None),
            use_case_main_flow=getattr(r, "use_case_main_flow", None),
            use_case_alternate_flows=getattr(r, "use_case_alternate_flows", None),
            use_case_postconditions=getattr(r, "use_case_postconditions", None),
            quantified_target=getattr(r, "quantified_target", None),
            dependencies=getattr(r, "dependencies", None),
            is_baselined=bool(getattr(r, "is_baselined", False)),
            baseline_id=getattr(r, "baseline_id", None),
            status=r.approval_status,
            version=r.current_version,
            created_at=r.created_at,
            updated_at=r.updated_at,
        ))
    return res


@router.post("/{workflow_id}/requirements", response_model=SRSTemplateResponse, status_code=201)
def create_rdm_requirement(
    workflow_id: int,
    body: SRSTemplateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """Stage B: Create a formal SRS requirement record enforcing source provider/session, statement, and acceptance criteria."""
    wf = _get_workflow_or_404(db, workflow_id)

    # 1. Source-required rule: must trace to provider or session
    if not body.source_provider_id and not body.source_session_id and not (body.source_reference and body.source_reference.strip()):
        raise HTTPException(
            status_code=422,
            detail="Source provider or elicitation session is required for every SRS requirement (source-required rule)."
        )

    # 2. Statement required
    if not body.statement or not body.statement.strip():
        raise HTTPException(
            status_code=422,
            detail="Single unambiguous requirement statement is required."
        )

    # 3. Testable acceptance criteria required
    if not body.acceptance_criteria or not body.acceptance_criteria.strip():
        raise HTTPException(
            status_code=422,
            detail="Objectively testable acceptance criteria is required."
        )

    qms_id = generate_qms_id(db, "ECOM", "REQ")
    count = db.query(Requirement).filter(Requirement.project_id == wf.project_id).count() + 1
    req_code = f"REQ-ECOM-{count:03d}"

    source_ref = body.source_reference
    if not source_ref and body.source_provider_id:
        p = db.query(RequirementProvider).filter(RequirementProvider.id == body.source_provider_id).first()
        if p:
            source_ref = f"{p.name} ({p.role or p.organization})"
    elif not source_ref and body.source_session_id:
        s = db.query(ElicitationSession).filter(ElicitationSession.id == body.source_session_id).first()
        if s:
            source_ref = f"{s.title} ({s.session_code})"

    req = Requirement(
        project_id=wf.project_id,
        requirement_code=req_code,
        qms_id=qms_id,
        title=body.title,
        statement=body.statement,
        description=body.description or body.statement,
        req_type=body.req_type,
        priority=body.priority,
        source_provider_id=body.source_provider_id,
        source_session_id=body.source_session_id,
        source_reference=source_ref,
        rationale=body.rationale,
        acceptance_criteria=body.acceptance_criteria,
        use_case_actors=body.use_case_actors,
        use_case_preconditions=body.use_case_preconditions,
        use_case_main_flow=body.use_case_main_flow,
        use_case_alternate_flows=body.use_case_alternate_flows,
        use_case_postconditions=body.use_case_postconditions,
        quantified_target=body.quantified_target,
        dependencies=body.dependencies,
        approval_status=body.status or "approved",
        created_by=current_user.id,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    log_audit(db, current_user, "CREATE", "requirement", str(req.id),
              f"Requirement {req.qms_id} ({req.requirement_code}): {req.title}")
    return SRSTemplateResponse(
        id=req.id,
        qms_id=req.qms_id,
        legacy_id=req.legacy_id,
        requirement_code=req.requirement_code,
        project_id=req.project_id,
        title=req.title,
        statement=req.statement,
        description=req.description,
        req_type=req.req_type,
        priority=req.priority,
        source_provider_id=req.source_provider_id,
        source_session_id=req.source_session_id,
        source_reference=req.source_reference,
        rationale=req.rationale,
        acceptance_criteria=req.acceptance_criteria,
        use_case_actors=req.use_case_actors,
        use_case_preconditions=req.use_case_preconditions,
        use_case_main_flow=req.use_case_main_flow,
        use_case_alternate_flows=req.use_case_alternate_flows,
        use_case_postconditions=req.use_case_postconditions,
        quantified_target=req.quantified_target,
        dependencies=req.dependencies,
        is_baselined=False,
        status=req.approval_status,
        version=req.current_version,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.put("/{workflow_id}/requirements/{req_id}", response_model=SRSTemplateResponse)
def update_rdm_requirement(
    workflow_id: int,
    req_id: int,
    body: SRSTemplateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """Stage B: Update an SRS requirement. Immutability rule: baselined requirements cannot be edited directly!"""
    wf = _get_workflow_or_404(db, workflow_id)
    req = db.query(Requirement).filter(
        Requirement.id == req_id,
        Requirement.project_id == wf.project_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found.")

    # Immutability Check: Baselined requirements cannot be modified directly
    if getattr(req, "is_baselined", False):
        raise HTTPException(
            status_code=400,
            detail=f"Requirement {req.requirement_code} is locked under an immutable SRS Baseline. Modifications cannot be made directly; changes must go through Stage E via a formal Change Request (CR)."
        )

    # Optimistic concurrency check
    if body.version is not None and body.version != req.current_version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: Requirement was modified by another transaction. Please refresh."
        )

    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(req, k, v)
    req.current_version += 1
    req.updated_at = utc_now()
    db.commit()
    db.refresh(req)
    log_audit(db, current_user, "UPDATE", "requirement", str(req.id), f"Updated requirement {req.requirement_code}")
    return SRSTemplateResponse(
        id=req.id,
        qms_id=req.qms_id,
        legacy_id=req.legacy_id,
        requirement_code=req.requirement_code,
        project_id=req.project_id,
        title=req.title,
        statement=req.statement or req.description,
        description=req.description,
        req_type=getattr(req, "req_type", "functional") or "functional",
        priority=getattr(req, "priority", "Must") or "Must",
        source_provider_id=req.source_provider_id,
        source_session_id=req.source_session_id,
        source_reference=req.source_reference,
        rationale=req.rationale,
        acceptance_criteria=req.acceptance_criteria,
        use_case_actors=req.use_case_actors,
        use_case_preconditions=req.use_case_preconditions,
        use_case_main_flow=req.use_case_main_flow,
        use_case_alternate_flows=req.use_case_alternate_flows,
        use_case_postconditions=req.use_case_postconditions,
        quantified_target=req.quantified_target,
        dependencies=req.dependencies,
        is_baselined=bool(req.is_baselined),
        status=req.approval_status,
        version=req.current_version,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


@router.get("/{workflow_id}/dependency-map")
def get_dependency_map(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stage B: Return graph of dependencies between requirements."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    nodes = []
    edges = []
    for r in reqs:
        nodes.append({
            "id": r.requirement_code,
            "qms_id": getattr(r, "qms_id", None),
            "title": r.title,
            "priority": getattr(r, "priority", "Must"),
            "req_type": getattr(r, "req_type", "functional"),
            "status": r.approval_status,
            "is_baselined": bool(getattr(r, "is_baselined", False)),
        })
        deps_raw = getattr(r, "dependencies", None)
        if deps_raw:
            parsed_deps = []
            if isinstance(deps_raw, list):
                parsed_deps = deps_raw
            elif isinstance(deps_raw, str):
                deps_str = deps_raw.strip()
                if deps_str.startswith("["):
                    try:
                        parsed_deps = json.loads(deps_str)
                    except Exception:
                        parsed_deps = [d.strip().strip("'\"") for d in deps_str.strip("[]").split(",") if d.strip()]
                else:
                    parsed_deps = [d.strip().strip("'\"") for d in deps_str.split(",") if d.strip()]
            for d in parsed_deps:
                edges.append({
                    "from": r.requirement_code,
                    "to": d,
                    "source": r.requirement_code,
                    "target": d
                })

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
    }


@router.get("/{workflow_id}/srs-baselines/{baseline_id}", response_model=SRSBaselineResponse)
def get_srs_baseline(
    workflow_id: int,
    baseline_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    baseline = db.query(SRSBaseline).filter(
        SRSBaseline.id == baseline_id,
        SRSBaseline.rdm_workflow_id == workflow_id,
    ).first()
    if not baseline:
        raise HTTPException(status_code=404, detail="SRS Baseline not found.")
    return baseline


# ═══════════════════════════════════════════════════════════════════════════
# Stage C: Analysis & Feasibility Flags
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/analysis-flags", response_model=List[AnalysisFlagResponse])
def list_analysis_flags(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(AnalysisFlag).filter(AnalysisFlag.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/analysis-flags", response_model=AnalysisFlagResponse, status_code=201)
def create_analysis_flag(
    workflow_id: int,
    body: AnalysisFlagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "project_manager", "Administrator", "admin"])),
):
    """
    Records PM 4-point feasibility analysis: Complete, Feasible, Realizable, Testable.
    Enforces separation of duties: Analyst cannot analyze their own authored requirement.
    All four flags are required to pass; a reason (unmet_reason) is mandatory when any flag is false.
    """
    wf = _get_workflow_or_404(db, workflow_id)
    req = db.query(Requirement).filter(Requirement.id == body.requirement_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found.")

    if req.created_by == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Separation of duties: You authored requirement {req.requirement_code}. You cannot perform feasibility analysis on your own requirement."
        )

    flags_all_true = (
        body.is_complete is True and
        body.is_feasible is True and
        body.is_realizable is True and
        body.is_testable is True
    )
    if not flags_all_true:
        if not body.unmet_reason or len(body.unmet_reason.strip()) < 3:
            raise HTTPException(
                status_code=400,
                detail="When any feasibility flag (complete, feasible, realizable, testable) is false, an explanation reason (unmet_reason) is mandatory."
            )

    flag = AnalysisFlag(
        rdm_workflow_id=workflow_id,
        analysed_by_id=current_user.id if current_user.id != 999 else None,
        analysed_by_name=current_user.full_name or current_user.username,
        analysed_at=utc_now(),
        is_passed=flags_all_true,
        **body.model_dump(),
    )
    db.add(flag)
    db.commit()
    db.refresh(flag)
    log_audit(db, current_user, "CREATE", "analysis_flag", str(flag.id),
              f"Feasibility analysis for requirement #{body.requirement_id} (Passed: {flags_all_true})")
    return flag


@router.put("/{workflow_id}/analysis-flags/{flag_id}", response_model=AnalysisFlagResponse)
def update_analysis_flag(
    workflow_id: int,
    flag_id: int,
    body: AnalysisFlagUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "project_manager", "Administrator", "admin"])),
):
    _get_workflow_or_404(db, workflow_id)
    flag = db.query(AnalysisFlag).filter(
        AnalysisFlag.id == flag_id,
        AnalysisFlag.rdm_workflow_id == workflow_id,
    ).first()
    if not flag:
        raise HTTPException(status_code=404, detail="Analysis flag not found.")

    if body.version is not None and body.version != flag.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: Analysis flag was modified by another transaction."
        )

    req = db.query(Requirement).filter(Requirement.id == flag.requirement_id).first()
    if req and req.created_by == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separation of duties: You authored this requirement and cannot modify its analysis flags."
        )

    new_complete = body.is_complete if body.is_complete is not None else flag.is_complete
    new_feasible = body.is_feasible if body.is_feasible is not None else flag.is_feasible
    new_realizable = body.is_realizable if body.is_realizable is not None else flag.is_realizable
    new_testable = body.is_testable if body.is_testable is not None else flag.is_testable
    new_reason = body.unmet_reason if body.unmet_reason is not None else flag.unmet_reason

    flags_all_true = (
        new_complete is True and
        new_feasible is True and
        new_realizable is True and
        new_testable is True
    )
    if not flags_all_true:
        if not new_reason or len(new_reason.strip()) < 3:
            raise HTTPException(
                status_code=400,
                detail="When any feasibility flag (complete, feasible, realizable, testable) is false, an explanation reason (unmet_reason) is mandatory."
            )

    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(flag, k, v)
    flag.version += 1
    flag.is_passed = flags_all_true
    flag.analysed_by_id = current_user.id if current_user.id != 999 else None
    flag.analysed_by_name = current_user.full_name or current_user.username
    flag.analysed_at = utc_now()
    db.commit()
    db.refresh(flag)
    log_audit(db, current_user, "UPDATE", "analysis_flag", str(flag.id), f"Updated feasibility analysis flag (Passed: {flags_all_true})")
    return flag


# ═══════════════════════════════════════════════════════════════════════════
# Stage C Documents (Technical Architecture, Design, Test Plan)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/stage-c-documents", response_model=List[StageCDocumentResponse])
def list_stage_c_documents(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List attached engineering documents for Stage C."""
    _get_workflow_or_404(db, workflow_id)
    return db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/stage-c-documents", response_model=StageCDocumentResponse, status_code=201)
def attach_stage_c_document(
    workflow_id: int,
    body: StageCDocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Technical Architect attaches Technical Architecture Document and Design Document references.
    Test Manager attaches Test Plan reference. Stage C cannot close until all three exist.
    """
    wf = _get_workflow_or_404(db, workflow_id)
    user_role = normalize_role(current_user.role)

    # Role enforcement: Technical Architect for arch/design; Test Manager for test plan
    if body.doc_type in ["tech_arch_doc", "design_doc"]:
        allowed = ["technical_architect", "technical architect", "architect", "admin", "administrator"]
        if user_role not in allowed and current_user.role not in ["Technical Architect", "Administrator", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Only Technical Architect can attach {body.doc_type.replace('_', ' ').title()}. Current role: {current_user.role}"
            )
    elif body.doc_type == "test_plan":
        allowed = ["test_manager", "test manager", "qa_lead", "tester", "admin", "administrator"]
        if user_role not in allowed and current_user.role not in ["Test Manager", "Tester", "QA Lead", "Administrator", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Only Test Manager can attach Test Plan. Current role: {current_user.role}"
            )
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid document type: {body.doc_type}. Must be 'tech_arch_doc', 'design_doc', or 'test_plan'."
        )

    doc_prefix = "DES" if body.doc_type in ["tech_arch_doc", "design_doc"] else "TST"
    qms_id = generate_qms_id(db, "ECOM", doc_prefix)

    doc = StageCDocument(
        qms_id=qms_id,
        rdm_workflow_id=workflow_id,
        doc_type=body.doc_type,
        title=body.title,
        version_label=body.version_label,
        owner_name=body.owner_name or current_user.full_name or current_user.username,
        owner_role=body.owner_role or current_user.role,
        link_or_ref=body.link_or_ref,
        attached_by_id=current_user.id if current_user.id != 999 else None,
        attached_by_name=current_user.full_name or current_user.username,
        attached_at=utc_now(),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    log_audit(db, current_user, "ATTACH_DOCUMENT", "stage_c_document", str(doc.id),
              f"Attached {doc.doc_type} ({doc.qms_id}) v{doc.version_label} by {doc.attached_by_name}")
    return doc


# ═══════════════════════════════════════════════════════════════════════════
# Stage C: Impact Assessment & Estimation (CDO + CEO)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/estimation", response_model=List[ImpactEstimationResponse])
def list_estimations(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(ImpactEstimation).filter(ImpactEstimation.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/estimation", response_model=ImpactEstimationResponse, status_code=201)
def create_estimation(
    workflow_id: int,
    body: ImpactEstimationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["CDO", "cdo", "Administrator", "admin"])),
):
    """
    CDO creates estimation per requirement set or CR:
    - method: analogy, expert judgment, three-point, work breakdown
    - assumptions, effort per activity (requirements, design, dev, test, review, management)
    - three-point PERT values: E = (O + 4M + P) / 6
    - contingency, schedule, cost, resources
    - impact on existing commitments: conflict flag + mandatory mitigation
    - automatically spawns estimation review in the review procedure engine
    """
    wf = _get_workflow_or_404(db, workflow_id)

    # Conflict mitigation rule
    if body.conflict_flag and (not body.mitigation or len(body.mitigation.strip()) < 5):
        raise HTTPException(
            status_code=400,
            detail="Mitigation strategy is mandatory when conflict_flag is True (impacts on existing commitments detected)."
        )

    # Three-point PERT math
    if body.optimistic_effort is not None and body.most_likely_effort is not None and body.pessimistic_effort is not None:
        expected_effort = round((body.optimistic_effort + 4.0 * body.most_likely_effort + body.pessimistic_effort) / 6.0, 2)
        contingency_days = round(expected_effort * ((body.contingency_percent or 15.0) / 100.0), 2)
        total_effort = round(expected_effort + contingency_days, 2)
    else:
        activities_sum = sum([
            body.requirements_effort or 0.0,
            body.design_effort or 0.0,
            body.development_effort or 0.0,
            body.testing_effort or 0.0,
            body.review_effort or 0.0,
            body.management_effort or 0.0,
        ])
        expected_effort = activities_sum if activities_sum > 0 else (body.effort_days or 0.0)
        contingency_days = round(expected_effort * ((body.contingency_percent or 15.0) / 100.0), 2)
        total_effort = round(expected_effort + contingency_days, 2)

    # Deterministic Monte Carlo PERT simulation (Signature Add-on 4)
    from app.core.monte_carlo import run_monte_carlo_simulation
    sim_seed = body.simulation_seed if body.simulation_seed is not None else 42
    sim_method = body.simulation_method or "beta-pert"
    sim_runs = body.simulation_runs or 10000

    sim_res = None
    if body.optimistic_effort is not None and body.most_likely_effort is not None and body.pessimistic_effort is not None:
        sim_res = run_monte_carlo_simulation(
            optimistic_effort=body.optimistic_effort,
            most_likely_effort=body.most_likely_effort,
            pessimistic_effort=body.pessimistic_effort,
            schedule_weeks=body.schedule_weeks,
            seed=sim_seed,
            method=sim_method,
            runs=sim_runs
        )

    qms_id = generate_qms_id(db, "ECOM", "EST")
    count = db.query(ImpactEstimation).filter(ImpactEstimation.rdm_workflow_id == workflow_id).count() + 1
    est_code = f"EST-ECOM-{workflow_id:02d}-{count:02d}"

    est = ImpactEstimation(
        qms_id=qms_id,
        estimation_code=est_code,
        rdm_workflow_id=workflow_id,
        requirement_set_id=body.requirement_set_id,
        change_request_id=body.change_request_id,
        method=body.method or "three-point",
        assumptions=body.assumptions,
        requirements_effort=body.requirements_effort or 0.0,
        design_effort=body.design_effort or 0.0,
        development_effort=body.development_effort or 0.0,
        testing_effort=body.testing_effort or 0.0,
        review_effort=body.review_effort or 0.0,
        management_effort=body.management_effort or 0.0,
        total_effort=total_effort,
        optimistic_effort=body.optimistic_effort,
        most_likely_effort=body.most_likely_effort,
        pessimistic_effort=body.pessimistic_effort,
        expected_effort=expected_effort,
        contingency_percent=body.contingency_percent or 15.0,
        contingency_days=contingency_days,
        schedule_weeks=body.schedule_weeks,
        schedule_impact_days=body.schedule_impact_days,
        schedule_start_date=body.schedule_start_date,
        schedule_end_date=body.schedule_end_date,
        cost_impact=body.cost_impact,
        resources_allocated=body.resources_allocated,
        conflict_flag=bool(body.conflict_flag),
        conflicts_with_projects=body.conflicts_with_projects,
        mitigation=body.mitigation,
        effort_days=body.effort_days if body.effort_days is not None else total_effort,
        simulation_seed=sim_seed,
        simulation_method=sim_method,
        simulation_runs=sim_runs,
        simulation_p50_effort=sim_res["effort"]["p50"] if sim_res else None,
        simulation_p80_effort=sim_res["effort"]["p80"] if sim_res else None,
        simulation_p90_effort=sim_res["effort"]["p90"] if sim_res else None,
        simulation_p50_schedule=sim_res["schedule"]["p50"] if sim_res else None,
        simulation_p80_schedule=sim_res["schedule"]["p80"] if sim_res else None,
        simulation_p90_schedule=sim_res["schedule"]["p90"] if sim_res else None,
        simulation_results=json.dumps(sim_res) if sim_res else None,
        status="submitted",
        ceo_decision="Pending",
        assessed_by_id=current_user.id if current_user.id != 999 else None,
        assessed_at=utc_now(),
    )
    db.add(est)
    db.flush()

    # Automatically spawn Estimation Review in Review Procedure engine
    from app.routers.reviews import DEFAULT_ESTIMATION_CHECKLIST
    rev_qms_id = generate_qms_id(db, "ECOM", "RVW")
    est_review = Review(
        qms_id=rev_qms_id,
        review_code=f"RVW-EST-{est.id:03d}",
        project_id=wf.project_id,
        review_type="estimation",
        artifact_type="estimation",
        artifact_id=est.qms_id,
        artifact_version=f"v{est.version}.0",
        title=f"Estimation Review: {est.qms_id}",
        target_ref=f"Estimation {est.qms_id} by CDO",
        author_id=current_user.id if current_user.id != 999 else None,
        author_name=current_user.full_name or current_user.username,
        status="in_progress",
        decision="In Review",
        planned_date=utc_now(),
        checklist_results=json.dumps(DEFAULT_ESTIMATION_CHECKLIST),
        created_at=utc_now(),
    )
    db.add(est_review)
    db.flush()
    est.review_id = est_review.id

    # Populate 8-point estimation review checklist items
    from app.models.review import ReviewChecklistItem
    for cat, name, desc, mand in DEFAULT_ESTIMATION_CHECKLIST:
        db.add(ReviewChecklistItem(
            review_id=est_review.id,
            category=cat,
            checklist_description=f"{name}: {desc}",
            is_mandatory=mand,
            review_result="pending"
        ))

    db.commit()
    db.refresh(est)
    log_audit(db, current_user, "CREATE", "impact_estimation", str(est.id),
              f"CDO Impact Estimation submitted: {est.total_effort} total effort days (Expected: {est.expected_effort}d, Contingency: {est.contingency_days}d)")
    return est


@router.put("/{workflow_id}/estimation/{est_id}", response_model=ImpactEstimationResponse)
def update_estimation(
    workflow_id: int,
    est_id: int,
    body: ImpactEstimationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["CDO", "Quality Manager", "quality_manager", "admin"])),
):
    _get_workflow_or_404(db, workflow_id)
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not est:
        raise HTTPException(status_code=404, detail="Impact estimation not found.")
    if est.status == "approved":
        raise HTTPException(status_code=400, detail="Cannot edit an estimation that has already been approved by CEO.")

    # Concurrency check
    if body.version is not None and body.version != est.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: Estimation modified concurrently. Please refresh."
        )

    for k, v in body.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(est, k, v)
    est.version += 1
    est.assessed_by_id = current_user.id if current_user.id != 999 else None
    est.assessed_at = utc_now()
    db.commit()
    db.refresh(est)
    log_audit(db, current_user, "UPDATE", "impact_estimation", str(est.id), "Updated impact estimation")
    return est


@router.post("/{workflow_id}/estimation/{est_id}/ceo-decision", response_model=ImpactEstimationResponse)
@router.post("/{workflow_id}/estimation/{est_id}/approve", response_model=ImpactEstimationResponse)
def ceo_decision_estimation(
    workflow_id: int,
    est_id: int,
    body: Optional[ImpactEstimationCEOReview] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["CEO", "Administrator", "admin"])),
):
    """
    CEO decision on the estimation:
    - Approved, Approved with conditions, or Rejected.
    - If Rejected, returns to CDO for rework.
    - If Approved, baselines the Revised Plan (milestones, dates, owners).
    """
    _get_workflow_or_404(db, workflow_id)
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not est:
        raise HTTPException(status_code=404, detail="Impact estimation not found.")

    decision = "Approved"
    if body:
        decision = body.ceo_decision or body.decision or "Approved"
    comments = "Approved as baselined."
    if body:
        comments = body.ceo_comments or body.comments or "Approved as baselined."
    plan_data = body.revised_plan_data if body and body.revised_plan_data else None

    if decision == "Rejected":
        est.status = "rejected"
        est.ceo_decision = "Rejected"
        est.ceo_comments = comments
        est.approved_by_id = current_user.id if current_user.id != 999 else None
        est.approved_at = utc_now()
        est.version += 1
        db.commit()
        db.refresh(est)
        log_audit(db, current_user, "REJECT_ESTIMATION", "impact_estimation", str(est.id),
                  f"CEO rejected estimation #{est.id}: {comments}. Returned to CDO for rework.")
        return est

    # Approved or Approved with conditions
    est.approved_by_id = current_user.id if current_user.id != 999 else None
    est.approved_at = utc_now()
    est.status = "approved"
    est.ceo_decision = decision
    est.ceo_comments = comments
    est.is_baselined = True
    est.version += 1

    if not plan_data:
        plan_data = json.dumps([
            {"milestone": "Requirements Freeze", "target_date": (utc_now() + datetime.timedelta(days=7)).strftime("%Y-%m-%d"), "owner": "Lead BA", "status": "committed"},
            {"milestone": "Architecture & Design Sign-off", "target_date": (utc_now() + datetime.timedelta(days=21)).strftime("%Y-%m-%d"), "owner": "Technical Architect", "status": "committed"},
            {"milestone": "Sprint Development Complete", "target_date": (utc_now() + datetime.timedelta(days=int((est.total_effort or 30) * 1.2))).strftime("%Y-%m-%d"), "owner": "Project Manager", "status": "committed"},
            {"milestone": "UAT & Release Gate Verification", "target_date": (utc_now() + datetime.timedelta(days=int((est.total_effort or 30) * 1.5))).strftime("%Y-%m-%d"), "owner": "Test Manager", "status": "committed"},
        ])
    est.revised_plan_data = plan_data
    est.revised_plan_ref = f"Revised Plan for {est.qms_id} ({decision})"

    db.commit()
    db.refresh(est)
    log_audit(db, current_user, "APPROVE", "impact_estimation", str(est.id),
              f"CEO decision '{decision}' on estimation #{est.id} -> Revised Plan baselined")
    return est


@router.post("/{workflow_id}/estimation/{est_id}/revise", response_model=ImpactEstimationResponse)
def revise_estimation(
    workflow_id: int,
    est_id: int,
    body: ImpactEstimationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["CDO", "cdo", "Administrator", "admin"])),
):
    """CDO creates revised estimation version when rework is needed or scope changes."""
    _get_workflow_or_404(db, workflow_id)
    parent = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent estimation not found.")

    parent.is_current = False

    if body.conflict_flag and (not body.mitigation or len(body.mitigation.strip()) < 5):
        raise HTTPException(status_code=400, detail="Mitigation strategy is mandatory when conflict_flag is True.")

    if body.optimistic_effort is not None and body.most_likely_effort is not None and body.pessimistic_effort is not None:
        expected_effort = round((body.optimistic_effort + 4.0 * body.most_likely_effort + body.pessimistic_effort) / 6.0, 2)
        contingency_days = round(expected_effort * ((body.contingency_percent or 15.0) / 100.0), 2)
        total_effort = round(expected_effort + contingency_days, 2)
    else:
        activities_sum = sum([
            body.requirements_effort or 0.0,
            body.design_effort or 0.0,
            body.development_effort or 0.0,
            body.testing_effort or 0.0,
            body.review_effort or 0.0,
            body.management_effort or 0.0,
        ])
        expected_effort = activities_sum if activities_sum > 0 else (body.effort_days or 0.0)
        contingency_days = round(expected_effort * ((body.contingency_percent or 15.0) / 100.0), 2)
        total_effort = round(expected_effort + contingency_days, 2)

    # Deterministic Monte Carlo PERT simulation (Signature Add-on 4)
    from app.core.monte_carlo import run_monte_carlo_simulation
    sim_seed = body.simulation_seed if body.simulation_seed is not None else (parent.simulation_seed or 42)
    sim_method = body.simulation_method or parent.simulation_method or "beta-pert"
    sim_runs = body.simulation_runs or parent.simulation_runs or 10000

    sim_res = None
    if body.optimistic_effort is not None and body.most_likely_effort is not None and body.pessimistic_effort is not None:
        sim_res = run_monte_carlo_simulation(
            optimistic_effort=body.optimistic_effort,
            most_likely_effort=body.most_likely_effort,
            pessimistic_effort=body.pessimistic_effort,
            schedule_weeks=body.schedule_weeks or parent.schedule_weeks,
            seed=sim_seed,
            method=sim_method,
            runs=sim_runs
        )

    qms_id = generate_qms_id(db, "ECOM", "EST")
    new_est = ImpactEstimation(
        qms_id=qms_id,
        estimation_code=f"{parent.estimation_code or 'EST'}-v{parent.version + 1}",
        rdm_workflow_id=workflow_id,
        requirement_set_id=body.requirement_set_id or parent.requirement_set_id,
        change_request_id=body.change_request_id or parent.change_request_id,
        method=body.method or parent.method,
        assumptions=body.assumptions or parent.assumptions,
        requirements_effort=body.requirements_effort or 0.0,
        design_effort=body.design_effort or 0.0,
        development_effort=body.development_effort or 0.0,
        testing_effort=body.testing_effort or 0.0,
        review_effort=body.review_effort or 0.0,
        management_effort=body.management_effort or 0.0,
        optimistic_effort=body.optimistic_effort,
        most_likely_effort=body.most_likely_effort,
        pessimistic_effort=body.pessimistic_effort,
        expected_effort=expected_effort,
        contingency_percent=body.contingency_percent or 15.0,
        contingency_days=contingency_days,
        total_effort=total_effort,
        effort_days=total_effort,
        schedule_weeks=body.schedule_weeks or parent.schedule_weeks,
        schedule_impact_days=body.schedule_impact_days,
        schedule_start_date=body.schedule_start_date,
        schedule_end_date=body.schedule_end_date,
        cost_impact=body.cost_impact or parent.cost_impact,
        resources_allocated=body.resources_allocated or parent.resources_allocated,
        conflict_flag=bool(body.conflict_flag),
        conflicts_with_projects=body.conflicts_with_projects,
        mitigation=body.mitigation,
        simulation_seed=sim_seed,
        simulation_method=sim_method,
        simulation_runs=sim_runs,
        simulation_p50_effort=sim_res["effort"]["p50"] if sim_res else None,
        simulation_p80_effort=sim_res["effort"]["p80"] if sim_res else None,
        simulation_p90_effort=sim_res["effort"]["p90"] if sim_res else None,
        simulation_p50_schedule=sim_res["schedule"]["p50"] if sim_res else None,
        simulation_p80_schedule=sim_res["schedule"]["p80"] if sim_res else None,
        simulation_p90_schedule=sim_res["schedule"]["p90"] if sim_res else None,
        simulation_results=json.dumps(sim_res) if sim_res else None,
        assessed_by_id=current_user.id if current_user.id != 999 else None,
        assessed_at=utc_now(),
        status="submitted",
        ceo_decision="Pending",
        version=parent.version + 1,
        parent_estimation_id=parent.id,
        is_current=True,
    )
    db.add(new_est)
    db.commit()
    db.refresh(new_est)
    log_audit(db, current_user, "REVISE_ESTIMATION", "impact_estimation", str(new_est.id),
              f"Revised estimation {new_est.qms_id} v{new_est.version} (parent: #{parent.id})")
    return new_est


@router.get("/{workflow_id}/estimation/{est_id}/comparison", response_model=EstimationComparisonResponse)
def compare_estimation_versions(
    workflow_id: int,
    est_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compares current estimation with parent version in terms of effort, schedule and cost."""
    _get_workflow_or_404(db, workflow_id)
    current = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not current:
        raise HTTPException(status_code=404, detail="Estimation not found.")

    if not current.parent_estimation_id:
        return EstimationComparisonResponse(
            current_version=current.version,
            previous_version=None,
            effort_variance_days=0.0,
            schedule_variance_weeks=0.0,
            cost_variance=0.0,
            comparison_summary="Base version — no prior version to compare."
        )

    parent = db.query(ImpactEstimation).filter(ImpactEstimation.id == current.parent_estimation_id).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent estimation record not found.")

    c_effort = current.total_effort or current.effort_days or 0.0
    p_effort = parent.total_effort or parent.effort_days or 0.0
    c_sched = current.schedule_weeks or 0.0
    p_sched = parent.schedule_weeks or 0.0
    c_cost = current.cost_impact or 0.0
    p_cost = parent.cost_impact or 0.0

    return EstimationComparisonResponse(
        current_version=current.version,
        previous_version=parent.version,
        effort_variance_days=round(c_effort - p_effort, 2),
        schedule_variance_weeks=round(c_sched - p_sched, 2),
        cost_variance=round(c_cost - p_cost, 2),
        comparison_summary=f"Comparison: Effort changed by {round(c_effort - p_effort, 2)} days, Schedule by {round(c_sched - p_sched, 2)} weeks, Cost by ${round(c_cost - p_cost, 2)}."
    )


@router.get("/{workflow_id}/estimation/{est_id}/simulation")
def get_estimation_simulation(
    workflow_id: int,
    est_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the deterministic Monte Carlo simulation result for this estimation version:
    Effort and schedule at P50, P80, P90, with histogram bins and method metadata.
    """
    _get_workflow_or_404(db, workflow_id)
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estimation not found.")

    if est.simulation_results:
        try:
            return json.loads(est.simulation_results)
        except Exception:
            pass

    # If not previously stored, run simulation on the fly
    from app.core.monte_carlo import run_monte_carlo_simulation
    o = est.optimistic_effort or (est.total_effort * 0.8 if est.total_effort else 20.0)
    m = est.most_likely_effort or (est.total_effort if est.total_effort else 25.0)
    p = est.pessimistic_effort or (est.total_effort * 1.3 if est.total_effort else 35.0)
    seed = est.simulation_seed or 42
    method = est.simulation_method or "beta-pert"
    runs = est.simulation_runs or 10000

    sim_res = run_monte_carlo_simulation(
        optimistic_effort=o,
        most_likely_effort=m,
        pessimistic_effort=p,
        schedule_weeks=est.schedule_weeks,
        seed=seed,
        method=method,
        runs=runs
    )

    est.simulation_seed = seed
    est.simulation_method = method
    est.simulation_runs = runs
    est.simulation_p50_effort = sim_res["effort"]["p50"]
    est.simulation_p80_effort = sim_res["effort"]["p80"]
    est.simulation_p90_effort = sim_res["effort"]["p90"]
    est.simulation_p50_schedule = sim_res["schedule"]["p50"]
    est.simulation_p80_schedule = sim_res["schedule"]["p80"]
    est.simulation_p90_schedule = sim_res["schedule"]["p90"]
    est.simulation_results = json.dumps(sim_res)
    db.commit()
    db.refresh(est)

    return sim_res


@router.post("/{workflow_id}/estimation/{est_id}/simulate")
def run_estimation_simulation_reproduce(
    workflow_id: int,
    est_id: int,
    seed: Optional[int] = Query(42),
    method: Optional[str] = Query("beta-pert"),
    runs: Optional[int] = Query(10000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Executes or re-runs a seeded, deterministic Monte Carlo simulation (10,000 runs)
    and updates the estimation version with the new seed, method, and P50/P80/P90 distributions.
    """
    _get_workflow_or_404(db, workflow_id)
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estimation not found.")

    from app.core.monte_carlo import run_monte_carlo_simulation
    o = est.optimistic_effort or (est.total_effort * 0.8 if est.total_effort else 20.0)
    m = est.most_likely_effort or (est.total_effort if est.total_effort else 25.0)
    p = est.pessimistic_effort or (est.total_effort * 1.3 if est.total_effort else 35.0)

    sim_res = run_monte_carlo_simulation(
        optimistic_effort=o,
        most_likely_effort=m,
        pessimistic_effort=p,
        schedule_weeks=est.schedule_weeks,
        seed=seed or 42,
        method=method or "beta-pert",
        runs=runs or 10000
    )

    est.simulation_seed = seed or 42
    est.simulation_method = method or "beta-pert"
    est.simulation_runs = runs or 10000
    est.simulation_p50_effort = sim_res["effort"]["p50"]
    est.simulation_p80_effort = sim_res["effort"]["p80"]
    est.simulation_p90_effort = sim_res["effort"]["p90"]
    est.simulation_p50_schedule = sim_res["schedule"]["p50"]
    est.simulation_p80_schedule = sim_res["schedule"]["p80"]
    est.simulation_p90_schedule = sim_res["schedule"]["p90"]
    est.simulation_results = json.dumps(sim_res)
    db.commit()
    db.refresh(est)

    return sim_res


@router.post("/{workflow_id}/estimation/{est_id}/variance", response_model=ImpactEstimationResponse)
def update_estimation_variance(
    workflow_id: int,
    est_id: int,
    body: ImpactEstimationVarianceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Delivery Head", "Administrator", "admin", "quality_manager"])),
):
    """Project Manager records actual effort, schedule, and cost to calculate estimation variance."""
    _get_workflow_or_404(db, workflow_id)
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.id == est_id,
        ImpactEstimation.rdm_workflow_id == workflow_id,
    ).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estimation not found.")

    base_effort = est.total_effort or est.expected_effort or est.effort_days or 1.0
    var_pct = round(((body.actual_effort - base_effort) / base_effort) * 100.0, 2)

    est.actual_effort = body.actual_effort
    est.actual_cost = body.actual_cost
    est.actual_schedule_weeks = body.actual_schedule_weeks
    est.variance_percent = var_pct
    est.variance_explanation = body.variance_explanation
    est.variance_updated_at = utc_now()
    est.version += 1

    db.commit()
    db.refresh(est)
    log_audit(db, current_user, "RECORD_VARIANCE", "impact_estimation", str(est.id),
              f"Recorded actual effort {body.actual_effort}d (Variance: {var_pct}% vs estimated {base_effort}d)")
    return est


# ═══════════════════════════════════════════════════════════════════════════
# Stage E: Change Requests & CCB
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/change-requests", response_model=List[ChangeRequestResponse])
def list_change_requests(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(ChangeRequest).filter(ChangeRequest.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/change-requests", response_model=ChangeRequestResponse, status_code=201)
def create_change_request(
    workflow_id: int,
    body: ChangeRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "BA Team", "Developer", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    cr_code = _generate_cr_code(db, workflow_id)
    qms_id = generate_qms_id(db, "ECOM", "CR")
    cr = ChangeRequest(
        cr_code=cr_code,
        qms_id=qms_id,
        legacy_id=cr_code,
        rdm_workflow_id=workflow_id,
        requested_by_id=current_user.id if current_user.id != 999 else None,
        status="submitted",
        **body.model_dump(),
    )
    db.add(cr)
    db.commit()
    db.refresh(cr)
    log_audit(db, current_user, "CREATE", "change_request", str(cr.id),
              f"Raised CR {cr_code} ({qms_id}): {body.title}")
    return cr


@router.get("/{workflow_id}/change-requests/{cr_id}", response_model=ChangeRequestResponse)
def get_change_request(
    workflow_id: int,
    cr_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    cr = db.query(ChangeRequest).filter(
        ChangeRequest.id == cr_id,
        ChangeRequest.rdm_workflow_id == workflow_id,
    ).first()
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found.")
    return cr


@router.put("/{workflow_id}/change-requests/{cr_id}/transition", response_model=ChangeRequestResponse)
def transition_change_request(
    workflow_id: int,
    cr_id: int,
    body: CRTransitionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Advance CR status through its lifecycle."""
    _get_workflow_or_404(db, workflow_id)
    cr = db.query(ChangeRequest).filter(
        ChangeRequest.id == cr_id,
        ChangeRequest.rdm_workflow_id == workflow_id,
    ).first()
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found.")

    if cr.status == "ccb_review" and body.new_status in ("approved", "rejected", "deferred"):
        raise HTTPException(
            status_code=400,
            detail="CCB decisions require recorded quorum voting. Please use POST /ccb-decision."
        )

    if body.version is not None and body.version != cr.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: CR was updated by another transaction. Please refresh."
        )

    user_role = normalize_role(current_user.role)
    ok, reason = can_transition_cr(cr, body.new_status, user_role)
    if not ok:
        raise HTTPException(status_code=400, detail=reason)

    if body.version is not None and body.version != cr.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: CR updated by another user. Please refresh."
        )

    old_status = cr.status
    cr.status = body.new_status
    cr.version += 1

    if body.new_status == "approved":
        set_suspect_flags_from_impacts(cr)

    db.commit()
    db.refresh(cr)
    log_audit(db, current_user, "TRANSITION", "change_request", str(cr.id),
              f"CR {cr.cr_code}: {old_status} → {body.new_status}")
    return cr


@router.post("/{workflow_id}/change-requests/{cr_id}/ccb-decision", response_model=ChangeRequestResponse)
def ccb_decision(
    workflow_id: int,
    cr_id: int,
    body: CCBDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["CCB Member", "Project Manager", "Quality Manager", "Technical Architect", "Reviewer", "Test Manager", "Tester", "Administrator"])),
):
    """
    Records CCB decision with 3-member quorum (PM + Technical Architect + Test Manager / QA).
    On approval: propagates 'Suspect, needs update' flags and creates update tasks!
    """
    wf = _get_workflow_or_404(db, workflow_id)
    cr = db.query(ChangeRequest).filter(
        ChangeRequest.id == cr_id,
        ChangeRequest.rdm_workflow_id == workflow_id,
    ).first()
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found.")
    if cr.status != "ccb_review":
        raise HTTPException(
            status_code=400,
            detail=f"CR must be in 'ccb_review' status to record CCB decision. Current status: '{cr.status}'."
        )

    if body.version is not None and body.version != cr.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: CR was updated by another transaction. Please refresh."
        )

    user_role = normalize_role(current_user.role)
    ok, reason = can_transition_cr(
        cr=cr,
        new_status=body.decision,
        user_role=user_role,
        ccb_member_ids=body.ccb_member_ids,
        ccb_member_roles=body.ccb_member_roles,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=reason)

    old_status = cr.status
    cr.status = body.decision
    cr.ccb_decision = body.decision
    cr.ccb_rationale = body.rationale
    cr.ccb_decided_by_ids = json.dumps(body.ccb_member_ids)
    cr.ccb_decided_at = utc_now()
    cr.version += 1

    # On approval: propagate suspect flags & generate update tasks
    if body.decision == "approved":
        set_suspect_flags_from_impacts(cr)

        # Automatically create suspect update tasks in DevTasks
        affected = [
            ("SRS", "SRS", cr.impact_srs, f"Update SRS to reflect {cr.cr_code}"),
            ("Design", "DSG", cr.impact_design, f"Update Architecture & Design docs for {cr.cr_code}"),
            ("Code", "COD", cr.impact_code, f"Implement code changes for {cr.cr_code}"),
            ("Test Plan", "TPL", cr.impact_test_plan, f"Update Test Plan for {cr.cr_code}"),
            ("Test Cases", "TCS", cr.impact_test_cases, f"Update / author test cases for {cr.cr_code}"),
        ]
        for name, short_code, impacted, desc in affected:
            if impacted:
                t = DevTask(
                    project_id=wf.project_id,
                    task_code=f"TASK-CR-{cr.id:03d}-{short_code}",
                    title=f"[{cr.cr_code}] {desc}",
                    description=f"Suspect artifact update task automatically generated upon CCB approval of Change Request {cr.cr_code}.",
                    status="todo",
                    priority=cr.priority,
                )
                db.add(t)

    db.commit()
    db.refresh(cr)
    log_audit(db, current_user, "CCB_DECISION", "change_request", str(cr.id),
              f"CCB Decision on {cr.cr_code}: {body.decision}. Rationale: {body.rationale[:80]}")
    return cr


@router.post("/{workflow_id}/change-requests/{cr_id}/customer-approve", response_model=ChangeRequestResponse)
def customer_approve_cr(
    workflow_id: int,
    cr_id: int,
    body: CustomerApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Customer", "Project Manager", "Quality Manager", "Administrator"])),
):
    """Records Customer approval for an approved CR (mandatory before implementation)."""
    _get_workflow_or_404(db, workflow_id)
    cr = db.query(ChangeRequest).filter(
        ChangeRequest.id == cr_id,
        ChangeRequest.rdm_workflow_id == workflow_id,
    ).first()
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found.")
    if body.version is not None and body.version != cr.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: CR was updated by another transaction. Please refresh."
        )
    if cr.status != "approved":
        raise HTTPException(
            status_code=400,
            detail=f"Customer approval can only be recorded when CR is in 'approved' status. Current: '{cr.status}'."
        )

    cr.customer_approved_by = body.customer_name
    cr.customer_approved_at = utc_now()
    cr.version += 1
    db.commit()
    db.refresh(cr)
    log_audit(db, current_user, "CUSTOMER_APPROVE", "change_request", str(cr.id),
              f"Customer {body.customer_name} approved CR {cr.cr_code}")
    return cr


@router.put("/{workflow_id}/change-requests/{cr_id}/clear-suspect", response_model=ChangeRequestResponse)
def clear_suspect_artifact(
    workflow_id: int,
    cr_id: int,
    body: ClearSuspectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Clears a suspect artifact flag when updated."""
    _get_workflow_or_404(db, workflow_id)
    cr = db.query(ChangeRequest).filter(
        ChangeRequest.id == cr_id,
        ChangeRequest.rdm_workflow_id == workflow_id,
    ).first()
    if not cr:
        raise HTTPException(status_code=404, detail="Change request not found.")
    if body.version is not None and body.version != cr.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Optimistic concurrency failure: CR was updated by another transaction. Please refresh."
        )

    artifact_map = {
        "srs": ("suspect_srs", "srs_updated_at"),
        "design": ("suspect_design", "design_updated_at"),
        "code": ("suspect_code", "code_updated_at"),
        "test_plan": ("suspect_test_plan", "test_plan_updated_at"),
        "test_cases": ("suspect_test_cases", "test_cases_updated_at"),
    }
    if body.artifact not in artifact_map:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown artifact '{body.artifact}'. Valid artifacts: {list(artifact_map.keys())}"
        )

    flag_field, ts_field = artifact_map[body.artifact]
    if not getattr(cr, flag_field):
        raise HTTPException(
            status_code=400,
            detail=f"Artifact '{body.artifact}' was not impacted/marked suspect for CR {cr.cr_code}."
        )

    setattr(cr, flag_field, False)
    setattr(cr, ts_field, utc_now())
    cr.version += 1
    db.commit()
    db.refresh(cr)
    log_audit(db, current_user, "CLEAR_SUSPECT", "change_request", str(cr.id),
              f"Cleared suspect status for {body.artifact} on {cr.cr_code}. Revision note: {body.revision_note}")
    return cr


# ═══════════════════════════════════════════════════════════════════════════
# Milestone Reviews
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/milestone-reviews", response_model=List[MilestoneReviewResponse])
@router.get("/workflows/{workflow_id}/milestone-reviews", response_model=List[MilestoneReviewResponse])
def list_milestone_reviews(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    return db.query(MilestoneReview).filter(MilestoneReview.rdm_workflow_id == workflow_id).all()


@router.post("/{workflow_id}/milestone-reviews", response_model=MilestoneReviewResponse, status_code=201)
@router.post("/workflows/{workflow_id}/milestone-reviews", response_model=MilestoneReviewResponse, status_code=201)
def create_milestone_review(
    workflow_id: int,
    body: MilestoneReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    data = body.model_dump()

    # Pre-fill from real live RTM data if not provided
    if data.get("rtm_completeness_pct") is None or data.get("gaps_found") is None:
        try:
            rtm_matrix = get_rtm_matrix(workflow_id, db, current_user)
            if data.get("rtm_completeness_pct") is None:
                data["rtm_completeness_pct"] = rtm_matrix.gaps.traceability_completeness_percentage
            if data.get("gaps_found") is None:
                data["gaps_found"] = json.dumps(rtm_matrix.gaps.model_dump())
            if not data.get("gaps_with_owners"):
                data["gaps_with_owners"] = json.dumps({
                    "requirements_with_no_design": {"count": rtm_matrix.gaps.requirements_with_no_design, "owner": "Technical Architect", "action": "Complete Technical Architecture Document review"},
                    "requirements_with_no_code": {"count": rtm_matrix.gaps.requirements_with_no_code, "owner": "Lead Developer", "action": "Implement missing tasks and PRs"},
                    "requirements_with_no_test": {"count": rtm_matrix.gaps.requirements_with_no_test, "owner": "Test Manager", "action": "Author verification test cases"},
                    "requirements_with_failing_test": {"count": rtm_matrix.gaps.requirements_with_failing_test, "owner": "QA Lead", "action": "Triage failures and log defect fixes"},
                    "orphan_tests_count": {"count": rtm_matrix.gaps.orphan_tests_count, "owner": "Test Manager", "action": "Link orphaned test cases to requirements"}
                })
        except Exception:
            pass

    qms_id = generate_qms_id(db, "ECOM", "REV")
    is_pm = (current_user.role or "").lower() in ["project manager", "project_manager", "admin", "administrator"]
    pm_sig = data.get("pm_signature") or (getattr(current_user, "full_name", None) or current_user.username if is_pm else None)

    mr = MilestoneReview(
        rdm_workflow_id=workflow_id,
        qms_id=qms_id,
        entry_criteria_checked=data.get("entry_criteria_checked", True),
        pm_signature=pm_sig,
        gaps_with_owners=data.get("gaps_with_owners"),
        milestone_name=data["milestone_name"],
        rtm_completeness_pct=data.get("rtm_completeness_pct"),
        gaps_found=data.get("gaps_found"),
    )
    db.add(mr)
    db.commit()
    db.refresh(mr)
    log_audit(db, current_user, "CREATE", "milestone_review", str(mr.id),
              f"Milestone review: {body.milestone_name}")
    return mr


@router.put("/{workflow_id}/milestone-reviews/{mr_id}/complete", response_model=MilestoneReviewResponse)
@router.put("/workflows/{workflow_id}/milestone-reviews/{mr_id}/complete", response_model=MilestoneReviewResponse)
def complete_milestone_review(
    workflow_id: int,
    mr_id: int,
    body: Optional[MilestoneReviewComplete] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    _get_workflow_or_404(db, workflow_id)
    mr = db.query(MilestoneReview).filter(
        MilestoneReview.id == mr_id,
        MilestoneReview.rdm_workflow_id == workflow_id,
    ).first()
    if not mr:
        raise HTTPException(status_code=404, detail="Milestone review not found.")
    mr.status = (body.status if body and body.status else None) or "completed"
    mr.reviewed_by_id = current_user.id if current_user.id != 999 else None
    mr.reviewed_at = utc_now()
    if body and body.pm_signature:
        mr.pm_signature = body.pm_signature
    elif not mr.pm_signature:
        mr.pm_signature = getattr(current_user, "full_name", None) or current_user.username
    db.commit()
    db.refresh(mr)
    log_audit(db, current_user, "COMPLETE", "milestone_review", str(mr.id),
              f"Milestone review completed: {mr.milestone_name}")
    return mr


# ═══════════════════════════════════════════════════════════════════════════
# Bidirectional Traceability Matrix (RTM)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/rtm", response_model=RTMResponse)
def get_rtm_matrix(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Computes bi-directional Requirement Traceability Matrix:
    Business Objective ↔ Requirement ↔ Design Review ↔ Code Task (PR) ↔ Test Case ↔ Defect.
    Also computes gaps and quality metrics.
    """
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    all_tests = db.query(TestCase).filter(TestCase.project_id == wf.project_id).all()

    items = []
    req_ids = {r.id for r in reqs}
    assigned_test_ids = set()

    reqs_with_no_design = 0
    reqs_with_no_code = 0
    reqs_with_no_test = 0
    reqs_with_failing_test = 0

    for r in reqs:
        # 1. Business Objective
        obj = db.query(QualityObjective).filter(QualityObjective.id == r.quality_objective_id).first() if getattr(r, "quality_objective_id", None) else None

        # 2. Design elements
        design_reviews = db.query(Review).filter(
            Review.requirement_id == r.id,
            Review.review_type.in_(["design", "architecture"])
        ).all()

        # 3. Code modules / PRs
        dev_tasks = db.query(DevTask).filter(DevTask.requirement_id == r.id).all()

        # 4. Test cases
        test_cases = db.query(TestCase).filter(TestCase.requirement_id == r.id).all()
        for tc in test_cases:
            assigned_test_ids.add(tc.id)

        # 5. Defects
        defects = db.query(Defect).filter(Defect.requirement_id == r.id).all()

        has_design = len(design_reviews) > 0
        has_code = len(dev_tasks) > 0
        has_test = len(test_cases) > 0
        has_passing = any(getattr(tc, "status", "") == "pass" for tc in test_cases)
        has_failing = any(getattr(tc, "status", "") == "fail" for tc in test_cases)

        if not has_design:
            reqs_with_no_design += 1
        if not has_code:
            reqs_with_no_code += 1
        if not has_test:
            reqs_with_no_test += 1
        if has_failing:
            reqs_with_failing_test += 1

        items.append(RTMChainItem(
            req_id=r.id,
            req_code=r.requirement_code,
            title=r.title,
            priority=getattr(r, "priority", "must"),
            approval_status=getattr(r, "approval_status", "approved"),
            objective_id=obj.id if obj else None,
            objective_title=obj.title if obj else None,
            objective_factor=obj.quality_factor if obj else None,
            design_reviews=[{"id": d.id, "title": d.title, "status": d.status} for d in design_reviews],
            dev_tasks=[{"id": t.id, "code": t.task_code, "status": t.status, "branch": t.branch, "pr_url": t.pr_url} for t in dev_tasks],
            test_cases=[{"id": tc.id, "code": tc.tc_code, "title": tc.title, "status": tc.status} for tc in test_cases],
            defects=[{"id": df.id, "code": df.defect_code, "title": df.title, "severity": df.severity, "status": df.status, "sub_type": df.sub_type} for df in defects],
            has_design=has_design,
            has_code=has_code,
            has_test=has_test,
            has_passing_test=has_passing,
            is_orphan_test=False,
        ))

    # Orphan tests (tests with no requirement)
    orphan_tests = [tc for tc in all_tests if tc.requirement_id is None or tc.requirement_id not in req_ids]
    orphan_count = len(orphan_tests)

    # Coverage metrics
    total_reqs = len(reqs)
    baselines = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == workflow_id).all()
    baselined_pct = 100.0 if baselines else 0.0

    reqs_with_test = total_reqs - reqs_with_no_test
    test_cov_pct = (reqs_with_test / total_reqs * 100.0) if total_reqs > 0 else 0.0

    complete_chains = sum(1 for item in items if item.has_design and item.has_code and item.has_test and item.has_passing_test)
    trace_comp_pct = (complete_chains / total_reqs * 100.0) if total_reqs > 0 else 0.0

    gaps = RTMGapSummary(
        requirements_with_no_design=reqs_with_no_design,
        requirements_with_no_code=reqs_with_no_code,
        requirements_with_no_test=reqs_with_no_test,
        requirements_with_failing_test=reqs_with_failing_test,
        orphan_tests_count=orphan_count,
        baselined_percentage=round(baselined_pct, 1),
        test_coverage_percentage=round(test_cov_pct, 1),
        traceability_completeness_percentage=round(trace_comp_pct, 1),
    )

    return RTMResponse(items=items, gaps=gaps)


# ═══════════════════════════════════════════════════════════════════════════
# Defect Category REQ Statistics
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/req-defects", response_model=List[ReqDefectStatistic])
def get_requirement_defect_statistics(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns requirements causing the most defects, with REQ category breakdown."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()

    stats = []
    for r in reqs:
        defects = db.query(Defect).filter(Defect.requirement_id == r.id).all()
        if defects:
            req_cat_count = sum(
                1 for d in defects
                if getattr(d, "category", "").lower() in ("requirement_defect", "req")
            )
            crit_count = sum(
                1 for d in defects
                if getattr(d, "severity", "").lower() in ("critical", "high")
            )
            stats.append(ReqDefectStatistic(
                requirement_id=r.id,
                requirement_code=r.requirement_code,
                title=r.title,
                total_defects=len(defects),
                req_defects_count=req_cat_count,
                critical_defects_count=crit_count,
            ))

    stats.sort(key=lambda s: (s.req_defects_count, s.total_defects), reverse=True)
    return stats


# ═══════════════════════════════════════════════════════════════════════════
# Deliverables Summary
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/deliverables", response_model=DeliverablesResponse)
def get_deliverables(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wf = _get_workflow_or_404(db, workflow_id)

    baselines = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == workflow_id).all()
    latest_baseline = baselines[-1] if baselines else None

    open_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.status == "open",
    ).count()
    resolved_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.status == "resolved",
    ).count()

    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    total_reqs = len(reqs)

    flags = db.query(AnalysisFlag).filter(AnalysisFlag.rdm_workflow_id == workflow_id).all()
    fully_analysed = sum(
        1 for f in flags
        if all([f.is_complete, f.is_feasible, f.is_realizable, f.is_testable])
    )

    req_ids = [r.id for r in reqs]
    covered_req_ids = set()
    if req_ids:
        test_cases = db.query(TestCase).filter(TestCase.requirement_id.in_(req_ids)).all()
        covered_req_ids = {tc.requirement_id for tc in test_cases}
    rtm_pct = (len(covered_req_ids) / total_reqs * 100.0) if total_reqs > 0 else 0.0

    open_crs = db.query(ChangeRequest).filter(
        ChangeRequest.rdm_workflow_id == workflow_id,
        ChangeRequest.status.in_(["submitted", "impact_analysed", "ccb_review"]),
    ).count()
    approved_pending = db.query(ChangeRequest).filter(
        ChangeRequest.rdm_workflow_id == workflow_id,
        ChangeRequest.status == "approved",
    ).count()

    # Deliverables status determination
    srs_status = "Done" if latest_baseline else ("In progress" if reqs else "Not started")
    est = db.query(ImpactEstimation).filter(
        ImpactEstimation.rdm_workflow_id == workflow_id,
        ImpactEstimation.status == "approved"
    ).first()
    revised_plan_status = "Done" if est else ("In progress" if db.query(ImpactEstimation).filter(ImpactEstimation.rdm_workflow_id == workflow_id).count() > 0 else "Not started")
    rtm_status = "Done" if rtm_pct >= 90.0 else "In progress"
    stage_c_docs = db.query(StageCDocument).filter(StageCDocument.rdm_workflow_id == workflow_id).all()
    has_test_plan = any(d.doc_type == "test_plan" for d in stage_c_docs) or any(f.test_plan_ref for f in flags)
    test_plan_status = "Done" if has_test_plan else "In progress"

    return DeliverablesResponse(
        srs_baseline_count=len(baselines),
        srs_latest_version=latest_baseline.version_label if latest_baseline else None,
        srs_signed_by=latest_baseline.signed_by_customer if latest_baseline else None,
        srs_status=srs_status,
        revised_plan_status=revised_plan_status,
        revised_plan_effort_days=est.effort_days if est else None,
        rtm_status=rtm_status,
        rtm_coverage_pct=round(rtm_pct, 1),
        test_plan_status=test_plan_status,
        open_conflicts=open_conflicts,
        resolved_conflicts=resolved_conflicts,
        total_requirements=total_reqs,
        requirements_fully_analysed=fully_analysed,
        open_change_requests=open_crs,
        approved_crs_pending_implementation=approved_pending,
        ledger_head_hash=get_ledger_head_hash(db),
    )


# ═══════════════════════════════════════════════════════════════════════════
# CSV & HTML Exports
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/export/srs")
def export_srs_csv(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export latest SRS baseline requirements as CSV."""
    wf = _get_workflow_or_404(db, workflow_id)
    baseline = (
        db.query(SRSBaseline)
        .filter(SRSBaseline.rdm_workflow_id == workflow_id)
        .order_by(SRSBaseline.id.desc())
        .first()
    )
    if not baseline:
        raise HTTPException(status_code=404, detail="No SRS baseline found for this workflow.")

    snapshot = json.loads(baseline.snapshot_json)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", "code", "title", "description", "status", "priority", "acceptance_criteria", "author_id"])
    writer.writeheader()
    for row in snapshot:
        clean_row = {k: row.get(k, "") for k in writer.fieldnames}
        writer.writerow(clean_row)
    output.seek(0)
    log_audit(db, current_user, "REPORT_EXPORT", "SRSBaseline", str(baseline.id), f"Exported SRS CSV baseline {baseline.version_label}")
    head_hash = get_ledger_head_hash(db)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=srs_{baseline.version_label}.csv",
            "X-Ledger-Head-Hash": head_hash,
        },
    )


@router.get("/{workflow_id}/export/srs/html", response_class=HTMLResponse)
def export_srs_html(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Print-friendly HTML view of the baselined SRS."""
    wf = _get_workflow_or_404(db, workflow_id)
    baseline = (
        db.query(SRSBaseline)
        .filter(SRSBaseline.rdm_workflow_id == workflow_id)
        .order_by(SRSBaseline.id.desc())
        .first()
    )
    assumptions_risks = db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == workflow_id).all()

    reqs_data = []
    if baseline:
        reqs_data = json.loads(baseline.snapshot_json)
    else:
        reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
        reqs_data = [{"code": r.requirement_code, "title": r.title, "description": r.description, "priority": r.priority, "status": r.approval_status} for r in reqs]

    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>ShopAssure QMS — Software Requirements Specification</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.5; color: #1e293b; max-width: 900px; margin: 40px auto; padding: 0 20px; }}
    h1 {{ font-size: 24px; border-bottom: 2px solid #2563eb; padding-bottom: 8px; margin-bottom: 4px; }}
    .meta {{ font-size: 13px; color: #64748b; margin-bottom: 24px; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; text-transform: uppercase; background: #e2e8f0; }}
    table {{ width: 100%; border-collapse: collapse; margin: 20px 0; font-size: 13px; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px 12px; text-align: left; vertical-align: top; }}
    th {{ background: #f8fafc; font-weight: 600; }}
    .stamp {{ border: 2px solid #15803d; color: #15803d; padding: 8px 16px; border-radius: 6px; font-weight: bold; display: inline-block; margin-top: 12px; }}
    @media print {{ body {{ margin: 0; }} }}
  </style>
</head>
<body>
  <h1>ShopAssure QMS — Software Requirements Specification (SRS)</h1>
  <div class="meta">
    Project ID: {wf.project_id} | Version: {baseline.version_label if baseline else "Working Draft"} | 
    Hash: <code>{baseline.content_hash[:16] if baseline else "N/A"}</code> | Exported on {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
  </div>

  {f'<div class="stamp">✓ BASELINED & SIGNED OFF BY {baseline.signed_by_customer.upper()} ON {baseline.signed_at.strftime("%Y-%m-%d")}</div>' if baseline else '<div class="stamp" style="border-color:#b45309;color:#b45309;">WORKING DRAFT — PENDING BASELINE</div>'}

  <h2>1. Functional & Non-Functional Specifications</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 15%;">Req Code</th>
        <th style="width: 25%;">Title</th>
        <th style="width: 45%;">Statement / Description</th>
        <th style="width: 15%;">Priority</th>
      </tr>
    </thead>
    <tbody>
      {''.join(f'<tr><td><strong>{r.get("code","")}</strong></td><td>{r.get("title","")}</td><td>{r.get("description","")}</td><td><span class="badge">{r.get("priority","")}</span></td></tr>' for r in reqs_data)}
    </tbody>
  </table>

  <h2>2. Stated Assumptions & Risks</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 15%;">Type</th>
        <th style="width: 40%;">Description</th>
        <th style="width: 25%;">Mitigation / Impact</th>
        <th style="width: 20%;">Acknowledged By</th>
      </tr>
    </thead>
    <tbody>
      {''.join(f'<tr><td><span class="badge">{ar.record_type}</span></td><td>{ar.description}</td><td>{ar.mitigation or ar.impact or "—"}</td><td>{ar.acknowledged_by or "Pending"}</td></tr>' for ar in assumptions_risks)}
    </tbody>
  </table>

  <script>window.onload = function() {{ if (window.location.search.includes('print=true')) window.print(); }};</script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


@router.get("/{workflow_id}/export/rtm")
@router.get("/{workflow_id}/export/rtm/csv")
def export_rtm_csv(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export Requirements Traceability Matrix as CSV."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()

    rows = []
    for r in reqs:
        tcs = db.query(TestCase).filter(TestCase.requirement_id == r.id).all()
        flag = db.query(AnalysisFlag).filter(
            AnalysisFlag.requirement_id == r.id,
            AnalysisFlag.rdm_workflow_id == workflow_id,
        ).first()
        tasks = db.query(DevTask).filter(DevTask.requirement_id == r.id).all()
        reviews = db.query(Review).filter(Review.requirement_id == r.id).all()
        defects = db.query(Defect).filter(Defect.requirement_id == r.id).all()

        rows.append({
            "req_code": r.requirement_code,
            "title": r.title,
            "status": getattr(r, "approval_status", "approved"),
            "priority": getattr(r, "priority", "must"),
            "design_reviews": "|".join(rev.title for rev in reviews) if reviews else "",
            "dev_tasks": "|".join(t.task_code for t in tasks) if tasks else "",
            "test_cases": "|".join(tc.tc_code for tc in tcs) if tcs else "",
            "test_coverage": "COVERED" if tcs else "GAP",
            "defects": "|".join(d.defect_code for d in defects) if defects else "",
            "is_complete": flag.is_complete if flag else "",
            "is_feasible": flag.is_feasible if flag else "",
            "is_realizable": flag.is_realizable if flag else "",
            "is_testable": flag.is_testable if flag else "",
        })

    output = io.StringIO()
    fieldnames = [
        "req_code", "title", "status", "priority", "design_reviews",
        "dev_tasks", "test_cases", "test_coverage", "defects",
        "is_complete", "is_feasible", "is_realizable", "is_testable"
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rtm.csv"},
    )


@router.get("/{workflow_id}/export/xlsx")
def export_master_excel(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and downloads the comprehensive multi-sheet Master Excel workbook."""
    from app.services.rdm_excel_export import generate_rdm_master_excel
    buf = generate_rdm_master_excel(db, workflow_id)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=ShopAssure_QMS_Requirements_Management_Master_WF{workflow_id}.xlsx"},
    )


@router.get("/{workflow_id}/export/rtm/xlsx")
def export_rtm_excel_file(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and downloads the dedicated RTM Excel workbook."""
    from app.services.rdm_excel_export import generate_rtm_excel
    buf = generate_rtm_excel(db, workflow_id)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Requirements_Traceability_Matrix_RTM_WF{workflow_id}.xlsx"},
    )


@router.get("/{workflow_id}/export/srs/xlsx")
def export_srs_excel_file(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and downloads the dedicated SRS Specifications Excel workbook."""
    from app.services.rdm_excel_export import generate_srs_excel
    buf = generate_srs_excel(db, workflow_id)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Software_Requirements_Specification_SRS_WF{workflow_id}.xlsx"},
    )


@router.get("/{workflow_id}/export/cr/xlsx")
def export_cr_excel_file(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and downloads the Change Requests & CCB Log Excel workbook."""
    from app.services.rdm_excel_export import generate_cr_excel
    buf = generate_cr_excel(db, workflow_id)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Change_Requests_and_CCB_Log_WF{workflow_id}.xlsx"},
    )


@router.get("/{workflow_id}/export/dossier/pdf")
def export_dossier_pdf_file(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and downloads the comprehensive executive PDF dossier."""
    from app.services.rdm_excel_export import generate_rdm_pdf
    buf = generate_rdm_pdf(db, workflow_id)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=ShopAssure_QMS_Requirements_Management_Dossier_WF{workflow_id}.pdf"},
    )


@router.get("/{workflow_id}/export/dossier/html", response_class=HTMLResponse)
def export_dossier_html_file(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates and displays the standalone printable HTML Executive Dossier."""
    wf = _get_workflow_or_404(db, workflow_id)
    from pathlib import Path
    candidate_paths = [
        Path("exports") / "ShopAssure_QMS_Requirements_Management_Dossier.html",
        Path("../exports") / "ShopAssure_QMS_Requirements_Management_Dossier.html",
        Path(__file__).resolve().parent.parent.parent.parent / "exports" / "ShopAssure_QMS_Requirements_Management_Dossier.html",
    ]
    for p in candidate_paths:
        if p.exists():
            return HTMLResponse(content=p.read_text(encoding="utf-8"))
    
    project = db.query(Project).filter(Project.id == wf.project_id).first()
    proj_name = project.name if project else f"Project #{wf.project_id}"
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    baseline = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == wf.id).first()
    rtm_res = get_rtm_matrix(wf.id, db)
    gaps = rtm_res.gaps
    
    html_content = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>ShopAssure QMS Dossier</title><style>body{{font-family:sans-serif;padding:30px;}}</style></head><body><h1>ShopAssure QMS Requirements Dossier</h1><p>Project: {proj_name}</p><p>Total Requirements: {len(reqs)} | Test Coverage: {gaps.test_coverage_percentage}%</p></body></html>"""
    return HTMLResponse(content=html_content)


# ═══════════════════════════════════════════════════════════════════════════
# Audit Trail (Append-Only)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{workflow_id}/audit", response_model=List[RDMAuditEntry])
def get_rdm_audit(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_workflow_or_404(db, workflow_id)
    rdm_entity_types = {
        "rdm_workflow", "requirement_provider", "elicitation_plan",
        "conflict_log", "assumption_risk", "prototype_record",
        "rdm_checklist_item", "srs_baseline", "analysis_flag",
        "impact_estimation", "change_request", "milestone_review",
    }
    return (
        db.query(AuditLog)
        .filter(AuditLog.entity_type.in_(rdm_entity_types))
        .order_by(AuditLog.id.desc())
        .limit(200)
        .all()
    )


# ═══════════════════════════════════════════════════════════════════════════
# Reset Demo Data
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/{workflow_id}/reset-demo")
@router.post("/reset-demo/{project_id}")
def reset_rdm_demo_data(
    project_id: Optional[int] = None,
    workflow_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Resets the RDM module to its rich e-commerce demo dataset:
    - 3 requirement providers
    - ~20 requirements (with duplicate payment, refund, checkout, coupon conflict)
    - 2 assumptions & 2 risks
    - Signed SRS v1.0 baseline
    - 1 approved CR with suspect artifacts (CR-RDM-001-001)
    - 1 CR in ccb_review (CR-RDM-001-002)
    - RTM gap items (some requirements without tests)
    """
    from app.database.init_db import seed_rdm_demo_data
    proj_id = project_id or 1
    if workflow_id:
        wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
        if wf:
            proj_id = wf.project_id

    seed_rdm_demo_data(db, project_id=proj_id)
    log_audit(db, current_user, "RESET_DEMO", "rdm_workflow", str(proj_id), "Restored RDM demo data")
    return {"message": "RDM demo data successfully restored to realistic e-commerce baseline."}


# ═══════════════════════════════════════════════════════════════════════════
# Signature Add-on 3: Requirement Linter & Conflict Detector
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/linter/rules")
def get_linter_rules():
    """Returns the Requirement Linter rule catalog (names, severities, and explanations for audit and viva)."""
    return get_linter_rules_catalog()


@router.post("/{workflow_id}/requirements/{req_id}/lint", response_model=RequirementLintResponse)
def lint_single_requirement(
    workflow_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Executes deterministic linter on a single requirement, returning Clarity Score (0-100) and exact highlighted findings."""
    wf = _get_workflow_or_404(db, workflow_id)
    req = db.query(Requirement).filter(Requirement.id == req_id, Requirement.project_id == wf.project_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found.")

    req_data = {
        "id": req.id,
        "requirement_code": req.requirement_code,
        "title": req.title,
        "statement": getattr(req, "statement", None) or req.description,
        "description": req.description,
        "req_type": getattr(req, "req_type", "functional"),
        "acceptance_criteria": req.acceptance_criteria,
        "quantified_target": getattr(req, "quantified_target", None),
        "use_case_actors": getattr(req, "use_case_actors", None),
        "use_case_alternate_flows": getattr(req, "use_case_alternate_flows", None),
        "category": req.category,
        "source_provider_id": getattr(req, "source_provider_id", None),
        "source_session_id": getattr(req, "source_session_id", None),
        "source_reference": getattr(req, "source_reference", None),
    }
    lint_res = lint_requirement(req_data)
    req.clarity_score = lint_res["clarity_score"]
    req.lint_findings = json.dumps(lint_res["findings"])
    db.commit()
    db.refresh(req)

    return RequirementLintResponse(
        requirement_id=req.id,
        requirement_code=req.requirement_code,
        title=req.title,
        clarity_score=lint_res["clarity_score"],
        is_acceptable=lint_res["is_acceptable"],
        threshold=lint_res["threshold"],
        findings_count=lint_res["findings_count"],
        total_penalty=lint_res["total_penalty"],
        findings=lint_res["findings"],
        highlighted_terms=lint_res["highlighted_terms"],
    )


@router.post("/{workflow_id}/lint-all")
def lint_all_requirements(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Runs deterministic linter across all project requirements and caches clarity scores."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    results = []
    for r in reqs:
        req_data = {
            "id": r.id,
            "requirement_code": r.requirement_code,
            "title": r.title,
            "statement": getattr(r, "statement", None) or r.description,
            "description": r.description,
            "req_type": getattr(r, "req_type", "functional"),
            "acceptance_criteria": r.acceptance_criteria,
            "quantified_target": getattr(r, "quantified_target", None),
            "use_case_actors": getattr(r, "use_case_actors", None),
            "use_case_alternate_flows": getattr(r, "use_case_alternate_flows", None),
            "category": r.category,
            "source_provider_id": getattr(r, "source_provider_id", None),
            "source_session_id": getattr(r, "source_session_id", None),
            "source_reference": getattr(r, "source_reference", None),
        }
        lint_res = lint_requirement(req_data)
        r.clarity_score = lint_res["clarity_score"]
        r.lint_findings = json.dumps(lint_res["findings"])
        results.append({
            "requirement_id": r.id,
            "requirement_code": r.requirement_code,
            "title": r.title,
            "clarity_score": lint_res["clarity_score"],
            "is_acceptable": lint_res["is_acceptable"],
            "findings_count": lint_res["findings_count"],
        })
    db.commit()
    log_audit(db, current_user, "LINT_ALL", "requirement", str(workflow_id),
              f"Executed requirement linter across {len(results)} requirements")
    return {"total_linted": len(results), "requirements": results}


@router.get("/{workflow_id}/conflict-candidates", response_model=List[ConflictCandidateResponse])
def list_conflict_candidates(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns candidate conflicts detected across requirements awaiting BA confirmation or dismissal."""
    _get_workflow_or_404(db, workflow_id)
    return db.query(ConflictCandidate).filter(
        ConflictCandidate.rdm_workflow_id == workflow_id
    ).order_by(ConflictCandidate.detected_at.desc()).all()


@router.post("/{workflow_id}/detect-conflicts")
def run_conflict_detector(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Scans all requirements pairwise using deterministic rules to detect new candidate conflicts (never auto-resolves)."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    req_dicts = [
        {
            "id": r.id,
            "requirement_code": r.requirement_code,
            "title": r.title,
            "statement": getattr(r, "statement", None) or r.description,
            "description": r.description,
            "acceptance_criteria": r.acceptance_criteria,
            "category": r.category,
        }
        for r in reqs
    ]
    detected = detect_candidate_conflicts(req_dicts)

    new_count = 0
    created_candidates = []
    for d in detected:
        existing = db.query(ConflictCandidate).filter(
            ConflictCandidate.rdm_workflow_id == workflow_id,
            ConflictCandidate.req_a_code == d["req_a_code"],
            ConflictCandidate.req_b_code == d["req_b_code"],
            ConflictCandidate.conflict_type == d["conflict_type"],
        ).first()
        if not existing:
            qms_id = generate_qms_id(db, "ECOM", "FND")
            cand = ConflictCandidate(
                rdm_workflow_id=workflow_id,
                qms_id=qms_id,
                req_a_code=d["req_a_code"],
                req_b_code=d["req_b_code"],
                conflict_type=d["conflict_type"],
                severity=d.get("severity", "Medium"),
                description=d["description"],
                similarity_score=d.get("similarity_score"),
                shared_subject=d.get("shared_subject"),
                status="candidate",
            )
            db.add(cand)
            new_count += 1
            created_candidates.append(d)

    db.commit()
    log_audit(db, current_user, "DETECT_CONFLICTS", "conflict_candidate", str(workflow_id),
              f"Ran conflict detector scan: {len(detected)} candidate(s) found ({new_count} new)")
    return {
        "total_detected": len(detected),
        "newly_added": new_count,
        "candidates": detected,
    }


@router.post("/{workflow_id}/conflict-candidates/{candidate_id}/confirm", response_model=ConflictCandidateResponse)
def confirm_conflict_candidate(
    workflow_id: int,
    candidate_id: int,
    body: ConfirmConflictCandidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Technical Architect", "Reviewer", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """BA confirms candidate conflict; enters official ConflictLog with resolution strategy note."""
    _get_workflow_or_404(db, workflow_id)
    cand = db.query(ConflictCandidate).filter(
        ConflictCandidate.id == candidate_id,
        ConflictCandidate.rdm_workflow_id == workflow_id,
    ).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Conflict candidate not found.")

    conf = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.req_a_code == cand.req_a_code,
        ConflictLog.req_b_code == cand.req_b_code,
    ).first()
    if not conf:
        qms_id = generate_qms_id(db, "ECOM", "FND")
        conf = ConflictLog(
            rdm_workflow_id=workflow_id,
            qms_id=qms_id,
            req_a_code=cand.req_a_code,
            req_b_code=cand.req_b_code,
            conflict_description=cand.description,
            resolution=body.resolution_decision or "Confirmed by BA; resolution decision in progress.",
            status="open",
        )
        db.add(conf)
        db.flush()

    cand.status = "confirmed"
    cand.confirmed_conflict_id = conf.id
    cand.reviewed_at = utc_now()
    cand.reviewed_by_id = current_user.id if current_user.id != 999 else None
    cand.reviewed_by_name = current_user.full_name or current_user.username
    db.commit()
    db.refresh(cand)

    log_audit(db, current_user, "CONFIRM_CONFLICT", "conflict_candidate", str(cand.id),
              f"Confirmed conflict between {cand.req_a_code} and {cand.req_b_code} into ConflictLog {conf.qms_id}")
    return cand


@router.post("/{workflow_id}/conflict-candidates/{candidate_id}/dismiss", response_model=ConflictCandidateResponse)
def dismiss_conflict_candidate(
    workflow_id: int,
    candidate_id: int,
    body: DismissConflictCandidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["BA Team", "Developer", "Project Manager", "Technical Architect", "Reviewer", "Quality Manager", "Administrator", "admin", "quality_manager"])),
):
    """BA dismisses candidate conflict with recorded justification."""
    _get_workflow_or_404(db, workflow_id)
    cand = db.query(ConflictCandidate).filter(
        ConflictCandidate.id == candidate_id,
        ConflictCandidate.rdm_workflow_id == workflow_id,
    ).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Conflict candidate not found.")

    cand.status = "dismissed"
    cand.dismissed_reason = body.justification or body.reason or "Dismissed by reviewer"
    cand.reviewed_at = utc_now()
    cand.reviewed_by_id = current_user.id if current_user.id != 999 else None
    cand.reviewed_by_name = current_user.full_name or current_user.username
    db.commit()
    db.refresh(cand)

    log_audit(db, current_user, "DISMISS_CONFLICT", "conflict_candidate", str(cand.id),
              f"Dismissed candidate conflict between {cand.req_a_code} and {cand.req_b_code}: {cand.dismissed_reason}")
    return cand


@router.get("/{workflow_id}/requirements-health", response_model=RequirementsHealthResponse)
def get_requirements_health(
    workflow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Computes comprehensive requirements health summary: average clarity, share below threshold, open conflict candidates, per provider & per type."""
    wf = _get_workflow_or_404(db, workflow_id)
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    providers = db.query(RequirementProvider).filter(RequirementProvider.rdm_workflow_id == workflow_id).all()

    scores = []
    below_threshold_count = 0
    rule_counts: dict = {}

    provider_map: dict = {p.id: [] for p in providers}
    provider_map[None] = []

    type_map: dict = {}

    for r in reqs:
        score = r.clarity_score
        findings = []
        if score is None or not r.lint_findings:
            req_data = {
                "id": r.id,
                "requirement_code": r.requirement_code,
                "title": r.title,
                "statement": getattr(r, "statement", None) or r.description,
                "description": r.description,
                "req_type": getattr(r, "req_type", "functional"),
                "acceptance_criteria": r.acceptance_criteria,
                "quantified_target": getattr(r, "quantified_target", None),
                "use_case_actors": getattr(r, "use_case_actors", None),
                "use_case_alternate_flows": getattr(r, "use_case_alternate_flows", None),
                "category": r.category,
                "source_provider_id": getattr(r, "source_provider_id", None),
                "source_session_id": getattr(r, "source_session_id", None),
                "source_reference": getattr(r, "source_reference", None),
            }
            res = lint_requirement(req_data)
            score = res["clarity_score"]
            findings = res["findings"]
            r.clarity_score = score
            r.lint_findings = json.dumps(findings)
        else:
            try:
                findings = json.loads(r.lint_findings)
            except Exception:
                findings = []

        scores.append(score)
        if score < DEFAULT_CLARITY_THRESHOLD:
            below_threshold_count += 1

        for f in findings:
            rid = f.get("rule_id", "UNKNOWN")
            rname = f.get("rule_name", rid)
            if rid not in rule_counts:
                rule_counts[rid] = {"rule_id": rid, "rule_name": rname, "count": 0}
            rule_counts[rid]["count"] += 1

        prov_id = getattr(r, "source_provider_id", None)
        if prov_id in provider_map:
            provider_map[prov_id].append(score)
        else:
            provider_map[None].append(score)

        rtype = getattr(r, "req_type", "functional") or "functional"
        if rtype not in type_map:
            type_map[rtype] = []
        type_map[rtype].append(score)

    db.commit()

    total_reqs = len(reqs)
    avg_clarity = round(sum(scores) / total_reqs, 1) if total_reqs > 0 else 100.0
    share_below = round((below_threshold_count / total_reqs) * 100, 1) if total_reqs > 0 else 0.0

    provider_breakdown = []
    for p in providers:
        p_scores = provider_map.get(p.id, [])
        p_avg = round(sum(p_scores) / len(p_scores), 1) if p_scores else 100.0
        p_below = sum(1 for s in p_scores if s < DEFAULT_CLARITY_THRESHOLD)
        provider_breakdown.append(RequirementsHealthProviderBreakdown(
            provider_id=p.id,
            provider_name=p.name,
            provider_role=p.role or p.organization,
            requirements_count=len(p_scores),
            average_clarity=p_avg,
            below_threshold_count=p_below,
        ))

    type_breakdown = []
    for rtype, t_scores in type_map.items():
        t_avg = round(sum(t_scores) / len(t_scores), 1) if t_scores else 100.0
        t_below = sum(1 for s in t_scores if s < DEFAULT_CLARITY_THRESHOLD)
        type_breakdown.append(RequirementsHealthTypeBreakdown(
            req_type=rtype,
            requirements_count=len(t_scores),
            average_clarity=t_avg,
            below_threshold_count=t_below,
        ))

    open_candidates = db.query(ConflictCandidate).filter(
        ConflictCandidate.rdm_workflow_id == workflow_id,
        ConflictCandidate.status == "candidate"
    ).count()
    confirmed_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.status == "open"
    ).count()
    resolved_conflicts = db.query(ConflictLog).filter(
        ConflictLog.rdm_workflow_id == workflow_id,
        ConflictLog.status == "resolved"
    ).count()

    top_findings = sorted(
        [RequirementsHealthTopFinding(**item) for item in rule_counts.values()],
        key=lambda x: x.count,
        reverse=True
    )[:5]

    return RequirementsHealthResponse(
        total_requirements=total_reqs,
        average_clarity_score=avg_clarity,
        share_below_threshold_percent=share_below,
        threshold=DEFAULT_CLARITY_THRESHOLD,
        below_threshold_count=below_threshold_count,
        open_conflict_candidates_count=open_candidates,
        confirmed_conflicts_count=confirmed_conflicts,
        resolved_conflicts_count=resolved_conflicts,
        breakdown_by_provider=provider_breakdown,
        breakdown_by_type=type_breakdown,
        top_findings=top_findings,
    )


@router.post("/{workflow_id}/requirements/{req_id}/pre-check-review")
def pre_check_requirement_review(
    workflow_id: int,
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Executes linter pre-check before review submission. Attaches lint results to review record."""
    wf = _get_workflow_or_404(db, workflow_id)
    req = db.query(Requirement).filter(Requirement.id == req_id, Requirement.project_id == wf.project_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found.")

    req_data = {
        "id": req.id,
        "requirement_code": req.requirement_code,
        "title": req.title,
        "statement": getattr(req, "statement", None) or req.description,
        "description": req.description,
        "req_type": getattr(req, "req_type", "functional"),
        "acceptance_criteria": req.acceptance_criteria,
        "quantified_target": getattr(req, "quantified_target", None),
        "use_case_actors": getattr(req, "use_case_actors", None),
        "use_case_alternate_flows": getattr(req, "use_case_alternate_flows", None),
        "category": req.category,
        "source_provider_id": getattr(req, "source_provider_id", None),
        "source_session_id": getattr(req, "source_session_id", None),
        "source_reference": getattr(req, "source_reference", None),
    }
    lint_res = lint_requirement(req_data)
    req.clarity_score = lint_res["clarity_score"]
    req.lint_findings = json.dumps(lint_res["findings"])

    rev = db.query(Review).filter(
        Review.requirement_id == req.id,
        Review.review_type == "requirement"
    ).first()
    if rev:
        rev.lint_score = lint_res["clarity_score"]
        rev.lint_findings = json.dumps(lint_res["findings"])
        findings_str = f"[Pre-Check Linter] Clarity Score: {lint_res['clarity_score']}/100. Findings: {lint_res['findings_count']} issues detected."
        rev.comments = f"{findings_str}\n" + (rev.comments or "")

    db.commit()

    return {
        "requirement_id": req.id,
        "requirement_code": req.requirement_code,
        "clarity_score": lint_res["clarity_score"],
        "is_acceptable": lint_res["is_acceptable"],
        "threshold": lint_res["threshold"],
        "findings_count": lint_res["findings_count"],
        "can_proceed_to_review": True,
        "findings": lint_res["findings"],
        "highlighted_terms": lint_res["highlighted_terms"],
    }
