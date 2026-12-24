"""
Async utilities — bounded concurrency, retry, timeout helpers.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


async def gather_limit(
    *coros: Awaitable[T],
    limit: int = 10,
    return_exceptions: bool = False,
) -> list[T | Exception]:
    """Run coroutines with bounded concurrency.

    Like asyncio.gather but limits how many coroutines run simultaneously.

    Args:
        coros: Coroutines to run.
        limit: Maximum number of concurrent coroutines.
        return_exceptions: If True, exceptions are returned instead of raised.

    Returns:
        List of results in the same order as input coroutines.
    """
    semaphore = asyncio.Semaphore(limit)

    async def _bounded(coro: Awaitable[T]) -> T:
        async with semaphore:
            return await coro

    return await asyncio.gather(
        *(_bounded(c) for c in coros),
        return_exceptions=return_exceptions,
    )


async def retry(
    fn: Callable[..., Awaitable[T]],
    *args,
    max_retries: int = 3,
    base_delay: float = 1.0,
    **kwargs,
) -> T:
    """Retry an async function with exponential backoff.

    Args:
        fn: Async function to retry.
        args: Positional arguments for fn.
        max_retries: Maximum number of retry attempts.
        base_delay: Base delay in seconds (doubles each retry).
        kwargs: Keyword arguments for fn.

    Returns:
        The function's return value.

    Raises:
        The last exception if all retries fail.
    """
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return await fn(*args, **kwargs)
        except Exception as e:
            last_exc = e
            if attempt < max_retries - 1:
                delay = base_delay * (2**attempt)
                await asyncio.sleep(delay)
    raise last_exc  # type: ignore[misc]
