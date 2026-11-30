import pytest
from integrations.detectifai.mock import MockDetectifAIClient
from integrations.detectifai.client import RealDetectifAIClient
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_mock_detectifai_eidos_enrollment():
    client = MockDetectifAIClient()
    wav_bytes = create_pcm_wav(5.0)
    
    res = await client.enroll_speaker(wav_bytes)
    assert res.status == "enrolled"
    assert res.speaker_id.startswith("spk_mock_")
    assert res.is_simulated is True

@pytest.mark.asyncio
async def test_mock_detectifai_eidos_verification():
    client = MockDetectifAIClient()
    wav_bytes = create_pcm_wav(5.0)
    enroll_res = await client.enroll_speaker(wav_bytes)

    # 1. Verification matching
    verify_res = await client.verify_speaker(enroll_res.speaker_id, wav_bytes)
    assert verify_res.verdict == "match"
    assert verify_res.match_score >= 0.8
    assert verify_res.is_simulated is True

    # 2. Forced mismatch test
    mismatch_res = await client.verify_speaker(enroll_res.speaker_id, wav_bytes, forced_verdict="no_match")
    assert mismatch_res.verdict == "no_match"
    assert mismatch_res.match_score < 0.3

@pytest.mark.asyncio
async def test_mock_detectifai_aletheia_detection():
    client = MockDetectifAIClient()
    wav_bytes = create_pcm_wav(5.0)

    # Real human test
    real_res = await client.detect_deepfake(wav_bytes)
    assert real_res.verdict == "real"
    assert real_res.synthetic_score < 0.1
    assert real_res.is_simulated is True

    # Cloned/synthetic test
    fake_res = await client.detect_deepfake(wav_bytes, forced_verdict="fake")
    assert fake_res.verdict == "fake"
    assert fake_res.synthetic_score > 0.8
