"""Login flows: Google (OAuth2 + OIDC), GitHub (OAuth2) and Auth0 (OIDC)."""
import secrets
from urllib.parse import urlencode

import jwt
from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from api.config import settings
from api.security import jwt_local

router = APIRouter(prefix="/auth", tags=["authentication"])
oauth = OAuth()

if settings.google_client_id:
    oauth.register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email profile"},
    )

if settings.github_client_id:
    oauth.register(
        name="github",
        client_id=settings.github_client_id,
        client_secret=settings.github_client_secret,
        authorize_url="https://github.com/login/oauth/authorize",
        access_token_url="https://github.com/login/oauth/access_token",
        api_base_url="https://api.github.com/",
        client_kwargs={"scope": "read:user user:email"},
    )

if settings.auth0_domain:
    oauth.register(
        name="auth0",
        client_id=settings.auth0_client_id,
        client_secret=settings.auth0_client_secret,
        server_metadata_url=f"https://{settings.auth0_domain}/.well-known/openid-configuration",
        client_kwargs={"scope": "openid profile email read:recommendations analyze:fraud read:audit"},
    )

# Server-side session store: the browser cookie only carries an opaque id.
SESSIONS: dict[str, dict] = {}


def _session(request: Request) -> dict | None:
    return SESSIONS.get(request.session.get("sid", ""))


def _client(name: str):
    client = getattr(oauth, name, None)
    if client is None:
        raise HTTPException(503, f"Provider '{name}' is not configured (see .env.example)")
    return client


def _start_session(request: Request, data: dict) -> None:
    sid = secrets.token_urlsafe(32)
    SESSIONS[sid] = data
    request.session["sid"] = sid


@router.get("/{provider}/login")
async def login(provider: str, request: Request):
    if provider not in {"google", "github", "auth0"}:
        raise HTTPException(404, "Unknown provider")
    redirect_uri = f"{settings.app_base_url}/auth/{provider}/callback"
    extra = {"audience": settings.auth0_audience} if provider == "auth0" else {}
    return await _client(provider).authorize_redirect(request, redirect_uri, **extra)


@router.get("/google/callback")
async def google_callback(request: Request):
    token = await _client("google").authorize_access_token(request)  # code -> tokens, validates ID token
    claims = token["userinfo"]  # verified OIDC ID Token claims
    _start_session(request, {
        "provider": "google", "id": claims["email"],
        "profile": {"name": claims.get("name"), "email": claims.get("email"), "picture": claims.get("picture")},
        "id_token_claims": {k: claims.get(k) for k in ("iss", "aud", "sub", "iat", "exp")},
        "issued": [],
    })
    return RedirectResponse("/")


@router.get("/github/callback")
async def github_callback(request: Request):
    token = await _client("github").authorize_access_token(request)  # code -> access token
    resp = await _client("github").get("user", token=token)  # GitHub REST API
    user = resp.json()
    _start_session(request, {
        "provider": "github", "id": user["login"],
        "profile": {"name": user.get("name") or user["login"], "email": user.get("email"),
                    "picture": user.get("avatar_url")},
        "id_token_claims": None,  # GitHub is plain OAuth 2.0: no ID token
        "github_scopes": token.get("scope"),
        "issued": [],
    })
    return RedirectResponse("/")


@router.get("/auth0/callback")
async def auth0_callback(request: Request):
    token = await _client("auth0").authorize_access_token(request)
    claims = token["userinfo"]
    _start_session(request, {
        "provider": "auth0", "id": claims["sub"],
        "profile": {"name": claims.get("name"), "email": claims.get("email"), "picture": claims.get("picture")},
        "id_token_claims": {k: claims.get(k) for k in ("iss", "aud", "sub", "iat", "exp")},
        "auth0_access_token": token["access_token"],  # audience = our protected API
        "issued": [],
    })
    return RedirectResponse("/")


@router.get("/me")
async def me(request: Request):
    s = _session(request)
    if not s:
        return JSONResponse({"authenticated": False}, status_code=401)
    return {"authenticated": True, "provider": s["provider"], "profile": s["profile"],
            "id_token_claims": s["id_token_claims"], "github_scopes": s.get("github_scopes")}


@router.post("/token")
async def issue_local_token(request: Request):
    """Exchanges the authenticated session for a short-lived local JWT."""
    s = _session(request)
    if not s:
        raise HTTPException(401, "Not logged in")
    token = jwt_local.issue_token(s["provider"], s["id"], s["profile"].get("name") or "")
    s["issued"].append(token)
    return {"access_token": token, "token_type": "Bearer", "expires_in": settings.jwt_ttl_minutes * 60}


@router.get("/auth0/token")
async def auth0_access_token(request: Request):
    s = _session(request)
    if not s or "auth0_access_token" not in s:
        raise HTTPException(401, "Not logged in with Auth0")
    return {"access_token": s["auth0_access_token"], "token_type": "Bearer"}


@router.get("/logout")
async def logout(request: Request):
    s = SESSIONS.pop(request.session.get("sid", ""), None)
    request.session.clear()
    target = "/"
    if s:
        for t in s["issued"]:
            jwt_local.revoke(t)  # tokens issued in this session stop working immediately
        if s["provider"] == "auth0":
            target = f"https://{settings.auth0_domain}/v2/logout?" + urlencode(
                {"client_id": settings.auth0_client_id, "returnTo": settings.app_base_url})
    return RedirectResponse(target)


@router.post("/inspect")
async def inspect(request: Request):
    """Teaching helper: decodes a JWT and reports whether verification succeeds."""
    token = (await request.json()).get("token", "")
    try:
        header = jwt.get_unverified_header(token)
        payload = jwt.decode(token, options={"verify_signature": False})
    except jwt.PyJWTError as exc:
        raise HTTPException(400, f"Not a JWT: {exc}")
    try:
        jwt_local.verify_token(token)
        verification = "VALID (signature, exp, iss, aud verified)"
    except jwt.PyJWTError as exc:
        verification = f"REJECTED: {exc}"
    return {"header": header, "payload": payload, "local_verification": verification}
