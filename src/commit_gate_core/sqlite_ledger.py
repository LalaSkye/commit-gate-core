"""File-backed ledger. Workers must share the same persistent SQLite file."""

import sqlite3
from contextlib import closing
from pathlib import Path


class SQLiteNonceLedger:
    def __init__(self, path: str | Path) -> None:
        if str(path) in ("", ":memory:"):
            raise ValueError("A persistent database path is required")
        database = Path(path).resolve()
        self._uri = database.as_uri() + "?mode=rw"
        with closing(sqlite3.connect(database)) as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS spent_nonces "
                "(nonce TEXT PRIMARY KEY NOT NULL, decision_id TEXT NOT NULL)"
            )

    def contains(self, nonce: str) -> bool:
        with closing(sqlite3.connect(self._uri, uri=True)) as connection:
            return connection.execute(
                "SELECT 1 FROM spent_nonces WHERE nonce = ?", (nonce,)
            ).fetchone() is not None

    def consume(self, nonce: str, decision_id: str) -> bool:
        with closing(sqlite3.connect(self._uri, uri=True)) as connection, connection:
            result = connection.execute(
                "INSERT INTO spent_nonces (nonce, decision_id) VALUES (?, ?) "
                "ON CONFLICT(nonce) DO NOTHING",
                (nonce, decision_id),
            )
            return result.rowcount == 1

    def rollback(self, nonce: str, decision_id: str) -> None:
        with closing(sqlite3.connect(self._uri, uri=True)) as connection, connection:
            connection.execute(
                "DELETE FROM spent_nonces WHERE nonce = ? AND decision_id = ?",
                (nonce, decision_id),
            )
