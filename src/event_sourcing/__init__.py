## @file __init__.py
#  @brief Public API surface of the @c event_sourcing package.
#
#  Re-exports every class an application needs so that everything can be
#  imported directly from @c event_sourcing. This module contains only
#  re-exports — no logic. See the C4 component diagram on the main page for
#  how the layers below relate.
from event_sourcing.aggregate import AggregateRoot
from event_sourcing.domain import SnapshotRecord, StoredEvent
from event_sourcing.exceptions import (
    AccountClosedError,
    AggregateNotFoundError,
    EventSourcingError,
    InsufficientFundsError,
    OptimisticConcurrencyError,
    UnknownEventTypeError,
)
from event_sourcing.repository import Repository
from event_sourcing.sqlite_store import SQLiteEventStore
from event_sourcing.store import EventStore

## @brief Names re-exported as the public API (kept sorted for RUF022).
__all__ = [
    "AccountClosedError",
    "AggregateNotFoundError",
    "AggregateRoot",
    "EventSourcingError",
    "EventStore",
    "InsufficientFundsError",
    "OptimisticConcurrencyError",
    "Repository",
    "SQLiteEventStore",
    "SnapshotRecord",
    "StoredEvent",
    "UnknownEventTypeError",
]
