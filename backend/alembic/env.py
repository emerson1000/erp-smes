
from alembic import context
from sqlalchemy import engine_from_config, pool
from logging.config import fileConfig
from app.core.config import settings
from app.core.db import Base
from app.modules.users.models import User, Organization
from app.modules.inventory.models import Product, Warehouse, StockMove
from app.modules.sales.models import Customer, Invoice
from app.modules.logistics.models import Supplier, PurchaseOrder
from app.modules.finance.models import Account
from app.modules.accounting.models import JournalEntry, JournalLine

config = context.config
if config.config_file_name:
    try:
        fileConfig(config.config_file_name)
    except KeyError:
        # Minimal alembic.ini without logging config
        pass
target_metadata = Base.metadata

def run_migrations_offline():
    context.configure(url=settings.DATABASE_URL, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    connectable = engine_from_config(
        {"sqlalchemy.url": settings.DATABASE_URL},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
