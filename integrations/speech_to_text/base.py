from abc import ABC, abstractmethod
from typing import Optional
from pydantic import BaseModel

class TranscriptionResult(BaseModel):
    text: str
    confidence: float = 1.0
    language: str = "en"
    is_simulated: bool = False

class BaseSTTAdapter(ABC):
    @abstractmethod
    async def transcribe(
        self,
        audio_bytes: bytes,
        expected_phrase: Optional[str] = None,
        language: str = "en"
    ) -> TranscriptionResult:
        """Transcribes audio bytes to text."""
        pass
