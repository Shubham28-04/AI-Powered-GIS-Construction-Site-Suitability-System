from __future__ import annotations

from fastapi import APIRouter

from .v1.endpoints import admin, analytics, assistant, auth, config, gis, health, layers, live, locations, predictions, projects, users


api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(config.router, prefix="/config", tags=["config"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(locations.router, prefix="/locations", tags=["locations"])
api_router.include_router(layers.router, prefix="/layers", tags=["layers"])
api_router.include_router(gis.router, prefix="/gis", tags=["gis"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["assistant"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["predictions"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(live.router, prefix="/live", tags=["live"])
