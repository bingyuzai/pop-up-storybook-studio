"""Reproducible chamber-toy score and Foley for the included 13-second scene."""

import sys
import wave

import numpy as np

rate = 48000
mix = np.zeros((13 * rate, 2))
rng = np.random.default_rng(526)


def add(at, sound, pan=0):
    offset = round(at * rate)
    n = min(len(sound), len(mix) - offset)
    if n > 0:
        mix[offset : offset + n] += sound[:n, None] * np.sqrt(
            [0.5 - pan * 0.45, 0.5 + pan * 0.45]
        )


def note(at, key, level=0.12, decay=0.21, pan=0, bell=False):
    t = np.arange(int(rate * decay * 7)) / rate
    f = 440 * 2 ** ((key - 69) / 12)
    phase = 2 * np.pi * f * t
    wave = sum(
        a * np.sin(phase * r) * np.exp(-t / decay * (1 + 0.18 * r))
        for r, a in (
            [(1, 1.0), (2.006, 0.32), (3.93, 0.18), (6.1, 0.045)]
            if bell
            else [(1, 1.0), (2, 0.39), (3, 0.14), (4, 0.055)]
        )
    )
    add(at, wave * level * (1 - np.exp(-t * 290)), pan)


def slide(at, f, g, d, level, pan):
    t = np.arange(int(rate * d)) / rate
    add(
        at,
        level
        * np.sin(2 * np.pi * t * (f + (g - f) * t / (2 * d)))
        * np.sin(t * np.pi / d) ** 1.65,
        pan,
    )


def air(at, d, level, smooth, pan):
    t = np.arange(int(rate * d)) / rate
    a = np.convolve(rng.normal(size=t.shape), np.ones(smooth) / smooth**0.5, "same")
    add(at, level * a * np.sin(np.pi * t / d) ** 1.5, pan)


for i, root in enumerate([50, 55, 52, 57, 50, 55, 59, 57, 55, 57, 50, 55, 50]):
    level = 0.062 if i in (5, 6, 10) else 0.108
    note(i + 0.012, root - 12, level, 0.245, -0.15)
    for offset in [0.26, 0.76]:
        note(i + offset, root + 7, level * 0.45, 0.09, 0.48)
        note(i + offset + 0.016, root + 12, level * 0.42, 0.11, 0.12)

for i, keys in enumerate(
    [
        [74, 78, 81, 86],
        [83, 0, 78, 79],
        [81, 76, 74, 0],
        [73, 76, 81, 85],
        [86, 81, 78, 74],
        [79, 0, 0, 0],
        [0, 74, 78, 83],
        [81, 0, 76, 73],
        [74, 79, 83, 86],
        [88, 85, 81, 0],
        [86, 0, 0, 0],
        [79, 83, 86, 90],
        [86, 0, 0, 0],
    ]
):
    for j, k in enumerate(keys):
        if k:
            note(
                i + 0.25 * j + 0.017 * (j % 2),
                k,
                0.105 if j == 0 else 0.075,
                0.29 if j == 0 else 0.15,
                -0.3 + 0.2 * j,
                True,
            )

for t in [0.12, 0.27, 0.47, 0.69, 6.56, 6.73, 6.91, 7.08]:
    air(t, 0.15, 0.032, 6, 0.1)
    slide(t, 205, 76, 0.095, 0.09, 0.25)
for t in [1.44, 1.99, 2.56, 3.1, 3.66, 4.23, 5.06, 7.55, 8.05, 8.65]:
    slide(t - 0.04, 362, 102, 0.096, 0.118, 0.31)
    slide(t + 0.013, 363, 558, 0.085, 0.047, 0.32)
for t in np.r_[np.arange(1.13, 4.96, 0.394), np.arange(7.33, 9.61, 0.39)]:
    for j in [0, 0.16]:
        air(t + j, 0.055, 0.034, 15, -0.54)
        slide(t + j, 177, 61, 0.068, 0.072, -0.48)
for i in range(17):
    air(
        5.36 + 0.046 * i,
        0.24,
        0.021 + np.sin(i / 16 * np.pi) * 0.021,
        9 + i % 6,
        0.9 - 0.106 * i,
    )
air(6.32, 0.18, 0.054, 34, -0.26)
for i in range(26):
    t = 7.2 + rng.uniform(0, 4.65)
    f = rng.uniform(440, 1130)
    slide(t, f, 1.33 * f, 0.053, 0.013, 0.69)
slide(8.66, 330, 930, 0.42, 0.052, 0.21)
air(9.69, 0.12, 0.045, 23, 0.08)
slide(9.727, 424, 88, 0.156, 0.16, 0.1)
for i, k in enumerate([74, 81, 86]):
    note(9.76 + i * 0.052, k, 0.125, 0.42, 0.12, True)
air(10.80, 0.23, 0.055, 7, 0.36)
air(10.92, 0.34, 0.073, 18, -0.23)
slide(10.95, 550, 140, 0.127, 0.088, -0.27)
for i, k in enumerate([62, 69, 74, 78, 81, 86]):
    note(11.93 + 0.057 * i, k, 0.11, 0.48, -0.4 + 0.15 * i, True)
for ms, level in [(70, 0.105), (139, 0.08), (225, 0.049), (304, 0.047)]:
    shift = int(rate * ms / 1000)
    mix[shift:] += mix[:-shift, ::-1] * level
mix[-24000:] *= np.linspace(1, 0, 24000)[:, None]
mix = np.tanh(mix * 1.43)
mix *= 0.85 / np.max(abs(mix))
with wave.open(sys.argv[1], "wb") as out:
    out.setparams((2, 2, rate, len(mix), "NONE", ""))
    out.writeframes((mix * 32767).astype("<i2").tobytes())
