
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from .models import WorkOrder
from .schemas import WOIn, WOOut

router = APIRouter(prefix="/operations", tags=["Operations"])

@router.post("/work-orders", response_model=WOOut)
async def create_wo(payload: WOIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    stmt = insert(WorkOrder).values(organization_id=org_id, **payload.model_dump()).returning(WorkOrder)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()

@router.get("/work-orders", response_model=list[WOOut])
async def list_wo(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(select(WorkOrder).where(WorkOrder.organization_id==org_id).order_by(WorkOrder.id.desc()))
    return res.scalars().all()
