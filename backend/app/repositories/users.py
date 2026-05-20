from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..db.sqlite import SQLiteDatabase


def _decode_user(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    row["is_active"] = bool(row["is_active"])
    return row


class UserRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database

    def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        company: str | None,
        role: str,
    ) -> dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        user_id = self.database.execute(
            """
            INSERT INTO users (email, password_hash, full_name, company, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (email, password_hash, full_name, company, role, timestamp, timestamp),
        )
        return self.get_by_id(user_id)

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        return _decode_user(
            self.database.fetchone(
                """
                SELECT id, email, password_hash, full_name, company, role, is_active, created_at, updated_at
                FROM users
                WHERE email = ?
                """,
                (email,),
            )
        )

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        return _decode_user(
            self.database.fetchone(
                """
                SELECT id, email, password_hash, full_name, company, role, is_active, created_at, updated_at
                FROM users
                WHERE id = ?
                """,
                (user_id,),
            )
        )

    def update_profile(self, *, user_id: int, full_name: str, company: str | None) -> dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        self.database.execute(
            """
            UPDATE users
            SET full_name = ?, company = ?, updated_at = ?
            WHERE id = ?
            """,
            (full_name, company, timestamp, user_id),
        )
        return self.get_by_id(user_id)

    def update_password(self, *, user_id: int, password_hash: str) -> None:
        timestamp = datetime.now(timezone.utc).isoformat()
        self.database.execute(
            """
            UPDATE users
            SET password_hash = ?, updated_at = ?
            WHERE id = ?
            """,
            (password_hash, timestamp, user_id),
        )

    def list_users(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        rows = self.database.fetchall(
            """
            SELECT id, email, password_hash, full_name, company, role, is_active, created_at, updated_at
            FROM users
            ORDER BY created_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        return [_decode_user(row) for row in rows]

    def count_users(self) -> int:
        row = self.database.fetchone("SELECT COUNT(*) AS total FROM users")
        return int(row["total"]) if row else 0

    def store_reset_token(self, *, user_id: int, token_hash: str, expires_at: str) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        self.database.execute(
            """
            INSERT INTO password_reset_tokens (user_id, token_hash, expires_at, used_at, created_at)
            VALUES (?, ?, ?, NULL, ?)
            """,
            (user_id, token_hash, expires_at, created_at),
        )

    def get_reset_token(self, *, token_hash: str) -> dict[str, Any] | None:
        return self.database.fetchone(
            """
            SELECT prt.id, prt.user_id, prt.token_hash, prt.expires_at, prt.used_at, u.email, u.full_name
            FROM password_reset_tokens prt
            JOIN users u ON u.id = prt.user_id
            WHERE prt.token_hash = ?
            """,
            (token_hash,),
        )

    def mark_reset_token_used(self, token_id: int) -> None:
        used_at = datetime.now(timezone.utc).isoformat()
        self.database.execute(
            "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
            (used_at, token_id),
        )
