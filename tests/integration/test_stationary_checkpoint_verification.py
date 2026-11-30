import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_stationary_checkpoint_verification_completion(client, seed_data):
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
            "external_worker_id": "SWIGGY_BLR_6601",
            "name": "Nagaraj S",
            "phone_number": "+919666777888",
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

    wav = create_pcm_wav(5.0)
    await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav, "audio/wav")},
        headers=headers
    )

    # 2. Create and start shift
    s_res = await client.post("/api/v1/shifts", json={"worker_id": worker_id}, headers=headers)
    shift_id = s_res.json()["data"]["id"]
    await client.post(f"/api/v1/shifts/{shift_id}/start", headers=headers)

    # 3. Trigger stationary pickup checkpoint
    cp_res = await client.post(
        f"/api/v1/shifts/{shift_id}/checkpoints/trigger",
        json={
            "trigger_type": "STATIONARY_PICKUP",
            "location_label": "Meghana Foods Koramangala",
            "stationary_confirmed": True
        },
        headers=headers
    )
    checkpoint_id = cp_res.json()["data"]["id"]

    # 4. Request challenge linked to this checkpoint
    c_res = await client.post(
        "/api/v1/verification/challenge",
        json={"worker_id": worker_id, "checkpoint_id": checkpoint_id},
        headers=headers
    )
    session_token = c_res.json()["data"]["session_token"]

    # 5. Submit verification
    wav_fresh = create_pcm_wav(5.1)
    sub_res = await client.post(
        "/api/v1/verification/submit",
        data={"session_token": session_token},
        files={"file": ("verify.wav", wav_fresh, "audio/wav")},
        headers=headers
    )
    assert sub_res.status_code == 200
    assert sub_res.json()["data"]["overall_status"] == "PASSED"

    # 6. Check that the checkpoint status automatically transitioned to COMPLETED
    cps = await client.get(f"/api/v1/shifts/{shift_id}/checkpoints", headers=headers)
    completed_cps = [c for c in cps.json()["data"] if c["id"] == checkpoint_id]
    assert len(completed_cps) == 1
    assert completed_cps[0]["status"] == "COMPLETED"
    assert completed_cps[0]["completed_at"] is not None
