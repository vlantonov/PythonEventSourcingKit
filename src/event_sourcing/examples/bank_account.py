## @file examples/bank_account.py
#  @brief Worked-example aggregate demonstrating the library.
#
#  Owns @ref event_sourcing.examples.bank_account.BankAccount "BankAccount" and
#  its four domain events (@c AccountOpened, @c MoneyDeposited,
#  @c MoneyWithdrawn, @c AccountClosed). It imports only from the public
#  @c event_sourcing package and is a pure consumer of the
#  @ref event_sourcing.aggregate.AggregateRoot "AggregateRoot" API — it never
#  imports a persistence module directly.
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from event_sourcing.aggregate import AggregateRoot
from event_sourcing.exceptions import AccountClosedError, InsufficientFundsError


class BankAccount(AggregateRoot):
    """@brief Event-sourced bank account demonstrating the full pattern.

    Shows the complete lifecycle: a factory that raises the opening event,
    guarded domain operations, @c on_<EventType> handlers that mutate state,
    and snapshot support for efficient rehydration.
    """

    def __init__(self, aggregate_id: str) -> None:
        """@brief Initialise an empty, open account at zero balance.

        @param aggregate_id Unique identifier for this account.
        """
        super().__init__(aggregate_id)
        self._owner: str = ""
        self._balance: Decimal = Decimal(0)
        self._is_closed: bool = False

    # ── factory ──────────────────────────────────────────────────────────────

    @classmethod
    def open_account(
        cls,
        owner: str,
        initial_balance: Decimal = Decimal(0),
    ) -> BankAccount:
        """@brief Open a new account and record the @c AccountOpened event.

        Generates a UUID aggregate id, records the opening event, and returns
        the new instance with that event pending.

        @param owner Name of the account owner.
        @param initial_balance Opening balance; must be non-negative.
        @return The newly opened @c BankAccount.
        @throws ValueError If @p initial_balance is negative.
        """
        if initial_balance < Decimal(0):
            raise ValueError(
                f"initial_balance cannot be negative, got {initial_balance}"
            )
        account = cls(str(uuid.uuid4()))
        account.record(
            "AccountOpened",
            {"owner": owner, "initial_balance": str(initial_balance)},
        )
        return account

    # ── domain operations ────────────────────────────────────────────────────

    def deposit(self, amount: Decimal) -> None:
        """@brief Deposit a positive amount, recording @c MoneyDeposited.

        @param amount Amount to deposit; must be positive.
        @throws event_sourcing.exceptions.AccountClosedError If the account is
                closed.
        @throws ValueError If @p amount is not positive.
        """
        if self._is_closed:
            raise AccountClosedError(self.aggregate_id)
        if amount <= Decimal(0):
            raise ValueError(f"Deposit amount must be positive, got {amount}")
        self.record("MoneyDeposited", {"amount": str(amount)})

    def withdraw(self, amount: Decimal) -> None:
        """@brief Withdraw a positive amount, recording @c MoneyWithdrawn.

        @param amount Amount to withdraw; must be positive and not exceed the
               current balance.
        @throws event_sourcing.exceptions.AccountClosedError If the account is
                closed.
        @throws ValueError If @p amount is not positive.
        @throws event_sourcing.exceptions.InsufficientFundsError If @p amount
                exceeds the balance.
        """
        if self._is_closed:
            raise AccountClosedError(self.aggregate_id)
        if amount <= Decimal(0):
            raise ValueError(f"Withdrawal amount must be positive, got {amount}")
        if amount > self._balance:
            raise InsufficientFundsError(self.aggregate_id, self._balance, amount)
        self.record("MoneyWithdrawn", {"amount": str(amount)})

    def close_account(self) -> None:
        """@brief Close the account, recording @c AccountClosed.

        @throws event_sourcing.exceptions.AccountClosedError If the account is
                already closed.
        """
        if self._is_closed:
            raise AccountClosedError(self.aggregate_id)
        self.record("AccountClosed", {})

    # ── event handlers (on_<EventType> convention) ───────────────────────────

    def on_AccountOpened(self, payload: dict[str, Any]) -> None:
        """@brief Apply @c AccountOpened: set owner and opening balance.

        @param payload Event payload with @c owner and @c initial_balance.
        """
        self._owner = payload["owner"]
        self._balance = Decimal(payload["initial_balance"])
        self._is_closed = False

    def on_MoneyDeposited(self, payload: dict[str, Any]) -> None:
        """@brief Apply @c MoneyDeposited: increase the balance.

        @param payload Event payload with @c amount.
        """
        self._balance += Decimal(payload["amount"])

    def on_MoneyWithdrawn(self, payload: dict[str, Any]) -> None:
        """@brief Apply @c MoneyWithdrawn: decrease the balance.

        @param payload Event payload with @c amount.
        """
        self._balance -= Decimal(payload["amount"])

    def on_AccountClosed(self, payload: dict[str, Any]) -> None:
        """@brief Apply @c AccountClosed: mark the account closed.

        @param payload Empty event payload.
        """
        self._is_closed = True

    # ── snapshot support ─────────────────────────────────────────────────────

    def snapshot_state(self) -> dict[str, Any]:
        """@brief Capture the full account state for a snapshot.

        @return Serialisable mapping of @c owner, @c balance, and @c is_closed.
        """
        return {
            "owner": self._owner,
            "balance": str(self._balance),
            "is_closed": self._is_closed,
        }

    def _restore_from_snapshot(self, state: dict[str, Any]) -> None:
        """@brief Restore account fields from a snapshot mapping.

        @param state Mapping previously produced by @ref snapshot_state.
        """
        self._owner = state["owner"]
        self._balance = Decimal(state["balance"])
        self._is_closed = bool(state["is_closed"])

    # ── properties ───────────────────────────────────────────────────────────

    @property
    def owner(self) -> str:
        """@brief The account owner's name."""
        return self._owner

    @property
    def balance(self) -> Decimal:
        """@brief The current account balance."""
        return self._balance

    @property
    def is_closed(self) -> bool:
        """@brief Whether the account has been closed."""
        return self._is_closed
