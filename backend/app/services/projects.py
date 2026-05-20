from __future__ import annotations

from ..core.exceptions import ResourceNotFoundError
from ..repositories.projects import ProjectRepository
from ..schemas.projects import ProjectCreate, ProjectListResponse, ProjectRead, ProjectUpdate


class ProjectService:
    def __init__(self, repository: ProjectRepository) -> None:
        self.repository = repository

    def create_project(self, current_user: dict, payload: ProjectCreate) -> ProjectRead:
        record = self.repository.create_project(user_id=int(current_user["id"]), **payload.model_dump())
        return ProjectRead.model_validate(record)

    def list_projects(self, current_user: dict, *, limit: int = 100, offset: int = 0) -> ProjectListResponse:
        items = [
            ProjectRead.model_validate(item)
            for item in self.repository.list_projects(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                limit=limit,
                offset=offset,
            )
        ]
        return ProjectListResponse(
            items=items,
            total=self.repository.count_projects(user_id=int(current_user["id"]), role=str(current_user["role"])),
        )

    def get_project(self, current_user: dict, project_id: int) -> ProjectRead:
        record = self.repository.get_project(
            project_id,
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
        )
        if record is None:
            raise ResourceNotFoundError(f"Project {project_id} was not found.")
        return ProjectRead.model_validate(record)

    def update_project(self, current_user: dict, project_id: int, payload: ProjectUpdate) -> ProjectRead:
        existing = self.repository.get_project(
            project_id,
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
        )
        if existing is None:
            raise ResourceNotFoundError(f"Project {project_id} was not found.")
        updates = {key: value for key, value in payload.model_dump().items() if value is not None}
        record = self.repository.update_project(project_id, updates=updates)
        return ProjectRead.model_validate(record)
