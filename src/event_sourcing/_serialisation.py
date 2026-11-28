## @file _serialisation.py
#  @brief Private JSON helpers for @ref event_sourcing.sqlite_store
#         "SQLiteEventStore". Not part of the public API.
#
#  Owns JSON encoding/decoding of @c payload and @c state dictionaries. This
#  module is private (leading underscore) and is imported only by
#  @ref event_sourcing.sqlite_store "sqlite_store". It operates on plain
#  @c dict[str, Any] and has no knowledge of any library type.
"""Private JSON helpers for SQLiteEventStore. Not part of the public API."""
from __future__ import annotations

import json
from typing import Any


def encode(data: dict[str, Any]) -> str:
    """@brief Serialise a mapping to a JSON string.

    @param data JSON-serialisable mapping to encode.
    @return The JSON text representation of @p data.
    """
    return json.dumps(data)


def decode(text: str) -> dict[str, Any]:
    """@brief Deserialise a JSON string back into a mapping.

    @param text JSON text previously produced by @ref encode.
    @return The decoded mapping.
    """
    result: dict[str, Any] = json.loads(text)
    return result
