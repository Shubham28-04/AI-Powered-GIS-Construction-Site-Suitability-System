from __future__ import annotations

from fastapi import APIRouter, Depends

from ....api.dependencies import get_analytics_service, get_current_user
from ....schemas.analytics import (
    DashboardOverviewResponse,
    MapInsightRequest,
    MapInsightResponse,
    PolygonAnalysisRequest,
    PolygonAnalysisResponse,
)
from ....services.analytics import AnalyticsService


router = APIRouter()


@router.get("/overview", response_model=DashboardOverviewResponse)
def dashboard_overview(
    current_user: dict = Depends(get_current_user),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> DashboardOverviewResponse:
    return analytics_service.dashboard_overview(current_user)


@router.post("/polygon-analysis", response_model=PolygonAnalysisResponse)
def polygon_analysis(
    payload: PolygonAnalysisRequest,
    current_user: dict = Depends(get_current_user),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> PolygonAnalysisResponse:
    return analytics_service.polygon_analysis(current_user, payload)


@router.post("/map-insights", response_model=MapInsightResponse)
def map_insights(
    payload: MapInsightRequest,
    current_user: dict = Depends(get_current_user),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
) -> MapInsightResponse:
    return analytics_service.map_insights(current_user, payload)
