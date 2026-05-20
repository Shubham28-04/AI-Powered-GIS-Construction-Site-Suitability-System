from __future__ import annotations

from fastapi import APIRouter

from ....core.config import get_settings


router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "name": settings.project_name,
        "version": settings.project_version,
        "environment": settings.app_env,
    }
