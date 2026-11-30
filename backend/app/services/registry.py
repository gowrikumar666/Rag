import sqlite3
from pathlib import Path


class DocumentRegistry:
    def __init__(self, database_path: Path):
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    uploaded_at TEXT NOT NULL
                )"""
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def add(self, document: dict[str, str | int]) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO documents (id, filename, page_count, chunk_count, uploaded_at) VALUES (?, ?, ?, ?, ?)",
                (document["id"], document["filename"], document["page_count"], document["chunk_count"], document["uploaded_at"]),
            )

    def list(self) -> list[dict[str, str | int]]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
        return [dict(row) for row in rows]

    def get(self, document_id: str) -> dict[str, str | int] | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return dict(row) if row else None

    def delete(self, document_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        return cursor.rowcount > 0