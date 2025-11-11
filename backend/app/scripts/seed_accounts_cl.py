
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert
from app.core.db import AsyncSessionLocal
from app.modules.finance.models import Account
ACCOUNTS = [
    ('1.1.1', 'Caja', 'asset'),
    ('1.1.2', 'Bancos', 'asset'),
    ('1.2.1', 'Clientes', 'asset'),
    ('2.1.1', 'Proveedores', 'liability'),
    ('3.1.1', 'Capital', 'equity'),
    ('4.1.1', 'Ingresos por ventas', 'income'),
    ('5.1.1', 'Costo de ventas', 'expense'),
    ('5.2.1', 'Gastos de administración', 'expense'),
    ('5.2.2', 'Gastos de ventas', 'expense'),
    ('5.3.1', 'Depreciación acumulada', 'expense')
]
async def main():
    async with AsyncSessionLocal() as db:  # type: AsyncSession
        for code, name, type_ in ACCOUNTS:
            await db.execute(insert(Account).values(organization_id=1, code=code, name=name, type=type_))
        await db.commit()
        print("✅ Plan de cuentas (simplificado IFRS PYMES Chile) cargado")
if __name__ == "__main__":
    asyncio.run(main())

# Ensure Inventory account 1.1.3 exists
ACCOUNTS.append(('1.1.3', 'Inventarios', 'asset'))
