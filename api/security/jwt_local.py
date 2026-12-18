"""Locally issued JWTs (HS256): creation, strict validation and revocation."""
import time
import uuid

import jwt

from api.config import ROLE_PERMISSIONS, settings

ALGORITHM = "HS256"
REVOKED_JTI: set[str] = set()  # in-memory denylist (use Redis in production)


def role_for(provider: str, identifier: str) -> str:
    key = f"{provider}:{identifier}".lower()
    if key in settings.admin_subjects:
        return "admin"
    if key in settings.analyst_subjects:
        return "analyst"
    return "user"


def issue_token(provider: str, identifier: str, name: str = "", ttl_seconds: int | None = None) -> str:
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters")
    now = int(time.time())
    role = role_for(provider, identifier)
    payload = {
        "sub": f"{provider}|{identifier}",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": now + (ttl_seconds if ttl_seconds is not None else settings.jwt_ttl_minutes * 60),
        "jti": uuid.uuid4().hex,
        "name": name,
        "role": role,
        "permissions": ROLE_PERMISSIONS[role],
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def verify_token(token: str) -> dict:
    """Signature, algorithm, exp, iss, aud and required claims are all checked."""
    claims = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[ALGORITHM],  # never trust the 'alg' header of the token
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"require": ["exp", "iat", "iss", "aud", "sub", "jti"]},
    )
    if claims["jti"] in REVOKED_JTI:
        raise jwt.InvalidTokenError("token has been revoked (logout)")
    return claims


def revoke(token: str) -> None:
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM],
                            audience=settings.jwt_audience, issuer=settings.jwt_issuer)
        REVOKED_JTI.add(claims["jti"])
    except jwt.PyJWTError:
        pass
