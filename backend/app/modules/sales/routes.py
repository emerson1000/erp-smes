
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, delete
from app.core.deps import get_db, get_current_user
from .models import Customer
from .schemas import CustomerIn, CustomerOut

router = APIRouter(prefix="/sales", tags=["Sales"])

@router.post("/customers", response_model=CustomerOut)
async def create_customer(payload: CustomerIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    stmt = insert(Customer).values(organization_id=org_id, **payload.model_dump()).returning(Customer)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()

@router.get("/customers", response_model=list[CustomerOut])
async def list_customers(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(select(Customer).where(Customer.organization_id==org_id).order_by(Customer.id.desc()))
    return res.scalars().all()

@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(customer_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(delete(Customer).where(Customer.id == customer_id, Customer.organization_id == org_id))
    if res.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    await db.commit()

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, update
from app.core.deps import get_db, get_current_user
from .models import Customer, Tax, Quote, QuoteLine, SalesOrder, SOLine
from ..inventory.models import Product
from ..finance.models import Account
from ..accounting.models import JournalEntry, JournalLine
from reportlab.pdfgen import canvas
from io import BytesIO
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/sales-extended", tags=["Sales Extended"])

@router.post("/taxes")
async def create_tax(name: str, rate: float, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(Tax).values(organization_id=org_id, name=name, rate=rate).returning(Tax))
    await db.commit()
    return res.scalar_one()

@router.post("/quotes")
async def create_quote(customer_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(Quote).values(organization_id=org_id, customer_id=customer_id).returning(Quote))
    await db.commit()
    return res.scalar_one()

@router.post("/quotes/{qid}/lines")
async def add_quote_line(qid: int, product_id: int, qty: float, price: float, tax_id: int | None = None, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    await db.execute(insert(QuoteLine).values(quote_id=qid, product_id=product_id, qty=qty, price=price, tax_id=tax_id))
    await db.commit()
    return {"ok": True}

@router.post("/quotes/{qid}/confirm")
async def quote_to_order(qid: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    # make SalesOrder from Quote
    res = await db.execute(select(Quote).where(Quote.id==qid))
    q = res.scalar_one()
    so_res = await db.execute(insert(SalesOrder).values(organization_id=q.organization_id, customer_id=q.customer_id, status='confirmed').returning(SalesOrder))
    so = so_res.scalar_one()
    # copy lines
    lines = (await db.execute(select(QuoteLine).where(QuoteLine.quote_id==qid))).scalars().all()
    for ln in lines:
        await db.execute(insert(SOLine).values(order_id=so.id, product_id=ln.product_id, qty=ln.qty, price=ln.price, tax_id=ln.tax_id))
    await db.commit()
    return {"order_id": so.id}

@router.get("/quotes/{qid}/pdf")
async def quote_pdf(qid: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    buffer = BytesIO()
    c = canvas.Canvas(buffer)
    c.setTitle(f"Quote {qid}")
    c.drawString(50, 800, f"Quote #{qid}")
    c.drawString(50, 780, "Cliente: ...")
    c.drawString(50, 760, "Detalle:")
    # simple lines
    c.drawString(60, 740, "Producto   Cantidad   Precio")
    y = 720
    res = await db.execute(select(QuoteLine).where(QuoteLine.quote_id==qid))
    for ln in res.scalars().all():
        c.drawString(60, y, f"{ln.product_id}   {ln.qty}   {ln.price}")
        y -= 20
    c.showPage(); c.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf")
