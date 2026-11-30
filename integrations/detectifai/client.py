import httpx
import uuid
from typing import Optional, Dict, Any
from app.core.config import settings
from app.core.exceptions import GigGuardException
from integrations.detectifai.types import (
    EidosEnrollResponse, EidosVerifyResponse, AletheiaDetectResponse
)

class DetectifAIError(GigGuardException):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(status_code=status_code, detail=f"DetectifAI Provider Error: {message}")

class RealDetectifAIClient:
    """
    Live Production Client for DetectifAI models (Eidos & Aletheia).
    Interacts directly with https://platform.detectif.ai/v1/ via REST endpoints.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        eidos_api_key: Optional[str] = None,
        aletheia_api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 15.0
    ):
        self.api_key = api_key or settings.DETECTIF_API_KEY
        self.eidos_api_key = eidos_api_key or settings.EIDOS_API_KEY or self.api_key
        self.aletheia_api_key = aletheia_api_key or settings.ALETHEIA_API_KEY or self.api_key
        self.base_url = (base_url or settings.DETECTIF_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.headers = {"Authorization": f"Bearer {self.api_key}"}
        self.eidos_headers = {"Authorization": f"Bearer {self.eidos_api_key}"}
        self.aletheia_headers = {"Authorization": f"Bearer {self.aletheia_api_key}"}

    async def enroll_speaker(
        self,
        audio_bytes: bytes,
        speaker_id: Optional[str] = None,
        filename: str = "enroll.wav"
    ) -> EidosEnrollResponse:
        """Calls POST /v1/speakers/enroll to register a speaker voiceprint."""
        url = f"{self.base_url}/speakers/enroll"
        files = {"file": (filename, audio_bytes, "audio/wav")}
        spk_id = speaker_id or f"spk_{uuid.uuid4().hex[:24]}"
        form_data = {"speaker_id": spk_id}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, headers=self.eidos_headers, files=files, data=form_data)
            except httpx.RequestError as exc:
                raise DetectifAIError(f"Connection failure during Eidos enrollment: {str(exc)}")

            if response.status_code not in (200, 201):
                raise DetectifAIError(
                    f"Eidos enrollment failed (HTTP {response.status_code}): {response.text}",
                    status_code=502
                )

            data = response.json()
            returned_speaker_id = data.get("speaker_id") or spk_id
            return EidosEnrollResponse(
                speaker_id=returned_speaker_id,
                status=data.get("status", "enrolled"),
                audio_duration_seconds=float(data.get("audio_duration_seconds") or 0.0),
                is_simulated=False,
                raw_response=data
            )

    async def verify_speaker(
        self,
        speaker_id: str,
        audio_bytes: bytes,
        filename: str = "verify.wav"
    ) -> EidosVerifyResponse:
        """Calls POST /v1/speakers/verify to verify a speaker voiceprint."""
        url = f"{self.base_url}/speakers/verify"
        files = {"file": (filename, audio_bytes, "audio/wav")}
        form_data = {"speaker_id": speaker_id}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, headers=self.eidos_headers, files=files, data=form_data)
            except httpx.RequestError as exc:
                raise DetectifAIError(f"Connection failure during Eidos verification: {str(exc)}")

            if response.status_code != 200:
                raise DetectifAIError(
                    f"Eidos verification failed (HTTP {response.status_code}): {response.text}",
                    status_code=502
                )

            data = response.json()
            res = data.get("result", {})
            decision = res.get("decision") or res.get("verdict") or data.get("decision") or data.get("verdict") or "no_match"
            sim = None
            if isinstance(res, dict):
                sim = res.get("similarity") or res.get("score") or res.get("match_score")
            if sim is None:
                sim = data.get("similarity") or data.get("score") or data.get("match_score")
            similarity = float(sim) if sim is not None else 0.0

            return EidosVerifyResponse(
                speaker_id=speaker_id,
                verdict=str(decision).lower(),
                match_score=similarity,
                is_simulated=False,
                raw_response=data
            )

    async def detect_deepfake(self, audio_bytes: bytes, filename: str = "check.wav") -> AletheiaDetectResponse:
        """Calls POST /v1/deepfake/detect to determine audio authenticity and synthetic score."""
        url = f"{self.base_url}/deepfake/detect"
        files = {"file": (filename, audio_bytes, "audio/wav")}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(url, headers=self.aletheia_headers, files=files)
            except httpx.RequestError as exc:
                raise DetectifAIError(f"Connection failure during Aletheia detection: {str(exc)}")

            if response.status_code != 200:
                raise DetectifAIError(
                    f"Aletheia detection failed (HTTP {response.status_code}): {response.text}",
                    status_code=502
                )

            data = response.json()
            res = data.get("result", {})
            verdict = res.get("verdict") or res.get("label") or data.get("verdict", "real")
            synthetic_score = res.get("score") if "score" in res else data.get("synthetic_score", 0.0)

            return AletheiaDetectResponse(
                verdict=verdict,
                synthetic_score=float(synthetic_score or 0.0),
                request_id=data.get("request_id"),
                is_simulated=False,
                raw_response=data
            )
