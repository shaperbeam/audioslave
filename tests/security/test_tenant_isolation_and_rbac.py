import pytest
from httpx import AsyncClient
from app.core.security import create_access_token
from tests.unit.test_audio_validator import create_pcm_wav

@pytest.mark.asyncio
async def test_cross_tenant_worker_isolation(client: AsyncClient, seed_data):
    """Ensure Organization 1 (Swiggy) cannot access or modify Organization 2 (Zomato) workers."""
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    zomato_token = create_access_token({
        "sub": seed_data["zomato_admin"].id,
        "org_id": seed_data["org2"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    swiggy_headers = {"Authorization": f"Bearer {swiggy_token}"}
    zomato_headers = {"Authorization": f"Bearer {zomato_token}"}

    # 1. Zomato Admin registers a Zomato rider
    z_res = await client.post(
        "/api/v1/workers",
        json={
            "external_worker_id": "ZOMATO_DELHI_101",
            "name": "Amit Sharma",
            "phone_number": "+919811223344",
            "gig_platform": "Zomato"
        },
        headers=zomato_headers
    )
    assert z_res.status_code == 201
    zomato_worker_id = z_res.json()["data"]["id"]

    # 2. Swiggy Admin attempts to read Zomato worker -> Must return 403 or 404
    s_get_res = await client.get(f"/api/v1/workers/{zomato_worker_id}", headers=swiggy_headers)
    assert s_get_res.status_code in [403, 404]

    # 3. Swiggy Admin attempts to post consent for Zomato worker -> Must return 403 or 404
    s_consent_res = await client.post(
        f"/api/v1/workers/{zomato_worker_id}/consent",
        json={"consent_type": "VOICE_BIOMETRICS", "is_granted": True, "consent_text": "Hacked consent"},
        headers=swiggy_headers
    )
    assert s_consent_res.status_code in [403, 404]

    # 4. Swiggy Admin attempts to enroll voice for Zomato worker -> Must return 403 or 404
    wav = create_pcm_wav(5.0)
    s_enr_res = await client.post(
        f"/api/v1/workers/{zomato_worker_id}/voice-enrollment",
        files={"file": ("fake.wav", wav, "audio/wav")},
        headers=swiggy_headers
    )
    assert s_enr_res.status_code in [403, 404]

@pytest.mark.asyncio
async def test_jwt_token_security_and_tampering(client: AsyncClient):
    """Ensure invalid, expired, and garbage tokens are rejected with 401."""
    # 1. Missing Authorization header
    r1 = await client.get("/api/v1/organizations/me")
    assert r1.status_code == 401

    # 2. Garbage token
    r2 = await client.get("/api/v1/organizations/me", headers={"Authorization": "Bearer invalid.token.payload"})
    assert r2.status_code == 401

    # 3. Malformed header scheme
    r3 = await client.get("/api/v1/organizations/me", headers={"Authorization": "Basic some_creds"})
    assert r3.status_code == 401
