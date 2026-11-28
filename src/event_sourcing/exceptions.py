## @file exceptions.py
#  @brief Public exception hierarchy for the event-sourcing library.
#
#  Owns every library-specific exception, rooted at
#  @ref event_sourcing.exceptions.EventSourcingError "EventSourcingError".
#  The @c BankAccount domain guards (@ref
#  event_sourcing.exceptions.InsufficientFundsError "InsufficientFundsError"
#  and @ref event_sourcing.exceptions.AccountClosedError "AccountClosedError")
#  live here too so that they remain importable from the top-level package.
#  This module does not import any other library module.
from __future__ import annotations


class EventSourcingError(Exception):
    """@brief Base exception for all event-sourcing library errors.

    Every other exception raised by the library derives from this class, so
    application code can catch @c EventSourcingError to handle any failure
    originating in the library.
    """


class OptimisticConcurrencyError(EventSourcingError):
    """@brief Raised when a concurrent write conflict is detected.

    Signals that the aggregate's current stored version did not match the
    @c expected_version supplied to @ref event_sourcing.store.EventStore.append
    "EventStore.append" — another writer advanced the aggregate first.
    """

    def __init__(self, aggregate_id: str, expected: int, actual: int | None) -> None:
        """@brief Construct the concurrency-conflict error.

        @param aggregate_id Identifier of the conflicting aggregate.
        @param expected Version the caller expected the aggregate to be at.
        @param actual Actual stored version, or @c None if the aggregate does
               not yet exist.
        """
        actual_str = (
            str(actual) if actual is not None else "None (aggregate does not exist)"
        )
        super().__init__(
            f"Concurrency conflict for aggregate '{aggregate_id}': "
            f"expected version {expected}, actual {actual_str}."
        )
        self.aggregate_id = aggregate_id
        self.expected = expected
        self.actual = actual


class AggregateNotFoundError(EventSourcingError):
    """@brief Raised when no snapshot and no events exist for an aggregate."""

    def __init__(self, aggregate_id: str) -> None:
        """@brief Construct the not-found error.

        @param aggregate_id Identifier of the missing aggregate.
        """
        super().__init__(f"Aggregate '{aggregate_id}' not found.")
        self.aggregate_id = aggregate_id


class UnknownEventTypeError(EventSourcingError):
    """@brief Raised when an aggregate has no handler for an event type.

    Thrown by @ref event_sourcing.aggregate.AggregateRoot.apply
    "AggregateRoot.apply" when no @c on_<EventType> method is found.
    """

    def __init__(self, event_type: str) -> None:
        """@brief Construct the unknown-event-type error.

        @param event_type Bare event-type name with no registered handler.
        """
        super().__init__(f"No handler registered for event type '{event_type}'.")
        self.event_type = event_type


class InsufficientFundsError(EventSourcingError):
    """@brief Domain guard: a withdrawal exceeds the account balance."""

    def __init__(self, aggregate_id: str, balance: object, amount: object) -> None:
        """@brief Construct the insufficient-funds error.

        @param aggregate_id Identifier of the account.
        @param balance Current available balance.
        @param amount Requested withdrawal amount that exceeds @p balance.
        """
        super().__init__(
            f"Insufficient funds in account '{aggregate_id}': "
            f"balance={balance}, requested={amount}."
        )
        self.aggregate_id = aggregate_id


class AccountClosedError(EventSourcingError):
    """@brief Domain guard: an operation targets an already-closed account."""

    def __init__(self, aggregate_id: str) -> None:
        """@brief Construct the account-closed error.

        @param aggregate_id Identifier of the closed account.
        """
        super().__init__(f"Account '{aggregate_id}' is already closed.")
        self.aggregate_id = aggregate_id
