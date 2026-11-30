from typing import Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Worker, Shift, VerificationAttempt, VerificationSession, FraudAlert
)
from app.core.constants import (
    AccountStatus, EnrollmentStatus, ShiftStatus, AlertStatus
)
from app.schemas.analytics import AnalyticsOverviewResponse

class AnalyticsService:
    @staticmethod
    async def get_overview(db: AsyncSession, org_id: str) -> AnalyticsOverviewResponse:
        # 1. Worker metrics
        total_workers = (await db.execute(
            select(func.count(Worker.id)).where(Worker.organization_id == org_id)
        )).scalar() or 0

        active_workers = (await db.execute(
            select(func.count(Worker.id)).where(
                Worker.organization_id == org_id,
                Worker.account_status == AccountStatus.ACTIVE
            )
        )).scalar() or 0

        enrolled_workers = (await db.execute(
            select(func.count(Worker.id)).where(
                Worker.organization_id == org_id,
                Worker.enrollment_status == EnrollmentStatus.ENROLLED
            )
        )).scalar() or 0

        # 2. Shift metrics
        active_shifts = (await db.execute(
            select(func.count(Shift.id)).where(
                Shift.organization_id == org_id,
                Shift.status == ShiftStatus.ACTIVE
            )
        )).scalar() or 0

        # 3. Verification metrics
        verif_base = select(VerificationAttempt.id, VerificationAttempt.overall_status).join(
            VerificationSession, VerificationAttempt.session_id == VerificationSession.id
        ).join(
            Worker, VerificationSession.worker_id == Worker.id
        ).where(Worker.organization_id == org_id)

        subq = verif_base.subquery()
        total_verifications = (await db.execute(
            select(func.count()).select_from(subq)
        )).scalar() or 0

        passed_verifications = (await db.execute(
            select(func.count()).select_from(subq).where(subq.c.overall_status == "PASSED")
        )).scalar() or 0

        mismatches = (await db.execute(
            select(func.count()).select_from(subq).where(subq.c.overall_status == "SPEAKER_MISMATCH")
        )).scalar() or 0

        deepfakes = (await db.execute(
            select(func.count()).select_from(subq).where(subq.c.overall_status == "SUSPICIOUS_SYNTHETIC")
        )).scalar() or 0

        replays = (await db.execute(
            select(func.count()).select_from(subq).where(subq.c.overall_status == "REPLAY_DETECTED")
        )).scalar() or 0

        failed_verifications = total_verifications - passed_verifications

        # 4. Alert metrics
        open_alerts = (await db.execute(
            select(func.count(FraudAlert.id)).where(
                FraudAlert.organization_id == org_id,
                FraudAlert.status != AlertStatus.RESOLVED
            )
        )).scalar() or 0

        resolved_alerts = (await db.execute(
            select(func.count(FraudAlert.id)).where(
                FraudAlert.organization_id == org_id,
                FraudAlert.status == AlertStatus.RESOLVED
            )
        )).scalar() or 0

        # 5. Success rate
        success_rate = round(
            (passed_verifications / float(total_verifications) * 100.0) if total_verifications > 0 else 100.0,
            2
        )

        fraud_dist = {
            "SPEAKER_MISMATCH": mismatches,
            "SUSPICIOUS_SYNTHETIC": deepfakes,
            "REPLAY_DETECTED": replays
        }

        return AnalyticsOverviewResponse(
            total_workers=total_workers,
            active_workers=active_workers,
            enrolled_workers=enrolled_workers,
            active_shifts=active_shifts,
            total_verifications=total_verifications,
            passed_verifications=passed_verifications,
            failed_verifications=failed_verifications,
            speaker_mismatches=mismatches,
            deepfakes_detected=deepfakes,
            replays_detected=replays,
            open_alerts=open_alerts,
            resolved_alerts=resolved_alerts,
            verification_success_rate_percent=success_rate,
            fraud_distribution=fraud_dist
        )
