from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.alerts import AlertResponse, AlertResolveRequest
from app.schemas.common import BaseResponse
from app.modules.alerts.service import AlertService
from app.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/alerts", tags=["Fraud Alerts"])

@router.get(
    "",
    response_model=BaseResponse[List[AlertResponse]],
    summary="List organization fraud alerts"
)
async def list_alerts(
    status_filter: Optional[str] = Query(default=None),
    severity_filter: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    alerts = await AlertService.list_alerts(
        db, current_user.organization_id, status_filter=status_filter, severity_filter=severity_filter
    )
    return BaseResponse(
        success=True,
        message="Alerts retrieved",
        data=[AlertResponse.model_validate(a) for a in alerts]
    )

@router.get(
    "/{id}",
    response_model=BaseResponse[AlertResponse],
    summary="Get alert details by ID"
)
async def get_alert(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    alert = await AlertService.get_alert(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Alert retrieved",
        data=AlertResponse.model_validate(alert)
    )

@router.post(
    "/{id}/acknowledge",
    response_model=BaseResponse[AlertResponse],
    summary="Acknowledge fraud alert by investigator"
)
async def acknowledge_alert(
    id: str,
    current_user: User = Depends(require_roles("INVESTIGATOR", "SECURITY_ANALYST", "ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    alert = await AlertService.acknowledge_alert(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Alert acknowledged",
        data=AlertResponse.model_validate(alert)
    )

@router.post(
    "/{id}/resolve",
    response_model=BaseResponse[AlertResponse],
    summary="Resolve fraud alert with case notes"
)
async def resolve_alert(
    id: str,
    req: AlertResolveRequest,
    current_user: User = Depends(require_roles("INVESTIGATOR", "SECURITY_ANALYST", "ORGANIZATION_ADMIN", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    alert = await AlertService.resolve_alert(db, current_user.organization_id, id, req.notes)
    return BaseResponse(
        success=True,
        message="Alert resolved",
        data=AlertResponse.model_validate(alert)
    )
