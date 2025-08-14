from __future__ import annotations
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from .config import settings

bearer = HTTPBearer(auto_error=False)

def create_token(sub: str) -> str:
    return jwt.encode({"sub": sub}, settings.jwt_secret, algorithm=settings.jwt_alg)

def require_jwt(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if creds is None:
        raise HTTPException(status_code=401, detail={"error":"missing_credentials"})
    try:
        jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_alg])
        return True
    except Exception:
        raise HTTPException(status_code=401, detail={"error":"invalid_token"})
