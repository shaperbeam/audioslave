import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.models import Worker, Shift, Checkpoint, PlatformEvent
from app.core.constants import ShiftStatus, CheckpointStatus, CheckpointTriggerType
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_list_supported_platforms(client: AsyncClient):
    resp = await client.get("/api/v1/integrations/platforms")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    platforms = data["data"]
    names = [p["platform_name"] for p in platforms]
    assert "Swiggy" in names
    assert "Zomato" in names
    assert "Zepto" in names
    assert "Urban Company" in names
    assert all(p["is_mock"] is True for p in platforms)

@pytest.mark.asyncio
async def test_platform_event_rider_onboarded(client: AsyncClient, seed_data, db_session: AsyncSession):
    admin_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {admin_token}"}
    payload = {
        "platform_name": "Swiggy",
        "event_type": "RIDER_ONBOARDED",
        "external_worker_id": "SWIGGY-BLR-9999",
        "event_payload": {
            "name": "Arun Prakash",
            "phone": "+919845099999",
            "city": "Bengaluru",
            "zone": "Koramangala"
        }
    }
    resp = await client.post("/api/v1/integrations/platform/events", json=payload, headers=headers)
    assert resp.status_code == 200
    res_data = resp.json()["data"]
    assert res_data["action_taken"] == "WORKER_PROVISIONED"
    assert res_data["status"] == "SUCCESS"

    # Verify worker was saved in db
    w = (await db_session.execute(
        select(Worker).where(Worker.external_worker_id == "SWIGGY-BLR-9999")
    )).scalar_one_or_none()
    assert w is not None
    assert w.name == "Arun Prakash"
    assert w.gig_platform == "Swiggy"

    # Second onboarding of same rider should acknowledge existing
    resp2 = await client.post("/api/v1/integrations/platform/events", json=payload, headers=headers)
    assert resp2.status_code == 200
    assert resp2.json()["data"]["action_taken"] == "WORKER_ALREADY_EXISTS"

@pytest.mark.asyncio
async def test_platform_event_shift_and_arrival(client: AsyncClient, seed_data, db_session: AsyncSession):
    admin_token = create_access_token({
        "sub": seed_data["swiggy_admin"].id,
        "org_id": seed_data["org1"].id,
        "roles": ["ORGANIZATION_ADMIN"]
    })
    headers = {"Authorization": f"Bearer {admin_token}"}
    ext_id = "ZEPTO-MUM-8888"

    # 1. Onboard rider
    onboard_payload = {
        "platform_name": "Zepto",
        "event_type": "RIDER_ONBOARDED",
        "external_worker_id": ext_id,
        "event_payload": {
            "name": "Karthik Nair",
            "phone": "+919845088888"
        }
    }
    await client.post("/api/v1/integrations/platform/events", json=onboard_payload, headers=headers)

    # 2. Shift started
    shift_payload = {
        "platform_name": "Zepto",
        "event_type": "SHIFT_STARTED",
        "external_worker_id": ext_id,
        "event_payload": {"vehicle": "EV Scooter"}
    }
    r_shift = await client.post("/api/v1/integrations/platform/events", json=shift_payload, headers=headers)
    assert r_shift.status_code == 200
    assert r_shift.json()["data"]["action_taken"] == "SHIFT_ACTIVATED"

    # 3. Arrived at dark store -> stationary checkpoint
    arrival_payload = {
        "platform_name": "Zepto",
        "event_type": "ARRIVED_AT_STORE",
        "external_worker_id": ext_id,
        "event_payload": {
            "store_name": "Zepto DarkStore Indiranagar #4",
            "geo_lat": 12.9716,
            "geo_lng": 77.5946
        }
    }
    r_arrival = await client.post("/api/v1/integrations/platform/events", json=arrival_payload, headers=headers)
    assert r_arrival.status_code == 200
    data = r_arrival.json()["data"]
    assert data["action_taken"] == "STATIONARY_CHECKPOINT_TRIGGERED"
    assert data["details"]["verification_ready"] is True

    # 4. Order picked up
    pickup_payload = {
        "platform_name": "Zepto",
        "event_type": "ORDER_PICKED_UP",
        "external_worker_id": ext_id,
        "event_payload": {"order_id": "ORD-ZEPTO-1029"}
    }
    r_pickup = await client.post("/api/v1/integrations/platform/events", json=pickup_payload, headers=headers)
    assert r_pickup.status_code == 200
    assert r_pickup.json()["data"]["action_taken"] == "ORDER_PICKUP_RECORDED"

    # 5. Shift ended
    end_payload = {
        "platform_name": "Zepto",
        "event_type": "SHIFT_ENDED",
        "external_worker_id": ext_id,
        "event_payload": {}
    }
    r_end = await client.post("/api/v1/integrations/platform/events", json=end_payload, headers=headers)
    assert r_end.status_code == 200
    assert r_end.json()["data"]["action_taken"] == "SHIFTS_CLOSED"
