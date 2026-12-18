"""FinGuard AI - FastAPI gateway providing authentication + protected API.
Run:  uvicorn api.main:app --reload --port 8001
The original Streamlit dashboard (app.py) is untouched."""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from api.config import settings
from api.routes import auth, resources

app = FastAPI(title="FinGuard AI - Auth API")
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    https_only=settings.app_base_url.startswith("https"),
    same_site="lax",
)
app.include_router(auth.router)
app.include_router(resources.router)
app.mount("/static", StaticFiles(directory="api/static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse("api/static/index.html")
