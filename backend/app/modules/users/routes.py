
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert
from app.core.deps import get_db, get_current_user
from .schemas import UserCreate, UserOut
from .models import User
from app.core.security import hash_password

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserOut)
async def me(current=Depends(get_current_user)):
    return current

@router.post("/", response_model=UserOut)
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    hashed = hash_password(payload.password)
    stmt = insert(User).values(
        email=payload.email, hashed_password=hashed,
        full_name=payload.full_name, organization_id=payload.organization_id
    ).returning(User)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()
