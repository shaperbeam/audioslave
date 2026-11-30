import pytest
import io
import wave
import struct
import math
from app.modules.audio.validator import AudioValidator
from app.core.exceptions import ValidationError

def create_pcm_wav(duration: float, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        n_samples = int(duration * sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            val = int(8000 * math.sin(2 * math.pi * 440 * (i / sample_rate)))
            frames.extend(struct.pack("<h", val))
        wav.writeframes(frames)
    return buf.getvalue()

def test_valid_audio_validation():
    wav_bytes = create_pcm_wav(duration=5.5)
    result = AudioValidator.validate_wav(wav_bytes)
    assert result.duration_seconds == 5.5
    assert result.channels == 1
    assert result.sample_rate == 16000
    assert len(result.sha256_hash) == 64

def test_audio_too_short():
    short_wav = create_pcm_wav(duration=2.0)
    with pytest.raises(ValidationError) as exc:
        AudioValidator.validate_wav(short_wav, min_duration=4.0)
    assert "below the minimum required duration" in str(exc.value.detail)

def test_corrupted_header():
    with pytest.raises(ValidationError) as exc:
        AudioValidator.validate_wav(b"NOT_A_WAV_HEADER_DATA_123456789012345678901234567890")
    assert "Must be a standard PCM WAV container" in str(exc.value.detail)
