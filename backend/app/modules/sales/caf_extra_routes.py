
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.deps import get_db, get_current_user
from app.modules.sales.dte_models import CAF, Folio

router = APIRouter(prefix="/caf", tags=["CAF & Folios"])

@router.get("/list")
async def caf_list(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    rows = (await db.execute(select(CAF))).scalars().all()
    return [{"id": r.id, "organization_id": r.organization_id, "tipo_dte": r.tipo_dte, "from": r.from_folio, "to": r.to_folio} for r in rows]

@router.get("/{caf_id}/folios")
async def caf_folios(caf_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    caf = (await db.execute(select(CAF).where(CAF.id==caf_id))).scalar_one_or_none()
    if not caf: raise HTTPException(404, "CAF no encontrado")
    rows = (await db.execute(select(Folio).where(Folio.organization_id==caf.organization_id, Folio.tipo_dte==caf.tipo_dte).order_by(Folio.folio.asc()))).scalars().all()
    return [{"id": f.id, "folio": f.folio, "used": f.used} for f in rows]

@router.get("/usage-stats")
async def usage_stats(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    q = await db.execute(select(Folio.tipo_dte, func.count().label("total"), func.sum(func.case((Folio.used==True,1), else_=0)).label("used")).group_by(Folio.tipo_dte))
    out = []
    for tipo, total, used in q:
        out.append({"tipo_dte": tipo, "total": int(total or 0), "used": int(used or 0), "free": int((total or 0)-(used or 0))})
    return out
