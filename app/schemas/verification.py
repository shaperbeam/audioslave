from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

class ChallengeRequest(BaseModel):
    worker_id: str
    checkpoint_id: Optional[str] = None
    language: str = Field(default="en", max_length=10)

class ChallengeResponse(BaseModel):
    session_id: str
    session_token: str
    challenge_phrase: str
    language: str
    expires_in_seconds: int
    expires_at: datetime

class TranscriptionDetail(BaseModel):
    transcribed_text: str
    normalized_text: str
    match_confidence: float
    word_error_rate: float
    is_match: bool

class SpeakerVerificationDetail(BaseModel):
    provider_speaker_id: str
    provider_verdict: str  # MATCH / NO_MATCH / INCONCLUSIVE
    provider_score: float
    is_simulated: bool

class DeepfakeDetectionDetail(BaseModel):
    provider_verdict: str  # REAL / FAKE / SUSPICIOUS
    synthetic_score: float
    provider_request_id: Optional[str]
    is_simulated: bool

class RiskAssessmentDetail(BaseModel):
    risk_score: int
    risk_category: str
    recommended_action: str
    triggered_rules: List[str] = []

class VerificationDetailResponse(BaseModel):
    verification_id: str
    worker_id: str
    session_id: str
    overall_status: str  # PASSED / FAILED / SUSPICIOUS_SYNTHETIC / SPEAKER_MISMATCH / CHALLENGE_FAILED
    attempt_number: int
    duration_seconds: float
    file_size_bytes: int
    sha256_hash: str
    transcription: Optional[TranscriptionDetail] = None
    speaker_verification: Optional[SpeakerVerificationDetail] = None
    deepfake_detection: Optional[DeepfakeDetectionDetail] = None
    risk_assessment: Optional[RiskAssessmentDetail] = None
    created_at: datetime

    model_config = {"from_attributes": True}
