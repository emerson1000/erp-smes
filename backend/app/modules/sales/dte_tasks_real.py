
from app.core.celery_app import celery_app
from app.core.db import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, update, select
from app.modules.sales.dte_models import DTERecord
from app.modules.sales.dte_builder_gen import build_dte
from app.modules.sales.models import Invoice
from app.integrations.sii_dte.adapter import sign_xml_enveloped, enviar_sii, consultar_sii
from app.modules.sales.ted_utils import build_ted_hash

@celery_app.task(name="app.modules.sales.dte_tasks.issue_dte_real")
def issue_dte_real(invoice_id: int, organization_id: int, tipo_dte: int = 33, ref_invoice_folio: int | None = None):
    import asyncio
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            xml, folio = await build_dte(invoice_id, organization_id, db, tipo_dte=tipo_dte, ref_invoice_folio=ref_invoice_folio)
            inv = (await db.execute(select(Invoice).where(Invoice.id==invoice_id))).scalar_one_or_none()
            xml_signed = sign_xml_enveloped(xml.decode("utf-8"))
            track = await enviar_sii(xml_signed)
            # Build TED hash & QR (scaffold)
            ted, qr = build_ted_hash(xml_signed, tipo_dte, folio, int(inv.total or 0) if 'inv' in locals() else 0, '11111111-1')
            res = await db.execute(insert(DTERecord).values(invoice_id=invoice_id, track_id=track, status="ENVIADO", tipo_dte=tipo_dte, folio=folio, ted_hash=ted, qr_url=qr, xml_signed=xml_signed.decode('utf-8')).returning(DTERecord.id))
            await db.commit()
            return res.scalar_one()
    return asyncio.get_event_loop().run_until_complete(_run())

@celery_app.task(name="app.modules.sales.dte_tasks.poll_status_real")
def poll_status_real(dte_id: int):
    import asyncio
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
            if not rec: return None
            status = await consultar_sii(rec.track_id)
            st = "ACEPTADO" if "ACEPT" in (status.get("raw","").upper()) else rec.status
            await db.execute(update(DTERecord).where(DTERecord.id==dte_id).values(status=st))
            await db.commit()
            return status
    return asyncio.get_event_loop().run_until_complete(_run())
