import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_token

@pytest.mark.asyncio
async def test_password_hashing():
    raw = "SecurePassword123!"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False

@pytest.mark.asyncio
async def test_jwt_token_flow():
    payload = {"sub": "user-123", "org_id": "org-456", "roles": ["ORGANIZATION_ADMIN"]}
    token = create_access_token(payload)
    decoded = decode_token(token)
    assert decoded["sub"] == "user-123"
    assert decoded["org_id"] == "org-456"
    assert decoded["type"] == "access"

@pytest.mark.asyncio
async def test_user_registration_and_login_api(client, seed_data):
    # 1. Register new user
    reg_payload = {
        "email": "zepto.admin@zepto.in",
        "password": "ZeptoPassword123!",
        "full_name": "Zepto Operations",
        "organization_name": "Zepto Quick Commerce",
        "roles": ["ORGANIZATION_ADMIN"]
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    reg_json = reg_res.json()
    assert reg_json["success"] is True
    assert reg_json["data"]["email"] == "zepto.admin@zepto.in"

    # 2. Login with registered user
    login_payload = {
        "email": "zepto.admin@zepto.in",
        "password": "ZeptoPassword123!"
    }
    login_res = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    login_json = login_res.json()
    assert login_json["success"] is True
    assert "access_token" in login_json["data"]
    assert "refresh_token" in login_json["data"]

    # 3. Login with wrong password
    bad_login = {
        "email": "zepto.admin@zepto.in",
        "password": "IncorrectPassword!"
    }
    bad_res = await client.post("/api/v1/auth/login", json=bad_login)
    assert bad_res.status_code == 401
