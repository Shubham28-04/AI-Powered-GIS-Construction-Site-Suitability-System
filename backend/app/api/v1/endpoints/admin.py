from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ....api.dependencies import get_analytics_service, get_auth_service, require_admin
from ....schemas.analytics import DashboardOverviewResponse
from ....schemas.users import UserListResponse
from ....services.analytics import AnalyticsService
from ....services.auth import AuthService


router = APIRouter()


@router.get("/overview", response_model=DashboardOverviewResponse)
def admin_overview(
    _admin_user: dict = Depends(require_admin),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> DashboardOverviewResponse:
    return analytics_service.dashboard_overview({"id": 0, "role": "admin"})


@router.get("/users", response_model=UserListResponse)
def admin_users(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _admin_user: dict = Depends(require_admin),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserListResponse:
    return auth_service.list_users(limit=limit, offset=offset)
