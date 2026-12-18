"""Automated security tests for the protected API (run: pytest -v)."""
import os

os.environ.setdefault("JWT_SECRET", "unit-test-secret-unit-test-secret-1234")
os.environ.setdefault("ADMIN_SUBJECTS", "github:adminuser")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from api.security import jwt_local  # noqa: E402
from scripts.make_test_tokens import build  # noqa: E402

client = TestClient(app)
TOKENS = build()
TX = {"amount": 2500, "hour": 2, "distance_km": 300, "velocity_1h": 7, "failed_attempts": 3}


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def test_no_token_is_401():
    r = client.get("/api/recommendations")
    assert r.status_code == 401 and "WWW-Authenticate" in r.headers


def test_valid_token_is_200():
    assert client.get("/api/recommendations", headers=h(TOKENS["valid_user"])).status_code == 200


def test_garbage_token_is_401():
    assert client.get("/api/recommendations", headers=h("not.a.jwt")).status_code == 401


def test_expired_token_is_401():
    r = client.get("/api/recommendations", headers=h(TOKENS["expired"]))
    assert r.status_code == 401 and "expired" in r.json()["detail"]


def test_tampered_token_is_401():
    r = client.get("/api/admin/audit", headers=h(TOKENS["tampered"]))
    assert r.status_code == 401 and "Signature" in r.json()["detail"]


def test_wrong_audience_is_401():
    assert client.get("/api/recommendations", headers=h(TOKENS["wrong_audience"])).status_code == 401


def test_alg_none_is_rejected():
    import base64, json
    seg = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    forged = f'{seg({"alg": "none", "typ": "JWT"})}.{seg({"sub": "x", "iss": "finguard-api"})}.'
    assert client.get("/api/admin/audit", headers=h(forged)).status_code == 401


def test_insufficient_permission_is_403():
    r = client.post("/api/fraud/analyze", json=TX, headers=h(TOKENS["valid_user"]))
    assert r.status_code == 403
    assert client.get("/api/admin/audit", headers=h(TOKENS["valid_user"])).status_code == 403


def test_admin_can_access_everything():
    assert client.post("/api/fraud/analyze", json=TX, headers=h(TOKENS["valid_admin"])).status_code == 200
    assert client.get("/api/admin/audit", headers=h(TOKENS["valid_admin"])).status_code == 200


def test_revoked_token_after_logout_is_401():
    tok = jwt_local.issue_token("test", "someone", "S")
    assert client.get("/api/me", headers=h(tok)).status_code == 200
    jwt_local.revoke(tok)
    assert client.get("/api/me", headers=h(tok)).status_code == 401
