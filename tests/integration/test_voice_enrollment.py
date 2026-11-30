import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_voice_enrollment_workflow(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register worker
    w_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "SWIGGY_BLR_8812",
            "name": "Sunil Gowda",
            "phone_number": "+919845012345",
            "gig_platform": "Swiggy"
        },
        headers=headers
    )
    worker_id = w_res.json()["data"]["id"]

    wav_5s = create_pcm_wav(5.0)

    # 2. Try enrolling without consent -> Must fail (403 Forbidden)
    no_consent_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav_5s, "audio/wav")},
        headers=headers
    )
    assert no_consent_res.status_code == 403
    assert "consent has not been granted" in no_consent_res.json()["message"]

    # 3. Grant Biometric Consent
    consent_payload = {
        "consent_type": "VOICE_BIOMETRICS",
        "is_granted": True,
        "consent_text": "I explicitly consent to voice biometric processing for platform verification."
    }
    c_res = await client.post(
        f"/api/v1/workers/{worker_id}/consent",
        json=consent_payload,
        headers=headers
    )
    assert c_res.status_code == 201
    assert c_res.json()["data"]["is_granted"] is True

    # 4. Successful Voice Enrollment via Eidos
    enroll_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav_5s, "audio/wav")},
        headers=headers
    )
    assert enroll_res.status_code == 201
    enr_data = enroll_res.json()["data"]
    assert enr_data["provider"] == "DETECTIFAI_EIDOS"
    assert enr_data["provider_speaker_id"].startswith("spk_")
    assert enr_data["is_active"] is True

    # 5. Verify worker status updated to ENROLLED
    w_updated = await client.get(f"/api/v1/workers/{worker_id}", headers=headers)
    assert w_updated.json()["data"]["enrollment_status"] == "ENROLLED"

    # 6. Retrieve active voice enrollment
    active_enr = await client.get(f"/api/v1/workers/{worker_id}/voice-enrollment", headers=headers)
    assert active_enr.status_code == 200
    assert active_enr.json()["data"]["provider_speaker_id"] == enr_data["provider_speaker_id"]

    # 7. Re-enrollment workflow: upload a second clip
    wav_6s = create_pcm_wav(6.0)
    re_enroll_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("re_enroll.wav", wav_6s, "audio/wav")},
        headers=headers
    )
    assert re_enroll_res.status_code == 201
    new_enr_data = re_enroll_res.json()["data"]
    assert new_enr_data["id"] != enr_data["id"]

    # 8. Check worker history shows 2 enrollments
    hist_res = await client.get(f"/api/v1/workers/{worker_id}/history", headers=headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["data"]["enrollments_count"] == 2
