import uuid
from datetime import UTC, datetime, timedelta

from livekit import api

from app.config.settings import Settings

AGENT_NAME = "interviewer"
TOKEN_TTL = timedelta(minutes=10)
ROOM_TIMEOUT_SECONDS = 90  # longer than the 60 s reconnect grace


class LiveKitGateway:
    def __init__(self, settings: Settings):
        self.url = settings.livekit_url
        self._key = settings.livekit_api_key
        self._secret = settings.livekit_api_secret.get_secret_value()

    def _client(self) -> api.LiveKitAPI:
        return api.LiveKitAPI(self.url.replace("ws", "http", 1), self._key, self._secret)

    def room_request(self, room_name: str) -> api.CreateRoomRequest:
        return api.CreateRoomRequest(
            name=room_name,
            empty_timeout=ROOM_TIMEOUT_SECONDS,
            departure_timeout=ROOM_TIMEOUT_SECONDS,
            agents=[api.RoomAgentDispatch(agent_name=AGENT_NAME)],
        )

    async def ensure_room(self, room_name: str) -> None:
        """Create the room with the interviewer dispatched, or re-dispatch if it has none."""
        async with self._client() as lk:
            existing = await lk.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
            if not existing.rooms:
                await lk.room.create_room(self.room_request(room_name))
                return
            if not await lk.agent_dispatch.list_dispatch(room_name):
                await lk.agent_dispatch.create_dispatch(
                    api.CreateAgentDispatchRequest(agent_name=AGENT_NAME, room=room_name)
                )

    async def delete_room(self, room_name: str) -> None:
        async with self._client() as lk:
            await lk.room.delete_room(api.DeleteRoomRequest(room=room_name))

    def create_token(self, session_id: uuid.UUID, room_name: str) -> tuple[str, datetime]:
        grants = api.VideoGrants(
            room_join=True,
            room=room_name,
            can_publish=True,
            can_publish_sources=["microphone"],
            can_publish_data=True,
            can_subscribe=True,
        )
        token = (
            api.AccessToken(self._key, self._secret)
            .with_identity(f"candidate-{session_id}")
            .with_grants(grants)
            .with_ttl(TOKEN_TTL)
            .to_jwt()
        )
        return token, datetime.now(UTC) + TOKEN_TTL
