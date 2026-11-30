import hashlib
import uuid
from typing import Optional
from integrations.detectifai.types import (
    EidosEnrollResponse, EidosVerifyResponse, AletheiaDetectResponse
)

class MockDetectifAIClient:
    """
    Deterministic Mock Provider for DetectifAI models (Eidos & Aletheia).
    Used for local development, offline runs, and automated unit/integration tests.
    Every response explicitly sets `is_simulated = True`.
    """

    def __init__(self):
        self.enrolled_speakers = {}

    async def enroll_speaker(
        self,
        audio_bytes: bytes,
        speaker_id: Optional[str] = None,
        filename: str = "audio.wav",
        **kwargs
    ) -> EidosEnrollResponse:
        """Simulates Eidos speaker enrollment from audio bytes."""
        audio_hash = hashlib.sha256(audio_bytes).hexdigest()[:12]
        spk_id = speaker_id or f"spk_mock_{audio_hash}"
        self.enrolled_speakers[spk_id] = audio_hash

        return EidosEnrollResponse(
            speaker_id=spk_id,
            status="enrolled",
            audio_duration_seconds=round(max(4.0, len(audio_bytes) / 32000.0), 2),
            is_simulated=True,
            raw_response={
                "provider": "DetectifAI Eidos Mock",
                "simulated": True,
                "speaker_id": spk_id
            }
        )

    async def verify_speaker(
        self,
        speaker_id: str,
        audio_bytes: bytes,
        forced_verdict: Optional[str] = None,
        **kwargs
    ) -> EidosVerifyResponse:
        """Simulates Eidos speaker verification."""
        if forced_verdict == "no_match":
            return EidosVerifyResponse(
                speaker_id=speaker_id,
                verdict="no_match",
                match_score=0.18,
                is_simulated=True,
                raw_response={"simulated": True, "verdict": "no_match", "score": 0.18}
            )

        # If audio hash matches enrolled audio or default match
        audio_hash = hashlib.sha256(audio_bytes).hexdigest()[:12]
        enrolled_hash = self.enrolled_speakers.get(speaker_id)

        # High match if same speaker hash, else standard passing score
        if enrolled_hash and enrolled_hash == audio_hash:
            score = 0.96
            verdict = "match"
        else:
            score = 0.88
            verdict = "match"

        return EidosVerifyResponse(
            speaker_id=speaker_id,
            verdict=verdict,
            match_score=score,
            is_simulated=True,
            raw_response={"simulated": True, "verdict": verdict, "score": score}
        )

    async def detect_deepfake(
        self,
        audio_bytes: bytes,
        forced_verdict: Optional[str] = None,
        **kwargs
    ) -> AletheiaDetectResponse:
        """Simulates Aletheia deepfake detection."""
        if forced_verdict == "fake":
            return AletheiaDetectResponse(
                verdict="fake",
                synthetic_score=0.94,
                request_id=f"req_mock_{uuid.uuid4().hex[:8]}",
                is_simulated=True,
                raw_response={"simulated": True, "verdict": "fake", "score": 0.94}
            )

        return AletheiaDetectResponse(
            verdict="real",
            synthetic_score=0.03,
            request_id=f"req_mock_{uuid.uuid4().hex[:8]}",
            is_simulated=True,
            raw_response={"simulated": True, "verdict": "real", "score": 0.03}
        )
