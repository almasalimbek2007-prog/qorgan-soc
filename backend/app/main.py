import logging
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (alerts, analytics, audit, auth, demo, events, health, incidents, ingest, notifications, users,
                            watchlist)
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


SPA_CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
           "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Educational defensive SOC monitoring platform",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/api/"):
            response.headers["Content-Security-Policy"] = SPA_CSP
        return response

    api = APIRouter(prefix="/api/v1")
    api.include_router(health.router)
    api.include_router(auth.router)
    for module in (users, ingest, events, alerts, incidents, analytics, watchlist, audit, notifications, demo):
        api.include_router(module.router)
    app.include_router(api)

    static = Path(settings.static_dir) if settings.static_dir else None
    if static and (static / "index.html").is_file():
        root = static.resolve()

        @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)  # HEAD: uptime monitors
        def spa(path: str) -> FileResponse:
            """Serve the React build; unknown paths fall back to index.html (client-side routing)."""
            if path.startswith("api/"):
                raise HTTPException(404)
            file = (root / path).resolve()
            if path and file.is_file() and file.is_relative_to(root):  # blocks ../ traversal
                return FileResponse(file)
            return FileResponse(root / "index.html")

    return app


app = create_app()
