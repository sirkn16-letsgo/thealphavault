"""Bridge between sync Celery and async SQLAlchemy."""
import asyncio
from collections.abc import Awaitable
from typing import TypeVar

T = TypeVar("T")


def run_async(coro: Awaitable[T]) -> T:
    """Run an async coroutine in a sync Celery task. Creates a fresh event loop per call."""
    return asyncio.run(coro)
