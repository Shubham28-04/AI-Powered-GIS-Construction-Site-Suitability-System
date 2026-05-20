from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ....api.dependencies import get_current_user, get_project_service
from ....schemas.projects import ProjectCreate, ProjectListResponse, ProjectRead, ProjectUpdate
from ....services.projects import ProjectService


router = APIRouter()


@router.get("", response_model=ProjectListResponse)
def list_projects(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectListResponse:
    return project_service.list_projects(current_user, limit=limit, offset=offset)


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(
    payload: ProjectCreate,
    current_user: dict = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectRead:
    return project_service.create_project(current_user, payload)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: int,
    current_user: dict = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectRead:
    return project_service.get_project(current_user, project_id)


@router.put("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: dict = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectRead:
    return project_service.update_project(current_user, project_id, payload)
