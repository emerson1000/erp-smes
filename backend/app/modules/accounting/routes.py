
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from .models import JournalEntry, JournalLine
from .schemas import JEIn, JEOut

router = APIRouter(prefix="/accounting", tags=["Accounting"])

@router.post("/journal", response_model=JEOut)
async def post_journal(payload: JEIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    if not payload.lines or not any(l.debit for l in payload.lines) or not any(l.credit for l in payload.lines):
        raise HTTPException(status_code=400, detail="Debe incluir líneas con débitos y créditos")
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(JournalEntry).values(organization_id=org_id, description=payload.description).returning(JournalEntry))
    entry = res.scalar_one()
    total_debit = 0
    total_credit = 0
    for l in payload.lines:
        total_debit += l.debit
        total_credit += l.credit
        await db.execute(insert(JournalLine).values(entry_id=entry.id, account_id=l.account_id, debit=l.debit, credit=l.credit))
    if round(float(total_debit),2) != round(float(total_credit),2):
        raise HTTPException(status_code=400, detail="Asiento no balanceado")
    await db.commit()
    return JEOut(id=entry.id, description=entry.description)
