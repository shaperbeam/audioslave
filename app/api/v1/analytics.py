from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.analytics import AnalyticsOverviewResponse
from app.schemas.common import BaseResponse
from app.modules.analytics.service import AnalyticsService
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])

@router.get(
    "/overview",
    response_model=BaseResponse[AnalyticsOverviewResponse],
    summary="Retrieve tenant dashboard overview metrics"
)
async def get_analytics_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    overview = await AnalyticsService.get_overview(db, current_user.organization_id)
    return BaseResponse(
        success=True,
        message="Analytics overview retrieved",
        data=overview
    )

@router.get(
    "/fraud",
    response_model=BaseResponse[dict],
    summary="Retrieve fraud distribution statistics"
)
async def get_fraud_analytics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    overview = await AnalyticsService.get_overview(db, current_user.organization_id)
    return BaseResponse(
        success=True,
        message="Fraud analytics retrieved",
        data=overview.fraud_distribution
    )

@router.get(
    "/verifications",
    response_model=BaseResponse[dict],
    summary="Retrieve verification attempts breakdown and success rate"
)
async def get_verification_analytics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    overview = await AnalyticsService.get_overview(db, current_user.organization_id)
    return BaseResponse(
        success=True,
        message="Verification analytics retrieved",
        data={
            "total_verifications": overview.total_verifications,
            "passed_verifications": overview.passed_verifications,
            "failed_verifications": overview.failed_verifications,
            "success_rate_percent": overview.verification_success_rate_percent
        }
    )

@router.get(
    "/shifts",
    response_model=BaseResponse[dict],
    summary="Retrieve workforce shift metrics"
)
async def get_shift_analytics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    overview = await AnalyticsService.get_overview(db, current_user.organization_id)
    return BaseResponse(
        success=True,
        message="Shift analytics retrieved",
        data={
            "active_shifts": overview.active_shifts,
            "total_workers": overview.total_workers,
            "active_workers": overview.active_workers,
            "enrolled_workers": overview.enrolled_workers
        }
    )
