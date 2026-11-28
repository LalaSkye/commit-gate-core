"""File-backed ledger. Workers must share the same persistent SQLite file."""

import sqlite3
from contextlib import closing
from pathlib import Path


class SQLiteNonceLedger:
    def __init__(self, path: str | Path) -> None:
        database = self._database_path(path)
        self._uri = database.as_uri() + "?mode=rw"
        with closing(sqlite3.connect(self._uri, uri=True)) as connection:
            connection.execute("SELECT nonce, decision_id FROM spent_nonces LIMIT 0")

    @staticmethod
    def _database_path(path: str | Path) -> Path:
        if str(path) in ("", ":memory:"):
            raise ValueError("A persistent database path is required")
        return Path(path).resolve()

    @classmethod
    def create(cls, path: str | Path) -> "SQLiteNonceLedger":
        """Provision a new ledger once. An existing path is never reinitialised."""
        database = cls._database_path(path)
        with database.open("xb"):
            pass
        with closing(sqlite3.connect(database.as_uri() + "?mode=rw", uri=True)) as connection:
            connection.execute(
                "CREATE TABLE spent_nonces "
                "(nonce TEXT PRIMARY KEY NOT NULL, decision_id TEXT NOT NULL)"
            )

        return cls(database)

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
