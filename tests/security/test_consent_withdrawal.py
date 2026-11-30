import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_consent_withdrawal_revocation(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register worker & grant consent
    w_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "SWIGGY_BLR_9999",
            "name": "Anil Rao",
            "phone_number": "+919811223344",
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
            "consent_text": "I consent to voice biometric processing."
        },
        headers=headers
    )

    # 2. Enroll Voice
    wav = create_pcm_wav(5.0)
    enr_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav, "audio/wav")},
        headers=headers
    )
    assert enr_res.status_code == 201
    assert enr_res.json()["data"]["is_active"] is True

    # 3. Withdraw Consent (DPDP Act Right to Withdraw)
    withdraw_res = await client.post(
        f"/api/v1/workers/{worker_id}/consent",
        json={
            "consent_type": "VOICE_BIOMETRICS",
            "is_granted": False,
            "consent_text": "I hereby withdraw all consent for voice biometric data processing."
        },
        headers=headers
    )
    assert withdraw_res.status_code == 201

    # 4. Verify worker status changed to REVOKED
    worker_check = await client.get(f"/api/v1/workers/{worker_id}", headers=headers)
    assert worker_check.json()["data"]["enrollment_status"] == "REVOKED"

    # 5. Verify active enrollment is now gone (404 Not Found)
    active_enr_check = await client.get(f"/api/v1/workers/{worker_id}/voice-enrollment", headers=headers)
    assert active_enr_check.status_code == 404

    # 6. Attempting another enrollment is immediately blocked
    blocked_enr = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enroll.wav", wav, "audio/wav")},
        headers=headers
    )
    assert blocked_enr.status_code == 403
