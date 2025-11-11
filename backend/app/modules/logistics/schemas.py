
from pydantic import BaseModel, EmailStr

class SupplierIn(BaseModel):
    name: str
    email: EmailStr | None = None

class SupplierOut(SupplierIn):
    id: int
    organization_id: int
    class Config:
        from_attributes = True
