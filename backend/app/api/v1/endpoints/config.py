from __future__ import annotations

from fastapi import APIRouter

from ....core.config import get_settings


router = APIRouter()


@router.get("")
def dashboard_config() -> dict:
    settings = get_settings()
    return {
        "project_name": settings.project_name,
        "project_version": settings.project_version,
        "map_styles": settings.map_styles,
        "default_view": {
            "latitude": settings.default_latitude,
            "longitude": settings.default_longitude,
            "zoom": settings.default_zoom,
        },
        "features": {
            "authentication": True,
            "dark_mode": True,
            "ai_assistant": True,
            "geofencing": True,
            "heatmaps": True,
            "websockets": True,
            "mapbox_enabled": bool(settings.mapbox_access_token),
            "geojson_overlay": True,
            "location_clustering": True,
            "route_visualization": True,
            "ml_analysis": True,
        },
        "auth": {
            "supports_dev_reset_token": settings.enable_dev_reset_tokens,
        },
        "websocket_path": "/api/v1/live/ws",
    }
