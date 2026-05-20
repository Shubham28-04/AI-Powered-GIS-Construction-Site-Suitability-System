from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.dependencies import get_auth_service, get_database
from .api.router import api_router
from .core.config import FRONTEND_ROOT, get_settings
from .core.logging import RequestLoggingMiddleware, configure_logging
from .core.rate_limit import RateLimitMiddleware
from .core.exceptions import AppError


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    app = FastAPI(
        title=settings.project_name,
        version=settings.project_version,
        description="Production-grade GeoBuild AI Platform API for GIS analytics, secure collaboration, and lightweight AI site intelligence.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        max_requests=settings.request_limit_per_minute,
        window_seconds=60,
    )

    app.include_router(api_router, prefix=settings.api_prefix)
    _register_exception_handlers(app)
    _register_startup_hooks(app)
    _register_spa(app)
    return app


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "message": "Request validation failed.",
                "details": exc.errors(),
            },
        )

    @app.exception_handler(ValueError)
    async def handle_value_error(_request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "message": str(exc),
                "details": {},
            },
        )


def _register_startup_hooks(app: FastAPI) -> None:
    @app.on_event("startup")
    async def initialize_database() -> None:
        get_database().initialize()
        get_auth_service().ensure_seed_admin()


def _register_spa(app: FastAPI) -> None:
    settings = get_settings()
    dist_dir = settings.frontend_dist_dir
    assets_dir = dist_dir / "assets"

    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

    @app.get("/", include_in_schema=False, response_model=None)
    async def index():
        if settings.frontend_build_available:
            return FileResponse(dist_dir / "index.html")
        return JSONResponse(
            {
                "message": "Frontend build not found. Run the React frontend with Vite during development.",
                "frontend_root": str(FRONTEND_ROOT),
            }
        )

    @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
    async def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"message": "Not found."}, status_code=404)

        if settings.frontend_build_available:
            requested_path = dist_dir / Path(full_path)
            if requested_path.is_file():
                return FileResponse(requested_path)
            return FileResponse(dist_dir / "index.html")

        return JSONResponse(
            {
                "message": "Frontend build not found. Start Vite with `npm run dev` in the frontend folder.",
            },
            status_code=404,
        )


app = create_app()
