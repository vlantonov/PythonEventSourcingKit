## @file domain.py
#  @brief Immutable value objects that cross the layer boundaries.
#
#  This module owns the two frozen dataclasses that travel between the domain,
#  persistence, and orchestration layers: @ref event_sourcing.domain.StoredEvent
#  "StoredEvent" and @ref event_sourcing.domain.SnapshotRecord "SnapshotRecord".
#  It contains no I/O, no business logic, and no mutable state.
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class StoredEvent:
    """@brief Immutable record of a single domain event as persisted.

    A @c StoredEvent is the atomic unit of the event log. Instances are
    @c frozen (hashable, immutable) so that an event, once recorded, can
    never be mutated in place — a core guarantee of the Event Sourcing
    pattern.
    """

    aggregate_id: str  ##< Identifier of the aggregate the event belongs to.
    version: int  ##< Per-aggregate, monotonically increasing version, starting at 1 for the first event.
    event_type: str  ##< Bare class name of the event, e.g. @c "AccountOpened".
    payload: dict[str, Any]  ##< JSON-serialisable mapping carrying the event data.
    occurred_at: datetime  ##< UTC timestamp of when the event was recorded.


@dataclass(frozen=True)
class SnapshotRecord:
    """@brief Immutable snapshot of an aggregate's full state at a version.

    Snapshots are an optimisation: instead of replaying the entire event
    history, the @ref event_sourcing.repository.Repository "Repository" can
    restore from the latest snapshot and replay only the events recorded
    afterwards. Instances are @c frozen.
    """

    aggregate_id: str  ##< Identifier of the aggregate the snapshot belongs to.
    version: int  ##< Aggregate version captured at snapshot time.
    state: dict[str, Any]  ##< Full serialisable mapping of the aggregate's state.
    taken_at: datetime  ##< UTC timestamp of when the snapshot was taken.
