from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel

class VoiceEnrollmentResponse(BaseModel):
    id: str
    worker_id: str
    provider: str
    provider_speaker_id: str
    audio_duration_seconds: float
    is_active: bool
    enrolled_at: datetime
    revoked_at: Optional[datetime] = None
    is_simulated: bool = False

    model_config = {"from_attributes": True}
