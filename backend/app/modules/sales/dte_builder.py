
from lxml import etree
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from app.modules.sales.models import Invoice, InvoiceLine, Customer
from app.modules.sales.dte_models import Folio, DTERecord
from decimal import Decimal

IVA_RATE = Decimal("0.19")

async def build_dte_with_folio(invoice_id: int, organization_id: int, db: AsyncSession) -> bytes:
    inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
    if not inv:
        raise ValueError("Invoice not found")
    cust = (await db.execute(select(Customer).where(Customer.id==inv.customer_id))).scalar_one_or_none()
    lines = (await db.execute(select(InvoiceLine).where(InvoiceLine.invoice_id==invoice_id))).scalars().all()

    # asignar folio
    folio = (await db.execute(select(Folio).where(Folio.organization_id==organization_id, Folio.tipo_dte==33, Folio.used==False).order_by(Folio.folio.asc()))).scalar_one_or_none()
    if not folio:
        raise ValueError("Sin folios disponibles")
    await db.execute(update(Folio).where(Folio.id==folio.id).values(used=True))

    neto = Decimal("0")
    for ln in lines:
        neto += Decimal(str(ln.qty))*Decimal(str(ln.price))
    iva = (neto*IVA_RATE).quantize(Decimal("1."))  # redondeo simple
    total = neto + iva

    DTE = etree.Element("DTE")
    Doc = etree.SubElement(DTE, "Documento")
    Enc = etree.SubElement(Doc, "Encabezado")
    IdDoc = etree.SubElement(Enc, "IdDoc")
    etree.SubElement(IdDoc, "TipoDTE").text = "33"
    etree.SubElement(IdDoc, "Folio").text = str(folio.folio)

    Emisor = etree.SubElement(Enc, "Emisor")
    etree.SubElement(Emisor, "RUTEmisor").text = "00000000-0"
    etree.SubElement(Emisor, "RznSocEmisor").text = "Tu Empresa SpA"

    Recep = etree.SubElement(Enc, "Receptor")
    etree.SubElement(Recep, "RUTRecep").text = "11111111-1"
    etree.SubElement(Recep, "RznSocRecep").text = getattr(cust, "name", "Cliente")

    Tot = etree.SubElement(Doc, "Totales")
    etree.SubElement(Tot, "MntNeto").text = str(int(neto))
    etree.SubElement(Tot, "IVA").text = str(int(iva))
    etree.SubElement(Tot, "MntTotal").text = str(int(total))

    for i, ln in enumerate(lines, start=1):
        Det = etree.SubElement(Doc, "Detalle")
        etree.SubElement(Det, "NroLinDet").text = str(i)
        etree.SubElement(Det, "NmbItem").text = f"Product {ln.product_id}"
        etree.SubElement(Det, "QtyItem").text = str(ln.qty)
        etree.SubElement(Det, "PrcItem").text = str(int(Decimal(str(ln.price))))

    return etree.tostring(DTE, encoding="utf-8", xml_declaration=True)
