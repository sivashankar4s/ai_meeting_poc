import os

import pytest
from httpx import ASGITransport, AsyncClient

from app.config.settings import Settings
from app.main import create_app
from app.persistence.db import make_engine, make_session_factory
from app.persistence.models import Base
from app.seed import seed
from app.sessions.livekit import LiveKitGateway

TEST_DB = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://interview:interview@127.0.0.1:5433/interview_test",
)
SECRET = "test-secret-value-that-is-long-enough-123"


class FakeGateway(LiveKitGateway):
    def __init__(self, settings):
        super().__init__(settings)
        self.rooms, self.deleted, self.fail = [], [], False

    async def ensure_room(self, room_name):
        if self.fail:
            raise ConnectionError("media server down")
        self.rooms.append(room_name)

    async def delete_room(self, room_name):
        self.deleted.append(room_name)


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        livekit_url="ws://127.0.0.1:7880",
        livekit_api_key="devkey",
        livekit_api_secret=SECRET,
        database_url=TEST_DB,
        app_base_url="http://127.0.0.1:5173",
        stt_provider="fake",
        llm_provider="fake",
        tts_provider="fake",
    )


@pytest.fixture
async def factory():
    engine = make_engine(TEST_DB)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    maker = make_session_factory(engine)
    async with maker() as db:
        await seed(db)
    yield maker
    await engine.dispose()


@pytest.fixture
def gateway(settings):
    return FakeGateway(settings)


@pytest.fixture
async def client(settings, gateway, factory):
    app = create_app(settings=settings, gateway=gateway, session_factory=factory)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1") as c:
        yield c
