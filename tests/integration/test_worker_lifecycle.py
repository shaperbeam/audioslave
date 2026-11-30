import pytest
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_worker_registration_and_lifecycle(client, seed_data):
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {swiggy_token}"}

    # 1. Register Worker
    worker_payload = {
        "external_worker_id": "SWIGGY_BLR_7741",
        "name": "Ramesh Kumar",
        "phone_number": "+919876543210",
        "gig_platform": "Swiggy"
    }
    create_res = await client.post("/api/v1/workers", json=worker_payload, headers=headers)
    assert create_res.status_code == 201
    worker_data = create_res.json()["data"]
    worker_id = worker_data["id"]
    assert worker_data["external_worker_id"] == "SWIGGY_BLR_7741"
    assert worker_data["enrollment_status"] == "NOT_ENROLLED"

    # 2. Prevent duplicate external ID in same tenant
    dup_res = await client.post("/api/v1/workers", json=worker_payload, headers=headers)
    assert dup_res.status_code == 409

    # 3. Retrieve Worker by ID
    get_res = await client.get(f"/api/v1/workers/{worker_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["data"]["name"] == "Ramesh Kumar"

    # 4. List Workers
    list_res = await client.get("/api/v1/workers", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["data"]["total"] >= 1

    # 5. Update Worker
    update_payload = {"phone_number": "+919876599999"}
    patch_res = await client.patch(f"/api/v1/workers/{worker_id}", json=update_payload, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["data"]["phone_number"] == "+919876599999"
