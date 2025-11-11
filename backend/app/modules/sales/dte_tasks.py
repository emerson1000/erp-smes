
from app.core.celery_app import celery_app
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, update, select
from app.core.db import AsyncSessionLocal
from app.integrations.sii_dte import build_xml_stub, sign_xml_stub, send_to_sii_stub, get_status_stub
from app.modules.sales.dte_models import DTERecord
from app.modules.sales.models import Invoice

@celery_app.task(name="app.modules.sales.dte_tasks.issue_dte")
def issue_dte(invoice_id: int):
    import asyncio
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            xml = build_xml_stub(invoice_id)
            signed = sign_xml_stub(xml)
            track = await send_to_sii_stub(signed)
            res = await db.execute(insert(DTERecord).values(invoice_id=invoice_id, track_id=track, status="ENVIADO").returning(DTERecord.id))
            await db.commit()
            return res.scalar_one()
    return asyncio.get_event_loop().run_until_complete(_run())

@celery_app.task(name="app.modules.sales.dte_tasks.poll_status")
def poll_status(dte_id: int):
    import asyncio
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
            if not rec: return None
            status = await get_status_stub(rec.track_id)
            await db.execute(update(DTERecord).where(DTERecord.id==dte_id).values(status=status.get("status")))
            await db.commit()
            return status
    return asyncio.get_event_loop().run_until_complete(_run())
