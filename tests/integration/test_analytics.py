import pytest
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_analytics_endpoints(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Overview
    res = await client.get("/api/v1/analytics/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()["data"]
    assert "total_workers" in data
    assert "verification_success_rate_percent" in data
    assert "fraud_distribution" in data

    # 2. Fraud Breakdown
    fraud_res = await client.get("/api/v1/analytics/fraud", headers=headers)
    assert fraud_res.status_code == 200
    assert "SPEAKER_MISMATCH" in fraud_res.json()["data"]

    # 3. Verifications
    verif_res = await client.get("/api/v1/analytics/verifications", headers=headers)
    assert verif_res.status_code == 200
    assert "total_verifications" in verif_res.json()["data"]

    # 4. Shifts
    shift_res = await client.get("/api/v1/analytics/shifts", headers=headers)
    assert shift_res.status_code == 200
    assert "active_shifts" in shift_res.json()["data"]
