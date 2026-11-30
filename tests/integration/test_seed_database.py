import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Organization, User, Role

@pytest.mark.asyncio
async def test_seeded_data_integrity(seed_data, db_session: AsyncSession):
    # Check that organizations exist
    orgs = (await db_session.execute(select(Organization))).scalars().all()
    assert len(orgs) >= 2

    # Check that users and roles exist
    users = (await db_session.execute(select(User))).scalars().all()
    assert len(users) >= 3

    roles = (await db_session.execute(select(Role))).scalars().all()
    assert len(roles) >= 5
