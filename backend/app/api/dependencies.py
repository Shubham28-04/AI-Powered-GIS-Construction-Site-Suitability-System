from __future__ import annotations

from functools import lru_cache

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..core.config import get_settings
from ..core.exceptions import AuthenticationError, AuthorizationError
from ..core.security import decode_access_token
from ..db.sqlite import SQLiteDatabase
from ..repositories.locations import LocationRepository
from ..repositories.projects import ProjectRepository
from ..repositories.spatial import SpatialRepository
from ..repositories.users import UserRepository
from ..services.analytics import AnalyticsService
from ..services.assistant import AssistantService
from ..services.auth import AuthService
from ..services.geocoding import GeocodingService
from ..services.gis import GisService
from ..services.layers import LayerService
from ..services.live_updates import LiveUpdateManager
from ..services.locations import LocationService
from ..services.predictions import PredictionService
from ..services.projects import ProjectService


bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def get_database() -> SQLiteDatabase:
    return SQLiteDatabase(get_settings().database_path)


@lru_cache(maxsize=1)
def get_user_repository() -> UserRepository:
    return UserRepository(get_database())


@lru_cache(maxsize=1)
def get_project_repository() -> ProjectRepository:
    return ProjectRepository(get_database())


@lru_cache(maxsize=1)
def get_location_repository() -> LocationRepository:
    return LocationRepository(get_database())


@lru_cache(maxsize=1)
def get_spatial_repository() -> SpatialRepository:
    return SpatialRepository(get_database())


@lru_cache(maxsize=1)
def get_auth_service() -> AuthService:
    return AuthService(get_user_repository(), get_settings())


@lru_cache(maxsize=1)
def get_project_service() -> ProjectService:
    return ProjectService(get_project_repository())


@lru_cache(maxsize=1)
def get_location_service() -> LocationService:
    return LocationService(get_location_repository())


@lru_cache(maxsize=1)
def get_geocoding_service() -> GeocodingService:
    return GeocodingService(get_settings())


@lru_cache(maxsize=1)
def get_gis_service() -> GisService:
    return GisService(get_settings())


@lru_cache(maxsize=1)
def get_layer_service() -> LayerService:
    return LayerService(get_spatial_repository())


@lru_cache(maxsize=1)
def get_analytics_service() -> AnalyticsService:
    return AnalyticsService(get_project_repository(), get_location_repository(), get_spatial_repository())


@lru_cache(maxsize=1)
def get_assistant_service() -> AssistantService:
    return AssistantService(get_analytics_service(), get_project_repository(), get_spatial_repository())


@lru_cache(maxsize=1)
def get_prediction_service() -> PredictionService:
    return PredictionService(
        location_repository=get_location_repository(),
        project_repository=get_project_repository(),
        spatial_repository=get_spatial_repository(),
    )


@lru_cache(maxsize=1)
def get_live_update_manager() -> LiveUpdateManager:
    return LiveUpdateManager()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    if credentials is None:
        raise AuthenticationError("Log in to continue.")
    payload = decode_access_token(credentials.credentials, get_settings())
    subject = payload.get("sub")
    if subject is None:
        raise AuthenticationError("Your session token is missing the user identity.")
    return auth_service.get_user_record(int(subject))


def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "admin":
        raise AuthorizationError("Admin privileges are required for this operation.")
    return current_user
