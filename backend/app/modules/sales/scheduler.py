
from app.core.celery_app import celery_app
from app.core.db import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.modules.sales.dte_models import DTERecord
from app.modules.sales.dte_tasks_real import poll_status_real

@celery_app.task(name="app.modules.sales.scheduler.poll_dte_pending")
def poll_dte_pending():
    import asyncio
    async def _run():
        async with AsyncSessionLocal() as db:  # type: AsyncSession
            rows = (await db.execute(select(DTERecord).where(DTERecord.status=='ENVIADO'))).scalars().all()
            for r in rows:
                poll_status_real.delay(r.id)
    return asyncio.get_event_loop().run_until_complete(_run())
