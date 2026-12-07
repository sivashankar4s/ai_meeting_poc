from sqlalchemy import select

from app.persistence.models import RoleProfile
from app.sessions import service


async def make_session(factory):
    async with factory() as db:
        profile = (await db.execute(select(RoleProfile))).scalars().first()
        return (await service.create_session(db, profile.id, "t")).id
