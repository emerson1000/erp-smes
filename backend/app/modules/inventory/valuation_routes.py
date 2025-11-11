
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from app.modules.inventory.models import StockMove
from decimal import Decimal
router = APIRouter(prefix="/inventory-valuation", tags=["Inventory Valuation"])
def _price(m): 
    try: 
        return Decimal(m.reason.split("@",1)[1]) if m.reason and "@" in m.reason else Decimal("0")
    except: return Decimal("0")
@router.get("/fifo/{product_id}")
async def fifo(product_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    moves = (await db.execute(select(StockMove).where(StockMove.product_id==product_id).order_by(StockMove.id.asc()))).scalars().all()
    lots=[]; 
    for m in moves:
        q=Decimal(str(m.qty)); p=_price(m)
        if q>0: lots.append([q,p])
        else:
            to_issue=-q
            while to_issue>0 and lots:
                take=min(lots[0][0], to_issue)
                lots[0][0]-=take
                if lots[0][0]==0: lots.pop(0)
                to_issue-=take
    tq=sum((q for q,_ in lots), Decimal("0")); tv=sum((q*c for q,c in lots), Decimal("0"))
    unit=float((tv/tq) if tq else Decimal("0"))
    return {"qty": float(tq), "value": float(tv), "unit_cost": unit}
@router.get("/wavg/{product_id}")
async def wavg(product_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    moves = (await db.execute(select(StockMove).where(StockMove.product_id==product_id).order_by(StockMove.id.asc()))).scalars().all()
    qty=Decimal("0"); val=Decimal("0")
    for m in moves:
        q=Decimal(str(m.qty)); p=_price(m)
        if q>0: val+=q*p; qty+=q
        else:
            unit=(val/qty) if qty else Decimal("0")
            val+=q*unit; qty+=q
    unit=float((val/qty) if qty else Decimal("0"))
    return {"qty": float(qty), "value": float(val), "unit_cost": unit}
