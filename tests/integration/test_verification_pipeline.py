import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_complete_verification_pipeline(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register worker & record consent & enroll voice
    w_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "SWIGGY_BLR_1101",
            "name": "Kiran Reddy",
            "phone_number": "+919988776655",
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
    enr_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav, "audio/wav")},
        headers=headers
    )
    assert enr_res.status_code == 201

    # 2. Request a dynamic challenge
    challenge_req = {"worker_id": worker_id}
    c_res = await client.post("/api/v1/verification/challenge", json=challenge_req, headers=headers)
    assert c_res.status_code == 201
    c_data = c_res.json()["data"]
    session_token = c_data["session_token"]
    assert len(c_data["challenge_phrase"].split()) == 6

    # 3. Submit verification audio
    sub_res = await client.post(
        "/api/v1/verification/submit",
        data={"session_token": session_token},
        files={"file": ("verify.wav", wav, "audio/wav")},
        headers=headers
    )
    assert sub_res.status_code == 200
    sub_data = sub_res.json()["data"]
    assert sub_data["overall_status"] == "PASSED"
    assert sub_data["transcription"]["is_match"] is True
    assert sub_data["speaker_verification"]["provider_verdict"] == "MATCH"
    assert sub_data["deepfake_detection"]["provider_verdict"] == "REAL"
    assert sub_data["deepfake_detection"]["synthetic_score"] < 0.1

    verification_id = sub_data["verification_id"]

    # 4. Fetch details by ID
    det_res = await client.get(f"/api/v1/verification/{verification_id}", headers=headers)
    assert det_res.status_code == 200
    assert det_res.json()["data"]["verification_id"] == verification_id

    # 5. List worker verifications
    list_res = await client.get(f"/api/v1/workers/{worker_id}/verifications", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) == 1
