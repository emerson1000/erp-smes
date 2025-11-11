
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.deps import get_db
from app.core.security import verify_password, create_token
from .schemas import TokenPair
from app.modules.users.models import User

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/login", response_model=TokenPair)
async def login(email: str, password: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenPair(
        access_token=create_token(user.email, 60),
        refresh_token=create_token(user.email, 60*24*7),
    )
