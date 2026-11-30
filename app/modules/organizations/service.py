import secrets
import hashlib
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Organization, OrganizationApiKey, VerificationPolicy
from app.core.exceptions import DuplicateResourceError, NotFoundError, PermissionDeniedError
from app.schemas.organizations import OrganizationCreateRequest, OrganizationUpdateRequest, ApiKeyCreateRequest

class OrganizationService:
    @staticmethod
    async def create_organization(db: AsyncSession, req: OrganizationCreateRequest) -> Organization:
        stmt = select(Organization).where(Organization.slug == req.slug)
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise DuplicateResourceError(f"Organization with slug '{req.slug}' already exists")

        org = Organization(name=req.name, slug=req.slug)
        db.add(org)
        await db.flush()

        # Create default verification policy for this organization
        default_policy = VerificationPolicy(
            organization_id=org.id,
            name="Standard Gig Shift Policy",
            checkpoint_interval_minutes=120,
            grace_period_minutes=15,
            challenge_ttl_seconds=60,
            max_missed_checkpoints=2
        )
        db.add(default_policy)
        await db.commit()
        await db.refresh(org)
        return org

    @staticmethod
    async def get_organization_by_id(db: AsyncSession, org_id: str) -> Organization:
        stmt = select(Organization).where(Organization.id == org_id)
        res = await db.execute(stmt)
        org = res.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organization", org_id)
        return org

    @staticmethod
    async def update_organization(db: AsyncSession, org_id: str, req: OrganizationUpdateRequest) -> Organization:
        org = await OrganizationService.get_organization_by_id(db, org_id)
        if req.name is not None:
            org.name = req.name
        if req.status is not None:
            org.status = req.status
        await db.commit()
        await db.refresh(org)
        return org

    @staticmethod
    async def create_api_key(db: AsyncSession, org_id: str, req: ApiKeyCreateRequest) -> tuple[OrganizationApiKey, str]:
        # Generate raw key: gg_live_32chars
        raw_token = secrets.token_urlsafe(32)
        raw_key = f"gg_live_{raw_token}"
        prefix = raw_key[:12]
        key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

        expires_at = None
        if req.expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=req.expires_in_days)

        api_key = OrganizationApiKey(
            organization_id=org_id,
            name=req.name,
            key_hash=key_hash,
            prefix=prefix,
            is_active=True,
            expires_at=expires_at
        )
        db.add(api_key)
        await db.commit()
        await db.refresh(api_key)
        return api_key, raw_key

    @staticmethod
    async def list_api_keys(db: AsyncSession, org_id: str) -> List[OrganizationApiKey]:
        stmt = select(OrganizationApiKey).where(OrganizationApiKey.organization_id == org_id)
        res = await db.execute(stmt)
        return list(res.scalars().all())
