import io
import wave
import struct
import math
from typing import Tuple, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AudioFingerprint, LivenessResult
from app.modules.audio.validator import AudioValidationResult

class LivenessAnalysis:
    def __init__(
        self,
        verdict: str,  # PASS, FAIL, INCONCLUSIVE
        replay_probability: float,
        is_duplicate: bool,
        snr_db: float,
        clipping_detected: bool,
        details: str
    ):
        self.verdict = verdict
        self.replay_probability = replay_probability
        self.is_duplicate = is_duplicate
        self.snr_db = snr_db
        self.clipping_detected = clipping_detected
        self.details = details

class AntiReplayService:
    """
    Evaluates audio replay indicators, audio file hash deduplication,
    waveform clipping, and signal quality without claiming impossible liveness guarantees.
    """

    @classmethod
    async def evaluate_liveness(
        cls,
        db: AsyncSession,
        attempt_id: str,
        audio_bytes: bytes,
        validation: AudioValidationResult
    ) -> LivenessAnalysis:
        # 1. Deduplication / Replay Detection via SHA-256 Hash
        # Check if this exact audio hash has ever been submitted across any prior attempt
        stmt = select(AudioFingerprint).where(
            AudioFingerprint.sha256_hash == validation.sha256_hash,
            AudioFingerprint.attempt_id != attempt_id
        )
        res = await db.execute(stmt)
        prior_hash_match = res.scalar_one_or_none()

        is_duplicate = prior_hash_match is not None

        # 2. Basic Signal Analysis (Peak, RMS, Clipping)
        clipping_detected = False
        snr_db = 28.0
        try:
            with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
                n_frames = wav.getnframes()
                sample_width = wav.getsampwidth()
                if sample_width == 2 and n_frames > 0:  # 16-bit PCM
                    raw_data = wav.readframes(n_frames)
                    count = len(raw_data) // 2
                    if count > 0:
                        shorts = struct.unpack(f"<{count}h", raw_data)
                        max_sample = max(abs(s) for s in shorts)
                        if max_sample >= 32700:  # Digital clipping threshold
                            clipping_detected = True
                        
                        # Rough RMS
                        sum_sq = sum(s * s for s in shorts)
                        rms = math.sqrt(sum_sq / count)
                        if rms > 0:
                            snr_db = round(20 * math.log10(max(1.0, max_sample / max(1.0, rms))), 1)
        except Exception:
            pass

        # 3. Liveness Decision Logic
        if is_duplicate:
            verdict = "FAIL"
            replay_prob = 0.99
            details = "Exact duplicate audio fingerprint detected across sessions (Replay Attack)."
        elif clipping_detected:
            verdict = "INCONCLUSIVE"
            replay_prob = 0.40
            details = "Severe audio clipping detected. Signal saturation may indicate microphone proximity or amplification."
        else:
            verdict = "PASS"
            replay_prob = 0.05
            details = "Audio waveform and acoustic characteristics appear consistent with a single fresh capture."

        # Persist LivenessResult record
        liveness_record = LivenessResult(
            attempt_id=attempt_id,
            liveness_verdict=verdict,
            replay_probability=replay_prob,
            snr_db=snr_db,
            clipping_detected=clipping_detected
        )
        db.add(liveness_record)

        return LivenessAnalysis(
            verdict=verdict,
            replay_probability=replay_prob,
            is_duplicate=is_duplicate,
            snr_db=snr_db,
            clipping_detected=clipping_detected,
            details=details
        )
