import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.defect import Defect, DefectHistory
from app.models.user import User
from app.schemas.all_schemas import DefectCreate, DefectUpdate, DefectStatusUpdate, DefectResponse
from app.services.auth import get_current_user, require_roles
from app.services.audit import log_audit
from app.core.id_generation import generate_qms_id
from app.core.defect_taxonomy import (
    CATEGORIES, SUB_TYPES, TRANSACTION_SUBTYPES, SEVERITIES, PHASES, STATUS_LIFECYCLE,
    suggest_subtypes, calculate_capa_ranking,
    calculate_injected_vs_detected_matrix, calculate_phase_containment,
    calculate_cost_of_delay, calculate_pattern_miner
)

router = APIRouter(prefix="/api/defects", tags=["Defects & Non-Conformance"])

def generate_defect_code(db: Session, project_id: int) -> str:
    count = db.query(Defect).filter(Defect.project_id == project_id).count() + 1
    return f"DEF-{project_id:02d}-{count:03d}"

@router.get("/taxonomy")
def get_defect_taxonomy():
    """Returns the central defect taxonomy: categories, sub-types, severities, phases, and lifecycle."""
    return {
        "categories": CATEGORIES,
        "sub_types": list(SUB_TYPES.values()),
        "transaction_subtypes": list(TRANSACTION_SUBTYPES.values()),
        "severities": list(SEVERITIES.values()),
        "phases": PHASES,
        "statuses": STATUS_LIFECYCLE,
    }

@router.get("/suggest")
def suggest_defect_category(text: str = Query("", description="Keywords to analyze for defect sub-type suggestion")):
    """Optional suggest helper returning matching sub-types ranked by keyword relevance."""
    return {
        "text": text,
        "suggestions": suggest_subtypes(text)
    }

@router.get("/capa-ranking")
def get_defect_capa_ranking(project_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Returns standard Corrective and Preventive Actions per sub-type ranked by severity-weighted score."""
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    defects = query.all()
    return calculate_capa_ranking(defects)

@router.get("/matrix")
@router.get("/injected-vs-detected-matrix")
def get_injected_vs_detected_matrix(project_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Computes the 6x6 Injected versus Detected Defect Matrix and containment totals."""
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    defects = query.all()
    return calculate_injected_vs_detected_matrix(defects)

@router.get("/phase-containment")
def get_phase_containment(project_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Signature Add-on 7.1: Per-phase containment %, escape distance distribution, and heat map."""
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    defects = query.all()
    return calculate_phase_containment(defects)

@router.get("/cost-of-delay")
def get_cost_of_delay(project_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Signature Add-on 7.2: Illustrative relative effort units under standard cost-of-change curve."""
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    defects = query.all()
    return calculate_cost_of_delay(defects)

@router.get("/pattern-miner")
def get_pattern_miner(project_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Signature Add-on 7.3: Groups defects and non-conformances by root cause, sub-type, and phase."""
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    defects = query.all()
    clusters = calculate_pattern_miner(defects)
    return {
        "systemic_causes_ranked": clusters,
        "clusters": clusters,
        "proposed_preventive_actions": [
            {
                "sub_type": c["sub_type"],
                "root_cause": c["systemic_root_cause"],
                "action": c["proposed_preventive_action"],
                "recommended_checklist_item": c["proposed_checklist_item"]
            }
            for c in clusters
        ]
    }

@router.get("", response_model=list[DefectResponse])
def get_defects(
    project_id: int = None,
    severity: str = None,
    status_filter: str = None,
    category: str = None,
    sub_type: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Defect)
    if project_id:
        query = query.filter(Defect.project_id == project_id)
    if severity:
        query = query.filter(Defect.severity == severity)
    if status_filter:
        query = query.filter(Defect.status == status_filter)
    if category:
        if category == "transaction":
            query = query.filter(Defect.category.in_(["transaction", "payment_transaction"]))
        else:
            query = query.filter(Defect.category == category)
    if sub_type:
        query = query.filter(Defect.sub_type == sub_type)
    return query.all()

@router.get("/{defect_id}", response_model=DefectResponse)
def get_defect(defect_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    defect = db.query(Defect).filter(Defect.id == defect_id).first()
    if not defect:
        raise HTTPException(status_code=404, detail="Defect not found")
    return defect

@router.post("", response_model=DefectResponse)
def create_defect(
    data: DefectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cat = data.category
    if cat == "payment_transaction":
        cat = "transaction"
    sub = data.sub_type

    if cat == "transaction":
        if not sub or not sub.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Transaction defects require a valid sub-type code (e.g. TXN-DUP, TXN-FAIL, TXN-AMT, TXN-STATE, TXN-INV)."
            )
        sub = sub.strip().upper()
        if sub not in TRANSACTION_SUBTYPES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid transaction sub-type '{data.sub_type}'. Must be one of: {', '.join(sorted(TRANSACTION_SUBTYPES.keys()))}."
            )

    code = generate_defect_code(db, data.project_id)
    qms_id = generate_qms_id(db, "ECOM", "DEF")
    is_prod = data.is_production_leakage or (1 if data.phase_detected == "Production" else 0)

    defect = Defect(
        defect_code=code,
        qms_id=qms_id,
        project_id=data.project_id,
        requirement_id=data.requirement_id,
        test_case_id=data.test_case_id,
        review_missed_id=getattr(data, "review_missed_id", None) or getattr(data, "review_id", None),
        title=data.title,
        description=data.description,
        category=cat,
        sub_type=sub,
        severity=data.severity,
        priority=data.priority,
        affected_module=data.affected_module,
        steps_to_reproduce=data.steps_to_reproduce,
        expected_result=data.expected_result,
        actual_result=data.actual_result,
        assigned_to_id=data.assigned_to_id,
        phase_injected=data.phase_injected or "Code",
        phase_detected=data.phase_detected or "Test",
        is_production_leakage=is_prod,
        status="open",
        retest_result="pending"
    )
    db.add(defect)
    db.flush()

    # Initial history record
    hist = DefectHistory(
        defect_id=defect.id,
        changed_by=current_user.username,
        old_status="none",
        new_status="open",
        comments="Defect reported and logged into registry"
    )
    db.add(hist)
    db.commit()
    db.refresh(defect)
    log_audit(db, current_user, "CREATE", "Defect", defect.defect_code, f"Logged {defect.severity} defect: {defect.title} [{defect.sub_type or defect.category}]")
    return defect

@router.put("/{defect_id}/status", response_model=DefectResponse)
def update_defect_status(
    defect_id: int,
    data: DefectStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    defect = db.query(Defect).filter(Defect.id == defect_id).first()
    if not defect:
        raise HTTPException(status_code=404, detail="Defect not found")

    # Optimistic Concurrency Check
    curr_ver = getattr(defect, "version", 1) or 1
    if data.version is not None and data.version != curr_ver:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Optimistic concurrency conflict: Defect has been modified (current version: {curr_ver}, provided version: {data.version}). Refresh and retry."
        )
    defect.version = curr_ver + 1

    old_status = defect.status
    target_status = data.new_status

    # QA verification and strict separation of duties enforcement
    if target_status in ["verified", "closed"]:
        user_role = (current_user.role or "").strip().lower()
        qa_roles = ["tester", "qa_lead", "qa lead", "quality_manager", "admin", "quality manager", "test manager", "test_manager", "administrator"]
        if user_role not in qa_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Verification requires QA role. Current role: '{current_user.role}'"
            )
        # Separation of duties: Fixer cannot verify own fix
        if defect.assigned_developer_id == current_user.id and user_role not in ["admin", "administrator"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of duties violation: The developer who worked on or fixed the defect cannot self-verify their own fix. QA verification required."
            )

    # Preserve any updated resolution information
    if data.root_cause:
        defect.root_cause = data.root_cause
    if data.corrective_action:
        defect.corrective_action = data.corrective_action
    if data.preventive_action:
        defect.preventive_action = data.preventive_action
    if data.resolution_notes:
        defect.resolution_notes = data.resolution_notes

    # Retest evaluation rule:
    # If retesting fails, automatically reopen defect!
    if data.retest_result == "failed":
        target_status = "open"
        defect.retest_result = "failed"
        comments = f"Retest FAILED. Defect automatically reopened: {data.comments or 'Verification failed in retest'}"
    elif data.retest_result == "passed":
        defect.retest_result = "passed"
        comments = f"Retest PASSED. {data.comments or ''}"
    else:
        comments = data.comments or f"Status changed from {old_status} to {target_status}"

    defect.status = target_status

    if target_status == "closed":
        defect.closed_at = datetime.datetime.now(datetime.timezone.utc)
    elif old_status == "closed" and target_status != "closed":
        defect.closed_at = None

    hist = DefectHistory(
        defect_id=defect.id,
        changed_by=current_user.username,
        old_status=old_status,
        new_status=defect.status,
        comments=comments
    )
    db.add(hist)
    db.commit()
    db.refresh(defect)
    log_audit(db, current_user, "DEFECT_STATUS", "Defect", defect.defect_code, f"Transitioned {old_status} -> {defect.status}")
    return defect

@router.put("/{defect_id}", response_model=DefectResponse)
def update_defect_details(
    defect_id: int,
    data: DefectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    defect = db.query(Defect).filter(Defect.id == defect_id).first()
    if not defect:
        raise HTTPException(status_code=404, detail="Defect not found")

    # Optimistic Concurrency Check
    curr_ver = getattr(defect, "version", 1) or 1
    if data.version is not None and data.version != curr_ver:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Optimistic concurrency conflict: Defect has been modified (current version: {curr_ver}, provided version: {data.version}). Refresh and retry."
        )
    defect.version = curr_ver + 1

    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(defect, k, v)

    db.commit()
    db.refresh(defect)
    log_audit(db, current_user, "UPDATE", "Defect", defect.defect_code, "Updated defect fields")
    return defect
