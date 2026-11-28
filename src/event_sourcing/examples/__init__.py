## @file examples/__init__.py
#  @brief Public surface of the worked-example sub-package.
#
#  Re-exports @ref event_sourcing.examples.bank_account.BankAccount
#  "BankAccount". The @c examples package is a consumer of the library, not
#  part of its core layering.
from event_sourcing.examples.bank_account import BankAccount

## @brief Names re-exported from the examples sub-package.
__all__ = ["BankAccount"]
