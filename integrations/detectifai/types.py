from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class EidosEnrollResponse(BaseModel):
    speaker_id: str
    status: str = "enrolled"
    audio_duration_seconds: float = Field(default=0.0)
    is_simulated: bool = False
    raw_response: Optional[Dict[str, Any]] = None

class EidosVerifyResponse(BaseModel):
    speaker_id: str
    verdict: str  # "match" or "no_match"
    match_score: float
    is_simulated: bool = False
    raw_response: Optional[Dict[str, Any]] = None

class AletheiaDetectResponse(BaseModel):
    verdict: str  # "real", "fake", or "suspicious"
    synthetic_score: float
    request_id: Optional[str] = None
    is_simulated: bool = False
    raw_response: Optional[Dict[str, Any]] = None
