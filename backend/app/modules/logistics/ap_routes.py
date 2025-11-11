
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from app.core.permissions import require_permissions
from app.modules.logistics.models import PurchaseOrder
from app.modules.finance.models import Account
from app.modules.accounting.models import JournalEntry, JournalLine
router = APIRouter(prefix="/ap", tags=["Accounts Payable"])
@router.post("/vendor-invoice", dependencies=[Depends(require_permissions(["accounting:post"]))])
async def vendor_invoice(po_id: int, amount: float, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    po = (await db.execute(select(PurchaseOrder).where(PurchaseOrder.id==po_id))).scalar_one_or_none()
    if not po: raise HTTPException(404,"PO not found")
    grni = (await db.execute(select(Account).where(Account.code=="2.1.3"))).scalar_one_or_none()
    ap = (await db.execute(select(Account).where(Account.code=="2.1.1"))).scalar_one_or_none()
    if not (grni and ap): raise HTTPException(400,"Missing GRNI (2.1.3) or AP (2.1.1) accounts")
    je = (await db.execute(insert(JournalEntry).values(organization_id=po.organization_id, description=f"Vendor invoice PO {po.id}").returning(JournalEntry))).scalar_one()
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=grni.id, debit=amount, credit=0))
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=ap.id, debit=0, credit=amount))
    await db.commit(); return {"posted":True,"journal_entry_id":je.id}
