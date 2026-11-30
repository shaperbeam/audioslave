import pytest
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav
from integrations.detectifai import get_detectifai_client

@pytest.mark.asyncio
async def test_investigation_case_and_resolution_flow(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN", "INVESTIGATOR"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register, enroll & trigger alert via proxy voice
    w_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "SWIGGY_BLR_9901",
            "name": "Investigation Target",
            "phone_number": "+919871122334",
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

    c_res = await client.post("/api/v1/verification/challenge", json={"worker_id": worker_id}, headers=headers)
    session_token = c_res.json()["data"]["session_token"]

    detectifai = get_detectifai_client()
    original_verify = detectifai.verify_speaker

    async def mock_mismatch(*args, **kwargs):
        res = await original_verify(*args, **kwargs)
        res.verdict = "no_match"
        res.match_score = 0.15
        return res

    detectifai.verify_speaker = mock_mismatch

    try:
        await client.post(
            "/api/v1/verification/submit",
            data={"session_token": session_token},
            files={"file": ("verify.wav", wav, "audio/wav")},
            headers=headers
        )
    finally:
        detectifai.verify_speaker = original_verify

    # 2. Retrieve the generated alert
    alerts_res = await client.get("/api/v1/alerts", headers=headers)
    assert len(alerts_res.json()["data"]) >= 1
    alert_id = alerts_res.json()["data"][0]["id"]

    # 3. Acknowledge alert
    ack_res = await client.post(f"/api/v1/alerts/{alert_id}/acknowledge", headers=headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["data"]["status"] == "ACKNOWLEDGED"

    # 4. Open Investigation Case
    case_res = await client.post(
        "/api/v1/investigations",
        json={"alert_id": alert_id, "summary": "Investigating potential account sharing at Koramangala hub."},
        headers=headers
    )
    assert case_res.status_code == 201
    case_id = case_res.json()["data"]["id"]

    # 5. Add Analyst Note
    note_res = await client.post(
        f"/api/v1/investigations/{case_id}/notes",
        json={"note": "Contacted partner by phone; partner stated cousin was riding the shift."},
        headers=headers
    )
    assert note_res.status_code == 201
    assert "cousin" in note_res.json()["data"]["note"]

    # 6. Resolve Alert
    resolve_res = await client.post(
        f"/api/v1/alerts/{alert_id}/resolve",
        json={"notes": "Confirmed proxy account rental. Temporary 48-hour shift suspension applied."},
        headers=headers
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["data"]["status"] == "RESOLVED"
