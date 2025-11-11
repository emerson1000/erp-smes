
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, delete
from app.core.deps import get_db, get_current_user
from .models import Supplier
from .schemas import SupplierIn, SupplierOut

router = APIRouter(prefix="/logistics", tags=["Logistics"])

@router.post("/suppliers", response_model=SupplierOut)
async def create_supplier(payload: SupplierIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    stmt = insert(Supplier).values(organization_id=org_id, **payload.model_dump()).returning(Supplier)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()

@router.get("/suppliers", response_model=list[SupplierOut])
async def list_suppliers(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(select(Supplier).where(Supplier.organization_id==org_id).order_by(Supplier.id.desc()))
    return res.scalars().all()

@router.delete("/suppliers/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(supplier_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(delete(Supplier).where(Supplier.id == supplier_id, Supplier.organization_id == org_id))
    if res.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")
    await db.commit()

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from .models import Supplier, PurchaseOrder
from ..inventory.models import StockMove
router = APIRouter(prefix="/logistics-extended", tags=["Logistics Extended"])

@router.post("/purchase-orders")
async def create_po(supplier_id: int, total: float, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(PurchaseOrder).values(organization_id=org_id, supplier_id=supplier_id, total=total, status='open').returning(PurchaseOrder))
    await db.commit()
    return res.scalar_one()

@router.post("/receipts")
async def receive_po(po_id: int, product_id: int, warehouse_id: int, qty: float, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    # create stock move (Kardex)
    await db.execute(insert(StockMove).values(organization_id=org_id, product_id=product_id, warehouse_id=warehouse_id, qty=qty, reason='receipt'))
    await db.commit()
    return {"ok": True}
