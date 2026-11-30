import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import (
    Worker, VoiceEnrollment, VerificationSession, VoiceChallenge,
    VerificationAttempt, ChallengeTranscription, SpeakerVerificationResult,
    DeepfakeDetectionResult, AudioFingerprint, Checkpoint,
    RiskAssessment, RiskRuleTrigger
)
from app.core.constants import (
    VerificationSessionStatus, VerificationStatus, EnrollmentStatus, CheckpointStatus
)
from app.core.exceptions import (
    NotFoundError, ValidationError, PermissionDeniedError, TenantViolationError
)
from app.modules.challenges.generator import ChallengeGenerator
from app.modules.challenges.matcher import ChallengeMatcher
from app.modules.audio.validator import AudioValidator
from app.modules.liveness.anti_replay import AntiReplayService
from app.modules.risk.engine import RiskEngine
from app.modules.alerts.service import AlertService
from app.modules.workers.service import WorkerService
from integrations.detectifai import get_detectifai_client
from integrations.speech_to_text import get_stt_adapter
from app.core.config import settings
from app.schemas.verification import (
    ChallengeRequest, ChallengeResponse, VerificationDetailResponse,
    TranscriptionDetail, SpeakerVerificationDetail, DeepfakeDetectionDetail,
    RiskAssessmentDetail
)

def to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

class VerificationService:
    CHALLENGE_TTL_SECONDS = 60

    @staticmethod
    async def create_verification_challenge(
        db: AsyncSession,
        org_id: str,
        req: ChallengeRequest
    ) -> ChallengeResponse:
        """
        Creates an ephemeral verification session and generates a single-use
        random challenge phrase with a strict time-to-live (TTL).
        """
        worker = await WorkerService.get_worker(db, org_id, req.worker_id)
        if worker.enrollment_status != EnrollmentStatus.ENROLLED:
            raise PermissionDeniedError(
                f"Worker '{worker.name}' has not completed voice enrollment. Current status: {worker.enrollment_status}"
            )

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=VerificationService.CHALLENGE_TTL_SECONDS)
        session_token = f"sess_{secrets.token_urlsafe(32)}"

        session = VerificationSession(
            checkpoint_id=req.checkpoint_id,
            worker_id=worker.id,
            session_token=session_token,
            status=VerificationSessionStatus.ACTIVE,
            created_at=now,
            expires_at=expires_at
        )
        db.add(session)
        await db.flush()

        phrase = ChallengeGenerator.generate_challenge(language=req.language)
        challenge = VoiceChallenge(
            session_id=session.id,
            challenge_phrase=phrase,
            language_code=req.language,
            is_consumed=False,
            created_at=now,
            expires_at=expires_at
        )
        db.add(challenge)
        await db.commit()

        return ChallengeResponse(
            session_id=session.id,
            session_token=session_token,
            challenge_phrase=phrase,
            language=req.language,
            expires_in_seconds=VerificationService.CHALLENGE_TTL_SECONDS,
            expires_at=expires_at
        )

    @staticmethod
    async def submit_verification_audio(
        db: AsyncSession,
        session_token: str,
        audio_bytes: bytes,
        filename: str = "verification.wav",
        client_transcript: Optional[str] = None
    ) -> VerificationDetailResponse:
        """
        Executes the multi-signal verification pipeline:
        1. Validates session token & challenge expiry.
        2. Validates audio format & duration (4-120s).
        3. Transcribes spoken challenge via STT adapter & verifies phrase match.
        4. If challenge fails, halts early (Challenge Mismatch).
        5. If challenge passes, queries Eidos (biometrics) & Aletheia (deepfake).
        6. Persists all signals independently.
        """
        now = datetime.now(timezone.utc)

        # 1. Session lookup
        stmt = select(VerificationSession).where(
            VerificationSession.session_token == session_token
        ).options(
            selectinload(VerificationSession.challenges),
            selectinload(VerificationSession.worker)
        )
        res = await db.execute(stmt)
        session = res.scalar_one_or_none()

        if not session:
            raise NotFoundError("Verification Session", session_token)

        if session.status != VerificationSessionStatus.ACTIVE or now > to_utc(session.expires_at):
            session.status = VerificationSessionStatus.EXPIRED
            await db.commit()
            raise ValidationError("Verification session has expired or is no longer active. Request a new challenge.")

        # 2. Challenge lookup
        active_challenge = None
        for ch in session.challenges:
            if not ch.is_consumed and now <= to_utc(ch.expires_at):
                active_challenge = ch
                break

        if not active_challenge:
            raise ValidationError("Challenge phrase has expired or has already been consumed.")

        active_challenge.is_consumed = True

        # 3. Audio Validation (requires at least 2.0s for challenge verification)
        validation = AudioValidator.validate_wav(audio_bytes, min_duration=2.0)

        # 4. Create Attempt Record
        attempt = VerificationAttempt(
            session_id=session.id,
            attempt_number=1,
            audio_format="WAV",
            file_size_bytes=validation.file_size_bytes,
            duration_seconds=validation.duration_seconds,
            overall_status=VerificationStatus.INCONCLUSIVE
        )
        db.add(attempt)
        await db.flush()

        # 5. Audio Fingerprint & Anti-Replay Liveness Check
        liveness = await AntiReplayService.evaluate_liveness(
            db, attempt.id, audio_bytes, validation
        )

        fingerprint = AudioFingerprint(
            attempt_id=attempt.id,
            sha256_hash=validation.sha256_hash,
            is_duplicate=liveness.is_duplicate
        )
        db.add(fingerprint)

        if liveness.is_duplicate:
            attempt.overall_status = "REPLAY_DETECTED"
            session.status = VerificationSessionStatus.FAILED
            await db.commit()
            await db.refresh(attempt)

            return VerificationDetailResponse(
                verification_id=attempt.id,
                worker_id=session.worker_id,
                session_id=session.id,
                overall_status=attempt.overall_status,
                attempt_number=attempt.attempt_number,
                duration_seconds=attempt.duration_seconds,
                file_size_bytes=attempt.file_size_bytes,
                sha256_hash=validation.sha256_hash,
                transcription=None,
                speaker_verification=None,
                deepfake_detection=None,
                risk_assessment=RiskAssessmentDetail(
                    risk_score=95,
                    risk_category="CRITICAL",
                    recommended_action="FREEZE_SHIFT",
                    triggered_rules=["RULE_REPLAY_DETECTED"]
                ),
                created_at=attempt.created_at
            )

        # 6. STT Transcription & Challenge Matching
        stt_adapter = get_stt_adapter()
        stt_result = await stt_adapter.transcribe(
            audio_bytes,
            expected_phrase=active_challenge.challenge_phrase,
            language=active_challenge.language_code,
            client_transcript=client_transcript
        )

        match_res = ChallengeMatcher.match(
            challenge_phrase=active_challenge.challenge_phrase,
            spoken_text=stt_result.text
        )

        transcription_record = ChallengeTranscription(
            attempt_id=attempt.id,
            transcribed_text=stt_result.text,
            normalized_text=match_res.normalized_spoken,
            match_confidence=match_res.match_confidence,
            word_error_rate=match_res.word_error_rate,
            is_match=match_res.is_match
        )
        db.add(transcription_record)

        # 7. Query DetectifAI Eidos (Biometrics) & Aletheia (Deepfake)
        # Even if challenge phrase mismatch occurs, voice similarity and authenticity are always evaluated
        worker = session.worker
        enr_stmt = select(VoiceEnrollment).where(
            VoiceEnrollment.worker_id == worker.id,
            VoiceEnrollment.is_active == True
        )
        enr_res = await db.execute(enr_stmt)
        active_enrollment = enr_res.scalar_one_or_none()

        if not active_enrollment:
            raise NotFoundError("Active Voice Enrollment for Worker", worker.id)

        detectifai = get_detectifai_client()

        # Engine A: Eidos Speaker Verification
        eidos_res = await detectifai.verify_speaker(
            speaker_id=active_enrollment.provider_speaker_id,
            audio_bytes=audio_bytes
        )
        speaker_record = SpeakerVerificationResult(
            attempt_id=attempt.id,
            provider_speaker_id=eidos_res.speaker_id,
            provider_verdict=eidos_res.verdict.upper(),
            provider_score=eidos_res.match_score,
            is_simulated=eidos_res.is_simulated,
            raw_response=eidos_res.raw_response
        )
        db.add(speaker_record)

        # Engine B: Aletheia Deepfake Detection
        aletheia_res = await detectifai.detect_deepfake(audio_bytes=audio_bytes)
        deepfake_record = DeepfakeDetectionResult(
            attempt_id=attempt.id,
            provider_verdict=aletheia_res.verdict.upper(),
            synthetic_score=aletheia_res.synthetic_score,
            provider_request_id=aletheia_res.request_id,
            is_simulated=aletheia_res.is_simulated,
            raw_response=aletheia_res.raw_response
        )
        db.add(deepfake_record)

        # 8. Synthesize Verification Verdict Across All Signals
        is_synthetic = aletheia_res.verdict.lower() in ["fake", "synthetic"] or aletheia_res.synthetic_score > 0.5
        is_speaker_mismatch = (
            eidos_res.verdict.lower() in ["no_match", "mismatch"]
            or eidos_res.match_score < settings.EIDOS_SIMILARITY_THRESHOLD
        )
        is_challenge_mismatch = not match_res.is_match

        if is_synthetic:
            attempt.overall_status = "SUSPICIOUS_SYNTHETIC"
            session.status = VerificationSessionStatus.FAILED
        elif is_speaker_mismatch:
            attempt.overall_status = "SPEAKER_MISMATCH"
            session.status = VerificationSessionStatus.FAILED
        elif is_challenge_mismatch:
            attempt.overall_status = "CHALLENGE_FAILED"
            session.status = VerificationSessionStatus.FAILED
        else:
            attempt.overall_status = "PASSED"
            session.status = VerificationSessionStatus.COMPLETED

            # Complete checkpoint if linked to this session
            if session.checkpoint_id:
                cp_stmt = select(Checkpoint).where(Checkpoint.id == session.checkpoint_id)
                cp_res = await db.execute(cp_stmt)
                cp = cp_res.scalar_one_or_none()
                if cp:
                    cp.status = CheckpointStatus.COMPLETED
                    cp.completed_at = now

        # 10. Risk Evaluation & Alert Dispatch
        risk_eval = RiskEngine.evaluate(
            challenge_match=match_res.is_match,
            is_duplicate_audio=liveness.is_duplicate,
            eidos_verdict=eidos_res.verdict,
            eidos_score=eidos_res.match_score,
            aletheia_verdict=aletheia_res.verdict,
            aletheia_score=aletheia_res.synthetic_score,
            clipping_detected=liveness.clipping_detected,
            snr_db=liveness.snr_db
        )

        risk_assessment = RiskAssessment(
            attempt_id=attempt.id,
            risk_score=risk_eval.risk_score,
            risk_category=risk_eval.risk_category,
            recommended_action=risk_eval.recommended_action,
            supporting_evidence=risk_eval.supporting_evidence
        )
        db.add(risk_assessment)
        await db.flush()

        for rule in risk_eval.triggered_rules:
            r_trigger = RiskRuleTrigger(
                assessment_id=risk_assessment.id,
                rule_code=rule.rule_code,
                weight=rule.weight,
                description=rule.description
            )
            db.add(r_trigger)

        shift_id = None
        if session.checkpoint_id:
            cp_shift_stmt = select(Checkpoint.shift_id).where(Checkpoint.id == session.checkpoint_id)
            shift_id = (await db.execute(cp_shift_stmt)).scalar()

        await AlertService.create_alert_from_risk(
            db=db,
            org_id=worker.organization_id,
            worker_id=worker.id,
            shift_id=shift_id,
            assessment_id=risk_assessment.id,
            risk_eval=risk_eval
        )

        await db.commit()
        await db.refresh(attempt)

        return VerificationDetailResponse(
            verification_id=attempt.id,
            worker_id=session.worker_id,
            session_id=session.id,
            overall_status=attempt.overall_status,
            attempt_number=attempt.attempt_number,
            duration_seconds=attempt.duration_seconds,
            file_size_bytes=attempt.file_size_bytes,
            sha256_hash=validation.sha256_hash,
            transcription=TranscriptionDetail(
                transcribed_text=transcription_record.transcribed_text,
                normalized_text=transcription_record.normalized_text,
                match_confidence=transcription_record.match_confidence,
                word_error_rate=transcription_record.word_error_rate,
                is_match=transcription_record.is_match
            ),
            speaker_verification=SpeakerVerificationDetail(
                provider_speaker_id=speaker_record.provider_speaker_id,
                provider_verdict=speaker_record.provider_verdict,
                provider_score=speaker_record.provider_score,
                is_simulated=speaker_record.is_simulated
            ),
            deepfake_detection=DeepfakeDetectionDetail(
                provider_verdict=deepfake_record.provider_verdict,
                synthetic_score=deepfake_record.synthetic_score,
                provider_request_id=deepfake_record.provider_request_id,
                is_simulated=deepfake_record.is_simulated
            ),
            risk_assessment=RiskAssessmentDetail(
                risk_score=risk_eval.risk_score,
                risk_category=risk_eval.risk_category,
                recommended_action=risk_eval.recommended_action,
                triggered_rules=[r.rule_code for r in risk_eval.triggered_rules]
            ),
            created_at=attempt.created_at
        )

    @staticmethod
    async def get_verification_details(
        db: AsyncSession,
        org_id: str,
        verification_id: str
    ) -> VerificationDetailResponse:
        stmt = select(VerificationAttempt).where(
            VerificationAttempt.id == verification_id
        ).options(
            selectinload(VerificationAttempt.session).selectinload(VerificationSession.worker),
            selectinload(VerificationAttempt.transcription),
            selectinload(VerificationAttempt.speaker_result),
            selectinload(VerificationAttempt.deepfake_result),
            selectinload(VerificationAttempt.audio_fingerprint)
        )
        res = await db.execute(stmt)
        attempt = res.scalar_one_or_none()

        if not attempt:
            raise NotFoundError("Verification Attempt", verification_id)

        session = attempt.session
        if session.worker.organization_id != org_id:
            raise TenantViolationError("Verification attempt belongs to another organization")

        sha = attempt.audio_fingerprint.sha256_hash if attempt.audio_fingerprint else ""

        transcription_detail = None
        if attempt.transcription:
            transcription_detail = TranscriptionDetail(
                transcribed_text=attempt.transcription.transcribed_text,
                normalized_text=attempt.transcription.normalized_text,
                match_confidence=attempt.transcription.match_confidence,
                word_error_rate=attempt.transcription.word_error_rate,
                is_match=attempt.transcription.is_match
            )

        speaker_detail = None
        if attempt.speaker_result:
            speaker_detail = SpeakerVerificationDetail(
                provider_speaker_id=attempt.speaker_result.provider_speaker_id,
                provider_verdict=attempt.speaker_result.provider_verdict,
                provider_score=attempt.speaker_result.provider_score,
                is_simulated=attempt.speaker_result.is_simulated
            )

        deepfake_detail = None
        if attempt.deepfake_result:
            deepfake_detail = DeepfakeDetectionDetail(
                provider_verdict=attempt.deepfake_result.provider_verdict,
                synthetic_score=attempt.deepfake_result.synthetic_score,
                provider_request_id=attempt.deepfake_result.provider_request_id,
                is_simulated=attempt.deepfake_result.is_simulated
            )

        return VerificationDetailResponse(
            verification_id=attempt.id,
            worker_id=session.worker_id,
            session_id=session.id,
            overall_status=attempt.overall_status,
            attempt_number=attempt.attempt_number,
            duration_seconds=attempt.duration_seconds,
            file_size_bytes=attempt.file_size_bytes,
            sha256_hash=sha,
            transcription=transcription_detail,
            speaker_verification=speaker_detail,
            deepfake_detection=deepfake_detail,
            created_at=attempt.created_at
        )

    @staticmethod
    async def list_worker_verifications(
        db: AsyncSession,
        org_id: str,
        worker_id: str
    ) -> List[VerificationDetailResponse]:
        worker = await WorkerService.get_worker(db, org_id, worker_id)

        stmt = select(VerificationAttempt).join(
            VerificationSession, VerificationAttempt.session_id == VerificationSession.id
        ).where(
            VerificationSession.worker_id == worker.id
        ).options(
            selectinload(VerificationAttempt.session),
            selectinload(VerificationAttempt.transcription),
            selectinload(VerificationAttempt.speaker_result),
            selectinload(VerificationAttempt.deepfake_result),
            selectinload(VerificationAttempt.audio_fingerprint)
        ).order_by(VerificationAttempt.created_at.desc())

        res = await db.execute(stmt)
        attempts = list(res.scalars().all())

        results = []
        for attempt in attempts:
            sha = attempt.audio_fingerprint.sha256_hash if attempt.audio_fingerprint else ""
            tr = None
            if attempt.transcription:
                tr = TranscriptionDetail(
                    transcribed_text=attempt.transcription.transcribed_text,
                    normalized_text=attempt.transcription.normalized_text,
                    match_confidence=attempt.transcription.match_confidence,
                    word_error_rate=attempt.transcription.word_error_rate,
                    is_match=attempt.transcription.is_match
                )
            spk = None
            if attempt.speaker_result:
                spk = SpeakerVerificationDetail(
                    provider_speaker_id=attempt.speaker_result.provider_speaker_id,
                    provider_verdict=attempt.speaker_result.provider_verdict,
                    provider_score=attempt.speaker_result.provider_score,
                    is_simulated=attempt.speaker_result.is_simulated
                )
            df = None
            if attempt.deepfake_result:
                df = DeepfakeDetectionDetail(
                    provider_verdict=attempt.deepfake_result.provider_verdict,
                    synthetic_score=attempt.deepfake_result.synthetic_score,
                    provider_request_id=attempt.deepfake_result.provider_request_id,
                    is_simulated=attempt.deepfake_result.is_simulated
                )

            results.append(VerificationDetailResponse(
                verification_id=attempt.id,
                worker_id=worker.id,
                session_id=attempt.session_id,
                overall_status=attempt.overall_status,
                attempt_number=attempt.attempt_number,
                duration_seconds=attempt.duration_seconds,
                file_size_bytes=attempt.file_size_bytes,
                sha256_hash=sha,
                transcription=tr,
                speaker_verification=spk,
                deepfake_detection=df,
                created_at=attempt.created_at
            ))

        return results
