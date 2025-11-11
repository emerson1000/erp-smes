
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from lxml import etree
from app.core.deps import get_db, get_current_user
from app.modules.sales.dte_models import CAF, Folio

router = APIRouter(prefix="/caf", tags=["CAF & Folios"])

@router.post("/upload")
async def upload(organization_id: int, tipo_dte: int, caf_xml: UploadFile = File(...), db: AsyncSession = Depends(get_db), user=Depends(get_current_user)):
    xml_bytes = await caf_xml.read()
    try:
        root = etree.fromstring(xml_bytes)
    except Exception as e:
        raise HTTPException(400, f"CAF XML inválido: {e}")

    # Buscar rango de folios (elementos <DA><RNG><D> y <H> en CAF)
    d = root.xpath("//*[local-name()='RNG']/*[local-name()='D']/text()")
    h = root.xpath("//*[local-name()='RNG']/*[local-name()='H']/text()")
    if not d or not h:
        raise HTTPException(400, "No se pudo determinar rango de folios")
    desde, hasta = int(d[0]), int(h[0])

    res = await db.execute(insert(CAF).values(
        organization_id=organization_id, tipo_dte=tipo_dte,
        from_folio=desde, to_folio=hasta, xml=xml_bytes.decode("utf-8")
    ).returning(CAF.id))
    caf_id = res.scalar_one()

    # Precrear folios libres
    folios = [{"organization_id": organization_id, "tipo_dte": tipo_dte, "folio": f, "used": False} for f in range(desde, hasta+1)]
    for chunk in [folios[i:i+1000] for i in range(0, len(folios), 1000)]:
        await db.execute(Folio.__table__.insert(), chunk)
    await db.commit()
    return {"caf_id": caf_id, "folios_created": (hasta-desde+1)}

@router.get("/next-folio")
async def next_folio(organization_id: int, tipo_dte: int, db: AsyncSession = Depends(get_db), user=Depends(get_current_user)):
    q = await db.execute(select(Folio).where(Folio.organization_id==organization_id, Folio.tipo_dte==tipo_dte, Folio.used==False).order_by(Folio.folio.asc()))
    f = q.scalar_one_or_none()
    if not f:
        raise HTTPException(404, "Sin folios disponibles")
    return {"folio": f.folio, "folio_id": f.id}
