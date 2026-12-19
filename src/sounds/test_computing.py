import itertools
import math
import tempfile
import wave
from pathlib import Path

from src.sounds.computing import RATE, render, write


def _bursts(samples: list[int]) -> list[list[int]]:
    """Splits samples into runs of sound separated by at least 10 ms of silence."""
    # Reason: a tone passes through 0 at its zero crossings; only a long run is a gap.
    gap = RATE // 100
    bursts: list[list[int]] = []
    current: list[int] = []
    zeros = 0
    for sample in samples:
        zeros = zeros + 1 if sample == 0 else 0
        current.append(sample)
        if zeros == gap:
            sound = current[:-gap]
            if any(sound):
                bursts.append(sound)
            current = []
        elif zeros > gap:
            current = []
    if any(current):
        bursts.append(current)
    return bursts


def _hz(burst: list[int]) -> float:
    """A burst's pitch, from its zero crossings."""
    crossings = sum(1 for a, b in itertools.pairwise(burst) if (a < 0) != (b < 0))
    return crossings / 2 / (len(burst) / RATE)


def test_two_high_beeps_then_two_low_boops() -> None:
    """The loop is beep beep boop boop: four tones, the first two higher."""
    # arrange
    expected = (4, True, True)
    # act
    bursts = _bursts(render())
    pitches = [_hz(burst) for burst in bursts]
    actual = (
        len(bursts),
        math.isclose(pitches[0], pitches[1], rel_tol=0.05),
        min(pitches[:2]) > max(pitches[2:]),
    )
    # assert
    assert actual == expected


def test_loop_starts_and_ends_silent_so_it_repeats_without_a_click() -> None:
    """Both ends are silence, so playing it on repeat has no seam."""
    # arrange
    expected = (0, 0)
    # act
    samples = render()
    actual = (samples[0], samples[-1])
    # assert
    assert actual == expected


def test_writes_a_mono_16_bit_wav() -> None:
    """The file is a plain WAV any player can loop."""
    # arrange
    expected = (1, 2, RATE, len(render()))
    # act
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "computing.wav"
        write(path)
        with wave.open(str(path)) as wav:
            actual = (
                wav.getnchannels(),
                wav.getsampwidth(),
                wav.getframerate(),
                wav.getnframes(),
            )
    # assert
    assert actual == expected
