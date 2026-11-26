from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.core.dependencies import get_current_user
from app.services.inbox import get_next_best_actions

router = APIRouter(prefix="/api/inbox", tags=["Next Best Action Inbox"])

@router.get("/actions")
def get_persona_inbox_actions(
    request: Request,
    role: Optional[str] = Query(None, description="Optional role override for previewing specific persona views"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns ranked 'Next Best Action' inbox items computed from live database records
    specifically tailored for the active persona or role.
    """
    # Header override or query override takes precedence (allows instant persona switcher synchronization)
    header_role = request.headers.get("X-Role") or request.headers.get("x-role")
    active_role = role or header_role or current_user.role

    return get_next_best_actions(db, current_user, role_override=active_role)
