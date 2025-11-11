
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from app.modules.inventory.models import StockMove
from app.modules.finance.models import Account
from app.modules.accounting.models import JournalEntry, JournalLine
from decimal import Decimal

router = APIRouter(prefix="/logistics-auto", tags=["Logistics Auto Posting"])

def _price_from_reason(reason: str) -> Decimal:
    try:
        if reason and "@" in reason:
            return Decimal(reason.split("@",1)[1])
    except Exception:
        pass
    return Decimal("0")

@router.post("/receipt/post")
async def post_grni_from_receipt(stockmove_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    mv = (await db.execute(select(StockMove).where(StockMove.id==stockmove_id))).scalar_one_or_none()
    if not mv:
        raise HTTPException(404, "StockMove not found")
    if mv.qty <= 0:
        raise HTTPException(400, "Not a receipt")
    unit = _price_from_reason(mv.reason or "")
    amount = Decimal(str(mv.qty)) * unit
    inv = (await db.execute(select(Account).where(Account.code=="1.1.3"))).scalar_one_or_none()
    grni = (await db.execute(select(Account).where(Account.code=="2.1.3"))).scalar_one_or_none()
    if not (inv and grni):
        raise HTTPException(400, "Missing Inventory (1.1.3) or GRNI (2.1.3) accounts")
    je = (await db.execute(insert(JournalEntry).values(organization_id=mv.organization_id, description=f"Receipt {mv.id} posting").returning(JournalEntry))).scalar_one()
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=inv.id, debit=amount, credit=0))
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=grni.id, debit=0, credit=amount))
    await db.commit()
    return {"posted": True, "journal_entry_id": je.id, "amount": float(amount)}
