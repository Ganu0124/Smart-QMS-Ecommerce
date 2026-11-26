from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.all_schemas import AuditLogResponse
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/api/audit", tags=["Audit Trail"])

@router.get("/logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    entity_type: Optional[str] = Query(None, description="Filter by entity type (Requirement, Defect, Review, etc.)"),
    action: Optional[str] = Query(None, description="Filter by action (CREATE, UPDATE, APPROVE, REJECT, etc.)"),
    role: Optional[str] = Query(None, description="Filter by user role"),
    actor: Optional[str] = Query(None, description="Filter by actor username"),
    search: Optional[str] = Query(None, description="Full text search across entity ID, actor, change summary"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves immutable, append-only audit trail logs with comprehensive multi-field filtering.
    """
    query = db.query(AuditLog).order_by(AuditLog.timestamp.desc())

    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if action:
        query = query.filter(AuditLog.action.ilike(action))
    if role:
        query = query.filter(AuditLog.role.ilike(role))
    if actor:
        query = query.filter(AuditLog.username.ilike(f"%{actor}%"))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (AuditLog.username.ilike(term))
            | (AuditLog.entity_id.ilike(term))
            | (AuditLog.action.ilike(term))
            | (AuditLog.change_details.ilike(term))
            | (AuditLog.qms_id.ilike(term))
            | (AuditLog.role.ilike(term))
        )

    logs = query.limit(limit).all()

    for item in logs:
        # Populate alias attributes for complete response parity
        setattr(item, "actor", item.username)
        setattr(item, "entity", item.entity_type)
        setattr(item, "before_after_summary", item.change_details)
        setattr(item, "time", item.timestamp)

    return logs
