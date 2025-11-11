
from pydantic import BaseModel

class WOIn(BaseModel):
    title: str
    description: str | None = None

class WOOut(WOIn):
    id: int
    organization_id: int
    status: str
    class Config:
        from_attributes = True
