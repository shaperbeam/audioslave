import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav
from integrations.detectifai import get_detectifai_client

@pytest.mark.asyncio
async def test_high_risk_verification_triggers_alert(client, seed_data):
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
            "external_worker_id": "SWIGGY_BLR_8801",
            "name": "Target Alert Worker",
            "phone_number": "+919123456789",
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

    # 2. Request challenge
    c_res = await client.post(
        "/api/v1/verification/challenge",
        json={"worker_id": worker_id},
        headers=headers
    )
    session_token = c_res.json()["data"]["session_token"]

    # 3. Simulate deepfake voice
    detectifai = get_detectifai_client()
    original_detect = detectifai.detect_deepfake

    async def mock_fake(*args, **kwargs):
        res = await original_detect(*args, **kwargs)
        res.verdict = "fake"
        res.synthetic_score = 0.95
        return res

    detectifai.detect_deepfake = mock_fake

    try:
        sub_res = await client.post(
            "/api/v1/verification/submit",
            data={"session_token": session_token},
            files={"file": ("verify.wav", wav, "audio/wav")},
            headers=headers
        )
        assert sub_res.status_code == 200
        assert sub_res.json()["data"]["overall_status"] == "SUSPICIOUS_SYNTHETIC"

        # 4. Check Risk Assessments endpoint
        risk_res = await client.get("/api/v1/risk/assessments", headers=headers)
        assert risk_res.status_code == 200
        assessments = risk_res.json()["data"]
        assert len(assessments) >= 1
        assert assessments[0]["risk_category"] == "HIGH"

        # 5. Check Fraud Alerts endpoint
        alerts_res = await client.get("/api/v1/alerts", headers=headers)
        assert alerts_res.status_code == 200
        alerts = alerts_res.json()["data"]
        assert len(alerts) >= 1
        assert alerts[0]["category"] == "DEEPFAKE_INDICATION"
        assert alerts[0]["status"] == "OPEN"
    finally:
        detectifai.detect_deepfake = original_detect
