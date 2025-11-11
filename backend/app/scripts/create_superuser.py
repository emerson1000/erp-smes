
import argparse
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.db import AsyncSessionLocal
from app.core.security import hash_password
from app.modules.users.models import User, Organization

async def main(email: str, password: str, org: str):
    async with AsyncSessionLocal() as db:  # type: AsyncSession
        res = await db.execute(select(Organization).where(Organization.name==org))
        org_obj = res.scalar_one_or_none()
        if not org_obj:
            res2 = await db.execute(insert(Organization).values(name=org).returning(Organization))
            org_obj = res2.scalar_one()
        await db.execute(insert(User).values(
            email=email, hashed_password=hash_password(password), role="admin",
            organization_id=org_obj.id, full_name="Admin"
        ))
        await db.commit()
        print(f"✅ Superusuario creado para {email} en org '{org_obj.name}' (id={org_obj.id})")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--org", required=True)
    args = parser.parse_args()
    asyncio.run(main(args.email, args.password, args.org))
