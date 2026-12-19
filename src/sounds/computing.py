"""The "computing" sound: a short loop played while a voice request is processed.

Two high beeps, two low boops, then a rest; generated here, so it's our own
work, released CC0. Run this module to regenerate computing.wav next to it.
"""

import math
import wave
from pathlib import Path
from typing import Final

# Reason: Voice PE plays 48 kHz mono natively, and 48 kHz divides evenly to 16 and 8 kHz.
RATE: Final[int] = 48000
BEEP_HZ: Final[float] = 1046.5  # C6
BOOP_HZ: Final[float] = 659.3  # E5
TONE_S: Final[float] = 0.12
GAP_S: Final[float] = 0.07
LOOP_S: Final[float] = 1.0
FADE_S: Final[float] = 0.008
# Reason: quiet (about -12 dBFS) so it sits under speech and never startles.
PEAK: Final[int] = 8000
WAV: Final[Path] = Path(__file__).parent / "computing.wav"


def _tone(hz: float) -> list[int]:
    """One tone with short raised-cosine fades, so it starts and stops without a click."""
    n = round(TONE_S * RATE)
    fade = round(FADE_S * RATE)

    def envelope(i: int) -> float:
        edge = min(i, n - 1 - i)
        return 1.0 if edge >= fade else 0.5 - 0.5 * math.cos(math.pi * edge / fade)

    return [
        round(PEAK * envelope(i) * math.sin(2 * math.pi * hz * i / RATE))
        for i in range(n)
    ]


def render() -> list[int]:
    """The loop's 16-bit mono samples, silent at both ends."""
    gap = [0] * round(GAP_S * RATE)
    samples: list[int] = []
    for hz in (BEEP_HZ, BEEP_HZ, BOOP_HZ, BOOP_HZ):
        samples += [*_tone(hz), *gap]
    return samples + [0] * (round(LOOP_S * RATE) - len(samples))


def write(path: Path) -> None:
    """Writes the loop as a mono 16-bit WAV file."""
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(
            b"".join(s.to_bytes(2, "little", signed=True) for s in render())
        )


if __name__ == "__main__":
    write(WAV)
