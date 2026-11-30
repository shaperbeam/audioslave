from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Worker, WorkerConsent, VoiceEnrollment
from app.core.constants import EnrollmentStatus
from app.core.exceptions import ValidationError, NotFoundError, PermissionDeniedError
from app.modules.audio.validator import AudioValidator
from app.modules.workers.service import WorkerService
from integrations.detectifai import get_detectifai_client
from app.schemas.enrollment import VoiceEnrollmentResponse

class EnrollmentService:
    @staticmethod
    async def enroll_worker_voice(
        db: AsyncSession,
        org_id: str,
        worker_id: str,
        audio_bytes: bytes,
        filename: str = "enrollment.wav"
    ) -> VoiceEnrollmentResponse:
        """
        Executes complete voice onboarding workflow:
        1. Verifies explicit biometric consent is granted.
        2. Validates WAV headers and 4-120s duration boundaries.
        3. Invokes DetectifAI Eidos (/v1/speakers/enroll).
        4. Re-enrollment workflow: deactivates any existing voiceprint.
        5. Persists enrollment record with provider speaker_id.
        6. Updates worker enrollment status to ENROLLED.
        """
        worker = await WorkerService.get_worker(db, org_id, worker_id)

        # 1. Consent Check: The most recent consent record must exist AND be granted
        consent_stmt = select(WorkerConsent).where(
            WorkerConsent.worker_id == worker.id,
            WorkerConsent.consent_type == "VOICE_BIOMETRICS"
        ).order_by(WorkerConsent.timestamp.desc())
        consent_res = await db.execute(consent_stmt)
        latest_consent = consent_res.scalars().first()

        if not latest_consent or not latest_consent.is_granted:
            raise PermissionDeniedError(
                "Explicit voice biometric consent has not been granted by this worker or has been withdrawn. "
                "DPDP Act requires prior active consent before processing voice recordings."
            )

        # 2. Audio Validation
        validation = AudioValidator.validate_wav(audio_bytes)

        # 3. DetectifAI Eidos API Call
        client = get_detectifai_client()
        speaker_id = f"spk_{worker.id.replace('-', '')[:24]}"
        eidos_res = await client.enroll_speaker(audio_bytes, speaker_id=speaker_id, filename=filename)

        # 4. Re-enrollment Handling: Deactivate prior active enrollments
        prior_stmt = select(VoiceEnrollment).where(
            VoiceEnrollment.worker_id == worker.id,
            VoiceEnrollment.is_active == True
        )
        prior_res = await db.execute(prior_stmt)
        for prior_enr in prior_res.scalars().all():
            prior_enr.is_active = False
            prior_enr.revoked_at = datetime.now(timezone.utc)

        # 5. Persist New Enrollment (Raw audio is NOT stored permanently)
        new_enrollment = VoiceEnrollment(
            worker_id=worker.id,
            provider="DETECTIFAI_EIDOS",
            provider_speaker_id=eidos_res.speaker_id,
            audio_duration_seconds=validation.duration_seconds,
            is_active=True,
            provider_metadata={
                "is_simulated": eidos_res.is_simulated,
                "audio_sha256": validation.sha256_hash,
                "sample_rate": validation.sample_rate,
                "channels": validation.channels
            }
        )
        db.add(new_enrollment)

        # 6. Update Worker Status
        worker.enrollment_status = EnrollmentStatus.ENROLLED
        await db.commit()
        await db.refresh(new_enrollment)

        return VoiceEnrollmentResponse(
            id=new_enrollment.id,
            worker_id=new_enrollment.worker_id,
            provider=new_enrollment.provider,
            provider_speaker_id=new_enrollment.provider_speaker_id,
            audio_duration_seconds=new_enrollment.audio_duration_seconds,
            is_active=new_enrollment.is_active,
            enrolled_at=new_enrollment.enrolled_at,
            revoked_at=new_enrollment.revoked_at,
            is_simulated=eidos_res.is_simulated
        )

    @staticmethod
    async def get_active_enrollment(
        db: AsyncSession,
        org_id: str,
        worker_id: str
    ) -> VoiceEnrollmentResponse:
        worker = await WorkerService.get_worker(db, org_id, worker_id)

        stmt = select(VoiceEnrollment).where(
            VoiceEnrollment.worker_id == worker.id,
            VoiceEnrollment.is_active == True
        )
        res = await db.execute(stmt)
        enrollment = res.scalar_one_or_none()

        if not enrollment:
            raise NotFoundError("Voice Enrollment for Worker", worker_id)

        is_simulated = False
        if enrollment.provider_metadata and enrollment.provider_metadata.get("is_simulated"):
            is_simulated = True

        return VoiceEnrollmentResponse(
            id=enrollment.id,
            worker_id=enrollment.worker_id,
            provider=enrollment.provider,
            provider_speaker_id=enrollment.provider_speaker_id,
            audio_duration_seconds=enrollment.audio_duration_seconds,
            is_active=enrollment.is_active,
            enrolled_at=enrollment.enrolled_at,
            revoked_at=enrollment.revoked_at,
            is_simulated=is_simulated
        )
