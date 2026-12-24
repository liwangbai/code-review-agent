"""
Simple TTL in-memory cache for non-critical data.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class TTLCache:
    """A simple dictionary-based cache with TTL expiration.

    Not thread-safe. For use in single-threaded async contexts.
    """

    def __init__(self, default_ttl: float = 300.0):
        """
        Args:
            default_ttl: Default time-to-live in seconds (default: 5 minutes).
        """
        self._data: dict[str, tuple[float, object]] = {}
        self._default_ttl = default_ttl

    def get(self, key: str) -> object | None:
        """Get a value by key. Returns None if expired or missing."""
        entry = self._data.get(key)
        if entry is None:
            return None
        expiry, value = entry
        if time.monotonic() > expiry:
            del self._data[key]
            return None
        return value

    def set(self, key: str, value: object, ttl: float | None = None) -> None:
        """Set a value with optional TTL override."""
        ttl = ttl if ttl is not None else self._default_ttl
        self._data[key] = (time.monotonic() + ttl, value)

    def delete(self, key: str) -> None:
        """Remove a key from the cache."""
        self._data.pop(key, None)

    def clear(self) -> None:
        """Clear all cached entries."""
        self._data.clear()

    def cleanup(self) -> int:
        """Remove all expired entries. Returns count of removed entries."""
        now = time.monotonic()
        expired = [k for k, (expiry, _) in self._data.items() if now > expiry]
        for k in expired:
            del self._data[k]
        return len(expired)
