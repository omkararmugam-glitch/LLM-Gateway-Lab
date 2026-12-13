import hashlib
import secrets

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import cfg


def hashed(s):
    return hashlib.sha256(s.encode()).digest()


async def user(auth: HTTPAuthorizationCredentials | None = Security(HTTPBearer(auto_error=False))):
    if auth:
        for name, key in {**cfg.user_keys, "admin": cfg.gateway_key}.items():
            raw = key.get_secret_value()
            if len(raw) >= 24 and secrets.compare_digest(hashed(auth.credentials), hashed(raw)):
                return name
    raise HTTPException(401, "invalid credentials", headers={"WWW-Authenticate": "Bearer"})
