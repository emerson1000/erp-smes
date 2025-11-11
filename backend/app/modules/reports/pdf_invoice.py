
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from app.modules.sales.models import Invoice, InvoiceLine, Customer
from app.modules.sales.dte_models import DTERecord
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
import qrcode
from io import BytesIO as _BIO
from fastapi.responses import StreamingResponse
from io import BytesIO

router = APIRouter(prefix="/pdf", tags=["PDF"])

@router.get("/invoice/{invoice_id}")
async def invoice_pdf(invoice_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    cust = (await db.execute(select(Customer).where(Customer.id==inv.customer_id))).scalar_one_or_none()
    lines = (await db.execute(select(InvoiceLine).where(InvoiceLine.invoice_id==invoice_id))).scalars().all()

    buf = BytesIO(); c = canvas.Canvas(buf, pagesize=A4); w,h=A4
    # Header
    title_map={33:"INVOICE",39:"BOLETA",61:"CREDIT NOTE"}
    title=title_map.get(getattr(inv,'tipo_dte',33),"INVOICE")
    c.setFont("Helvetica-Bold", 16); c.drawString(20*mm, h-25*mm, title)
    c.setFont("Helvetica", 9)
    c.drawRightString(w-20*mm, h-20*mm, "Tu Empresa SpA · RUT 00.000.000-0")
    c.line(20*mm, h-27*mm, w-20*mm, h-27*mm)

    # Meta
    y = h-40*mm
    c.setFont("Helvetica", 10)
    c.drawString(20*mm, y, f"Invoice #: {invoice_id}"); y -= 6*mm
    c.drawString(20*mm, y, f"Customer: {getattr(cust,'name','N/A')}"); y -= 10*mm

    # Table header
    c.setFont("Helvetica-Bold", 10)
    c.drawString(20*mm, y, "Item")
    c.drawRightString(w-60*mm, y, "Qty")
    c.drawRightString(w-40*mm, y, "Price")
    c.drawRightString(w-20*mm, y, "Total")
    y -= 5*mm
    c.line(20*mm, y, w-20*mm, y); y -= 5*mm
    c.setFont("Helvetica", 10)

    neto = 0
    for ln in lines:
        total = float(ln.qty*ln.price)
        neto += total
        c.drawString(20*mm, y, f"Product {ln.product_id}")
        c.drawRightString(w-60*mm, y, f"{ln.qty:.0f}")
        c.drawRightString(w-40*mm, y, f"{ln.price:,.0f}")
        c.drawRightString(w-20*mm, y, f"{total:,.0f}")
    # Fetch TED/QR from DB if available
    rec = (await db.execute(select(DTERecord).where(DTERecord.invoice_id==invoice_id))).scalar_one_or_none()
    if rec and getattr(rec, "qr_url", None):
        import qrcode
        from io import BytesIO as _BIO
        qr = qrcode.QRCode(box_size=2, border=1)
        qr.add_data(rec.qr_url)
        qr.make(fit=True)
        img = qr.make_image()
        buf_qr = _BIO(); img.save(buf_qr, format="PNG"); buf_qr.seek(0)
        c.drawImage(buf_qr, 20*mm, 20*mm, 25*mm, 25*mm, preserveAspectRatio=True, mask='auto')
        c.setFont("Helvetica", 8)
        if getattr(rec, "ted_hash", None):
            c.drawString(50*mm, 25*mm, f"TED: {rec.ted_hash}")
        c.setFont("Helvetica", 8)
        c.drawString(20*mm, 15*mm, "Timbre Electrónico SII - Documento Tributario Electrónico")

    c.showPage(); y = h-30*mm

    iva = round(neto*0.19)
    total = neto + iva

    # Totals
    if y < 30*mm:
        c.showPage(); y = h-50*mm
    c.line(20*mm, y, w-20*mm, y); y -= 8*mm
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(w-40*mm, y, "Neto:")
    c.drawRightString(w-20*mm, y, f"{neto:,.0f}"); y -= 6*mm
    c.drawRightString(w-40*mm, y, "IVA (19%):")
    c.drawRightString(w-20*mm, y, f"{iva:,.0f}"); y -= 6*mm
    c.drawRightString(w-40*mm, y, "TOTAL:")
    c.drawRightString(w-20*mm, y, f"{total:,.0f}")
    # Fetch TED/QR from DB if available
    rec = (await db.execute(select(DTERecord).where(DTERecord.invoice_id==invoice_id))).scalar_one_or_none()
    if rec and getattr(rec, "qr_url", None):
        import qrcode
        from io import BytesIO as _BIO
        qr = qrcode.QRCode(box_size=2, border=1)
        qr.add_data(rec.qr_url)
        qr.make(fit=True)
        img = qr.make_image()
        buf_qr = _BIO(); img.save(buf_qr, format="PNG"); buf_qr.seek(0)
        c.drawImage(buf_qr, 20*mm, 20*mm, 25*mm, 25*mm, preserveAspectRatio=True, mask='auto')
        c.setFont("Helvetica", 8)
        if getattr(rec, "ted_hash", None):
            c.drawString(50*mm, 25*mm, f"TED: {rec.ted_hash}")
        c.setFont("Helvetica", 8)
        c.drawString(20*mm, 15*mm, "Timbre Electrónico SII - Documento Tributario Electrónico")

    c.showPage(); c.save(); buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf")
