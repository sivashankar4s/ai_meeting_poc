from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.persistence.models import RoleProfile

router = APIRouter()


@router.get("/profiles")
async def list_profiles(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(RoleProfile).order_by(RoleProfile.name))).scalars()
    # questions and expected concepts are deliberately not returned to the browser
    return [
        {"id": p.id, "name": p.name, "role": p.role, "experience_years": p.experience_years,
         "topics": p.topics, "duration_minutes": p.duration_minutes}
        for p in rows
    ]
