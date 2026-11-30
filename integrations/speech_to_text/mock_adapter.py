from typing import Optional
from integrations.speech_to_text.base import BaseSTTAdapter, TranscriptionResult

class MockSTTAdapter(BaseSTTAdapter):
    """
    Deterministic STT Adapter for automated tests and offline execution.
    Can be configured to simulate transcription errors, background noise, or exact phrase matches.
    """

    def __init__(self, forced_text: Optional[str] = None):
        self.forced_text = forced_text

    async def transcribe(
        self,
        audio_bytes: bytes,
        expected_phrase: Optional[str] = None,
        language: str = "en"
    ) -> TranscriptionResult:
        if self.forced_text is not None:
            return TranscriptionResult(
                text=self.forced_text,
                confidence=0.92,
                language=language,
                is_simulated=True
            )

        # Default to expected phrase if provided (simulating a worker speaking correctly)
        spoken_text = expected_phrase if expected_phrase else "blue elephant seven"
        return TranscriptionResult(
            text=spoken_text,
            confidence=0.95,
            language=language,
            is_simulated=True
        )
