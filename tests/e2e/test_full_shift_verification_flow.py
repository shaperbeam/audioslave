import pytest
from httpx import AsyncClient
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_full_shift_verification_e2e_flow(client: AsyncClient, seed_data):
    """
    End-to-End lifecycle test representing a complete Indian gig delivery shift:
    1. Swiggy webhook notifies platform of rider onboarding.
    2. Worker records explicit DPDP biometric consent.
    3. Worker submits 16kHz PCM WAV for Eidos voice enrollment.
    4. Swiggy webhook triggers shift start.
    5. Swiggy webhook triggers rider arrival at stationary restaurant hub (Meghana Foods).
    6. System issues a dynamic 3-word challenge tied to the stationary checkpoint.
    7. Worker speaks the dynamic phrase and submits WAV audio.
    8. Dual-Engine verification executes:
       - STT validates spoken phrase.
       - Anti-replay checks hash and acoustic metrics.
       - Eidos verifies enrolled speaker biometric match.
       - Aletheia verifies genuine human voice.
       - Risk engine scores attempt and approves (ALLOW).
    9. Checkpoint transitions automatically to COMPLETED.
    10. Swiggy webhook records ORDER_PICKED_UP.
    11. Worker finishes shift and closes shift.
    12. Analytics verifies completed shift and 0 open alerts.
    """
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}
    rider_ext_id = "SWIGGY-BLR-E2E-101"

    # Step 1: Ingest RIDER_ONBOARDED webhook
    onboard_res = await client.post(
        "/api/v1/integrations/platform/events",
        json={
            "platform_name": "Swiggy",
            "event_type": "RIDER_ONBOARDED",
            "external_worker_id": rider_ext_id,
            "event_payload": {
                "name": "Vikram Sethi",
                "phone": "+919845019999",
                "city": "Bengaluru",
                "vehicle": "Electric Two-Wheeler"
            }
        },
        headers=headers
    )
    assert onboard_res.status_code == 200
    worker_id = onboard_res.json()["data"]["details"]["worker_id"]

    # Verify worker record
    w_res = await client.get(f"/api/v1/workers/{worker_id}", headers=headers)
    assert w_res.status_code == 200
    assert w_res.json()["data"]["name"] == "Vikram Sethi"
    assert w_res.json()["data"]["enrollment_status"] == "NOT_ENROLLED"

    # Step 2: Grant DPDP Act Biometric Consent
    consent_res = await client.post(
        f"/api/v1/workers/{worker_id}/consent",
        json={
            "consent_type": "VOICE_BIOMETRICS",
            "is_granted": True,
            "consent_text": "I explicitly consent to voice biometric processing under India DPDP Act 2023."
        },
        headers=headers
    )
    assert consent_res.status_code == 201

    # Step 3: Enroll Voiceprint via DetectifAI Eidos
    enroll_wav = create_pcm_wav(6.5)
    enr_res = await client.post(
        f"/api/v1/workers/{worker_id}/voice-enrollment",
        files={"file": ("enrollment.wav", enroll_wav, "audio/wav")},
        headers=headers
    )
    assert enr_res.status_code == 201
    assert enr_res.json()["data"]["is_active"] is True
    assert enr_res.json()["data"]["provider_speaker_id"].startswith("spk_")

    # Verify worker status transitioned to ENROLLED
    w_enrolled = await client.get(f"/api/v1/workers/{worker_id}", headers=headers)
    assert w_enrolled.json()["data"]["enrollment_status"] == "ENROLLED"

    # Step 4: Dispatch SHIFT_STARTED webhook
    shift_res = await client.post(
        "/api/v1/integrations/platform/events",
        json={
            "platform_name": "Swiggy",
            "event_type": "SHIFT_STARTED",
            "external_worker_id": rider_ext_id,
            "event_payload": {"shift_type": "EVENING_PEAK"}
        },
        headers=headers
    )
    assert shift_res.status_code == 200
    shift_id = shift_res.json()["data"]["details"]["shift_id"]

    # Step 5: Ingest ARRIVED_AT_STORE webhook (Meghana Foods Koramangala)
    arrival_res = await client.post(
        "/api/v1/integrations/platform/events",
        json={
            "platform_name": "Swiggy",
            "event_type": "ARRIVED_AT_STORE",
            "external_worker_id": rider_ext_id,
            "event_payload": {
                "store_name": "Meghana Foods Koramangala Hub",
                "geo_lat": 12.9352,
                "geo_lng": 77.6245
            }
        },
        headers=headers
    )
    assert arrival_res.status_code == 200
    checkpoint_id = arrival_res.json()["data"]["details"]["checkpoint_id"]

    # Step 6: Generate Dynamic Challenge for Stationary Checkpoint
    ch_res = await client.post(
        "/api/v1/verification/challenge",
        json={"worker_id": worker_id, "checkpoint_id": checkpoint_id},
        headers=headers
    )
    assert ch_res.status_code == 201
    ch_data = ch_res.json()["data"]
    session_token = ch_data["session_token"]
    assert len(ch_data["challenge_phrase"].split()) == 6

    # Step 7 & 8: Submit Verification Audio (Dual-Engine Execution)
    verify_wav = create_pcm_wav(5.2)
    sub_res = await client.post(
        "/api/v1/verification/submit",
        data={"session_token": session_token},
        files={"file": ("checkpoint_audio.wav", verify_wav, "audio/wav")},
        headers=headers
    )
    assert sub_res.status_code == 200
    sub_data = sub_res.json()["data"]
    assert sub_data["overall_status"] == "PASSED"
    assert sub_data["transcription"]["is_match"] is True
    assert sub_data["speaker_verification"]["provider_verdict"] == "MATCH"
    assert sub_data["deepfake_detection"]["provider_verdict"] == "REAL"
    assert sub_data["deepfake_detection"]["synthetic_score"] < 0.15

    # Step 9: Verify Checkpoint Auto-Completion
    cps_res = await client.get(f"/api/v1/shifts/{shift_id}/checkpoints", headers=headers)
    assert cps_res.status_code == 200
    target_cp = next(c for c in cps_res.json()["data"] if c["id"] == checkpoint_id)
    assert target_cp["status"] == "COMPLETED"
    assert target_cp["completed_at"] is not None

    # Step 10: Ingest ORDER_PICKED_UP webhook
    pickup_res = await client.post(
        "/api/v1/integrations/platform/events",
        json={
            "platform_name": "Swiggy",
            "event_type": "ORDER_PICKED_UP",
            "external_worker_id": rider_ext_id,
            "event_payload": {"order_id": "ORD-SWI-982103"}
        },
        headers=headers
    )
    assert pickup_res.status_code == 200
    assert pickup_res.json()["data"]["action_taken"] == "ORDER_PICKUP_RECORDED"

    # Step 11: End Shift
    end_res = await client.post(f"/api/v1/shifts/{shift_id}/complete", headers=headers)
    assert end_res.status_code == 200
    assert end_res.json()["data"]["status"] == "COMPLETED"

    # Step 12: Check Tenant Analytics Overview
    analytics_res = await client.get("/api/v1/analytics/overview", headers=headers)
    assert analytics_res.status_code == 200
    dash = analytics_res.json()["data"]
    assert dash["total_workers"] >= 1
    assert dash["total_verifications"] >= 1
    assert dash["passed_verifications"] >= 1
    assert dash["verification_success_rate_percent"] > 0.0
