from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User, Organization
from app.schemas.organizations import (
    OrganizationCreateRequest, OrganizationUpdateRequest, OrganizationResponse,
    ApiKeyCreateRequest, ApiKeyResponse
)
from app.schemas.common import BaseResponse
from app.modules.organizations.service import OrganizationService
from app.core.dependencies import get_current_user, require_roles, get_current_organization

router = APIRouter(prefix="/organizations", tags=["Organizations"])

@router.post(
    "",
    response_model=BaseResponse[OrganizationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization tenant (SUPER_ADMIN only)"
)
async def create_organization(
    req: OrganizationCreateRequest,
    current_user: User = Depends(require_roles("SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    org = await OrganizationService.create_organization(db, req)
    return BaseResponse(
        success=True,
        message="Organization created successfully",
        data=OrganizationResponse.model_validate(org)
    )

@router.get(
    "/me",
    response_model=BaseResponse[OrganizationResponse],
    summary="Retrieve current user's organization profile"
)
async def get_my_organization(
    org: Organization = Depends(get_current_organization)
):
    return BaseResponse(
        success=True,
        message="Organization retrieved",
        data=OrganizationResponse.model_validate(org)
    )

@router.patch(
    "/me",
    response_model=BaseResponse[OrganizationResponse],
    summary="Update current organization settings (ORGANIZATION_ADMIN)"
)
async def update_my_organization(
    req: OrganizationUpdateRequest,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    updated_org = await OrganizationService.update_organization(db, current_user.organization_id, req)
    return BaseResponse(
        success=True,
        message="Organization updated successfully",
        data=OrganizationResponse.model_validate(updated_org)
    )

@router.post(
    "/api-keys",
    response_model=BaseResponse[ApiKeyResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Generate an API key for platform integration"
)
async def create_api_key(
    req: ApiKeyCreateRequest,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    api_key_obj, raw_key = await OrganizationService.create_api_key(db, current_user.organization_id, req)
    resp = ApiKeyResponse(
        id=api_key_obj.id,
        organization_id=api_key_obj.organization_id,
        name=api_key_obj.name,
        prefix=api_key_obj.prefix,
        is_active=api_key_obj.is_active,
        created_at=api_key_obj.created_at,
        expires_at=api_key_obj.expires_at,
        raw_api_key=raw_key
    )
    return BaseResponse(
        success=True,
        message="API key generated successfully. Store raw_api_key safely, it will not be shown again.",
        data=resp
    )

@router.get(
    "/api-keys",
    response_model=BaseResponse[List[ApiKeyResponse]],
    summary="List all API keys for current organization"
)
async def list_api_keys(
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    keys = await OrganizationService.list_api_keys(db, current_user.organization_id)
    resp_list = [
        ApiKeyResponse(
            id=k.id,
            organization_id=k.organization_id,
            name=k.name,
            prefix=k.prefix,
            is_active=k.is_active,
            created_at=k.created_at,
            expires_at=k.expires_at,
            raw_api_key=None
        )
        for k in keys
    ]
    return BaseResponse(
        success=True,
        message="API keys retrieved",
        data=resp_list
    )
