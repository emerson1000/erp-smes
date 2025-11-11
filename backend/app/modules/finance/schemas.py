
from pydantic import BaseModel

class AccountIn(BaseModel):
    code: str
    name: str
    type: str

class AccountOut(AccountIn):
    id: int
    organization_id: int
    class Config:
        from_attributes = True
