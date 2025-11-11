
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, update
from app.core.deps import get_db, get_current_user
from app.core.permissions import require_permissions
from app.modules.sales.models import Invoice, InvoiceLine
from app.modules.inventory.models import StockMove
from app.modules.finance.models import Account
from app.modules.accounting.models import JournalEntry, JournalLine
from decimal import Decimal

router = APIRouter(prefix="/billing-cogs", tags=["Billing COGS"])

async def _avg_cost(db, product_id: int):
    # Weighted average based on StockMove.reason="receipt@<unit>"
    from sqlalchemy import select
    from decimal import Decimal
    moves = (await db.execute(select(StockMove).where(StockMove.product_id==product_id).order_by(StockMove.id.asc()))).scalars().all()
    qty = Decimal("0"); val = Decimal("0")
    for m in moves:
        price = Decimal("0")
        if m.reason and "@" in m.reason:
            try: price = Decimal(m.reason.split("@",1)[1])
            except: price = Decimal("0")
        q = Decimal(str(m.qty))
        if q > 0:
            val += q*price; qty += q
        else:
            unit = (val/qty) if qty else Decimal("0")
            val += q*unit; qty += q
    unit = (val/qty) if qty else Decimal("0")
    return unit

@router.post("/invoices/{invoice_id}/post-cogs", dependencies=[Depends(require_permissions(["accounting:post"]))])
async def post_invoice_cogs(invoice_id: int, method: str = "wavg", db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv: raise HTTPException(404, "Invoice not found")
    lines = (await db.execute(select(InvoiceLine).where(InvoiceLine.invoice_id==invoice_id))).scalars().all()
    if not lines: return {"skipped":"no_lines"}

    inv_acc = (await db.execute(select(Account).where(Account.code=="1.1.3"))).scalar_one_or_none() # Inventory
    cogs = (await db.execute(select(Account).where(Account.code=="5.1.1"))).scalar_one_or_none()   # COGS
    if not (inv_acc and cogs):
        raise HTTPException(400, "Missing Inventory (1.1.3) or COGS (5.1.1) accounts")

    total_cogs = Decimal("0")
    for ln in lines:
        qty = Decimal(str(ln.qty or 0))
        if qty <= 0: continue
        if method=="wavg":
            unit = await _avg_cost(db, ln.product_id)
        else:
            # simple FIFO: issue at avg for now to keep deterministic without lot tracking here
            unit = await _avg_cost(db, ln.product_id)
        total_cogs += qty * unit
        # create stock issue move for traceability
        await db.execute(insert(StockMove).values(organization_id=inv.organization_id, product_id=ln.product_id, warehouse_id=1, qty=float(-qty), reason=f"sale@{unit}"))

    je = (await db.execute(insert(JournalEntry).values(organization_id=inv.organization_id, description=f"COGS Invoice {inv.id}").returning(JournalEntry))).scalar_one()
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=cogs.id, debit=total_cogs, credit=0))
    await db.execute(insert(JournalLine).values(entry_id=je.id, account_id=inv_acc.id, debit=0, credit=total_cogs))
    await db.commit()
    return {"posted": True, "journal_entry_id": je.id, "total_cogs": float(total_cogs)}
