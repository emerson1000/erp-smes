
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from sqlalchemy import MetaData
from app.core.config import settings

# Use asyncpg via async URL; fallback to psycopg2 sync if needed
db_url = settings.DATABASE_URL.replace("postgresql+psycopg2", "postgresql+asyncpg")
engine = create_async_engine(db_url, future=True, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base(metadata=MetaData())

async def init_db():
    # migrations via Alembic; nothing to do here at startup
    pass

async def get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
