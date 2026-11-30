import pytest
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_tenant_isolation_and_security(client, seed_data):
    # 1. Unauthenticated request rejected
    res = await client.get("/api/v1/organizations/me")
    assert res.status_code == 401

    # 2. Zomato Admin access
    zomato_token = create_access_token({
        "sub": seed_data["zomato_admin"].id,
        "org_id": seed_data["org2"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    zomato_headers = {"Authorization": f"Bearer {zomato_token}"}

    zomato_me = await client.get("/api/v1/organizations/me", headers=zomato_headers)
    assert zomato_me.status_code == 200
    assert zomato_me.json()["data"]["name"] == "Zomato Express"
    assert zomato_me.json()["data"]["slug"] == "zomato"

    # 3. Zomato admin generates an API key (scoped strictly to Zomato org)
    key_res = await client.post(
        "/api/v1/organizations/api-keys",
        json={"name": "Zomato Ingestion Key"},
        headers=zomato_headers
    )
    assert key_res.status_code == 201
    assert key_res.json()["data"]["organization_id"] == seed_data["org2"].id

    # 4. Swiggy admin lists keys -> sees only Swiggy keys (0 keys currently for Swiggy)
    swiggy_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    swiggy_headers = {"Authorization": f"Bearer {swiggy_token}"}
    swiggy_keys = await client.get("/api/v1/organizations/api-keys", headers=swiggy_headers)
    assert swiggy_keys.status_code == 200
    assert len(swiggy_keys.json()["data"]) == 0
