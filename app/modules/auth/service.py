import uuid
from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import User, Organization, Role, generate_uuid
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.exceptions import AuthenticationError, DuplicateResourceError, NotFoundError, ValidationError
from app.schemas.auth import UserRegisterRequest, UserLoginRequest, TokenResponse, UserResponse
from app.core.config import settings

class AuthService:
    @staticmethod
    async def register_user(db: AsyncSession, req: UserRegisterRequest) -> UserResponse:
        # Check if email exists
        stmt = select(User).where(User.email == req.email)
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise DuplicateResourceError(f"User with email '{req.email}' already exists")

        # Resolve or create organization
        org_id = None
        if req.organization_slug:
            org_stmt = select(Organization).where(Organization.slug == req.organization_slug)
            org_res = await db.execute(org_stmt)
            org = org_res.scalar_one_or_none()
            if not org:
                raise NotFoundError("Organization", req.organization_slug)
            org_id = org.id
        elif req.organization_name:
            slug = req.organization_name.lower().replace(" ", "-")
            new_org = Organization(name=req.organization_name, slug=slug)
            db.add(new_org)
            await db.flush()
            org_id = new_org.id
        else:
            # Default to master demo organization
            default_org_stmt = select(Organization).where(Organization.slug == "default-org")
            default_org_res = await db.execute(default_org_stmt)
            default_org = default_org_res.scalar_one_or_none()
            if not default_org:
                default_org = Organization(name="Default Organization", slug="default-org")
                db.add(default_org)
                await db.flush()
            org_id = default_org.id

        # Resolve roles
        user_roles: List[Role] = []
        for role_id in req.roles:
            role_stmt = select(Role).where(Role.id == role_id)
            role_res = await db.execute(role_stmt)
            role_obj = role_res.scalar_one_or_none()
            if not role_obj:
                role_obj = Role(id=role_id, description=f"Role {role_id}")
                db.add(role_obj)
                await db.flush()
            user_roles.append(role_obj)

        new_user = User(
            organization_id=org_id,
            email=req.email,
            password_hash=hash_password(req.password),
            full_name=req.full_name,
            is_active=True,
            roles=user_roles
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        return UserResponse(
            id=new_user.id,
            organization_id=new_user.organization_id,
            email=new_user.email,
            full_name=new_user.full_name,
            is_active=new_user.is_active,
            roles=[r.id for r in new_user.roles]
        )

    @staticmethod
    async def authenticate_user(db: AsyncSession, req: UserLoginRequest) -> TokenResponse:
        stmt = select(User).where(User.email == req.email).options(selectinload(User.roles))
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()

        if not user or not verify_password(req.password, user.password_hash):
            raise AuthenticationError("Invalid email or password")

        if not user.is_active:
            raise AuthenticationError("User account is inactive")

        role_ids = [r.id for r in user.roles]
        token_payload = {
            "sub": user.id,
            "org_id": user.organization_id,
            "email": user.email,
            "roles": role_ids
        }

        access_token = create_access_token(token_payload)
        refresh_token = create_refresh_token(token_payload)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            user_id=user.id,
            organization_id=user.organization_id,
            roles=role_ids
        )

    @staticmethod
    async def refresh_access_token(db: AsyncSession, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise AuthenticationError("Invalid token type for refresh")

        user_id = payload.get("sub")
        stmt = select(User).where(User.id == user_id).options(selectinload(User.roles))
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()

        if not user or not user.is_active:
            raise AuthenticationError("User is inactive or not found")

        role_ids = [r.id for r in user.roles]
        new_payload = {
            "sub": user.id,
            "org_id": user.organization_id,
            "email": user.email,
            "roles": role_ids
        }

        new_access_token = create_access_token(new_payload)
        new_refresh_token = create_refresh_token(new_payload)

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            user_id=user.id,
            organization_id=user.organization_id,
            roles=role_ids
        )
