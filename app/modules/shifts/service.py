from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Shift, Checkpoint, VerificationPolicy, Worker
from app.core.constants import ShiftStatus, CheckpointStatus, CheckpointTriggerType
from app.core.exceptions import (
    NotFoundError, ValidationError, TenantViolationError, PermissionDeniedError
)
from app.modules.workers.service import WorkerService
from app.schemas.shifts import (
    ShiftCreateRequest, ShiftResponse, CheckpointResponse, CheckpointTriggerRequest
)

def to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

class ShiftService:
    @staticmethod
    async def create_shift(
        db: AsyncSession,
        org_id: str,
        req: ShiftCreateRequest
    ) -> ShiftResponse:
        worker = await WorkerService.get_worker(db, org_id, req.worker_id)
        now = datetime.now(timezone.utc)

        scheduled_start = req.scheduled_start or now
        scheduled_end = req.scheduled_end or (scheduled_start + timedelta(hours=8))

        # Lookup organization's verification policy for interval configuration
        policy_stmt = select(VerificationPolicy).where(
            VerificationPolicy.organization_id == org_id,
            VerificationPolicy.is_active == True
        )
        policy_res = await db.execute(policy_stmt)
        policy = policy_res.scalars().first()

        interval_mins = req.checkpoint_interval_minutes or (policy.checkpoint_interval_minutes if policy else 120)
        grace_mins = policy.grace_period_minutes if policy else 15

        shift = Shift(
            organization_id=org_id,
            worker_id=worker.id,
            status=ShiftStatus.SCHEDULED,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_end
        )
        db.add(shift)
        await db.flush()

        # Pre-schedule first shift checkpoint
        first_checkpoint = Checkpoint(
            shift_id=shift.id,
            scheduled_time=scheduled_start,
            deadline_time=scheduled_start + timedelta(minutes=grace_mins),
            trigger_type=CheckpointTriggerType.SCHEDULED,
            status=CheckpointStatus.PENDING,
            stationary_confirmed=True,
            location_label="Shift Start Base Hub"
        )
        db.add(first_checkpoint)
        await db.commit()
        await db.refresh(shift)

        return ShiftResponse(
            id=shift.id,
            organization_id=shift.organization_id,
            worker_id=shift.worker_id,
            status=shift.status,
            scheduled_start=shift.scheduled_start,
            scheduled_end=shift.scheduled_end,
            started_at=shift.started_at,
            completed_at=shift.completed_at,
            checkpoints_count=1
        )

    @staticmethod
    async def start_shift(db: AsyncSession, org_id: str, shift_id: str) -> ShiftResponse:
        stmt = select(Shift).where(Shift.id == shift_id).options(selectinload(Shift.checkpoints))
        res = await db.execute(stmt)
        shift = res.scalar_one_or_none()

        if not shift:
            raise NotFoundError("Shift", shift_id)
        if shift.organization_id != org_id:
            raise TenantViolationError("Shift belongs to a different organization")

        if shift.status == ShiftStatus.ACTIVE:
            return ShiftResponse(
                id=shift.id,
                organization_id=shift.organization_id,
                worker_id=shift.worker_id,
                status=shift.status,
                scheduled_start=shift.scheduled_start,
                scheduled_end=shift.scheduled_end,
                started_at=shift.started_at,
                completed_at=shift.completed_at,
                checkpoints_count=len(shift.checkpoints)
            )

        shift.status = ShiftStatus.ACTIVE
        shift.started_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(shift)

        return ShiftResponse(
            id=shift.id,
            organization_id=shift.organization_id,
            worker_id=shift.worker_id,
            status=shift.status,
            scheduled_start=shift.scheduled_start,
            scheduled_end=shift.scheduled_end,
            started_at=shift.started_at,
            completed_at=shift.completed_at,
            checkpoints_count=len(shift.checkpoints)
        )

    @staticmethod
    async def complete_shift(db: AsyncSession, org_id: str, shift_id: str) -> ShiftResponse:
        stmt = select(Shift).where(Shift.id == shift_id).options(selectinload(Shift.checkpoints))
        res = await db.execute(stmt)
        shift = res.scalar_one_or_none()

        if not shift:
            raise NotFoundError("Shift", shift_id)
        if shift.organization_id != org_id:
            raise TenantViolationError("Shift belongs to a different organization")

        shift.status = ShiftStatus.COMPLETED
        shift.completed_at = datetime.now(timezone.utc)

        # Mark any remaining pending checkpoints as completed/cancelled
        for cp in shift.checkpoints:
            if cp.status == CheckpointStatus.PENDING:
                cp.status = CheckpointStatus.COMPLETED
                cp.completed_at = shift.completed_at

        await db.commit()
        await db.refresh(shift)

        return ShiftResponse(
            id=shift.id,
            organization_id=shift.organization_id,
            worker_id=shift.worker_id,
            status=shift.status,
            scheduled_start=shift.scheduled_start,
            scheduled_end=shift.scheduled_end,
            started_at=shift.started_at,
            completed_at=shift.completed_at,
            checkpoints_count=len(shift.checkpoints)
        )

    @staticmethod
    async def trigger_stationary_checkpoint(
        db: AsyncSession,
        org_id: str,
        shift_id: str,
        req: CheckpointTriggerRequest
    ) -> CheckpointResponse:
        """
        Creates an immediate checkpoint triggered by stationary events (e.g. restaurant order pickup).
        Enforces stationary verification safety so riders never verify while driving.
        """
        stmt = select(Shift).where(Shift.id == shift_id)
        res = await db.execute(stmt)
        shift = res.scalar_one_or_none()

        if not shift:
            raise NotFoundError("Shift", shift_id)
        if shift.organization_id != org_id:
            raise TenantViolationError("Shift belongs to a different organization")
        if shift.status != ShiftStatus.ACTIVE:
            raise ValidationError(f"Cannot trigger checkpoint on a shift with status '{shift.status}'. Shift must be ACTIVE.")

        if not req.stationary_confirmed:
            raise ValidationError("Road Safety Violation: Checkpoint verification is strictly permitted only when stationary.")

        now = datetime.now(timezone.utc)
        checkpoint = Checkpoint(
            shift_id=shift.id,
            scheduled_time=now,
            deadline_time=now + timedelta(minutes=10),
            trigger_type=req.trigger_type,
            status=CheckpointStatus.PENDING,
            stationary_confirmed=req.stationary_confirmed,
            location_label=req.location_label
        )
        db.add(checkpoint)
        await db.commit()
        await db.refresh(checkpoint)

        return CheckpointResponse.model_validate(checkpoint)

    @staticmethod
    async def get_shift_checkpoints(
        db: AsyncSession,
        org_id: str,
        shift_id: str
    ) -> List[CheckpointResponse]:
        stmt = select(Shift).where(Shift.id == shift_id)
        res = await db.execute(stmt)
        shift = res.scalar_one_or_none()

        if not shift:
            raise NotFoundError("Shift", shift_id)
        if shift.organization_id != org_id:
            raise TenantViolationError("Shift belongs to a different organization")

        cp_stmt = select(Checkpoint).where(
            Checkpoint.shift_id == shift_id
        ).order_by(Checkpoint.scheduled_time.asc())
        cp_res = await db.execute(cp_stmt)
        checkpoints = list(cp_res.scalars().all())

        return [CheckpointResponse.model_validate(cp) for cp in checkpoints]
