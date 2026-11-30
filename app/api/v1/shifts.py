from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.base import get_db
from app.database.models import User, Shift
from app.schemas.shifts import (
    ShiftCreateRequest, ShiftResponse, CheckpointResponse, CheckpointTriggerRequest
)
from app.schemas.common import BaseResponse
from app.modules.shifts.service import ShiftService
from app.core.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/shifts", tags=["Shift Management"])

@router.post(
    "",
    response_model=BaseResponse[ShiftResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a new shift for a gig worker"
)
async def create_shift(
    req: ShiftCreateRequest,
    current_user: User = Depends(require_roles("ORGANIZATION_ADMIN", "PLATFORM_OPERATOR", "SUPER_ADMIN")),
    db: AsyncSession = Depends(get_db)
):
    shift = await ShiftService.create_shift(db, current_user.organization_id, req)
    return BaseResponse(
        success=True,
        message="Shift scheduled successfully",
        data=shift
    )

@router.get(
    "",
    response_model=BaseResponse[List[ShiftResponse]],
    summary="List organization shifts with worker and status filters"
)
async def list_shifts(
    worker_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Shift).where(Shift.organization_id == current_user.organization_id)
    if worker_id:
        stmt = stmt.where(Shift.worker_id == worker_id)
    if status_filter:
        stmt = stmt.where(Shift.status == status_filter)

    stmt = stmt.order_by(Shift.scheduled_start.desc())
    res = await db.execute(stmt)
    shifts = list(res.scalars().all())

    items = [
        ShiftResponse(
            id=s.id,
            organization_id=s.organization_id,
            worker_id=s.worker_id,
            status=s.status,
            scheduled_start=s.scheduled_start,
            scheduled_end=s.scheduled_end,
            started_at=s.started_at,
            completed_at=s.completed_at,
            checkpoints_count=0
        )
        for s in shifts
    ]
    return BaseResponse(
        success=True,
        message="Shifts retrieved",
        data=items
    )

@router.post(
    "/{id}/start",
    response_model=BaseResponse[ShiftResponse],
    summary="Activate shift when worker logs in"
)
async def start_shift(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    shift = await ShiftService.start_shift(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Shift activated",
        data=shift
    )

@router.post(
    "/{id}/complete",
    response_model=BaseResponse[ShiftResponse],
    summary="Gracefully complete an active shift"
)
async def complete_shift(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    shift = await ShiftService.complete_shift(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Shift completed",
        data=shift
    )

@router.get(
    "/{id}/checkpoints",
    response_model=BaseResponse[List[CheckpointResponse]],
    summary="List all checkpoints for a shift"
)
async def list_checkpoints(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    checkpoints = await ShiftService.get_shift_checkpoints(db, current_user.organization_id, id)
    return BaseResponse(
        success=True,
        message="Checkpoints retrieved",
        data=checkpoints
    )

@router.post(
    "/{id}/checkpoints/trigger",
    response_model=BaseResponse[CheckpointResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Trigger stationary checkpoint (e.g. at restaurant pickup or dark store)"
)
async def trigger_stationary_checkpoint(
    id: str,
    req: CheckpointTriggerRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    cp = await ShiftService.trigger_stationary_checkpoint(
        db, current_user.organization_id, id, req
    )
    return BaseResponse(
        success=True,
        message="Stationary checkpoint created",
        data=cp
    )
