
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.deps import get_db, get_current_user

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/trial-balance")
async def trial_balance(db: AsyncSession = Depends(get_db), current=Depends(get_current_user), x_org_id: str | None = Header(default=None)):
    org_id = int(x_org_id or (current.organization_id or 1))
    sql = text('''
        SELECT a.code, a.name,
               COALESCE(SUM(jl.debit),0) as debit,
               COALESCE(SUM(jl.credit),0) as credit
        FROM accounts a
        LEFT JOIN journal_lines jl ON jl.account_id = a.id
        GROUP BY a.code, a.name
        ORDER BY a.code
    ''')
    res = await db.execute(sql.bindparams(org_id=org_id))
    rows = res.mappings().all()
    return rows

from fastapi import UploadFile, File
from fastapi.responses import StreamingResponse
import io, csv, pandas as pd

@router.get("/export/accounts.csv")
async def export_accounts_csv(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    res = await db.execute(text("SELECT code,name,type FROM accounts ORDER BY code"))
    rows = res.fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["code","name","type"])
    for r in rows:
        writer.writerow([r[0], r[1], r[2]])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv")

@router.get("/export/accounts.xlsx")
async def export_accounts_xlsx(db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    res = await db.execute(text("SELECT code,name,type FROM accounts ORDER BY code"))
    df = pd.DataFrame(res.fetchall(), columns=["code","name","type"])
    bio = io.BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="accounts")
    bio.seek(0)
    return StreamingResponse(bio, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
