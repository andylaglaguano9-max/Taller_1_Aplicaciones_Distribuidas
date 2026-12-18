"""Validation of Auth0-issued access tokens (RS256) using the tenant JWKS."""
import jwt
from jwt import PyJWKClient

from api.config import settings

_jwks_client: PyJWKClient | None = None


def issuer() -> str:
    return f"https://{settings.auth0_domain}/"


def _client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = PyJWKClient(f"https://{settings.auth0_domain}/.well-known/jwks.json", cache_keys=True)
    return _jwks_client


def verify_token(token: str) -> dict:
    # The public key is selected by the 'kid' header and fetched from Auth0 (JWKS).
    signing_key = _client().get_signing_key_from_jwt(token).key
    claims = jwt.decode(
        token,
        signing_key,
        algorithms=["RS256"],
        audience=settings.auth0_audience,
        issuer=issuer(),
        options={"require": ["exp", "iat", "iss", "aud", "sub"]},
    )
    # Permissions come from the RBAC "permissions" claim or, if absent, from the standard OAuth2 "scope" claim.
    granted = set(claims.get("permissions", [])) | set(claims.get("scope", "").split())
    claims["permissions"] = sorted(granted - {"openid", "profile", "email", "offline_access"})
    return claims
