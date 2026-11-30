import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_replay_attack_is_blocked(client, seed_data):
    """SCENARIO 4: An attacker attempts to replay previously captured audio -> REPLAY_DETECTED"""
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
            "external_worker_id": "SWIGGY_BLR_7701",
            "name": "Prashanth K",
            "phone_number": "+919333444555",
            "gig_platform": "Swiggy"
        },
        headers=headers
    )
    worker_id = w_res.json()["data"]["id"]

    await client.post(
        f"/api/v1/workers/{worker_id}/consent",
        json={"consent_type": "VOICE_BIOMETRICS", "is_granted": True, "consent_text": "Consent granted"},
        headers=headers
    )

    wav_enroll = create_pcm_wav(5.0)
    await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav_enroll, "audio/wav")},
        headers=headers
    )

    # 2. Session 1: Submit audio sample A
    c1 = await client.post("/api/v1/verification/challenge", json={"worker_id": worker_id}, headers=headers)
    token1 = c1.json()["data"]["session_token"]

    sample_a = create_pcm_wav(5.2)  # Specific audio bytes
    sub1 = await client.post(
        "/api/v1/verification/submit",
        data={"session_token": token1},
        files={"file": ("v1.wav", sample_a, "audio/wav")},
        headers=headers
    )
    assert sub1.status_code == 200
    assert sub1.json()["data"]["overall_status"] == "PASSED"

    # 3. Session 2: Attacker replays identical audio sample A
    c2 = await client.post("/api/v1/verification/challenge", json={"worker_id": worker_id}, headers=headers)
    token2 = c2.json()["data"]["session_token"]

    sub2 = await client.post(
        "/api/v1/verification/submit",
        data={"session_token": token2},
        files={"file": ("v2.wav", sample_a, "audio/wav")},  # Exact same audio bytes
        headers=headers
    )
    assert sub2.status_code == 200
    sub2_data = sub2.json()["data"]

    # Replay attack must be caught and blocked
    assert sub2_data["overall_status"] == "REPLAY_DETECTED"
