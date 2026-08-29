import os
from fastapi import Request
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)


def current_user(request: Request):
    return request.session.get("user")


def set_session(request: Request, user: dict):
    request.session["user"] = {"id": user["user_id"], "name": user["name"], "role": user["role"]}
