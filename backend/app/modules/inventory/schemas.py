
from pydantic import BaseModel

class ProductIn(BaseModel):
    sku: str
    name: str
    unit: str = "ea"
    price: float = 0.0

class ProductOut(ProductIn):
    id: int
    organization_id: int
    class Config:
        from_attributes = True
