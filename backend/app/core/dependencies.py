from typing import List, Optional
import jwt
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.config import settings
from app.core.security import decode_access_token
from app.core.roles import (
    ALL_ROLES,
    ROLE_NORMALIZATION_MAP,
    ROLE_EQUIVALENCE,
    normalize_role,
    is_role_authorized,
    has_permission,
)

security = HTTPBearer(auto_error=False)

# Backward-compatible alias dictionaries
ROLE_NORMALIZATION = ROLE_NORMALIZATION_MAP
ROLE_ALIASES = ROLE_EQUIVALENCE


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Validates identity via:
    1. X-User / X-Role headers or query parameters (demo persona switcher)
    2. JWT Bearer access token (header or 'token' query param)
    3. Graceful fallback to Quality Manager persona for browser file exports / downloads.
    """
    from app.models.user import User

    # 1. Demo-grade persona support: X-User & X-Role (headers OR query parameters)
    x_user = (
        request.headers.get("x-user")
        or request.headers.get("X-User")
        or request.query_params.get("x-user")
        or request.query_params.get("user")
        or request.query_params.get("username")
    )
    x_role = (
        request.headers.get("x-role")
        or request.headers.get("X-Role")
        or request.query_params.get("x-role")
        or request.query_params.get("role")
    )

    if x_user or x_role:
        role_norm = normalize_role(x_role or "developer")
        username_val = (x_user or "demo_user").strip().lower().replace(" ", "_")

        # Try to find existing user or persona in DB
        user = db.query(User).filter(
            (User.username == username_val) | (User.email == f"{username_val}@smartqms.io")
        ).first()

        if not user:
            # Map default known usernames for demo personas
            fallback_map = {
                "CEO": "admin",
                "Administrator": "admin",
                "CDO": "qamanager",
                "Quality Manager": "qamanager",
                "QA Lead": "qamanager",
                "Project Manager": "qamanager",
                "Delivery Head": "admin",
                "BA Team": "developer",
                "Developer": "developer",
                "Technical Architect": "reviewer",
                "Reviewer": "reviewer",
                "Test Manager": "tester",
                "Tester": "tester",
                "Customer": "developer",
                "CCB Member": "reviewer",
            }
            mapped_username = fallback_map.get(role_norm, "developer")
            user = db.query(User).filter(User.username == mapped_username).first()

        if user:
            # Dynamically set persona role for the active request context
            if x_role:
                user.role = role_norm
            return user
        else:
            # Ephemeral user object for customer or external roles
            ephemeral = User(
                id=999,
                username=username_val,
                email=f"{username_val}@smartqms.io",
                full_name=x_user or f"Demo {role_norm}",
                role=role_norm,
                is_active=True,
            )
            return ephemeral

    # 2. JWT Bearer token authentication (from header OR query parameter)
    token = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    elif request.query_params.get("token"):
        token = request.query_params.get("token")

    if token:
        if token.startswith("Bearer "):
            token = token[7:].strip()
        token = token.strip()
        if token:
            try:
                payload = decode_access_token(token)
                identifier: str = payload.get("sub")
                if identifier:
                    user = db.query(User).filter(
                        (User.email == identifier) | (User.username == identifier)
                    ).first()

                    if not user:
                        try:
                            user_id = int(payload.get("user_id", -1))
                            user = db.query(User).filter(User.id == user_id).first()
                        except Exception:
                            user = None

                    if user and user.is_active:
                        return user
            except jwt.ExpiredSignatureError:
                pass
            except (jwt.InvalidTokenError, Exception):
                pass

    # 3. Graceful fallback for browser downloads / exports / previews
    # Native browser <a> tag navigations do not attach custom authorization headers.
    path_lower = request.url.path.lower()
    if any(k in path_lower for k in ["/export", "/download", "/preview", "/deliverables"]):
        default_user = (
            db.query(User).filter(User.username == "qamanager").first()
            or db.query(User).filter(User.username == "admin").first()
            or db.query(User).first()
        )
        if default_user:
            return default_user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication token is missing. Please log in or pass X-Role header.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_optional_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
):
    """Optional user dependency for public or semi-public endpoints."""
    from app.models.user import User
    try:
        return get_current_user(request, credentials, db)
    except HTTPException:
        return (
            db.query(User).filter(User.username == "qamanager").first()
            or db.query(User).filter(User.username == "admin").first()
            or db.query(User).first()
        )


def get_current_active_user(current_user=Depends(get_current_user)):
    return current_user


def require_roles(allowed_roles: List[str]):
    """
    Enforces role-based access control (RBAC).
    Data-driven permissions. Unauthorised actions return 403 naming the required roles.
    """
    def role_verifier(current_user=Depends(get_current_user)):
        user_role = current_user.role or "Developer"
        if is_role_authorized(user_role, allowed_roles):
            return current_user

        formatted_roles = ", ".join([f"'{r}'" for r in allowed_roles])
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: Action requires role(s): [{formatted_roles}]. Your role is '{user_role}'."
        )

    return role_verifier
