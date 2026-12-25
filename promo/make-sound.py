#!/usr/bin/env python3
"""Writes public/sound.wav: the music and every sound effect, made from nothing but maths.

The times follow the plan in src/Promo.tsx: 120 beats a minute, so a bar is two seconds.
The bright notes are modelled on a kapis shell chime. Needs numpy and scipy.
"""
import numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
BEAT, BAR = 0.5, 2.0
LENGTH = 32.0
N = int(LENGTH * SR)
rng = np.random.default_rng(7)

dry, wet = np.zeros((N, 2)), np.zeros((N, 2))       # `wet` goes to the reverb
music, music_wet = np.zeros((N, 2)), np.zeros((N, 2))  # these duck under the kick


def tone(name):
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    return 440 * 2 ** ((names[name[:-1]] + (int(name[-1]) - 4) * 12) / 12)


def t(seconds):
    return np.arange(int(seconds * SR)) / SR


def band(x, low=None, high=None, order=2):
    if low and high:
        return sosfilt(butter(order, [low, high], "band", fs=SR, output="sos"), x, axis=0)
    return sosfilt(butter(order, low or high, "high" if low else "low", fs=SR, output="sos"), x, axis=0)


def add(bus, sound, at, gain=1.0, pan=0.0, send=0.0, send_bus=None):
    i = int(round(at * SR))
    if i >= N or i < 0:
        return
    if sound.ndim == 1:
        angle = (pan + 1) * np.pi / 4
        sound = np.stack([sound * np.cos(angle), sound * np.sin(angle)], 1) * 1.2
    sound = sound[:N - i] * gain
    bus[i:i + len(sound)] += sound
    if send:
        (wet if send_bus is None else send_bus)[i:i + len(sound)] += sound * send


def fade(x, start=0.002, end=0.01):
    a, b = int(start * SR), int(end * SR)
    x = x.copy()
    x[:a] = (x[:a].T * np.linspace(0, 1, a)).T
    x[-b:] = (x[-b:].T * np.linspace(1, 0, b)).T
    return x


# --- Instruments ---------------------------------------------------------------------------

def shell(freq, length=1.4, bright=1.0):
    """A thin shell being struck: a clear note, with high partials that are not quite in tune and die fast."""
    x = t(length)
    parts = [(1, 1, 3.2), (2.004, .34, 5), (2.76, .3 * bright, 9), (5.41, .2 * bright, 17), (8.93, .1 * bright, 30)]
    y = sum(a * np.sin(2 * np.pi * freq * r * x) * np.exp(-d * x) for r, a, d in parts if freq * r < 18000)
    tick = band(rng.normal(size=len(x)), 5200) * np.exp(-x * 480) * 0.22 * bright
    return fade(y + tick, 0.0008, 0.05)


def pad(notes, length, cutoff):
    x = t(length)
    out = np.zeros((len(x), 2))
    for n in notes:
        for side, cents in ((0, -7), (0, 5), (1, 8), (1, -4)):
            f = tone(n) * 2 ** (cents / 1200)
            p = (f * x + rng.random()) % 1
            out[:, side] += (2 * p - 1) * 0.5 + 0.35 * np.sin(2 * np.pi * f * x)
    out = band(out, high=cutoff, order=2) / len(notes)
    env = np.minimum(1, x / 0.25) * np.minimum(1, (length - x) / 0.3)
    return out * np.clip(env, 0, 1)[:, None]


def bass(freq, length):
    x = t(length)
    y = np.tanh(1.5 * np.sin(2 * np.pi * freq * x) + 0.25 * np.sin(4 * np.pi * freq * x))
    return fade(y * np.exp(-x * 2.2), 0.004, 0.03)


def kick(weight=1.0):
    x = t(0.42)
    f = 47 + 95 * np.exp(-x * 34)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 8.5) * weight
    return fade(y + band(rng.normal(size=len(x)), 2500) * np.exp(-x * 420) * 0.16, 0.0006, 0.05)


def clap():
    x = t(0.26)
    env = sum(np.where(x > d, np.exp(-(x - d) * k), 0) for d, k in ((0, 190), (.011, 190), (.023, 26)))
    return fade(band(rng.normal(size=(len(x), 2)), 900, 5200) * env[:, None] * 0.5, 0.0005, 0.03)


def hat(length=0.045, tone_=8200):
    x = t(max(length * 3, 0.06))
    return fade(band(rng.normal(size=len(x)), tone_, order=4) * np.exp(-x / length * 2.4), 0.0004, 0.01)


def whoosh(length, low=300, high=5200, peak=0.6):
    """Air moving past, from one ear to the other."""
    x = np.linspace(0, 1, int(length * SR))
    noise = rng.normal(size=len(x))
    layers = [band(noise, c * 0.7, min(c * 1.5, 18000)) for c in np.geomspace(low, high, 7)]
    where = np.interp(x, [0, peak, 1], [0, 6, 2])
    y = sum(l * np.exp(-((where - i) ** 2) / 0.9) for i, l in enumerate(layers))
    y *= np.where(x < peak, (x / peak) ** 2.4, ((1 - x) / (1 - peak)) ** 1.8)
    return np.stack([y * np.cos(x * np.pi / 2 * .7 + .24), y * np.sin(x * np.pi / 2 * .7 + .24)], 1)


def snap(pitch=1.0):
    """Two solid pieces fitting together."""
    x = t(0.13)
    y = np.sin(2 * np.pi * 310 * pitch * x) * np.exp(-x * 62) + 0.55 * np.sin(2 * np.pi * 1130 * pitch * x) * np.exp(-x * 120)
    return fade(y + band(rng.normal(size=len(x)), 2600) * np.exp(-x * 260) * 0.5, 0.0005, 0.02)


def click():
    x = t(0.05)
    y = band(rng.normal(size=len(x)), 1800, 7000) * np.exp(-x * 520)
    y2 = np.roll(y, int(0.021 * SR)) * 0.5
    return fade(y + y2 + 0.3 * np.sin(2 * np.pi * 190 * x) * np.exp(-x * 160), 0.0004, 0.01)


def boom():
    x = t(1.7)
    f = 34 + 60 * np.exp(-x * 9)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 2.7)
    return fade(np.tanh(1.7 * y) * 0.8 + band(rng.normal(size=len(x)), 60, 900) * np.exp(-x * 9) * 0.35, 0.001, 0.3)


# --- Harmony: one chord for each bar -------------------------------------------------------

A, E, B, Cs = (("A1", ["A3", "C#4", "E4", "G#4", "B4"]), ("E1", ["G#3", "B3", "E4", "F#4", "D#5"]),
               ("B1", ["F#3", "B3", "C#4", "D#4", "G#4"]), ("C#2", ["G#3", "B3", "C#4", "E4", "D#5"]))
chords = [A, B, Cs, A, E, B, Cs, Cs, A, E, B, A, B, E, E, E]
runs = {"A1": ["E5", "A5", "B5", "C#6"], "E1": ["E5", "G#5", "B5", "F#5"], "B1": ["D#5", "F#5", "B5", "C#6"], "C#2": ["E5", "G#5", "B5", "D#6"]}

for bar, (root, notes) in enumerate(chords):
    at = bar * BAR
    if bar < 13:
        cutoff = 620 if bar < 2 else 1500 if bar in (9, 10) else 2300
        add(music, pad(notes, BAR + 0.28, cutoff), at, 0.26 if bar < 2 else 0.42, send=0.5, send_bus=music_wet)
    if 2 <= bar < 13:
        f = tone(root)
        # On the off beats, with a push into the next bar.
        for step in (1, 3, 5, 7, 7.5):
            if bar in (9, 10) and step in (3, 7.5):
                continue
            add(music, bass(f if step != 7.5 else f * 1.5, 0.24), at + step * BEAT / 2, 0.17)
        for step in range(8):
            if bar in (9, 10) and step % 2:
                continue
            note = runs[root][(step * 3 + bar) % 4]
            soft = 0.09 if bar in (2, 9, 10) else 0.135
            add(music, shell(tone(note), 0.9, 0.55), at + step * BEAT / 2, soft, pan=np.sin(step * 2.1) * 0.7, send=0.7, send_bus=music_wet)

# --- Drums ------------------------------------------------------------------------------------

kicks = []
for beat in range(8, 52):
    bar, step = divmod(beat, 4)
    at = beat * BEAT
    if bar in (9, 10) and step in (1, 3):
        continue  # the menu gets room to breathe
    kicks.append(at)
    add(dry, kick(), at, 0.4)
for beat in range(12, 52):
    bar, step = divmod(beat, 4)
    if step in (1, 3):
        add(dry, clap(), beat * BEAT, 0.3 if bar not in (9, 10) else 0.17, send=0.3)
for eighth in range(24, 104):
    bar = eighth // 8
    at = eighth * BEAT / 2
    add(dry, hat(0.07 if eighth % 2 else 0.03), at, 0.24 if eighth % 2 else 0.12, pan=0.25)
    if bar not in (9, 10):
        add(dry, hat(0.02, 9500), at + BEAT / 4, 0.11, pan=-0.35)

# --- Same: a clock that never changes ------------------------------------------------------

for beat in range(1, 7):
    add(dry, snap(1.5), beat * BEAT, 0.07, send=0.4)
add(dry, whoosh(0.9, 200, 2600), 2.9, 0.13, send=0.3)
x = np.linspace(0, 1, int(1.0 * SR))
rise = band(rng.normal(size=(len(x), 2)), 700, 9000) * (x ** 3)[:, None]
rise += (np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 740, len(x))) / SR) * x ** 2 * 0.5)[:, None]
rise[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))[:, None]
add(dry, rise, 2.94, 0.15, send=0.35)

# --- Yours: the frame snaps together -------------------------------------------------------

add(dry, boom(), 4.0, 0.46, send=0.12)
reveal = 54 / 60
for i in range(4):
    add(dry, snap(0.9 + i * 0.09), 4.0 + (i * 0.09 + 0.1) * reveal, 0.34, pan=(-.6, .6, .6, -.6)[i], send=0.3)
for i in range(13):
    add(dry, snap(1.5 + i * 0.075), 4.0 + (0.47 + i * 0.029) * reveal, 0.075 + i * 0.006, pan=(-1) ** i * 0.6, send=0.35)
for i, n in enumerate(("C#5", "G#5", "B5", "E6")):
    add(dry, shell(tone(n), 1.8), 4.97 + i * 0.012, 0.15, pan=(i - 1.5) * 0.4, send=0.9)

# --- Montage: something new on every beat --------------------------------------------------

for i in range(16):
    at = 6 + i * BEAT
    root = chords[int(at // BAR)][0]
    note = runs[root][i % 4]
    add(dry, whoosh(0.2, 900, 7000, 0.75), at - 0.15, 0.13, send=0.15)
    add(dry, snap(1.05 + (i % 4) * 0.08), at, 0.22, pan=(-.35, .35)[i % 2], send=0.2)
    add(dry, shell(tone(note), 1.1), at, 0.2, pan=(.4, -.4)[i % 2], send=0.8)

# --- Fits: the window stretches and settles ------------------------------------------------

for at, length in ((14.0, 1.0), (15.0, 1.0), (16.0, 1.0), (17.0, 0.7)):
    add(dry, whoosh(length, 260, 3000, 0.5), at, 0.14, send=0.25)
    # The tiles refit as it goes.
    for k in range(9):
        u = (k + 1) / 10
        bend = 0.5 + 0.5 * np.sign(u - .5) * abs(2 * u - 1) ** 0.42
        add(dry, snap(1.7 + 0.08 * k), at + bend * length, 0.05, pan=(u - .5) * 1.2, send=0.25)

# --- Menu: four clicks ----------------------------------------------------------------------

add(dry, whoosh(0.5, 300, 4200, 0.5), 17.95, 0.13, send=0.3)
for beats, pick in ((1.5, None), (3, "A5"), (5, None), (6, "B5")):
    at = 18 + beats * BEAT
    add(dry, click(), at - 0.02, 0.5)
    if pick:
        add(dry, snap(1.0), at + 0.02, 0.2, send=0.25)
        for k, r in enumerate((1, 1.5, 2)):
            add(dry, shell(tone(pick) * r, 1.6), at + 0.03 + k * 0.045, 0.13, pan=(k - 1) * 0.5, send=0.9)
    else:
        add(dry, shell(tone("E5"), 0.5, 0.4), at, 0.06, send=0.5)

# --- Wall ---------------------------------------------------------------------------------------

add(dry, boom(), 22.0, 0.34, send=0.1)
add(dry, whoosh(1.5, 220, 5200, 0.3), 21.85, 0.2, send=0.35)
add(dry, whoosh(0.35, 500, 5000), 24.3, 0.1, send=0.3)
add(dry, rise, 24.94, 0.1, send=0.35)

# --- Close: nine panes, then the light ------------------------------------------------------

add(dry, boom(), 26.0, 0.42, send=0.15)
add(dry, whoosh(0.7, 200, 3000, 0.25), 25.95, 0.14, send=0.3)
scale = ["E4", "G#4", "B4", "D#5", "E5", "F#5", "G#5", "B5", "D#6"]
for i, n in enumerate(scale):
    at = 26 + (14 + i * 7.5 + 5) / 60
    add(dry, snap(1.1 + i * 0.05), at, 0.13, pan=(i % 3 - 1) * 0.5, send=0.3)
    add(dry, shell(tone(n), 1.6, 0.8), at, 0.12, pan=(i % 3 - 1) * 0.6, send=0.9)
light = 26 + 90 / 60
add(dry, pad(["E2", "E3", "B3", "E4", "G#4", "F#4", "D#5"], 4.5, 2600), light - 0.05, 0.36, send=0.7)
add(dry, bass(tone("E1"), 2.6), light, 0.22)
for i, n in enumerate(("E5", "B5", "E6", "G#6", "B6")):
    add(dry, shell(tone(n), 3.2), light + i * 0.055, 0.17 - i * 0.015, pan=(i - 2) * 0.35, send=1.0)
add(dry, whoosh(0.6, 300, 3600, 0.45), 28.0, 0.09, send=0.4)
for at, n in ((28.68, "G#5"), (29.17, "B5"), (29.22, "E6")):
    add(dry, shell(tone(n), 2.4, 0.6), at, 0.07, send=1.0)

# --- Mix -----------------------------------------------------------------------------------------

duck = np.ones(N)
for at in kicks:
    i = int(at * SR)
    x = t(0.32)
    dip = 1 - 0.62 * np.exp(-x * 9) * np.minimum(1, x / 0.004)
    duck[i:i + len(x)] = np.minimum(duck[i:i + len(x)], dip[:max(0, N - i)])
length = int(2.6 * SR)
room = rng.normal(size=(length, 2)) * np.exp(-np.arange(length) / SR * 2.9)[:, None]
room = band(band(room, 260), high=7800)
room[:int(0.012 * SR)] = 0
room /= np.sqrt((room ** 2).sum(0))


def reverb(x):
    return np.stack([fftconvolve(x[:, c], room[:, c])[:N] for c in (0, 1)], 1)


mix = dry + music * duck[:, None] + reverb(wet) * 0.42 + reverb(music_wet) * duck[:, None] * 0.34
mix = band(mix, 28)
mix = np.tanh(mix * 1.55) / 1.2
end = int(0.9 * SR)
mix[-end:] *= (np.cos(np.linspace(0, np.pi, end)) * .5 + .5)[:, None]
mix *= 0.7 / np.abs(mix).max()  # about -14 LUFS, the usual level online
out = Path(__file__).resolve().parent / "public/sound.wav"
out.parent.mkdir(exist_ok=True)
wavfile.write(out, SR, np.int16(mix * 32767))
print("sound.wav", round(len(mix) / SR, 2), "seconds, peak", round(np.abs(mix).max(), 2))
