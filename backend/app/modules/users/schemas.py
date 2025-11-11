
from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None
    organization_id: int | None = None

class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str | None
    role: str
    organization_id: int | None
    class Config:
        from_attributes = True

class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
