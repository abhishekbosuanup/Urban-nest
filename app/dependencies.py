from fastapi import HTTPException, Request
from app.auth import current_user


def require_roles(request: Request, *roles: str) -> dict:
    user = current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    if roles and user["role"] not in roles:
        raise HTTPException(status_code=403, detail="You do not have access to this action.")
    return user
