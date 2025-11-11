
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert
from app.core.deps import get_db, get_current_user
from app.modules.users.models import Organization
from pydantic import BaseModel

router = APIRouter(prefix="/tenants", tags=["Tenants"])

class OrgCreate(BaseModel):
    name: str

@router.get("/")
async def list_orgs(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    res = await db.execute(select(Organization))
    return [dict(id=o.id, name=o.name) for o in res.scalars().all()]

@router.post("/")
async def create_org(payload: OrgCreate, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    stmt = insert(Organization).values(name=payload.name).returning(Organization)
    res = await db.execute(stmt)
    await db.commit()
    o = res.scalar_one()
    return {"id": o.id, "name": o.name}
