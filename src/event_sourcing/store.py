## @file store.py
#  @brief Backend-agnostic event store abstract base class.
#
#  Owns the @ref event_sourcing.store.EventStore "EventStore" ABC that declares
#  the four persistence operations (@c append, @c load, @c save_snapshot,
#  @c load_snapshot). It imports only from @ref event_sourcing.domain "domain"
#  and @ref event_sourcing.exceptions "exceptions" — never @c sqlite3, @c json,
#  or any concrete I/O module — so that alternative backends (PostgreSQL, etc.)
#  can be substituted without touching application code.
from __future__ import annotations

from abc import ABC, abstractmethod

from event_sourcing.domain import SnapshotRecord, StoredEvent


class EventStore(ABC):
    """@brief Abstract interface for appending and loading events/snapshots.

    Concrete subclasses (e.g. @ref event_sourcing.sqlite_store.SQLiteEventStore
    "SQLiteEventStore") provide the actual storage. The interface is designed
    so the @ref event_sourcing.repository.Repository "Repository" and
    application code depend only on this abstraction.
    """

    @abstractmethod
    def append(
        self,
        aggregate_id: str,
        events: list[StoredEvent],
        expected_version: int,
    ) -> None:
        """@brief Atomically persist a batch of events for one aggregate.

        @param aggregate_id Identifier of the target aggregate.
        @param events Ordered events to append, with contiguous versions.
        @param expected_version The aggregate's current highest stored
               version expected by the caller; @c 0 means the aggregate must
               not yet exist.
        @throws event_sourcing.exceptions.OptimisticConcurrencyError If the
                aggregate's highest stored version differs from
                @p expected_version.
        """

    @abstractmethod
    def load(
        self,
        aggregate_id: str,
        after_version: int = 0,
    ) -> list[StoredEvent]:
        """@brief Load an aggregate's events in ascending version order.

        @param aggregate_id Identifier of the aggregate to load.
        @param after_version Exclusive lower bound; only events with
               @c version greater than this are returned.
        @return Events with @c version > @p after_version, ascending.
        """

    @abstractmethod
    def save_snapshot(self, snapshot: SnapshotRecord) -> None:
        """@brief Persist a snapshot without altering existing events.

        @param snapshot The snapshot record to store.
        """

    @abstractmethod
    def load_snapshot(self, aggregate_id: str) -> SnapshotRecord | None:
        """@brief Load the most recent snapshot for an aggregate.

        @param aggregate_id Identifier of the aggregate.
        @return The highest-version @ref event_sourcing.domain.SnapshotRecord
                "SnapshotRecord", or @c None if none exists.
        """
