"""Generates the tokens used by the security test scenarios (Part 3 and 5).
Usage: python scripts/make_test_tokens.py
Prints one token per scenario: valid_user, valid_admin, expired, tampered, wrong_audience."""
import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jwt  # noqa: E402

from api.config import ROLE_PERMISSIONS, settings  # noqa: E402
from api.security.jwt_local import issue_token  # noqa: E402


def b64(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).rstrip(b"=").decode()


def build() -> dict[str, str]:
    valid_user = issue_token("test", "plain.user@example.com", "Plain User")
    valid_admin = issue_token("github", sorted(settings.admin_subjects)[0].split(":", 1)[1]
                              if settings.admin_subjects else "admin", "Admin")
    expired = issue_token("test", "plain.user@example.com", "Plain User", ttl_seconds=-60)
    # Tampered: change the payload (role -> admin) but keep the ORIGINAL signature
    header, payload, signature = valid_user.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims.update(role="admin", permissions=ROLE_PERMISSIONS["admin"])
    tampered = f"{header}.{b64(claims)}.{signature}"
    now = int(time.time())
    wrong_aud = jwt.encode({"sub": "test|x", "iss": settings.jwt_issuer, "aud": "other-api", "iat": now,
                            "exp": now + 600, "jti": "x"}, settings.jwt_secret, algorithm="HS256")
    return {"valid_user": valid_user, "valid_admin": valid_admin, "expired": expired,
            "tampered": tampered, "wrong_audience": wrong_aud}


if __name__ == "__main__":
    for name, tok in build().items():
        print(f"--- {name}\n{tok}\n")
