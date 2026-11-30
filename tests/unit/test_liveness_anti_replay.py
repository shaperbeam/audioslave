import pytest
from app.modules.liveness.anti_replay import AntiReplayService
from app.modules.audio.validator import AudioValidator
from app.database.models import AudioFingerprint
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_fresh_audio_liveness(db_session):
    wav = create_pcm_wav(5.0)
    validation = AudioValidator.validate_wav(wav)

    res = await AntiReplayService.evaluate_liveness(
        db_session, attempt_id="attempt-001", audio_bytes=wav, validation=validation
    )
    assert res.verdict == "PASS"
    assert res.is_duplicate is False
    assert res.replay_probability < 0.1

@pytest.mark.asyncio
async def test_duplicate_audio_replay_detection(db_session):
    wav = create_pcm_wav(5.0)
    validation = AudioValidator.validate_wav(wav)

    # Simulate existing audio fingerprint from a prior attempt
    existing_fp = AudioFingerprint(
        attempt_id="prior-attempt-999",
        sha256_hash=validation.sha256_hash,
        is_duplicate=False
    )
    db_session.add(existing_fp)
    await db_session.commit()

    # Second submission with exact same audio
    res = await AntiReplayService.evaluate_liveness(
        db_session, attempt_id="new-attempt-002", audio_bytes=wav, validation=validation
    )
    assert res.verdict == "FAIL"
    assert res.is_duplicate is True
    assert res.replay_probability > 0.95
    assert "Replay Attack" in res.details
