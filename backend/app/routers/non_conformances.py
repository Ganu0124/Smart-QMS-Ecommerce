import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.non_conformance import NonConformance
from app.models.user import User
from app.schemas.all_schemas import (
    NonConformanceCreate, NonConformanceUpdate,
    NonConformanceStatusUpdate, NonConformanceResponse
)
from app.services.auth import get_current_user, require_roles
from app.services.audit import log_audit
from app.core.id_generation import generate_qms_id

router = APIRouter(prefix="/api/non-conformances", tags=["Non-Conformance Records"])

def generate_nc_code(db: Session, project_id: int) -> str:
    count = db.query(NonConformance).filter(NonConformance.project_id == project_id).count() + 1
    return f"NC-{project_id:02d}-{count:03d}"

@router.get("", response_model=List[NonConformanceResponse])
def get_non_conformances(
    project_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    deviation_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(NonConformance)
    if project_id:
        query = query.filter(NonConformance.project_id == project_id)
    if status_filter:
        query = query.filter(NonConformance.status == status_filter)
    if deviation_type:
        query = query.filter(NonConformance.deviation_type == deviation_type)
    if severity:
        query = query.filter(NonConformance.severity == severity)
    return query.order_by(NonConformance.id.desc()).all()

@router.get("/{nc_id}", response_model=NonConformanceResponse)
def get_non_conformance(nc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    nc = db.query(NonConformance).filter(NonConformance.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="Non-conformance record not found")
    return nc

@router.post("", response_model=NonConformanceResponse, status_code=status.HTTP_201_CREATED)
def create_non_conformance(
    data: NonConformanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    code = generate_nc_code(db, data.project_id)
    qms_id = generate_qms_id(db, "ECOM", "NC")

    nc = NonConformance(
        nc_code=code,
        qms_id=qms_id,
        legacy_id=code,
        version=1,
        project_id=data.project_id,
        title=data.title,
        description=data.description,
        deviation_type=data.deviation_type,
        severity=data.severity,
        status="open",
        identified_by_id=data.identified_by_id or current_user.id,
        assigned_to_id=data.assigned_to_id,
        root_cause=data.root_cause,
        correction=data.correction,
        corrective_action=data.corrective_action,
        preventive_action=data.preventive_action
    )
    db.add(nc)
    db.commit()
    db.refresh(nc)
    log_audit(db, current_user, "CREATE", "NonConformance", nc.qms_id or nc.nc_code,
              f"Logged {nc.severity} non-conformance: {nc.title} [{nc.deviation_type}]")
    return nc

@router.put("/{nc_id}/status", response_model=NonConformanceResponse)
def update_non_conformance_status(
    nc_id: int,
    data: NonConformanceStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    nc = db.query(NonConformance).filter(NonConformance.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="Non-conformance record not found")

    curr_ver = getattr(nc, "version", 1) or 1
    if data.version is not None and data.version != curr_ver:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Optimistic concurrency conflict: Non-conformance has been modified (current version: {curr_ver}, provided version: {data.version}). Refresh and retry."
        )

    old_status = nc.status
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
        # Separation of duties: Assignee / fixer cannot verify own correction
        if nc.assigned_to_id == current_user.id and user_role not in ["admin", "administrator"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of duties violation: The assignee who corrected the non-conformance cannot self-verify their own fix."
            )
        nc.verified_by_id = current_user.id

    if getattr(data, "assigned_to_id", None) is not None:
        nc.assigned_to_id = data.assigned_to_id
    if getattr(data, "remediation_action", None):
        nc.corrective_action = data.remediation_action
    if getattr(data, "verification_notes", None):
        nc.preventive_action = ((nc.preventive_action or "") + " " + data.verification_notes).strip()

    nc.status = target_status
    nc.version = curr_ver + 1

    if target_status == "closed":
        nc.closed_at = datetime.datetime.now(datetime.timezone.utc)
    elif old_status == "closed" and target_status != "closed":
        nc.closed_at = None

    db.commit()
    db.refresh(nc)
    log_audit(db, current_user, "NC_STATUS", "NonConformance", nc.qms_id or nc.nc_code,
              f"Transitioned non-conformance {old_status} -> {nc.status}")
    return nc

@router.put("/{nc_id}", response_model=NonConformanceResponse)
def update_non_conformance_details(
    nc_id: int,
    data: NonConformanceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    nc = db.query(NonConformance).filter(NonConformance.id == nc_id).first()
    if not nc:
        raise HTTPException(status_code=404, detail="Non-conformance record not found")

    curr_ver = getattr(nc, "version", 1) or 1
    if data.version is not None and data.version != curr_ver:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Optimistic concurrency conflict: Non-conformance has been modified (current version: {curr_ver}, provided version: {data.version}). Refresh and retry."
        )

    for k, v in data.model_dump(exclude_unset=True).items():
        if k != "version":
            setattr(nc, k, v)

    nc.version = curr_ver + 1
    db.commit()
    db.refresh(nc)
    log_audit(db, current_user, "UPDATE", "NonConformance", nc.qms_id or nc.nc_code, "Updated non-conformance fields")
    return nc
