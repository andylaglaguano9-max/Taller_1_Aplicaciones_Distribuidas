"""Central configuration. Every secret is read from environment variables
(.env file in development). Nothing sensitive is hard-coded."""
import os

from dotenv import load_dotenv

load_dotenv()


def _list(name: str) -> set[str]:
    return {v.strip().lower() for v in os.getenv(name, "").split(",") if v.strip()}


class Settings:
    app_base_url = os.getenv("APP_BASE_URL", "http://localhost:8001")
    session_secret = os.getenv("SESSION_SECRET", "change-me-session-secret-0123456789")

    # Locally issued JWTs (HS256)
    jwt_secret = os.getenv("JWT_SECRET", "")
    jwt_issuer = os.getenv("JWT_ISSUER", "finguard-api")
    jwt_audience = os.getenv("JWT_AUDIENCE", "finguard-clients")
    jwt_ttl_minutes = int(os.getenv("JWT_TTL_MINUTES", "15"))

    # Google (OAuth 2.0 + OpenID Connect)
    google_client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")

    # GitHub (plain OAuth 2.0)
    github_client_id = os.getenv("GITHUB_CLIENT_ID", "")
    github_client_secret = os.getenv("GITHUB_CLIENT_SECRET", "")

    # Auth0 (external identity provider)
    auth0_domain = os.getenv("AUTH0_DOMAIN", "")
    auth0_client_id = os.getenv("AUTH0_CLIENT_ID", "")
    auth0_client_secret = os.getenv("AUTH0_CLIENT_SECRET", "")
    auth0_audience = os.getenv("AUTH0_API_AUDIENCE", "")

    # Authorization: users that receive elevated roles in the local JWT.
    # Format: "google:someone@mail.com,github:octocat"
    admin_subjects = _list("ADMIN_SUBJECTS")
    analyst_subjects = _list("ANALYST_SUBJECTS")


settings = Settings()

# role -> permissions (RBAC) for locally issued tokens
ROLE_PERMISSIONS = {
    "user": ["read:recommendations"],
    "analyst": ["read:recommendations", "analyze:fraud"],
    "admin": ["read:recommendations", "analyze:fraud", "read:audit"],
}
