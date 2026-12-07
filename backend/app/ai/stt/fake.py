"""Stand-in speech-to-text: no network, no cost. Turns loud audio into numbered text."""

import array

from livekit.agents import APIConnectionError, APIConnectOptions, LanguageCode, stt
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS

LOUD_PEAK = 3000
SILENCE_SECONDS = 0.6


class FakeSTT(stt.STT):
    def __init__(self, *, fail: bool = False):
        super().__init__(capabilities=stt.STTCapabilities(streaming=True, interim_results=True))
        self.fail = fail
        self.utterances = 0

    @property
    def model(self) -> str:
        return "fake-stt"

    @property
    def provider(self) -> str:
        return "fake"

    async def _recognize_impl(self, buffer, *, language=None, conn_options=None):
        raise NotImplementedError("the fake provider is streaming only")

    def stream(self, *, language=None, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS):
        return _FakeStream(stt=self, conn_options=conn_options)


class _FakeStream(stt.RecognizeStream):
    def _event(self, kind, text: str | None = None):
        alternatives = []
        if text is not None:
            alternatives = [stt.SpeechData(language=LanguageCode("en"), text=text, confidence=1.0)]
        self._event_ch.send_nowait(stt.SpeechEvent(type=kind, alternatives=alternatives))

    async def _run(self) -> None:
        provider: FakeSTT = self._stt
        if provider.fail:
            raise APIConnectionError("fake speech-to-text failure")
        speaking, quiet, heard = False, 0.0, 0.0
        async for frame in self._input_ch:
            if not isinstance(frame, self._FlushSentinel):
                seconds = frame.samples_per_channel / frame.sample_rate
                heard += seconds
                samples = array.array("h", bytes(frame.data))
                if samples and max(map(abs, samples)) >= LOUD_PEAK:
                    quiet = 0.0
                    if not speaking:
                        speaking = True
                        provider.utterances += 1
                        self._event(stt.SpeechEventType.START_OF_SPEECH)
                        self._event(stt.SpeechEventType.INTERIM_TRANSCRIPT, "test utterance")
                    continue
                quiet += seconds
                if not speaking or quiet < SILENCE_SECONDS:
                    continue
            if speaking:
                speaking = False
                self._event(stt.SpeechEventType.FINAL_TRANSCRIPT, f"test utterance {provider.utterances}")
                self._event(stt.SpeechEventType.END_OF_SPEECH)
                self._usage(heard)
                heard = 0.0

    def _usage(self, seconds: float) -> None:
        self._event_ch.send_nowait(stt.SpeechEvent(
            type=stt.SpeechEventType.RECOGNITION_USAGE,
            recognition_usage=stt.RecognitionUsage(audio_duration=seconds),
        ))
