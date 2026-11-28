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

    @var aggregate_id Identifier of the aggregate the event belongs to.
    @var version Per-aggregate, monotonically increasing version, starting
         at 1 for the first event of an aggregate.
    @var event_type Bare class name of the event, e.g. @c "AccountOpened".
    @var payload JSON-serialisable mapping carrying the event data.
    @var occurred_at UTC timestamp of when the event was recorded.
    """

    aggregate_id: str
    version: int          # per-aggregate monotonically increasing, starts at 1
    event_type: str       # bare class name, e.g. "AccountOpened"
    payload: dict[str, Any]
    occurred_at: datetime  # UTC


@dataclass(frozen=True)
class SnapshotRecord:
    """@brief Immutable snapshot of an aggregate's full state at a version.

    Snapshots are an optimisation: instead of replaying the entire event
    history, the @ref event_sourcing.repository.Repository "Repository" can
    restore from the latest snapshot and replay only the events recorded
    afterwards. Instances are @c frozen.

    @var aggregate_id Identifier of the aggregate the snapshot belongs to.
    @var version Aggregate version captured at snapshot time.
    @var state Full serialisable mapping of the aggregate's state.
    @var taken_at UTC timestamp of when the snapshot was taken.
    """

    aggregate_id: str
    version: int          # aggregate version at snapshot time
    state: dict[str, Any]  # full serialisable aggregate state
    taken_at: datetime    # UTC
