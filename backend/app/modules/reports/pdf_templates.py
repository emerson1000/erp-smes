
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from app.modules.sales.models import Quote, QuoteLine, Customer
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from fastapi.responses import StreamingResponse
from io import BytesIO

router = APIRouter(prefix="/pdfx", tags=["PDF Templates"])

def _header(c, w, h, title):
    c.setFont("Helvetica-Bold", 18); c.drawString(20*mm, h-25*mm, title)
    c.setFont("Helvetica", 8); c.drawRightString(w-20*mm, h-20*mm, "Your Company · RUT 00.000.000-0")
    c.line(20*mm, h-27*mm, w-20*mm, h-27*mm)

@router.get("/quote/{quote_id}")
async def quote_pdf(quote_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    q = (await db.execute(select(Quote).where(Quote.id==quote_id))).scalar_one_or_none()
    if not q:
        from fastapi import HTTPException; raise HTTPException(404, "Quote not found")
    lines = (await db.execute(select(QuoteLine).where(QuoteLine.quote_id==quote_id))).scalars().all()
    buf = BytesIO(); from reportlab.lib.pagesizes import A4
    c = canvas.Canvas(buf, pagesize=A4); w,h=A4
    _header(c,w,h,"QUOTE")
    y=h-40*mm; c.setFont("Helvetica",10); c.drawString(20*mm,y, f"Quote #{q.id}"); y-=10*mm
    c.setFont("Helvetica-Bold",10); c.drawString(20*mm,y, "Items"); y-=6*mm
    c.setFont("Helvetica",10)
    total=0
    for ln in lines:
        line = f"Product {ln.product_id}  x{ln.qty}  @ {ln.price}"
        c.drawString(22*mm,y, line); y-=6*mm
        total += float(ln.qty*ln.price)
    y-=4*mm; c.line(20*mm,y, w-20*mm,y); y-=8*mm
    c.setFont("Helvetica-Bold",12); c.drawString(20*mm,y,"TOTAL"); c.drawRightString(w-20*mm,y, f"{total:,.0f}")
    c.showPage(); c.save(); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf")
