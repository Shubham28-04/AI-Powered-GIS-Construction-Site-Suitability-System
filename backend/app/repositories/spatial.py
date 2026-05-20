from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from ..db.sqlite import SQLiteDatabase


def _decode_json_field(row: dict[str, Any], field_name: str, target_name: str | None = None) -> dict[str, Any]:
    target_name = target_name or field_name
    row[target_name] = json.loads(row.pop(field_name) or "{}")
    return row


class SpatialRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database

    def create_layer(
        self,
        *,
        user_id: int,
        project_id: int | None,
        name: str,
        layer_type: str,
        geojson: dict[str, Any],
        style: dict[str, Any],
        feature_count: int,
    ) -> dict[str, Any]:
        created_at = datetime.now(timezone.utc).isoformat()
        layer_id = self.database.execute(
            """
            INSERT INTO layers (user_id, project_id, name, layer_type, geojson_text, style_json, feature_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, project_id, name, layer_type, json.dumps(geojson), json.dumps(style), feature_count, created_at),
        )
        return self.get_layer(layer_id, user_id=user_id, role="admin")

    def list_layers(self, *, user_id: int, role: str, project_id: int | None = None) -> list[dict[str, Any]]:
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
            SELECT id, user_id, project_id, name, layer_type, geojson_text, style_json, feature_count, created_at
            FROM layers
            {where_clause}
            ORDER BY created_at DESC, id DESC
            """,
            tuple(parameters),
        )
        decoded = []
        for row in rows:
            _decode_json_field(row, "geojson_text", "geojson")
            _decode_json_field(row, "style_json", "style")
            decoded.append(row)
        return decoded

    def count_layers(self, *, user_id: int, role: str) -> int:
        if role == "admin":
            row = self.database.fetchone("SELECT COUNT(*) AS total FROM layers")
        else:
            row = self.database.fetchone("SELECT COUNT(*) AS total FROM layers WHERE user_id = ?", (user_id,))
        return int(row["total"]) if row else 0

    def get_layer(self, layer_id: int, *, user_id: int, role: str) -> dict[str, Any] | None:
        conditions = ["id = ?"]
        parameters: list[Any] = [layer_id]
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        row = self.database.fetchone(
            f"""
            SELECT id, user_id, project_id, name, layer_type, geojson_text, style_json, feature_count, created_at
            FROM layers
            WHERE {' AND '.join(conditions)}
            """,
            tuple(parameters),
        )
        if row is None:
            return None
        _decode_json_field(row, "geojson_text", "geojson")
        _decode_json_field(row, "style_json", "style")
        return row

    def create_geofence(
        self,
        *,
        user_id: int,
        project_id: int | None,
        name: str,
        geometry: dict[str, Any],
        rule_kind: str,
        radius_meters: float | None,
    ) -> dict[str, Any]:
        created_at = datetime.now(timezone.utc).isoformat()
        geofence_id = self.database.execute(
            """
            INSERT INTO geofences (user_id, project_id, name, geometry_json, rule_kind, radius_meters, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, project_id, name, json.dumps(geometry), rule_kind, radius_meters, created_at),
        )
        return self.get_geofence(geofence_id, user_id=user_id, role="admin")

    def list_geofences(self, *, user_id: int, role: str, project_id: int | None = None) -> list[dict[str, Any]]:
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
            SELECT id, user_id, project_id, name, geometry_json, rule_kind, radius_meters, created_at
            FROM geofences
            {where_clause}
            ORDER BY created_at DESC, id DESC
            """,
            tuple(parameters),
        )
        decoded = []
        for row in rows:
            _decode_json_field(row, "geometry_json", "geometry")
            decoded.append(row)
        return decoded

    def count_geofences(self, *, user_id: int, role: str) -> int:
        if role == "admin":
            row = self.database.fetchone("SELECT COUNT(*) AS total FROM geofences")
        else:
            row = self.database.fetchone("SELECT COUNT(*) AS total FROM geofences WHERE user_id = ?", (user_id,))
        return int(row["total"]) if row else 0

    def get_geofence(self, geofence_id: int, *, user_id: int, role: str) -> dict[str, Any] | None:
        conditions = ["id = ?"]
        parameters: list[Any] = [geofence_id]
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        row = self.database.fetchone(
            f"""
            SELECT id, user_id, project_id, name, geometry_json, rule_kind, radius_meters, created_at
            FROM geofences
            WHERE {' AND '.join(conditions)}
            """,
            tuple(parameters),
        )
        if row is None:
            return None
        _decode_json_field(row, "geometry_json", "geometry")
        return row

    def create_prediction(
        self,
        *,
        user_id: int,
        project_id: int | None,
        image_name: str,
        soil_type: str,
        risk_level: str,
        suitability_score: float,
        confidence_score: float,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        created_at = datetime.now(timezone.utc).isoformat()
        prediction_id = self.database.execute(
            """
            INSERT INTO predictions (
                user_id, project_id, image_name, soil_type, risk_level,
                suitability_score, confidence_score, payload_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                project_id,
                image_name,
                soil_type,
                risk_level,
                suitability_score,
                confidence_score,
                json.dumps(payload),
                created_at,
            ),
        )
        return self.get_prediction(prediction_id, user_id=user_id, role="admin")

    def list_predictions(
        self,
        *,
        user_id: int,
        role: str,
        limit: int = 20,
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
            SELECT id, project_id, image_name, soil_type, risk_level, suitability_score, confidence_score, created_at
            FROM predictions
            {where_clause}
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            tuple([*parameters, limit, offset]),
        )
        return rows

    def count_predictions(self, *, user_id: int, role: str, project_id: int | None = None) -> int:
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
            f"SELECT COUNT(*) AS total FROM predictions {where_clause}",
            tuple(parameters),
        )
        return int(row["total"]) if row else 0

    def get_prediction(self, prediction_id: int, *, user_id: int, role: str) -> dict[str, Any] | None:
        conditions = ["id = ?"]
        parameters: list[Any] = [prediction_id]
        if role != "admin":
            conditions.append("user_id = ?")
            parameters.append(user_id)
        row = self.database.fetchone(
            f"""
            SELECT id, project_id, image_name, soil_type, risk_level, suitability_score,
                   confidence_score, payload_json, created_at
            FROM predictions
            WHERE {' AND '.join(conditions)}
            """,
            tuple(parameters),
        )
        if row is None:
            return None
        _decode_json_field(row, "payload_json", "payload")
        return row

    def get_latest_prediction(self, *, user_id: int, role: str, project_id: int | None = None) -> dict[str, Any] | None:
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
            f"""
            SELECT id, project_id, image_name, soil_type, risk_level, suitability_score,
                   confidence_score, payload_json, created_at
            FROM predictions
            {where_clause}
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """,
            tuple(parameters),
        )
        if row is None:
            return None
        _decode_json_field(row, "payload_json", "payload")
        return row
