import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.base import Base, get_db
from app.main import app
from app.core.security import hash_password, create_access_token
from app.database.models import Organization, User, Role
from app.core.config import settings

# Ensure tests use mock DetectifAI so automated synthetic sine-wave tests pass without hitting live quota
settings.MOCK_DETECTIFAI = True

# In-memory async SQLite engine for isolated tests
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False}
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()

@pytest_asyncio.fixture(scope="function")
async def seed_data(db_session: AsyncSession):
    # Seed roles
    roles = [
        Role(id="SUPER_ADMIN", description="Global administrator"),
        Role(id="ORGANIZATION_ADMIN", description="Tenant administrator"),
        Role(id="SECURITY_ANALYST", description="Fraud analyst"),
        Role(id="INVESTIGATOR", description="Case investigator"),
        Role(id="PLATFORM_OPERATOR", description="Operations officer"),
    ]
    for r in roles:
        db_session.add(r)
    await db_session.flush()

    # Seed Organization 1 (Swiggy)
    org1 = Organization(id="org-swiggy-uuid", name="Swiggy Delivery", slug="swiggy")
    # Seed Organization 2 (Zomato)
    org2 = Organization(id="org-zomato-uuid", name="Zomato Express", slug="zomato")
    db_session.add_all([org1, org2])
    await db_session.flush()

    # Super Admin User
    super_admin = User(
        id="user-super-admin-uuid",
        organization_id=org1.id,
        email="superadmin@gigguard.internal",
        password_hash=hash_password("SuperSecret123!"),
        full_name="Global Super Admin",
        is_active=True,
        roles=[roles[0]]
    )

    # Swiggy Admin User
    swiggy_admin = User(
        id="user-swiggy-admin-uuid",
        organization_id=org1.id,
        email="admin@swiggy.com",
        password_hash=hash_password("SwiggyAdmin123!"),
        full_name="Swiggy Ops Admin",
        is_active=True,
        roles=[roles[1]]
    )

    # Zomato Admin User
    zomato_admin = User(
        id="user-zomato-admin-uuid",
        organization_id=org2.id,
        email="admin@zomato.com",
        password_hash=hash_password("ZomatoAdmin123!"),
        full_name="Zomato Ops Admin",
        is_active=True,
        roles=[roles[1]]
    )

    db_session.add_all([super_admin, swiggy_admin, zomato_admin])
    await db_session.commit()

    return {
        "org1": org1,
        "org2": org2,
        "super_admin": super_admin,
        "swiggy_admin": swiggy_admin,
        "zomato_admin": zomato_admin
    }
