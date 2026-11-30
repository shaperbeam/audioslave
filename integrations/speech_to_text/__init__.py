from integrations.speech_to_text.base import BaseSTTAdapter, TranscriptionResult
from integrations.speech_to_text.mock_adapter import MockSTTAdapter
from integrations.speech_to_text.whisper_adapter import WhisperSTTAdapter
from integrations.speech_to_text.real_adapter import RealSpeechRecognitionAdapter

_global_stt_adapter = RealSpeechRecognitionAdapter()

def get_stt_adapter() -> BaseSTTAdapter:
    """Returns the configured Speech-to-Text adapter."""
    return _global_stt_adapter
