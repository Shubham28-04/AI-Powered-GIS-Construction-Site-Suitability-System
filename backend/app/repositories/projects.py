from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..db.sqlite import SQLiteDatabase


class ProjectRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database

    def create_project(
        self,
        *,
        user_id: int,
        name: str,
        description: str | None,
        status: str,
        latitude: float | None,
        longitude: float | None,
    ) -> dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        project_id = self.database.execute(
            """
            INSERT INTO projects (
                user_id, name, description, status, latitude, longitude,
                risk_level, latest_suitability, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
            """,
            (user_id, name, description, status, latitude, longitude, timestamp, timestamp),
        )
        return self.get_project(project_id, user_id=user_id, role="admin")

    def list_projects(
        self,
        *,
        user_id: int,
        role: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        conditions = []
        parameters: list[Any] = []
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        return self.database.fetchall(
            f"""
            SELECT id, user_id, name, description, status, latitude, longitude,
                   risk_level, latest_suitability, created_at, updated_at
            FROM projects
            {where_clause}
            ORDER BY updated_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            tuple([*parameters, limit, offset]),
        )

    def count_projects(self, *, user_id: int, role: str) -> int:
        conditions = []
        parameters: list[Any] = []
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        row = self.database.fetchone(
            f"SELECT COUNT(*) AS total FROM projects {where_clause}",
            tuple(parameters),
        )
        return int(row["total"]) if row else 0

    def get_project(self, project_id: int, *, user_id: int, role: str) -> dict[str, Any] | None:
        conditions = ["id = ?"]
        parameters: list[Any] = [project_id]
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        return self.database.fetchone(
            f"""
            SELECT id, user_id, name, description, status, latitude, longitude,
                   risk_level, latest_suitability, created_at, updated_at
            FROM projects
            WHERE {' AND '.join(conditions)}
            """,
            tuple(parameters),
        )

    def update_project(self, project_id: int, *, updates: dict[str, Any]) -> dict[str, Any] | None:
        if not updates:
            return self.database.fetchone(
                """
                SELECT id, user_id, name, description, status, latitude, longitude,
                       risk_level, latest_suitability, created_at, updated_at
                FROM projects
                WHERE id = ?
                """,
                (project_id,),
            )

        assignments = []
        values: list[Any] = []
        for key, value in updates.items():
            assignments.append(f"{key} = ?")
            values.append(value)
        values.append(datetime.now(timezone.utc).isoformat())
        values.append(project_id)
        self.database.execute(
            f"UPDATE projects SET {', '.join(assignments)}, updated_at = ? WHERE id = ?",
            tuple(values),
        )
        return self.database.fetchone(
            """
            SELECT id, user_id, name, description, status, latitude, longitude,
                   risk_level, latest_suitability, created_at, updated_at
            FROM projects
            WHERE id = ?
            """,
            (project_id,),
        )
