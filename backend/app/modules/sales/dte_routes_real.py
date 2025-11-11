
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from .dte_models import DTERecord
from .dte_tasks_real import issue_dte_real, poll_status_real
from .caf_routes import router as caf_router

router = APIRouter(prefix="/e-invoice-real", tags=["Electronic Invoicing (CL) – Real"])
router.include_router(caf_router, prefix="")

@router.post("/issue/{invoice_id}")
async def issue(invoice_id: int, organization_id: int, tipo_dte: int = Query(33, enum=[33,39,61]), ref_invoice_folio: int | None = None, current=Depends(get_current_user)):
    task_id = issue_dte_real.delay(invoice_id, organization_id, tipo_dte, ref_invoice_folio).id
    return {"queued": True, "task": task_id}

@router.get("/status/{dte_id}")
async def status(dte_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
    if not rec: raise HTTPException(404, "DTE not found")
    return {"dte_id": rec.id, "invoice_id": rec.invoice_id, "track_id": rec.track_id, "status": rec.status, "tipo_dte": rec.tipo_dte, "folio": rec.folio}

@router.get("/xml/{dte_id}")
async def xml_signed(dte_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
    if not rec or not getattr(rec, "xml_signed", None):
        raise HTTPException(404, "XML firmado no disponible")
    from fastapi.responses import Response
    return Response(rec.xml_signed, media_type="application/xml")

from .dte_tasks_retry import retry_dte

@router.post("/retry/{dte_id}")
async def retry(dte_id: int, current=Depends(get_current_user)):
    task_id = retry_dte.delay(dte_id).id
    return {"queued": True, "task": task_id}
