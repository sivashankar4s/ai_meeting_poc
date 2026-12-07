import asyncio
from collections.abc import Awaitable, Callable

GRACE_SECONDS = 60


class Presence:
    """Calls on_expire if the candidate stays away longer than the grace period."""

    def __init__(self, on_expire: Callable[[], Awaitable[None]], sleep=asyncio.sleep):
        self._on_expire, self._sleep = on_expire, sleep
        self._timer: asyncio.Task | None = None

    def joined(self) -> None:
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def left(self) -> None:
        self.joined()
        self._timer = asyncio.create_task(self._expire())

    async def _expire(self) -> None:
        await self._sleep(GRACE_SECONDS)
        self._timer = None
        await self._on_expire()
