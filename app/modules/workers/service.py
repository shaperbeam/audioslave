from typing import List, Optional, Tuple
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Worker, WorkerConsent, VoiceEnrollment, Shift, VerificationSession
from app.core.constants import AccountStatus, EnrollmentStatus
from app.core.exceptions import DuplicateResourceError, NotFoundError, TenantViolationError, ValidationError
from app.schemas.workers import (
    WorkerCreateRequest, WorkerUpdateRequest, WorkerConsentRequest,
    WorkerResponse, WorkerHistoryResponse, WorkerConsentResponse
)

class WorkerService:
    @staticmethod
    async def create_worker(db: AsyncSession, org_id: str, req: WorkerCreateRequest) -> Worker:
        # Check if external_worker_id exists within the same organization
        stmt = select(Worker).where(
            Worker.organization_id == org_id,
            Worker.external_worker_id == req.external_worker_id
        )
        res = await db.execute(stmt)
        if res.scalar_one_or_none():
            raise DuplicateResourceError(
                f"Worker with external ID '{req.external_worker_id}' already registered in this organization"
            )

        worker = Worker(
            organization_id=org_id,
            external_worker_id=req.external_worker_id,
            name=req.name,
            phone_number=req.phone_number,
            gig_platform=req.gig_platform,
            account_status=AccountStatus.ACTIVE,
            enrollment_status=EnrollmentStatus.NOT_ENROLLED
        )
        db.add(worker)
        await db.commit()
        await db.refresh(worker)
        return worker

    @staticmethod
    async def get_worker(db: AsyncSession, org_id: str, worker_id: str) -> Worker:
        stmt = select(Worker).where(Worker.id == worker_id)
        res = await db.execute(stmt)
        worker = res.scalar_one_or_none()
        if not worker:
            raise NotFoundError("Worker", worker_id)
        if worker.organization_id != org_id:
            raise TenantViolationError("Worker belongs to a different organization tenant")
        return worker

    @staticmethod
    async def list_workers(
        db: AsyncSession,
        org_id: str,
        skip: int = 0,
        limit: int = 50,
        platform: Optional[str] = None
    ) -> Tuple[List[Worker], int]:
        stmt = select(Worker).where(Worker.organization_id == org_id)
        if platform:
            stmt = stmt.where(Worker.gig_platform == platform)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_res = await db.execute(count_stmt)
        total = total_res.scalar() or 0

        stmt = stmt.order_by(Worker.created_at.desc()).offset(skip).limit(limit)
        res = await db.execute(stmt)
        workers = list(res.scalars().all())
        return workers, total

    @staticmethod
    async def update_worker(db: AsyncSession, org_id: str, worker_id: str, req: WorkerUpdateRequest) -> Worker:
        worker = await WorkerService.get_worker(db, org_id, worker_id)
        if req.name is not None:
            worker.name = req.name
        if req.phone_number is not None:
            worker.phone_number = req.phone_number
        if req.account_status is not None:
            worker.account_status = req.account_status

        await db.commit()
        await db.refresh(worker)
        return worker

    @staticmethod
    async def record_consent(
        db: AsyncSession,
        org_id: str,
        worker_id: str,
        req: WorkerConsentRequest,
        ip_address: Optional[str] = None
    ) -> WorkerConsent:
        worker = await WorkerService.get_worker(db, org_id, worker_id)

        consent = WorkerConsent(
            worker_id=worker.id,
            consent_type=req.consent_type,
            is_granted=req.is_granted,
            consent_text=req.consent_text,
            ip_address=ip_address
        )
        db.add(consent)

        # Consent Withdrawal Workflow
        if not req.is_granted:
            # Deactivate all active voice enrollments
            enroll_stmt = select(VoiceEnrollment).where(
                VoiceEnrollment.worker_id == worker.id,
                VoiceEnrollment.is_active == True
            )
            enroll_res = await db.execute(enroll_stmt)
            active_enrollments = list(enroll_res.scalars().all())
            for enr in active_enrollments:
                enr.is_active = False
            worker.enrollment_status = EnrollmentStatus.REVOKED

        await db.commit()
        await db.refresh(consent)
        return consent

    @staticmethod
    async def get_worker_history(db: AsyncSession, org_id: str, worker_id: str) -> WorkerHistoryResponse:
        worker = await WorkerService.get_worker(db, org_id, worker_id)

        # Fetch consents
        c_stmt = select(WorkerConsent).where(WorkerConsent.worker_id == worker.id).order_by(WorkerConsent.timestamp.desc())
        c_res = await db.execute(c_stmt)
        consents = list(c_res.scalars().all())

        # Fetch active enrollment
        e_stmt = select(VoiceEnrollment).where(
            VoiceEnrollment.worker_id == worker.id,
            VoiceEnrollment.is_active == True
        )
        e_res = await db.execute(e_stmt)
        active_enrollment = e_res.scalar_one_or_none()

        # Counts
        enr_count_stmt = select(func.count(VoiceEnrollment.id)).where(VoiceEnrollment.worker_id == worker.id)
        enr_count = (await db.execute(enr_count_stmt)).scalar() or 0

        shift_count_stmt = select(func.count(Shift.id)).where(Shift.worker_id == worker.id)
        shift_count = (await db.execute(shift_count_stmt)).scalar() or 0

        verif_count_stmt = select(func.count(VerificationSession.id)).where(VerificationSession.worker_id == worker.id)
        verif_count = (await db.execute(verif_count_stmt)).scalar() or 0

        return WorkerHistoryResponse(
            worker=WorkerResponse.model_validate(worker),
            active_enrollment_id=active_enrollment.id if active_enrollment else None,
            speaker_id=active_enrollment.provider_speaker_id if active_enrollment else None,
            consents=[WorkerConsentResponse.model_validate(c) for c in consents],
            enrollments_count=enr_count,
            shifts_count=shift_count,
            verifications_count=verif_count
        )

    @staticmethod
    async def delete_worker(db: AsyncSession, org_id: str, worker_id: str) -> None:
        worker = await WorkerService.get_worker(db, org_id, worker_id)
        await db.delete(worker)
        await db.commit()
