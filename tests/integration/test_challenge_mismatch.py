import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav
from integrations.speech_to_text import get_stt_adapter

@pytest.mark.asyncio
async def test_challenge_mismatch_halts_verification(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register & enroll worker
    w_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "SWIGGY_BLR_2202",
            "name": "Manjunath B",
            "phone_number": "+919777888999",
            "gig_platform": "Swiggy"
        },
        headers=headers
    )
    worker_id = w_res.json()["data"]["id"]

    await client.post(
        f"/api/v1/workers/{worker_id}/consent",
        json={
            "consent_type": "VOICE_BIOMETRICS",
            "is_granted": True,
            "consent_text": "I consent to voice verification."
        },
        headers=headers
    )

    wav = create_pcm_wav(5.0)
    await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav, "audio/wav")},
        headers=headers
    )

    # 2. Request challenge
    c_res = await client.post(
        "/api/v1/verification/challenge",
        json={"worker_id": worker_id},
        headers=headers
    )
    session_token = c_res.json()["data"]["session_token"]

    # 3. Configure mock STT to return a completely wrong phrase
    stt = get_stt_adapter()
    original_forced = getattr(stt, "forced_text", None)
    stt.forced_text = "wrong completely mismatched words"

    try:
        sub_res = await client.post(
            "/api/v1/verification/submit",
            data={"session_token": session_token},
            files={"file": ("verify.wav", wav, "audio/wav")},
            headers=headers
        )
        assert sub_res.status_code == 200
        sub_data = sub_res.json()["data"]

        # 4. Assert challenge failed but biometrics are still evaluated
        assert sub_data["overall_status"] == "CHALLENGE_FAILED"
        assert sub_data["transcription"]["is_match"] is False
        assert sub_data["speaker_verification"] is not None
        assert sub_data["speaker_verification"]["provider_score"] > 0
        assert sub_data["deepfake_detection"] is not None
    finally:
        stt.forced_text = original_forced
