import pytest
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_organization_management(client, seed_data):
    # 1. Super Admin creates new tenant
    super_token = create_access_token({
        "sub": seed_data["super_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["SUPER_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {super_token}"}

    create_org_payload = {
        "name": "Urban Company Home Services",
        "slug": "urban-company"
    }
    res = await client.post("/api/v1/organizations", json=create_org_payload, headers=headers)
    assert res.status_code == 201
    res_data = res.json()["data"]
    assert res_data["slug"] == "urban-company"

    # 2. Non-super admin tries to create tenant -> Forbidden (403)
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    swiggy_headers = {"Authorization": f"Bearer {swiggy_token}"}
    unauth_res = await client.post("/api/v1/organizations", json=create_org_payload, headers=swiggy_headers)
    assert unauth_res.status_code == 403

    # 3. Swiggy Admin views own organization
    me_res = await client.get("/api/v1/organizations/me", headers=swiggy_headers)
    assert me_res.status_code == 200
    assert me_res.json()["data"]["name"] == "Swiggy Delivery"

    # 4. Swiggy Admin generates an API Key
    key_payload = {"name": "Swiggy Order Dispatch Webhook Key"}
    key_res = await client.post("/api/v1/organizations/api-keys", json=key_payload, headers=swiggy_headers)
    assert key_res.status_code == 201
    key_data = key_res.json()["data"]
    assert key_data["name"] == "Swiggy Order Dispatch Webhook Key"
    assert key_data["raw_api_key"].startswith("gg_live_")
    assert key_data["prefix"] == key_data["raw_api_key"][:12]

    # 5. List API keys
    list_keys_res = await client.get("/api/v1/organizations/api-keys", headers=swiggy_headers)
    assert list_keys_res.status_code == 200
    assert len(list_keys_res.json()["data"]) == 1
    # raw_api_key is not returned when listing
    assert list_keys_res.json()["data"][0]["raw_api_key"] is None
