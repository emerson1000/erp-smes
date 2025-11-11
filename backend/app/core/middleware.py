
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert
from app.core.db import AsyncSessionLocal
from app.modules.audit.models import AuditLog

class OrgMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        org_id = request.headers.get("X-Org-ID")
        if org_id:
            request.state.org_id = org_id
        # audit
        try:
            async with AsyncSessionLocal() as db:  # type: AsyncSession
                await db.execute(insert(AuditLog).values(
                    user_email=request.headers.get("X-User-Email"),
                    method=request.method, path=str(request.url.path),
                    org_id=int(org_id) if org_id else None
                ))
                await db.commit()
        except Exception:
            pass
        response: Response = await call_next(request)
        return response
