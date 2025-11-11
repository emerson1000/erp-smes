
from app.core.celery_app import celery_app
from app.core.db import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, update
from app.modules.sales.dte_models import DTERecord, DTERetryLog
from app.integrations.sii_dte.adapter import enviar_sii

@celery_app.task(name="app.modules.sales.dte_tasks.retry_dte")
def retry_dte(dte_id: int):
    import asyncio, datetime as dt
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
            if not rec or not getattr(rec, "xml_signed", None):
                return {"error":"xml_signed not found"}
            # resend same XML to SII
            track = await enviar_sii(rec.xml_signed.encode("utf-8") if isinstance(rec.xml_signed, str) else rec.xml_signed)
            # log attempt
            log_id = (await db.execute(insert(DTERetryLog).values(dte_id=dte_id, track_id=track, status="REENVIADO").returning(DTERetryLog.id))).scalar_one()
            # update record
            await db.execute(update(DTERecord).where(DTERecord.id==dte_id).values(status="ENVIADO", last_retry_at=dt.datetime.utcnow(), last_track_id=track))
            await db.commit()
            return {"track_id": track, "log_id": log_id}
    return asyncio.get_event_loop().run_until_complete(_run())
