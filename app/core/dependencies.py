from typing import List, Callable
from fastapi import Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.base import get_db
from app.database.models import User, Organization
from app.core.security import decode_token
from app.core.exceptions import AuthenticationError, PermissionDeniedError, NotFoundError

security_scheme = HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Authenticates the user from the Bearer token."""
    if not credentials or not credentials.credentials:
        raise AuthenticationError("Authentication token is missing")

    token = credentials.credentials
    payload = decode_token(token)

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token payload missing subject")

    stmt = select(User).where(User.id == user_id).options(selectinload(User.roles))
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise AuthenticationError("User is inactive or not found")

    return user

def require_roles(*allowed_roles: str) -> Callable:
    """RBAC dependency ensuring user has at least one of the specified roles."""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role_ids = [r.id for r in current_user.roles]
        # Super admin always bypasses specific role checks
        if "SUPER_ADMIN" in user_role_ids:
            return current_user

        if not any(role in user_role_ids for role in allowed_roles):
            raise PermissionDeniedError(
                f"Operation requires one of the following roles: {', '.join(allowed_roles)}"
            )
        return current_user

    return role_checker

async def get_current_organization(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Organization:
    """Retrieves and validates the tenant organization for the current user."""
    stmt = select(Organization).where(Organization.id == current_user.organization_id)
    result = await db.execute(stmt)
    org = result.scalar_one_or_none()
    if not org or org.status != "ACTIVE":
        raise PermissionDeniedError("Organization is inactive or not found")
    return org
