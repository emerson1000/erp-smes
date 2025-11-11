
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, delete
from app.core.deps import get_db, get_current_user
from .models import Product
from .schemas import ProductIn, ProductOut

router = APIRouter(prefix="/inventory", tags=["Inventory"])

@router.post("/products", response_model=ProductOut)
async def create_product(payload: ProductIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    stmt = insert(Product).values(organization_id=org_id, **payload.model_dump()).returning(Product)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()

@router.get("/products", response_model=list[ProductOut])
async def list_products(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(select(Product).where(Product.organization_id==org_id).order_by(Product.id.desc()))
    return res.scalars().all()

@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(delete(Product).where(Product.id == product_id, Product.organization_id == org_id))
    if res.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    await db.commit()