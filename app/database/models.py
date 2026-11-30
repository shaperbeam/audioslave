import uuid
from datetime import datetime, timezone
from typing import Optional, List, Any, Dict
from sqlalchemy import (
    String, Boolean, Integer, Float, DateTime, Text, JSON, ForeignKey, Table, Column
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.core.constants import (
    UserRole, OrganizationStatus, AccountStatus, EnrollmentStatus,
    ShiftStatus, CheckpointStatus, CheckpointTriggerType,
    VerificationSessionStatus, VerificationStatus, RiskCategory,
    RecommendedAction, AlertCategory, AlertSeverity, AlertStatus,
    InvestigationStatus
)

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

# ---------------------------------------------------------------------------
# 5. user_roles Association Table
# ---------------------------------------------------------------------------
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", String(50), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

# ---------------------------------------------------------------------------
# 1. organizations
# ---------------------------------------------------------------------------
class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=OrganizationStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    users: Mapped[List["User"]] = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    api_keys: Mapped[List["OrganizationApiKey"]] = relationship("OrganizationApiKey", back_populates="organization", cascade="all, delete-orphan")
    workers: Mapped[List["Worker"]] = relationship("Worker", back_populates="organization", cascade="all, delete-orphan")
    policies: Mapped[List["VerificationPolicy"]] = relationship("VerificationPolicy", back_populates="organization", cascade="all, delete-orphan")
    alerts: Mapped[List["FraudAlert"]] = relationship("FraudAlert", back_populates="organization", cascade="all, delete-orphan")
    integrations: Mapped[List["PlatformIntegration"]] = relationship("PlatformIntegration", back_populates="organization", cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 2. organization_api_keys
# ---------------------------------------------------------------------------
class OrganizationApiKey(Base):
    __tablename__ = "organization_api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    prefix: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="api_keys")

# ---------------------------------------------------------------------------
# 4. roles
# ---------------------------------------------------------------------------
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

# ---------------------------------------------------------------------------
# 3. users
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="users")
    roles: Mapped[List["Role"]] = relationship("Role", secondary=user_roles, lazy="selectin")

# ---------------------------------------------------------------------------
# 6. workers
# ---------------------------------------------------------------------------
class Worker(Base):
    __tablename__ = "workers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    external_worker_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    gig_platform: Mapped[str] = mapped_column(String(100), default="Swiggy")
    account_status: Mapped[str] = mapped_column(String(50), default=AccountStatus.ACTIVE)
    enrollment_status: Mapped[str] = mapped_column(String(50), default=EnrollmentStatus.NOT_ENROLLED)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="workers")
    consents: Mapped[List["WorkerConsent"]] = relationship("WorkerConsent", back_populates="worker", cascade="all, delete-orphan")
    enrollments: Mapped[List["VoiceEnrollment"]] = relationship("VoiceEnrollment", back_populates="worker", cascade="all, delete-orphan")
    shifts: Mapped[List["Shift"]] = relationship("Shift", back_populates="worker", cascade="all, delete-orphan")
    sessions: Mapped[List["VerificationSession"]] = relationship("VerificationSession", back_populates="worker", cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 7. worker_consents
# ---------------------------------------------------------------------------
class WorkerConsent(Base):
    __tablename__ = "worker_consents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    worker_id: Mapped[str] = mapped_column(String(36), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False)
    consent_type: Mapped[str] = mapped_column(String(100), default="VOICE_BIOMETRICS")
    is_granted: Mapped[bool] = mapped_column(Boolean, default=True)
    consent_text: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    worker: Mapped["Worker"] = relationship("Worker", back_populates="consents")

# ---------------------------------------------------------------------------
# 8. voice_enrollments
# ---------------------------------------------------------------------------
class VoiceEnrollment(Base):
    __tablename__ = "voice_enrollments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    worker_id: Mapped[str] = mapped_column(String(36), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), default="DETECTIFAI_EIDOS")
    provider_speaker_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    audio_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    worker: Mapped["Worker"] = relationship("Worker", back_populates="enrollments")

# ---------------------------------------------------------------------------
# 9. verification_policies
# ---------------------------------------------------------------------------
class VerificationPolicy(Base):
    __tablename__ = "verification_policies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), default="Default Policy")
    checkpoint_interval_minutes: Mapped[int] = mapped_column(Integer, default=120)
    grace_period_minutes: Mapped[int] = mapped_column(Integer, default=15)
    challenge_ttl_seconds: Mapped[int] = mapped_column(Integer, default=60)
    max_missed_checkpoints: Mapped[int] = mapped_column(Integer, default=2)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="policies")

# ---------------------------------------------------------------------------
# 10. shifts
# ---------------------------------------------------------------------------
class Shift(Base):
    __tablename__ = "shifts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    worker_id: Mapped[str] = mapped_column(String(36), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=ShiftStatus.SCHEDULED)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    scheduled_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    worker: Mapped["Worker"] = relationship("Worker", back_populates="shifts")
    checkpoints: Mapped[List["Checkpoint"]] = relationship("Checkpoint", back_populates="shift", cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 11. checkpoints
# ---------------------------------------------------------------------------
class Checkpoint(Base):
    __tablename__ = "checkpoints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    shift_id: Mapped[str] = mapped_column(String(36), ForeignKey("shifts.id", ondelete="CASCADE"), index=True, nullable=False)
    scheduled_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deadline_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(50), default=CheckpointTriggerType.SCHEDULED)
    status: Mapped[str] = mapped_column(String(50), default=CheckpointStatus.PENDING)
    stationary_confirmed: Mapped[bool] = mapped_column(Boolean, default=True)
    location_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    shift: Mapped["Shift"] = relationship("Shift", back_populates="checkpoints")
    session: Mapped[Optional["VerificationSession"]] = relationship("VerificationSession", back_populates="checkpoint", uselist=False)

# ---------------------------------------------------------------------------
# 12. verification_sessions
# ---------------------------------------------------------------------------
class VerificationSession(Base):
    __tablename__ = "verification_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    checkpoint_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("checkpoints.id", ondelete="SET NULL"), nullable=True)
    worker_id: Mapped[str] = mapped_column(String(36), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False)
    session_token: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=VerificationSessionStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    checkpoint: Mapped[Optional["Checkpoint"]] = relationship("Checkpoint", back_populates="session")
    worker: Mapped["Worker"] = relationship("Worker", back_populates="sessions")
    challenges: Mapped[List["VoiceChallenge"]] = relationship("VoiceChallenge", back_populates="session", cascade="all, delete-orphan")
    attempts: Mapped[List["VerificationAttempt"]] = relationship("VerificationAttempt", back_populates="session", cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 13. voice_challenges
# ---------------------------------------------------------------------------
class VoiceChallenge(Base):
    __tablename__ = "voice_challenges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    challenge_phrase: Mapped[str] = mapped_column(String(255), nullable=False)
    language_code: Mapped[str] = mapped_column(String(10), default="en")
    is_consumed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped["VerificationSession"] = relationship("VerificationSession", back_populates="challenges")

# ---------------------------------------------------------------------------
# 14. verification_attempts
# ---------------------------------------------------------------------------
class VerificationAttempt(Base):
    __tablename__ = "verification_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    audio_format: Mapped[str] = mapped_column(String(10), default="WAV")
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    overall_status: Mapped[str] = mapped_column(String(50), default=VerificationStatus.INCONCLUSIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    session: Mapped["VerificationSession"] = relationship("VerificationSession", back_populates="attempts")
    transcription: Mapped[Optional["ChallengeTranscription"]] = relationship("ChallengeTranscription", back_populates="attempt", uselist=False, cascade="all, delete-orphan")
    speaker_result: Mapped[Optional["SpeakerVerificationResult"]] = relationship("SpeakerVerificationResult", back_populates="attempt", uselist=False, cascade="all, delete-orphan")
    deepfake_result: Mapped[Optional["DeepfakeDetectionResult"]] = relationship("DeepfakeDetectionResult", back_populates="attempt", uselist=False, cascade="all, delete-orphan")
    liveness_result: Mapped[Optional["LivenessResult"]] = relationship("LivenessResult", back_populates="attempt", uselist=False, cascade="all, delete-orphan")
    audio_fingerprint: Mapped[Optional["AudioFingerprint"]] = relationship("AudioFingerprint", back_populates="attempt", uselist=False, cascade="all, delete-orphan")
    risk_assessment: Mapped[Optional["RiskAssessment"]] = relationship("RiskAssessment", back_populates="attempt", uselist=False, cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 15. challenge_transcriptions
# ---------------------------------------------------------------------------
class ChallengeTranscription(Base):
    __tablename__ = "challenge_transcriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    transcribed_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    match_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    word_error_rate: Mapped[float] = mapped_column(Float, default=0.0)
    is_match: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="transcription")

# ---------------------------------------------------------------------------
# 16. speaker_verification_results (DetectifAI Eidos)
# ---------------------------------------------------------------------------
class SpeakerVerificationResult(Base):
    __tablename__ = "speaker_verification_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    provider_speaker_id: Mapped[str] = mapped_column(String(255), nullable=False)
    provider_verdict: Mapped[str] = mapped_column(String(50), nullable=False)  # MATCH / NO_MATCH / INCONCLUSIVE
    provider_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_response: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="speaker_result")

# ---------------------------------------------------------------------------
# 17. deepfake_detection_results (DetectifAI Aletheia)
# ---------------------------------------------------------------------------
class DeepfakeDetectionResult(Base):
    __tablename__ = "deepfake_detection_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    provider_verdict: Mapped[str] = mapped_column(String(50), nullable=False)  # REAL / FAKE / SUSPICIOUS
    synthetic_score: Mapped[float] = mapped_column(Float, default=0.0)
    provider_request_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_response: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="deepfake_result")

# ---------------------------------------------------------------------------
# 18. liveness_results
# ---------------------------------------------------------------------------
class LivenessResult(Base):
    __tablename__ = "liveness_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    liveness_verdict: Mapped[str] = mapped_column(String(50), default="PASS")  # PASS / FAIL / INCONCLUSIVE
    replay_probability: Mapped[float] = mapped_column(Float, default=0.0)
    snr_db: Mapped[float] = mapped_column(Float, default=25.0)
    clipping_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="liveness_result")

# ---------------------------------------------------------------------------
# 19. audio_fingerprints
# ---------------------------------------------------------------------------
class AudioFingerprint(Base):
    __tablename__ = "audio_fingerprints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    perceptual_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="audio_fingerprint")

# ---------------------------------------------------------------------------
# 20. risk_assessments
# ---------------------------------------------------------------------------
class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    attempt_id: Mapped[str] = mapped_column(String(36), ForeignKey("verification_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    risk_score: Mapped[int] = mapped_column(Integer, default=0)  # 0 to 100
    risk_category: Mapped[str] = mapped_column(String(50), default=RiskCategory.LOW)
    recommended_action: Mapped[str] = mapped_column(String(50), default=RecommendedAction.ALLOW)
    supporting_evidence: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    attempt: Mapped["VerificationAttempt"] = relationship("VerificationAttempt", back_populates="risk_assessment")
    rule_triggers: Mapped[List["RiskRuleTrigger"]] = relationship("RiskRuleTrigger", back_populates="assessment", cascade="all, delete-orphan")
    alert: Mapped[Optional["FraudAlert"]] = relationship("FraudAlert", back_populates="risk_assessment", uselist=False)

# ---------------------------------------------------------------------------
# 21. risk_rule_triggers
# ---------------------------------------------------------------------------
class RiskRuleTrigger(Base):
    __tablename__ = "risk_rule_triggers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    assessment_id: Mapped[str] = mapped_column(String(36), ForeignKey("risk_assessments.id", ondelete="CASCADE"), index=True, nullable=False)
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, default=0)
    description: Mapped[str] = mapped_column(String(255), nullable=False)

    assessment: Mapped["RiskAssessment"] = relationship("RiskAssessment", back_populates="rule_triggers")

# ---------------------------------------------------------------------------
# 22. fraud_alerts
# ---------------------------------------------------------------------------
class FraudAlert(Base):
    __tablename__ = "fraud_alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    worker_id: Mapped[str] = mapped_column(String(36), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False)
    shift_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("shifts.id", ondelete="SET NULL"), nullable=True)
    risk_assessment_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("risk_assessments.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(50), default=AlertCategory.SPEAKER_MISMATCH)
    severity: Mapped[str] = mapped_column(String(50), default=AlertSeverity.HIGH)
    status: Mapped[str] = mapped_column(String(50), default=AlertStatus.OPEN)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="alerts")
    risk_assessment: Mapped[Optional["RiskAssessment"]] = relationship("RiskAssessment", back_populates="alert")
    investigation_case: Mapped[Optional["InvestigationCase"]] = relationship("InvestigationCase", back_populates="alert", uselist=False)

# ---------------------------------------------------------------------------
# 23. investigation_cases
# ---------------------------------------------------------------------------
class InvestigationCase(Base):
    __tablename__ = "investigation_cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    alert_id: Mapped[str] = mapped_column(String(36), ForeignKey("fraud_alerts.id", ondelete="CASCADE"), index=True, nullable=False)
    assigned_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default=InvestigationStatus.UNDER_REVIEW)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    alert: Mapped["FraudAlert"] = relationship("FraudAlert", back_populates="investigation_case")
    notes: Mapped[List["InvestigationNote"]] = relationship("InvestigationNote", back_populates="case", cascade="all, delete-orphan")

# ---------------------------------------------------------------------------
# 24. investigation_notes
# ---------------------------------------------------------------------------
class InvestigationNote(Base):
    __tablename__ = "investigation_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("investigation_cases.id", ondelete="CASCADE"), index=True, nullable=False)
    author_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    case: Mapped["InvestigationCase"] = relationship("InvestigationCase", back_populates="notes")

# ---------------------------------------------------------------------------
# 25. notifications
# ---------------------------------------------------------------------------
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    channel: Mapped[str] = mapped_column(String(50), default="WEBHOOK")  # WEBHOOK / SMS / PUSH
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="SENT")
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

# ---------------------------------------------------------------------------
# 26. platform_integrations (Mock Platform Config)
# ---------------------------------------------------------------------------
class PlatformIntegration(Base):
    __tablename__ = "platform_integrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False)
    platform_name: Mapped[str] = mapped_column(String(100), nullable=False)  # Swiggy / Zomato / Zepto / Urban Company
    webhook_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="integrations")

# ---------------------------------------------------------------------------
# 27. platform_events (Webhook Ingestion History)
# ---------------------------------------------------------------------------
class PlatformEvent(Base):
    __tablename__ = "platform_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    platform_name: Mapped[str] = mapped_column(String(100), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)  # SHIFT_START / PICKUP_ARRIVAL
    event_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

# ---------------------------------------------------------------------------
# 28. audit_logs & analytics_snapshots
# ---------------------------------------------------------------------------
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    actor_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

class AnalyticsSnapshot(Base):
    __tablename__ = "analytics_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    organization_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True)
    snapshot_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    total_workers: Mapped[int] = mapped_column(Integer, default=0)
    active_shifts: Mapped[int] = mapped_column(Integer, default=0)
    verifications_count: Mapped[int] = mapped_column(Integer, default=0)
    mismatches_count: Mapped[int] = mapped_column(Integer, default=0)
    deepfakes_count: Mapped[int] = mapped_column(Integer, default=0)
    replays_count: Mapped[int] = mapped_column(Integer, default=0)
    metrics_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
