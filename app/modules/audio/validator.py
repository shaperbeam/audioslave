import io
import wave
import hashlib
from typing import Tuple, Dict, Any
from app.core.exceptions import ValidationError

class AudioValidationResult:
    def __init__(
        self,
        duration_seconds: float,
        sample_rate: int,
        channels: int,
        sample_width_bytes: int,
        sha256_hash: str,
        file_size_bytes: int
    ):
        self.duration_seconds = duration_seconds
        self.sample_rate = sample_rate
        self.channels = channels
        self.sample_width_bytes = sample_width_bytes
        self.sha256_hash = sha256_hash
        self.file_size_bytes = file_size_bytes

class AudioValidator:
    MIN_DURATION_SECONDS = 4.0
    MAX_DURATION_SECONDS = 120.0
    MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB

    @classmethod
    def validate_wav(
        cls,
        audio_bytes: bytes,
        min_duration: float = MIN_DURATION_SECONDS,
        max_duration: float = MAX_DURATION_SECONDS
    ) -> AudioValidationResult:
        """
        Validates WAV header structure, integrity, duration bounds, and computes hashes.
        Raises ValidationError if audio fails integrity or boundary rules.
        """
        file_size = len(audio_bytes)
        if file_size < 44:
            raise ValidationError("Audio file is too small or corrupted (< 44 byte header)")

        if file_size > cls.MAX_FILE_SIZE_BYTES:
            raise ValidationError(f"Audio file exceeds maximum size limit of {cls.MAX_FILE_SIZE_BYTES // (1024*1024)}MB")

        # Header check: RIFF and WAVE
        if not (audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE"):
            raise ValidationError("Invalid audio format: Must be a standard PCM WAV container (RIFF/WAVE header required)")

        try:
            with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
                channels = wav.getnchannels()
                sample_rate = wav.getframerate()
                sample_width = wav.getsampwidth()
                n_frames = wav.getnframes()
                
                if sample_rate <= 0:
                    raise ValidationError("Invalid audio sample rate (must be > 0)")
                    
                duration = round(n_frames / float(sample_rate), 3)
        except wave.Error as e:
            raise ValidationError(f"Corrupted WAV data stream: {str(e)}")

        if duration < min_duration:
            raise ValidationError(
                f"Audio duration ({duration}s) is below the minimum required duration of {min_duration}s for reliable analysis"
            )

        if duration > max_duration:
            raise ValidationError(
                f"Audio duration ({duration}s) exceeds the maximum allowed duration of {max_duration}s"
            )

        # Compute SHA-256 hash for anti-replay / deduplication
        sha256_hash = hashlib.sha256(audio_bytes).hexdigest()

        return AudioValidationResult(
            duration_seconds=duration,
            sample_rate=sample_rate,
            channels=channels,
            sample_width_bytes=sample_width,
            sha256_hash=sha256_hash,
            file_size_bytes=file_size
        )
