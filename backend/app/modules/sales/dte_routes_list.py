
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db, get_current_user
from .dte_models import DTERecord

router = APIRouter(prefix="/e-invoice-real", tags=["Electronic Invoicing (CL) – Real"])

@router.get("/records")
async def records(organization_id: int | None = None, invoice_id: int | None = None, limit: int = Query(50, le=200), offset: int = 0, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    stmt = select(DTERecord).order_by(DTERecord.id.desc())
    if invoice_id:
        stmt = stmt.where(DTERecord.invoice_id==invoice_id)
    # organization filter would need join to invoice; keep simple for now
    rows = (await db.execute(stmt.offset(offset).limit(limit))).scalars().all()
    return [{"id": r.id, "invoice_id": r.invoice_id, "track_id": r.track_id, "status": r.status, "tipo_dte": getattr(r,'tipo_dte',None), "folio": getattr(r,'folio',None), "last_retry_at": getattr(r,'last_retry_at',None), "last_track_id": getattr(r,'last_track_id',None)} for r in rows]

@router.get("/records/{dte_id}")
async def record_detail(dte_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    r = (await db.execute(select(DTERecord).where(DTERecord.id==dte_id))).scalar_one_or_none()
    if not r: raise HTTPException(404, "DTE not found")
    return {"id": r.id, "invoice_id": r.invoice_id, "track_id": r.track_id, "status": r.status}
