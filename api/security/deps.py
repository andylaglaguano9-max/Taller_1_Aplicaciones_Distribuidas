"""FastAPI dependencies: authentication (401) and authorization (403)."""
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.config import settings
from api.security import auth0, jwt_local

bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str, code: str = "invalid_token") -> HTTPException:
    return HTTPException(
        status_code=401,
        detail=detail,
        headers={"WWW-Authenticate": f'Bearer error="{code}"'},
    )


def current_principal(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    """Authenticates the caller. Accepts local tokens and Auth0 tokens."""
    if creds is None or creds.scheme.lower() != "bearer":
        raise _unauthorized("Missing bearer token", "missing_token")
    token = creds.credentials
    try:
        unverified_iss = jwt.decode(token, options={"verify_signature": False}).get("iss")
    except jwt.PyJWTError:
        raise _unauthorized("Malformed token")
    try:
        if unverified_iss == settings.jwt_issuer:
            claims = jwt_local.verify_token(token)
            claims["_source"] = "local"
        elif settings.auth0_domain and unverified_iss == auth0.issuer():
            claims = auth0.verify_token(token)
            claims["_source"] = "auth0"
        else:
            raise _unauthorized("Unknown token issuer")
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token has expired")
    except jwt.InvalidTokenError as exc:  # bad signature, aud, iss, revoked...
        raise _unauthorized(f"Invalid token: {exc}")
    except jwt.PyJWKClientError as exc:
        raise _unauthorized(f"Cannot resolve signing key: {exc}")
    return claims


def require_permission(permission: str):
    """Authorization: the caller is authenticated but must hold `permission`."""
    def checker(principal: dict = Depends(current_principal)) -> dict:
        if permission not in principal.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Missing permission: {permission}")
        return principal
    return checker
