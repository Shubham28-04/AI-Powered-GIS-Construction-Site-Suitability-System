from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from ..db.sqlite import SQLiteDatabase


def _decode_location(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    row["metadata"] = json.loads(row.pop("metadata_json") or "{}")
    row["is_owned"] = True
    return row


class LocationRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database

    def create(
        self,
        *,
        user_id: int,
        project_id: int | None,
        name: str,
        latitude: float,
        longitude: float,
        accuracy_meters: float | None,
        source: str,
        notes: str | None,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        created_at = datetime.now(timezone.utc).isoformat()
        location_id = self.database.execute(
            """
            INSERT INTO locations (
                user_id, project_id, name, latitude, longitude, accuracy_meters,
                source, notes, metadata_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                project_id,
                name,
                float(latitude),
                float(longitude),
                float(accuracy_meters) if accuracy_meters is not None else None,
                source,
                notes,
                json.dumps(metadata),
                created_at,
            ),
        )
        return self.get(location_id, user_id=user_id, role="admin")

    def list(
        self,
        *,
        user_id: int,
        role: str,
        limit: int = 100,
        offset: int = 0,
        project_id: int | None = None,
    ) -> list[dict[str, Any]]:
        conditions = []
        parameters: list[Any] = []
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        if project_id is not None:
            conditions.append("project_id = ?")
            parameters.append(project_id)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.database.fetchall(
            f"""
            SELECT id, user_id, project_id, name, latitude, longitude, accuracy_meters,
                   source, notes, metadata_json, created_at
            FROM locations
            {where_clause}
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            tuple([*parameters, limit, offset]),
        )
        return [_decode_location(row) for row in rows]

    def count(self, *, user_id: int, role: str, project_id: int | None = None) -> int:
        conditions = []
        parameters: list[Any] = []
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        if project_id is not None:
            conditions.append("project_id = ?")
            parameters.append(project_id)
        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        row = self.database.fetchone(
            f"SELECT COUNT(*) AS total FROM locations {where_clause}",
            tuple(parameters),
        )
        return int(row["total"]) if row else 0

    def get(self, location_id: int, *, user_id: int, role: str) -> dict[str, Any] | None:
        conditions = ["id = ?"]
        parameters: list[Any] = [location_id]
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        row = self.database.fetchone(
            f"""
            SELECT id, user_id, project_id, name, latitude, longitude, accuracy_meters,
                   source, notes, metadata_json, created_at
            FROM locations
            WHERE {' AND '.join(conditions)}
            """,
            tuple(parameters),
        )
        return _decode_location(row)
