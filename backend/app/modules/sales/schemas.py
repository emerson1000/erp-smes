
from pydantic import BaseModel, EmailStr

class CustomerIn(BaseModel):
    name: str
    email: EmailStr | None = None

class CustomerOut(CustomerIn):
    id: int
    organization_id: int
    class Config:
        from_attributes = True
