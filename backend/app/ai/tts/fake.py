"""Stand-in text-to-speech: a quiet tone, longer for longer text. No network, no cost."""

import array
import math

from livekit.agents import APIConnectionError, APIConnectOptions, tts, utils
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS

SAMPLE_RATE = 24000


class FakeTTS(tts.TTS):
    def __init__(self, *, fail: bool = False, seconds_per_char: float = 0.02):
        super().__init__(capabilities=tts.TTSCapabilities(streaming=False),
                         sample_rate=SAMPLE_RATE, num_channels=1)
        self.fail, self.seconds_per_char = fail, seconds_per_char

    @property
    def model(self) -> str:
        return "fake-tts"

    @property
    def provider(self) -> str:
        return "fake"

    def synthesize(self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS):
        return _FakeChunked(tts=self, input_text=text, conn_options=conn_options)


class _FakeChunked(tts.ChunkedStream):
    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        provider: FakeTTS = self._tts
        if provider.fail:
            raise APIConnectionError("fake text-to-speech failure")
        seconds = min(max(len(self._input_text) * provider.seconds_per_char, 0.3), 4.0)
        samples = array.array("h", (
            int(2000 * math.sin(2 * math.pi * 330 * i / SAMPLE_RATE))
            for i in range(int(SAMPLE_RATE * seconds))
        ))
        output_emitter.initialize(request_id=utils.shortuuid(), sample_rate=SAMPLE_RATE,
                                  num_channels=1, mime_type="audio/pcm")
        output_emitter.push(samples.tobytes())
        output_emitter.flush()
