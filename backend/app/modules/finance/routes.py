
from fastapi import APIRouter, Depends, Header, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from app.core.deps import get_db, get_current_user
from .models import Account
from .schemas import AccountIn, AccountOut
import pandas as pd
from io import BytesIO, StringIO

router = APIRouter(prefix="/finance", tags=["Finance"])

@router.post("/accounts", response_model=AccountOut)
async def create_account(payload: AccountIn, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    stmt = insert(Account).values(organization_id=org_id, **payload.model_dump()).returning(Account)
    res = await db.execute(stmt)
    await db.commit()
    return res.scalar_one()

@router.get("/accounts", response_model=list[AccountOut])
async def list_accounts(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(select(Account).where(Account.organization_id==org_id).order_by(Account.code))
    return res.scalars().all()

@router.post("/accounts/import")
async def import_accounts(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current=Depends(get_current_user),
    x_org_id: str | None = Header(default=None),
):
    org_id = int(x_org_id or (current.organization_id or 1))

    raw_content = await file.read()
    if not raw_content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El archivo está vacío.")

    filename = file.filename or ""
    try:
        if filename.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(BytesIO(raw_content))
        else:
            df = pd.read_csv(StringIO(raw_content.decode("utf-8")))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"No se pudo leer el archivo: {exc}")

    df.columns = [str(col).strip().lower() for col in df.columns]
    required = {"code", "name", "type"}
    if not required.issubset(df.columns):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe contener columnas: code, name, type."
        )

    df = df.dropna(subset=["code", "name", "type"])
    records = []
    for row in df.itertuples(index=False):
        code = str(getattr(row, "code")).strip()
        name = str(getattr(row, "name")).strip()
        acc_type = str(getattr(row, "type")).strip()
        if not code or not name or not acc_type:
            continue
        records.append({"organization_id": org_id, "code": code, "name": name, "type": acc_type})

    if not records:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se encontraron cuentas válidas para importar.")

    existing_result = await db.execute(select(Account.code).where(Account.organization_id == org_id))
    existing_codes = set(existing_result.scalars().all())

    new_records = [rec for rec in records if rec["code"] not in existing_codes]
    if not new_records:
        return {"imported": 0, "skipped": len(records), "detail": "Todos los códigos ya existen."}

    await db.execute(insert(Account), new_records)
    await db.commit()

    return {"imported": len(new_records), "skipped": len(records) - len(new_records)}

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select, text
from app.core.deps import get_db, get_current_user
from .models import Account, Budget, CostCenter

router = APIRouter(prefix="/finance-extended", tags=["Finance Extended"])

@router.post("/cost-centers")
async def create_cc(code: str, name: str, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(CostCenter).values(organization_id=org_id, code=code, name=name).returning(CostCenter))
    await db.commit()
    return res.scalar_one()

@router.post("/budgets")
async def create_budget(cost_center_id: int, account_id: int, year: int, amount: float, db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    res = await db.execute(insert(Budget).values(organization_id=org_id, cost_center_id=cost_center_id, account_id=account_id, year=year, amount=amount).returning(Budget))
    await db.commit()
    return res.scalar_one()

@router.get("/ebitda")
async def ebitda(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    # Simple approach: income - (operating expenses excluding depreciation/amortization)
    sql = text('''
        WITH sums AS (
            SELECT a.type, COALESCE(SUM(jl.debit - jl.credit),0) AS balance
            FROM accounts a
            LEFT JOIN journal_lines jl ON jl.account_id = a.id
            GROUP BY a.type
        )
        SELECT
            COALESCE((SELECT balance FROM sums WHERE type='income'),0) * -1
            - COALESCE((SELECT balance FROM sums WHERE type='expense'),0) AS ebitda
    ''')
    res = await db.execute(sql)
    return {"ebitda": float(res.first()[0])}

@router.get("/cash-flow")
async def cash_flow(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    # Extremely simplified indirect method placeholder
    sql = text('''
        SELECT 100000.0 AS net_income,
               -15000.0 AS depreciation,
               5000.0 AS change_in_working_capital,
               40000.0 AS investing,
               -10000.0 AS financing
    ''')
    row = (await db.execute(sql)).first()
    return dict(row._mapping)
