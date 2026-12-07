import array
import wave
from collections.abc import Iterator
from pathlib import Path

from livekit import rtc

CLIP = Path(__file__).parent / "assets" / "greeting.wav"
SPEECH_PEAK_THRESHOLD = 3000  # 16-bit peak level treated as the candidate speaking
SPEECH_FRAMES_REQUIRED = 10  # consecutive loud frames, to ignore clicks


def clip_frames(path: Path = CLIP, frame_ms: int = 20) -> Iterator[rtc.AudioFrame]:
    with wave.open(str(path)) as wav:
        rate, channels = wav.getframerate(), wav.getnchannels()
        while data := wav.readframes(rate * frame_ms // 1000):
            yield rtc.AudioFrame(data, rate, channels, len(data) // (2 * channels))


def is_speech(pcm: bytes) -> bool:
    samples = array.array("h", pcm)
    return bool(samples) and max(map(abs, samples)) >= SPEECH_PEAK_THRESHOLD
