from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.integrations import (
    PlatformEventRequest, PlatformEventResponse, PlatformConfigResponse
)
from app.schemas.common import BaseResponse
from app.modules.integrations.service import PlatformIntegrationService
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/integrations", tags=["Platform Integrations (Mock)"])

@router.post(
    "/platform/events",
    response_model=BaseResponse[PlatformEventResponse],
    status_code=status.HTTP_200_OK,
    summary="Ingest simulated dispatch webhook from Swiggy, Zomato, Zepto or Urban Company"
)
async def ingest_platform_event(
    req: PlatformEventRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    resp = await PlatformIntegrationService.process_event(
        db, current_user.organization_id, req
    )
    return BaseResponse(
        success=True,
        message="Platform event ingested and processed",
        data=resp
    )

@router.get(
    "/platforms",
    response_model=BaseResponse[List[PlatformConfigResponse]],
    summary="List supported gig platform integrations and mock webhook capabilities"
)
async def list_platforms():
    platforms = PlatformIntegrationService.list_supported_platforms()
    return BaseResponse(
        success=True,
        message="Supported gig platforms retrieved",
        data=platforms
    )
