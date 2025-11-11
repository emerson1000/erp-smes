
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from .dte_models import DTERecord
from .dte_tasks import issue_dte, poll_status

router = APIRouter(prefix="/e-invoice", tags=["Electronic Invoicing (CL) Tasks"])

@router.post("/issue/{invoice_id}")
async def issue(invoice_id: int, current=Depends(get_current_user)):
    task_id = issue_dte.delay(invoice_id).id
    return {"queued": True, "task": task_id}

@router.get("/status/{dte_id}")
async def status(dte_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    rec = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
    if not rec: raise HTTPException(404, "DTE not found")
    return {"dte_id": rec.id, "invoice_id": rec.invoice_id, "track_id": rec.track_id, "status": rec.status}
