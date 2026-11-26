from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Body, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.quality_plan import (
    QualityObjective, RiskAssessment, QualityAssurancePlan, ProjectMilestone
)
from app.models.project import Project
from app.models.user import User
from app.schemas.all_schemas import (
    QualityObjectiveCreate, QualityObjectiveUpdate, QualityObjectiveResponse,
    RiskAssessmentCreate, RiskAssessmentResponse,
    QAPlanCreate, QAPlanUpdate, QAPlanResponse,
    MilestoneCreate, MilestoneResponse
)
from app.core.dependencies import get_current_user, require_roles
from app.core.roles import normalize_role
from app.core.id_generation import generate_qms_id, normalize_project_code
from app.core.quality_factors import calculate_factor_weights, DEFAULT_CRITERIA_WEIGHTS
from app.services.audit import log_audit

router = APIRouter(prefix="/api/quality-plans", tags=["Quality Planning"])

def utc_now():
    return datetime.now(timezone.utc)


# ==============================================================================
# 1. Quality Factors (McCall & ISO 25010 Multi-Criteria Weighting Engine)
# ==============================================================================

@router.get("/factors")
def get_quality_factors(
    current_user: User = Depends(get_current_user)
):
    """
    Returns the 11 McCall quality factors with ISO 25010 equivalents, multi-criteria scores,
    criteria weights from config, raw arithmetic, and normalized weights summing strictly to 1.0000.
    """
    return calculate_factor_weights()


@router.post("/factors/recalculate")
def recalculate_quality_factors(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Technical Architect", "Administrator"]))
):
    """
    Recalculates quality factor weights based on custom criteria scores (1-5) or modified criteria weights.
    Returns normalized weights summing strictly to 1.0000 with step-by-step arithmetic.
    """
    custom_scores = payload.get("custom_scores")
    criteria_weights = payload.get("criteria_weights")

    result = calculate_factor_weights(custom_scores=custom_scores, criteria_weights=criteria_weights)
    
    log_audit(
        db, current_user, "RECALCULATE", "QualityFactors", "FACTORS",
        f"Recalculated McCall quality factor weights (total raw: {result['total_raw_score']}, total weight: {result['total_weight']})"
    )
    return result


# ==============================================================================
# 2. Quality Objectives (Measurable objectives tied to organization problems)
# ==============================================================================

@router.get("/objectives", response_model=List[QualityObjectiveResponse])
def get_objectives(
    project_id: Optional[int] = Query(None),
    quality_factor: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    priority_filter: Optional[str] = Query(None, alias="priority"),
    owner_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve quality objectives with optional filtering and search."""
    query = db.query(QualityObjective)
    if project_id:
        query = query.filter(QualityObjective.project_id == project_id)
    if quality_factor:
        query = query.filter(QualityObjective.quality_factor.ilike(f"%{quality_factor}%"))
    if status_filter:
        query = query.filter(QualityObjective.status == status_filter)
    if priority_filter:
        query = query.filter(QualityObjective.priority == priority_filter)
    if owner_id:
        query = query.filter(QualityObjective.owner_id == owner_id)
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (QualityObjective.title.ilike(s)) | (QualityObjective.description.ilike(s))
        )
    return query.order_by(QualityObjective.id.desc()).offset(skip).limit(limit).all()


@router.get("/objectives/{obj_id}", response_model=QualityObjectiveResponse)
def get_objective(
    obj_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve a single quality objective by ID."""
    obj = db.query(QualityObjective).filter(QualityObjective.id == obj_id).first()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quality Objective {obj_id} not found")
    return obj


@router.post("/objectives", response_model=QualityObjectiveResponse, status_code=status.HTTP_201_CREATED)
def create_objective(
    data: QualityObjectiveCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "Project Manager", "Administrator"]))
):
    """Create a new measurable quality objective tied to an organizational problem."""
    if not data.title or len(data.title.strip()) < 3:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Objective title must be at least 3 characters")
    if not data.quality_factor:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quality factor is required")
    if data.target_value is None and not data.measurable_target:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A measurable target is required for quality objectives")

    payload = data.model_dump()
    if not payload.get("due_date") and payload.get("deadline"):
        payload["due_date"] = payload["deadline"]
    if payload.get("unit") and not payload.get("measurement_unit"):
        payload["measurement_unit"] = payload["unit"]
    if not payload.get("owner_id"):
        payload["owner_id"] = current_user.id

    # Lookup project code for canonical QMS ID
    proj = db.query(Project).filter(Project.id == data.project_id).first()
    proj_code = normalize_project_code(proj.project_code if proj else "ECOM")
    payload["qms_id"] = generate_qms_id(db, proj_code, "OBJ")

    obj = QualityObjective(**payload)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    log_audit(db, current_user, "CREATE", "QualityObjective", str(obj.id), f"Created objective '{obj.title}' ({obj.qms_id})")
    return obj


@router.put("/objectives/{obj_id}", response_model=QualityObjectiveResponse)
def update_objective(
    obj_id: int,
    data: QualityObjectiveUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "Project Manager", "Administrator"]))
):
    """Update a quality objective."""
    obj = db.query(QualityObjective).filter(QualityObjective.id == obj_id).first()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quality Objective {obj_id} not found")

    for k, v in data.model_dump(exclude_unset=True).items():
        if hasattr(obj, k) and v is not None:
            setattr(obj, k, v)
        elif k == "deadline" and v is not None:
            obj.due_date = v
        elif k == "unit" and v is not None:
            obj.measurement_unit = v

    obj.version = (obj.version or 1) + 1
    db.commit()
    db.refresh(obj)
    log_audit(db, current_user, "UPDATE", "QualityObjective", str(obj.id), f"Updated objective '{obj.title}' (v{obj.version})")
    return obj


@router.delete("/objectives/{obj_id}", status_code=status.HTTP_200_OK)
def delete_objective(
    obj_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "Project Manager", "Administrator"]))
):
    """Delete a quality objective."""
    obj = db.query(QualityObjective).filter(QualityObjective.id == obj_id).first()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quality Objective {obj_id} not found")

    title = obj.title
    db.delete(obj)
    db.commit()
    log_audit(db, current_user, "DELETE", "QualityObjective", str(obj_id), f"Deleted objective '{title}'")
    return {"message": f"Quality objective '{title}' deleted successfully", "id": obj_id}


# ==============================================================================
# 3. Quality Assurance Plan (Versioned, approved by Project Manager)
# ==============================================================================

@router.get("/current", response_model=Optional[QAPlanResponse])
def get_current_qa_plan(
    project_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns the currently active / approved Quality Assurance Plan for the project.
    Falls back to the highest versioned plan if none is explicitly approved.
    """
    target_pid = project_id or 1
    plan = db.query(QualityAssurancePlan).filter(
        QualityAssurancePlan.project_id == target_pid,
        QualityAssurancePlan.status == "approved"
    ).order_by(QualityAssurancePlan.id.desc()).first()

    if not plan:
        plan = db.query(QualityAssurancePlan).filter(
            QualityAssurancePlan.project_id == target_pid
        ).order_by(QualityAssurancePlan.id.desc()).first()

    return plan


@router.get("", response_model=List[QAPlanResponse])
@router.get("/qa-plans", response_model=List[QAPlanResponse])
def get_qa_plans(
    project_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve all quality assurance plan records/versions for a project."""
    query = db.query(QualityAssurancePlan)
    if project_id:
        query = query.filter(QualityAssurancePlan.project_id == project_id)
    return query.order_by(QualityAssurancePlan.id.desc()).all()


@router.get("/{plan_id}", response_model=QAPlanResponse)
def get_qa_plan_by_id(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve a specific Quality Assurance Plan version."""
    plan = db.query(QualityAssurancePlan).filter(QualityAssurancePlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quality Assurance Plan {plan_id} not found")
    return plan


@router.post("", response_model=QAPlanResponse, status_code=status.HTTP_201_CREATED)
@router.post("/qa-plans", response_model=QAPlanResponse, status_code=status.HTTP_201_CREATED)
def create_or_upgrade_qa_plan(
    data: QAPlanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator"]))
):
    """
    Creates a new Quality Assurance Plan or upgraded version.
    - If changes are submitted for an existing plan, a new version is created.
    - Approval requires the Project Manager (or Administrator) role.
    """
    norm_role = normalize_role(current_user.role)
    is_pm_or_admin = norm_role in ("Project Manager", "Administrator")

    # Lookup project code for canonical QMS ID
    proj = db.query(Project).filter(Project.id == data.project_id).first()
    proj_code = normalize_project_code(proj.project_code if proj else "ECOM")
    qms_id = generate_qms_id(db, proj_code, "PLN")

    # Find previous active plan for linking & version bump
    prev_plan = db.query(QualityAssurancePlan).filter(
        QualityAssurancePlan.project_id == data.project_id
    ).order_by(QualityAssurancePlan.id.desc()).first()

    target_version = data.version
    if prev_plan and (not target_version or target_version == prev_plan.version):
        try:
            parts = prev_plan.version.split(".")
            if len(parts) == 2:
                target_version = f"{parts[0]}.{int(parts[1]) + 1}"
            else:
                target_version = f"{prev_plan.version}.1"
        except Exception:
            target_version = f"{prev_plan.version}-rev"

    payload = data.model_dump()
    payload["version"] = target_version
    payload["qms_id"] = qms_id
    payload["previous_version_id"] = prev_plan.id if prev_plan else None

    # Approval enforcement
    requested_status = payload.get("status", "approved")
    if requested_status == "approved" and is_pm_or_admin:
        payload["status"] = "approved"
        payload["approved_by_id"] = current_user.id
        payload["approved_by_name"] = current_user.full_name or current_user.username
        payload["approved_at"] = utc_now()
        # Supersede previous active plan
        if prev_plan and prev_plan.status == "approved":
            prev_plan.status = "superseded"
    elif requested_status == "approved" and not is_pm_or_admin:
        # Non-PM submits draft/submitted awaiting PM approval
        payload["status"] = "submitted"
        payload["approved_by_id"] = None
        payload["approved_by_name"] = None
        payload["approved_at"] = None

    plan = QualityAssurancePlan(**payload)
    db.add(plan)
    db.commit()
    db.refresh(plan)

    action_label = "APPROVE" if plan.status == "approved" else "CREATE"
    log_audit(
        db, current_user, action_label, "QualityAssurancePlan", str(plan.id),
        f"Created QA Plan {plan.title} (v{plan.version}, {plan.qms_id}, status: {plan.status})"
    )
    return plan


@router.post("/{plan_id}/approve", response_model=QAPlanResponse)
def approve_qa_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Administrator"]))
):
    """
    Approves a Quality Assurance Plan record.
    Strictly enforced on server: Only Project Manager or Administrator can approve quality plans.
    """
    plan = db.query(QualityAssurancePlan).filter(QualityAssurancePlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Quality Assurance Plan {plan_id} not found")

    # Mark any previously approved plans for this project as superseded
    db.query(QualityAssurancePlan).filter(
        QualityAssurancePlan.project_id == plan.project_id,
        QualityAssurancePlan.id != plan.id,
        QualityAssurancePlan.status == "approved"
    ).update({"status": "superseded"})

    plan.status = "approved"
    plan.approved_by_id = current_user.id
    plan.approved_by_name = current_user.full_name or current_user.username
    plan.approved_at = utc_now()

    db.commit()
    db.refresh(plan)

    log_audit(
        db, current_user, "APPROVE", "QualityAssurancePlan", str(plan.id),
        f"Project Manager approved QA Plan '{plan.title}' (v{plan.version}, {plan.qms_id})"
    )
    return plan


# ==============================================================================
# 4. Risk Assessments & Project Milestones
# ==============================================================================

@router.get("/risks", response_model=List[RiskAssessmentResponse])
def get_risks(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(RiskAssessment)
    if project_id:
        query = query.filter(RiskAssessment.project_id == project_id)
    return query.all()

@router.post("/risks", response_model=RiskAssessmentResponse)
def create_risk(
    data: RiskAssessmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "Project Manager", "Administrator"]))
):
    risk = RiskAssessment(**data.model_dump())
    db.add(risk)
    db.commit()
    db.refresh(risk)
    log_audit(db, current_user, "CREATE", "RiskAssessment", str(risk.id), f"Created risk assessment: {risk.risk_item}")
    return risk

@router.get("/milestones", response_model=List[MilestoneResponse])
def get_milestones(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(ProjectMilestone)
    if project_id:
        query = query.filter(ProjectMilestone.project_id == project_id)
    return query.all()

@router.post("/milestones", response_model=MilestoneResponse)
def create_milestone(
    data: MilestoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Project Manager", "Quality Manager", "Administrator"]))
):
    ms = ProjectMilestone(**data.model_dump())
    db.add(ms)
    db.commit()
    db.refresh(ms)
    log_audit(db, current_user, "CREATE", "ProjectMilestone", str(ms.id), f"Created milestone {ms.name}")
    return ms
