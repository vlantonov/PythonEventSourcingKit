## @file sqlite_store.py
#  @brief Concrete SQLite-backed implementation of the event store.
#
#  Owns @ref event_sourcing.sqlite_store.SQLiteEventStore "SQLiteEventStore":
#  DDL execution, all SQL queries, transaction management, and translation of
#  @c sqlite3.IntegrityError into
#  @ref event_sourcing.exceptions.OptimisticConcurrencyError
#  "OptimisticConcurrencyError". It contains no domain logic and delegates all
#  JSON encoding/decoding to the private @ref event_sourcing._serialisation
#  "_serialisation" module.
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from event_sourcing._serialisation import decode, encode
from event_sourcing.domain import SnapshotRecord, StoredEvent
from event_sourcing.exceptions import OptimisticConcurrencyError
from event_sourcing.store import EventStore

## @brief Schema DDL executed on connect.
#
#  Creates the @c events and @c snapshots tables if absent. The
#  @c UNIQUE(aggregate_id, version) constraint on @c events enforces
#  per-aggregate monotonic versioning and underpins optimistic concurrency.
_DDL = """
CREATE TABLE IF NOT EXISTS events (
    id            INTEGER  PRIMARY KEY AUTOINCREMENT,
    aggregate_id  TEXT     NOT NULL,
    version       INTEGER  NOT NULL,
    event_type    TEXT     NOT NULL,
    payload       TEXT     NOT NULL,
    occurred_at   TEXT     NOT NULL,
    UNIQUE (aggregate_id, version)
);

CREATE TABLE IF NOT EXISTS snapshots (
    id            INTEGER  PRIMARY KEY AUTOINCREMENT,
    aggregate_id  TEXT     NOT NULL,
    version       INTEGER  NOT NULL,
    state         TEXT     NOT NULL,
    taken_at      TEXT     NOT NULL,
    UNIQUE (aggregate_id, version)
);
"""


class SQLiteEventStore(EventStore):
    """@brief ACID event store backed by the stdlib @c sqlite3 module.

    Implements the @ref event_sourcing.store.EventStore "EventStore" interface
    with zero external infrastructure. Supports both file-backed and
    in-memory (@c ":memory:") databases, and works as a context manager so
    the connection is closed on exit.
    """

    def __init__(self, db_path: str | Path) -> None:
        """@brief Open (or create) the SQLite database and ensure the schema.

        @param db_path Filesystem path to the database file, or @c ":memory:"
               for a transient in-memory store.
        """
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.executescript(_DDL)

    # ── context-manager protocol ─────────────────────────────────────────────

    def __enter__(self) -> Self:
        """@brief Enter the runtime context and return @c self.

        @return This store instance.
        """
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """@brief Close the database connection on context exit.

        @param exc_type Exception type, if one was raised in the @c with block.
        @param exc_val Exception instance, if any.
        @param exc_tb Traceback, if any.
        """
        self.close()

    def close(self) -> None:
        """@brief Close the underlying SQLite connection."""
        self._conn.close()

    # ── EventStore interface ─────────────────────────────────────────────────

    def append(
        self,
        aggregate_id: str,
        events: list[StoredEvent],
        expected_version: int,
    ) -> None:
        """@brief Atomically append events, enforcing optimistic concurrency.

        Within a single transaction, reads the aggregate's current highest
        stored version and compares it to @p expected_version before inserting.
        A mismatch — or a @c UNIQUE constraint violation on concurrent insert —
        raises @ref event_sourcing.exceptions.OptimisticConcurrencyError
        "OptimisticConcurrencyError".

        @param aggregate_id Identifier of the target aggregate.
        @param events Ordered events to append; a no-op if empty.
        @param expected_version Current highest stored version expected by the
               caller (@c 0 for a new aggregate).
        @throws event_sourcing.exceptions.OptimisticConcurrencyError On a
                version mismatch or concurrent-write conflict.
        """
        if not events:
            return
        with self._conn:
            cursor = self._conn.execute(
                "SELECT MAX(version) FROM events WHERE aggregate_id = ?",
                (aggregate_id,),
            )
            raw: Any = cursor.fetchone()[0]
            # NULL from MAX() when no rows exist maps to version 0
            current_version: int = raw if raw is not None else 0
            if current_version != expected_version:
                raise OptimisticConcurrencyError(
                    aggregate_id, expected_version, raw
                )
            try:
                self._conn.executemany(
                    "INSERT INTO events "
                    "(aggregate_id, version, event_type, payload, occurred_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [
                        (
                            e.aggregate_id,
                            e.version,
                            e.event_type,
                            encode(e.payload),
                            e.occurred_at.isoformat(),
                        )
                        for e in events
                    ],
                )
            except sqlite3.IntegrityError as exc:
                raise OptimisticConcurrencyError(
                    aggregate_id, expected_version, current_version
                ) from exc

    def load(
        self,
        aggregate_id: str,
        after_version: int = 0,
    ) -> list[StoredEvent]:
        """@brief Load an aggregate's events in ascending version order.

        @param aggregate_id Identifier of the aggregate to load.
        @param after_version Exclusive lower bound on event version.
        @return Decoded @ref event_sourcing.domain.StoredEvent "StoredEvent"
                objects with @c version > @p after_version, ascending.
        """
        cursor = self._conn.execute(
            "SELECT aggregate_id, version, event_type, payload, occurred_at "
            "FROM events "
            "WHERE aggregate_id = ? AND version > ? "
            "ORDER BY version ASC",
            (aggregate_id, after_version),
        )
        return [
            StoredEvent(
                aggregate_id=row[0],
                version=row[1],
                event_type=row[2],
                payload=decode(row[3]),
                occurred_at=datetime.fromisoformat(row[4]),
            )
            for row in cursor.fetchall()
        ]

    def save_snapshot(self, snapshot: SnapshotRecord) -> None:
        """@brief Persist a snapshot in its own transaction.

        @param snapshot The @ref event_sourcing.domain.SnapshotRecord
               "SnapshotRecord" to store.
        """
        with self._conn:
            self._conn.execute(
                "INSERT INTO snapshots (aggregate_id, version, state, taken_at) "
                "VALUES (?, ?, ?, ?)",
                (
                    snapshot.aggregate_id,
                    snapshot.version,
                    encode(snapshot.state),
                    snapshot.taken_at.isoformat(),
                ),
            )

    def load_snapshot(self, aggregate_id: str) -> SnapshotRecord | None:
        """@brief Load the highest-version snapshot for an aggregate.

        @param aggregate_id Identifier of the aggregate.
        @return The most recent @ref event_sourcing.domain.SnapshotRecord
                "SnapshotRecord", or @c None if none exists.
        """
        cursor = self._conn.execute(
            "SELECT aggregate_id, version, state, taken_at "
            "FROM snapshots "
            "WHERE aggregate_id = ? "
            "ORDER BY version DESC "
            "LIMIT 1",
            (aggregate_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return SnapshotRecord(
            aggregate_id=row[0],
            version=row[1],
            state=decode(row[2]),
            taken_at=datetime.fromisoformat(row[3]),
        )
