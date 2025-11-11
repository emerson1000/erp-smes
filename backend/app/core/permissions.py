
from fastapi import Depends, HTTPException, status
from typing import Iterable
from app.core.deps import get_current_user
ROLE_PERMS = {"admin":{"*"},"manager":{"inventory:*","sales:*","logistics:*","finance:view","accounting:post","reports:*"},"user":{"inventory:view","sales:view","logistics:view","reports:view"}}
def require_permissions(perms: Iterable[str]):
    def dep(user=Depends(get_current_user)):
        role = getattr(user, "role", "user")
        allowed = ROLE_PERMS.get(role, set())
        for p in perms:
            if "*" in allowed: return
            ns = p.split(":")[0] + ":*"
            if p in allowed or ns in allowed: continue
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return dep
