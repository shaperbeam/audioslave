import pytest
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_shift_lifecycle_flow(client, seed_data):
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
            "external_worker_id": "SWIGGY_BLR_5501",
            "name": "Basavaraj M",
            "phone_number": "+919555666777",
            "gig_platform": "Swiggy"
        },
        headers=headers
    )
    worker_id = w_res.json()["data"]["id"]

    # 2. Schedule shift
    shift_payload = {"worker_id": worker_id}
    s_res = await client.post("/api/v1/shifts", json=shift_payload, headers=headers)
    assert s_res.status_code == 201
    shift_data = s_res.json()["data"]
    shift_id = shift_data["id"]
    assert shift_data["status"] == "SCHEDULED"
    assert shift_data["checkpoints_count"] == 1

    # 3. Start shift
    start_res = await client.post(f"/api/v1/shifts/{shift_id}/start", headers=headers)
    assert start_res.status_code == 200
    assert start_res.json()["data"]["status"] == "ACTIVE"
    assert start_res.json()["data"]["started_at"] is not None

    # 4. Trigger stationary checkpoint (pickup arrival)
    trigger_payload = {
        "trigger_type": "STATIONARY_PICKUP",
        "location_label": "KFC Indiranagar",
        "stationary_confirmed": True
    }
    cp_res = await client.post(f"/api/v1/shifts/{shift_id}/checkpoints/trigger", json=trigger_payload, headers=headers)
    assert cp_res.status_code == 201
    assert cp_res.json()["data"]["location_label"] == "KFC Indiranagar"
    assert cp_res.json()["data"]["status"] == "PENDING"

    # 5. List checkpoints
    list_cp_res = await client.get(f"/api/v1/shifts/{shift_id}/checkpoints", headers=headers)
    assert list_cp_res.status_code == 200
    assert len(list_cp_res.json()["data"]) == 2  # 1 initial + 1 stationary

    # 6. Complete shift
    complete_res = await client.post(f"/api/v1/shifts/{shift_id}/complete", headers=headers)
    assert complete_res.status_code == 200
    assert complete_res.json()["data"]["status"] == "COMPLETED"
    assert complete_res.json()["data"]["completed_at"] is not None
