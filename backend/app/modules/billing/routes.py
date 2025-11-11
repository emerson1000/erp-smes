
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, update
from app.core.deps import get_db, get_current_user
from app.core.permissions import require_permissions
from app.modules.sales.models import Invoice
from app.modules.finance.models import Account
from app.modules.accounting.models import JournalEntry, JournalLine
from decimal import Decimal
router = APIRouter(prefix="/billing", tags=["Billing"])
@router.post("/invoices/{invoice_id}/post", dependencies=[Depends(require_permissions(["accounting:post"]))])
async def post_invoice(invoice_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv: raise HTTPException(404, "Invoice not found")
    if inv.status == "posted": return {"status":"already_posted"}
    ar = (await db.execute(select(Account).where(Account.code=="1.2.1"))).scalar_one_or_none()
    income = (await db.execute(select(Account).where(Account.code=="4.1.1"))).scalar_one_or_none()
    tax = (await db.execute(select(Account).where(Account.code=="2.1.2"))).scalar_one_or_none()
    if not (ar and income): raise HTTPException(400, "Required accounts missing (1.2.1, 4.1.1)")
    total = Decimal(inv.total or 0); tax_amt = Decimal("0.00")
    je = (await db.execute(insert(JournalEntry).values(organization_id=inv.organization_id, description=f"Posting Invoice {inv.id}").returning(JournalEntry))).scalar_one()
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=ar.id, debit=total+tax_amt, credit=0))
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=income.id, debit=0, credit=total))
    if tax and tax_amt>0: await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=tax.id, debit=0, credit=tax_amt))
    await db.execute(update(Invoice).where(Invoice.id==invoice_id).values(status="posted")); await db.commit()
    return {"posted":True,"journal_entry_id":je.id}
@router.post("/invoices/{invoice_id}/credit-note", dependencies=[Depends(require_permissions(["accounting:post"]))])
async def credit_note(invoice_id: int, amount: float, reason: str, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv: raise HTTPException(404,"Invoice not found")
    ar = (await db.execute(select(Account).where(Account.code=="1.2.1"))).scalar_one_or_none()
    income = (await db.execute(select(Account).where(Account.code=="4.1.1"))).scalar_one_or_none()
    je = (await db.execute(insert(JournalEntry).values(organization_id=inv.organization_id, description=f"Credit note INV {invoice_id}: {reason}").returning(JournalEntry))).scalar_one()
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=ar.id, debit=0, credit=amount))
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=income.id, debit=amount, credit=0))
    await db.commit(); return {"credit_note_posted":True,"journal_entry_id":je.id}
