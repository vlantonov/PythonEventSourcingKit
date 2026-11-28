## @file aggregate.py
#  @brief Base class for event-sourced aggregates.
#
#  Owns @ref event_sourcing.aggregate.AggregateRoot "AggregateRoot": the
#  @c version counter, the @c pending_events list, the @c apply() dispatcher,
#  the @c record() helper, and the @c rehydrate() classmethod. It operates
#  purely in memory on @ref event_sourcing.domain.StoredEvent "StoredEvent"
#  value objects and never touches an @ref event_sourcing.store.EventStore
#  "EventStore".
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Self

from event_sourcing.domain import SnapshotRecord, StoredEvent
from event_sourcing.exceptions import UnknownEventTypeError


class AggregateRoot:
    """@brief Base class for event-sourced aggregates.

    Concrete aggregates subclass this and define @c on_<EventType>(payload)
    handler methods. State mutations are expressed exclusively as events via
    @ref record; the @ref apply dispatcher then updates in-memory state.

    @var aggregate_id Unique identifier of this aggregate instance.
    @var version Current version, equal to the last applied event's version.
    """

    aggregate_id: str
    version: int
    _pending_events: list[StoredEvent]

    def __init__(self, aggregate_id: str) -> None:
        """@brief Initialise an empty aggregate at version 0.

        @param aggregate_id Unique identifier for this aggregate.
        """
        self.aggregate_id = aggregate_id
        self.version = 0
        self._pending_events: list[StoredEvent] = []

    # ── public read API ──────────────────────────────────────────────────────

    @property
    def pending_events(self) -> list[StoredEvent]:
        """@brief Uncommitted events raised since the last load or clear.

        @return A copy of the pending-events list, so callers cannot mutate
                the aggregate's internal buffer.
        """
        return list(self._pending_events)

    def clear_pending_events(self) -> None:
        """@brief Discard the pending-events buffer.

        Called by @ref event_sourcing.repository.Repository.save
        "Repository.save" after a successful append.
        """
        self._pending_events.clear()

    # ── event lifecycle ──────────────────────────────────────────────────────

    def apply(self, event: StoredEvent) -> None:
        """@brief Dispatch an event to its handler and advance the version.

        Resolves @c on_<event.event_type> via @c getattr and invokes it with
        the event payload, then sets @c self.version to the event's version.
        Used internally by @ref record and @ref rehydrate.

        @param event The event to apply.
        @throws event_sourcing.exceptions.UnknownEventTypeError If no matching
                @c on_<EventType> handler method exists.
        """
        handler_name = f"on_{event.event_type}"
        handler = getattr(self, handler_name, None)
        if handler is None:
            raise UnknownEventTypeError(event.event_type)
        handler(event.payload)
        self.version = event.version

    def record(self, event_type: str, payload: dict[str, Any]) -> None:
        """@brief Raise a new event: build it, apply it, and buffer it.

        Domain methods on concrete subclasses call this to express a state
        change. The new event is assigned the next version, applied to update
        in-memory state, and appended to @ref pending_events.

        @param event_type Bare event-type name, e.g. @c "MoneyDeposited".
        @param payload JSON-serialisable mapping of event data.
        @throws event_sourcing.exceptions.UnknownEventTypeError If no matching
                handler exists for @p event_type.
        """
        next_version = self.version + 1
        event = StoredEvent(
            aggregate_id=self.aggregate_id,
            version=next_version,
            event_type=event_type,
            payload=payload,
            occurred_at=datetime.now(UTC),
        )
        self.apply(event)  # validates handler exists; updates self.version
        self._pending_events.append(event)

    # ── snapshot hooks ───────────────────────────────────────────────────────

    def snapshot_state(self) -> dict[str, Any]:
        """@brief Return a serialisable snapshot of the full aggregate state.

        Concrete subclasses must override this to participate in snapshots.

        @return A JSON-serialisable mapping of the aggregate's state; the base
                implementation returns an empty dict.
        """
        return {}

    def _restore_from_snapshot(self, state: dict[str, Any]) -> None:
        """@brief Restore aggregate fields from a snapshot state mapping.

        Called only by @ref rehydrate. Concrete subclasses must override this
        to restore their fields from @p state.

        @param state Mapping previously produced by @ref snapshot_state.
        """

    # ── rehydration ──────────────────────────────────────────────────────────

    @classmethod
    def rehydrate(
        cls,
        aggregate_id: str,
        events: list[StoredEvent],
        snapshot: SnapshotRecord | None = None,
    ) -> Self:
        """@brief Reconstruct an aggregate from a snapshot and/or events.

        Does @b not touch the @ref event_sourcing.store.EventStore
        "EventStore"; the @ref event_sourcing.repository.Repository
        "Repository" is responsible for fetching the snapshot and events
        before calling this. The returned instance always has an empty
        @ref pending_events buffer.

        @param aggregate_id Identifier of the aggregate to reconstruct.
        @param events Events to replay, in ascending version order.
        @param snapshot Optional snapshot to restore from before replaying
               @p events.
        @return A fully rehydrated instance of @p cls.
        """
        instance = cls(aggregate_id)
        if snapshot is not None:
            instance._restore_from_snapshot(snapshot.state)
            instance.version = snapshot.version
        for event in events:
            instance.apply(event)
        instance.clear_pending_events()
        return instance
