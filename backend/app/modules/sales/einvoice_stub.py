
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from app.modules.sales.models import Invoice, InvoiceLine, Customer
router = APIRouter(prefix="/e-invoice", tags=["Electronic Invoicing (CL)"])

@router.get("/payload/{invoice_id}")
async def preview_payload(invoice_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv:
        from fastapi import HTTPException; raise HTTPException(404, "Invoice not found")
    lines = (await db.execute(select(InvoiceLine).where(InvoiceLine.invoice_id==invoice_id))).scalars().all()
    cust = (await db.execute(select(Customer).where(Customer.id==inv.customer_id))).scalar_one_or_none()
    payload = {
        "Encabezado": {
            "IdDoc": {"TipoDTE": 33, "Folio": inv.id},
            "Emisor": {"RUTEmisor":"00000000-0","RznSocEmisor":"Tu Empresa SpA"},
            "Receptor": {"RUTRecep":"11111111-1","RznSocRecep": getattr(cust,'name','Cliente')},
        },
        "Detalle": [
            {"NmbItem": f"Product {ln.product_id}", "QtyItem": float(ln.qty), "PrcItem": float(ln.price)} for ln in lines
        ],
        "Totales": {"MntNeto": float(inv.total or 0), "IVA": 0, "MntTotal": float(inv.total or 0)}
    }
    return payload
