
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.db import init_db
from app.core.middleware import OrgMiddleware
from app.modules.routers import routers as module_routers

app = FastAPI(title="ERP SMES", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(OrgMiddleware)

@app.on_event("startup")
async def startup_event():
    await init_db()

# Root health
@app.get("/health")
async def health():
    return {"status": "ok"}

# Include modular routers
for r in module_routers:
    app.include_router(r)

