
from pydantic import BaseModel

class JELine(BaseModel):
    account_id: int
    debit: float = 0
    credit: float = 0

class JEIn(BaseModel):
    description: str
    lines: list[JELine]

class JEOut(BaseModel):
    id: int
    description: str
    class Config:
        from_attributes = True
