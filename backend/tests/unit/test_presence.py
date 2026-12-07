import asyncio

from app.agents.presence import Presence


def make():
    release, calls = asyncio.Event(), {"expired": 0, "delay": None}

    async def sleep(seconds):
        calls["delay"] = seconds
        await release.wait()

    async def expire():
        calls["expired"] += 1

    return Presence(expire, sleep=sleep), release, calls


async def settle():
    for _ in range(5):
        await asyncio.sleep(0)


async def test_expiry_after_sixty_seconds():
    presence, release, calls = make()
    presence.left()
    await settle()
    assert calls["delay"] == 60 and calls["expired"] == 0
    release.set()
    await settle()
    assert calls["expired"] == 1


async def test_reconnect_cancels_timer():
    presence, release, calls = make()
    presence.left()
    await settle()
    presence.joined()
    release.set()
    await settle()
    assert calls["expired"] == 0
