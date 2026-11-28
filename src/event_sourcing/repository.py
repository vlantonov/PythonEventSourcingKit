## @file repository.py
#  @brief Orchestration layer wiring the event store and aggregates together.
#
#  Owns @ref event_sourcing.repository.Repository "Repository", the single
#  entry point for application I/O. It calls @ref event_sourcing.store.EventStore
#  "EventStore" methods and @ref event_sourcing.aggregate.AggregateRoot.rehydrate
#  "AggregateRoot.rehydrate", and triggers automatic snapshotting. It does not
#  know the SQLite wire format or any serialisation detail.
from __future__ import annotations

from datetime import UTC, datetime
from typing import TypeVar

from event_sourcing.aggregate import AggregateRoot
from event_sourcing.domain import SnapshotRecord
from event_sourcing.exceptions import AggregateNotFoundError
from event_sourcing.store import EventStore

## @brief Type variable bound to @ref event_sourcing.aggregate.AggregateRoot
#  used to preserve the concrete aggregate type through @ref
#  event_sourcing.repository.Repository.rehydrate "Repository.rehydrate".
AggregateT = TypeVar("AggregateT", bound=AggregateRoot)


class Repository:
    """@brief Orchestrates persistence and rehydration of aggregates.

    The @c Repository is the single point through which application code
    saves and loads aggregates. It hides snapshot management and the
    optimistic-concurrency contract behind two methods: @ref rehydrate and
    @ref save.
    """

    def __init__(
        self,
        store: EventStore,
        snapshot_threshold: int = 50,
    ) -> None:
        """@brief Construct a repository over an event store.

        @param store The backing @ref event_sourcing.store.EventStore
               "EventStore" implementation.
        @param snapshot_threshold Auto-save a new snapshot once this many
               events have been replayed since the last snapshot (or since
               version 0 if none exists). Defaults to 50.
        """
        self._store = store
        self._snapshot_threshold = snapshot_threshold

    def rehydrate(
        self,
        aggregate_class: type[AggregateT],
        aggregate_id: str,
    ) -> AggregateT:
        """@brief Load the latest snapshot plus events and rebuild the aggregate.

        Loads the most recent snapshot, fetches the events recorded after it,
        and delegates reconstruction to
        @ref event_sourcing.aggregate.AggregateRoot.rehydrate
        "AggregateRoot.rehydrate". If the number of events replayed since the
        last snapshot meets or exceeds @c snapshot_threshold, a fresh snapshot
        is saved as a side effect.

        @param aggregate_class Concrete aggregate type to instantiate.
        @param aggregate_id Identifier of the aggregate to load.
        @return The fully rehydrated aggregate instance.
        @throws event_sourcing.exceptions.AggregateNotFoundError If neither a
                snapshot nor any events exist for @p aggregate_id.
        """
        snapshot = self._store.load_snapshot(aggregate_id)
        after_version = snapshot.version if snapshot is not None else 0
        events = self._store.load(aggregate_id, after_version=after_version)

        if snapshot is None and len(events) == 0:
            raise AggregateNotFoundError(aggregate_id)

        aggregate = aggregate_class.rehydrate(aggregate_id, events, snapshot)

        events_since_snapshot = len(events)
        if events_since_snapshot >= self._snapshot_threshold:
            self._store.save_snapshot(
                SnapshotRecord(
                    aggregate_id=aggregate_id,
                    version=aggregate.version,
                    state=aggregate.snapshot_state(),
                    taken_at=datetime.now(UTC),
                )
            )

        return aggregate

    def save(self, aggregate: AggregateRoot) -> None:
        """@brief Append an aggregate's pending events and clear them.

        Derives the expected stored version as
        @c aggregate.version - len(pending_events) and appends the pending
        events under the optimistic-concurrency contract. On success the
        aggregate's pending-events buffer is cleared. A no-op if there are no
        pending events.

        @param aggregate The aggregate whose pending events should be saved.
        @throws event_sourcing.exceptions.OptimisticConcurrencyError Propagated
                from @ref event_sourcing.store.EventStore.append
                "EventStore.append" on a write conflict.
        """
        pending = aggregate.pending_events
        if not pending:
            return
        expected_version = aggregate.version - len(pending)
        self._store.append(aggregate.aggregate_id, pending, expected_version)
        aggregate.clear_pending_events()
