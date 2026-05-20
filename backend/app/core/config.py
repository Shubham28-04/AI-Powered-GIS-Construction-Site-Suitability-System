from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = PROJECT_ROOT / "backend"
FRONTEND_ROOT = PROJECT_ROOT / "frontend"
LOCAL_RUNTIME_ROOT = Path(os.getenv("LOCALAPPDATA", str(BACKEND_ROOT / "data"))) / "GeoBuildAI"


def _default_map_styles() -> dict[str, dict[str, str]]:
    return {
        "street": {
            "name": "Street",
            "type": "raster",
            "tile_url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            "attribution": "© OpenStreetMap contributors",
        },
        "terrain": {
            "name": "Terrain",
            "type": "raster",
            "tile_url": "https://tile.opentopomap.org/{z}/{x}/{y}.png",
            "attribution": "© OpenTopoMap contributors",
        },
        "satellite": {
            "name": "Satellite",
            "type": "raster",
            "tile_url": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            "attribution": "Tiles © Esri",
        },
    }


@dataclass(slots=True)
class Settings:
    project_name: str = "GeoBuild AI Platform"
    project_version: str = "3.0.0"
    api_prefix: str = "/api/v1"
    app_env: str = "development"
    secret_key: str = "change-me-in-production-with-a-very-long-secret-key"
    access_token_expire_minutes: int = 720
    password_reset_expire_minutes: int = 30
    request_limit_per_minute: int = 120
    frontend_dist_dir: Path = FRONTEND_ROOT / "dist"
    frontend_dev_origin: str = "http://127.0.0.1:5173"
    database_path: Path = LOCAL_RUNTIME_ROOT / "geobuild_ai.db"
    default_latitude: float = 20.5937
    default_longitude: float = 78.9629
    default_zoom: float = 4.8
    geocoder_user_agent: str = "geobuild-ai-platform/3.0"
    geocoder_timeout_seconds: float = 8.0
    mapbox_access_token: str | None = None
    enable_dev_reset_tokens: bool = True
    seed_admin_email: str = "admin@geobuild.ai"
    seed_admin_password: str = "Admin@12345"
    allowed_origins: tuple[str, ...] = ("http://127.0.0.1:5173", "http://localhost:5173")
    map_styles: dict[str, dict[str, str]] = field(default_factory=_default_map_styles)

    @property
    def frontend_build_available(self) -> bool:
        return (self.frontend_dist_dir / "index.html").exists()

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() != "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    allowed_origins_raw = os.getenv("ALLOWED_ORIGINS", "")
    allowed_origins = tuple(origin.strip() for origin in allowed_origins_raw.split(",") if origin.strip())
    if not allowed_origins:
        allowed_origins = ("http://127.0.0.1:5173", "http://localhost:5173")

    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        secret_key=os.getenv("SECRET_KEY", "change-me-in-production-with-a-very-long-secret-key"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720")),
        password_reset_expire_minutes=int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "30")),
        request_limit_per_minute=int(os.getenv("REQUEST_LIMIT_PER_MINUTE", "120")),
        frontend_dev_origin=os.getenv("FRONTEND_DEV_ORIGIN", "http://127.0.0.1:5173"),
        database_path=Path(os.getenv("DATABASE_PATH", LOCAL_RUNTIME_ROOT / "geobuild_ai.db")),
        default_latitude=float(os.getenv("DEFAULT_LATITUDE", "20.5937")),
        default_longitude=float(os.getenv("DEFAULT_LONGITUDE", "78.9629")),
        default_zoom=float(os.getenv("DEFAULT_ZOOM", "4.8")),
        geocoder_user_agent=os.getenv("GEOCODER_USER_AGENT", "geobuild-ai-platform/3.0"),
        geocoder_timeout_seconds=float(os.getenv("GEOCODER_TIMEOUT_SECONDS", "8.0")),
        mapbox_access_token=os.getenv("MAPBOX_ACCESS_TOKEN") or None,
        enable_dev_reset_tokens=os.getenv("ENABLE_DEV_RESET_TOKENS", "true").lower() == "true",
        seed_admin_email=os.getenv("SEED_ADMIN_EMAIL", "admin@geobuild.ai"),
        seed_admin_password=os.getenv("SEED_ADMIN_PASSWORD", "Admin@12345"),
        allowed_origins=allowed_origins,
    )
