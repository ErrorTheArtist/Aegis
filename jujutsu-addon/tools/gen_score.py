#!/usr/bin/env python3
import argparse
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from film_plan import AT, BAR
from sculpt import NS, RP

SR = 44100
LONG = 38.2
BEAT = BAR / 4
OUT = RP / "sounds" / NS / "unlimited_void.ogg"
N = int(LONG * SR)
rng = np.random.default_rng(613)
dry, wet = np.zeros((2, N)), np.zeros((2, N))
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
clock = lambda d: np.arange(int(d * SR)) / SR
hiss = lambda d: rng.standard_normal(int(d * SR))
top = lambda x: x / (np.abs(x).max() + 1e-9)


def carve(x, fn):
    n = 1 << int(np.ceil(np.log2(x.shape[-1] + 1)))
    return np.fft.irfft(np.fft.rfft(x, n) * fn(np.fft.rfftfreq(n, 1 / SR)), n)[..., :x.shape[-1]]


def band(lo=0, hi=0, soft=2):
    def fn(f):
        g = np.ones_like(f)
        if lo:
            g = g / np.sqrt(1 + (lo / np.maximum(f, 1)) ** (2 * soft))
        if hi:
            g = g / np.sqrt(1 + (f / hi) ** (2 * soft))
        return g
    return fn


def edges(n, a, r):
    t = np.arange(n) / SR
    return np.clip(t / max(a, 1e-4), 0, 1) ** 1.4 * np.clip((n / SR - t) / max(r, 1e-4), 0, 1) ** 1.6


def put(x, at, gain=1.0, pan=0.0, space=0.25, wide=0.0):
    i = int(round(at * SR))
    if i < 0:
        x, i = x[..., -i:], 0
    x = np.atleast_2d(x)[..., : N - i]
    n = x.shape[-1]
    left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    a, b = x[0], x[-1]
    if wide:
        k = int(wide * SR)
        b = np.concatenate([np.zeros(k), b])[:n]
    both = np.stack([a * left, b * right]) * gain * 1.2
    dry[:, i:i + n] += both * (1 - space * 0.5)
    wet[:, i:i + n] += both * space


def saws(m, d, voices=7, spread=0.11, vib=0.0, seed=0):
    r = np.random.default_rng(1000 + seed + int(m * 10))
    t = clock(d)
    out = np.zeros((2, len(t)))
    sway = vib * np.sin(2 * np.pi * 5.1 * t) * np.clip(t / 0.8, 0, 1)
    for v in range(voices):
        cents = (v / (voices - 1) * 2 - 1) * spread
        f = hz(m + cents)
        ph = (np.cumsum(f * 2 ** (sway / 12)) / SR + r.random()) % 1.0
        pan = r.uniform(0.15, 0.85)
        s = 2 * ph - 1
        out[0] += s * (1 - pan)
        out[1] += s * pan
    return out / voices


def strings(m, d, a=0.5, r=0.7, bright=2600, vib=0.10):
    x = saws(m, d, 7, 0.12, vib)
    x = carve(x, lambda f: band(hz(m) * 0.7, bright, 1.4)(f) * (1 + 0.7 * np.exp(-((f - 1100) / 500) ** 2)))
    return x * edges(x.shape[-1], a, r) * 3.0


VOWEL = ((620, 90, 1.0), (1080, 130, 0.62), (2650, 220, 0.24), (3300, 300, 0.12))


def choir(m, d, a=0.6, r=0.9, air=0.06):
    x = saws(m, d, 9, 0.20, 0.16, 5)
    f0 = hz(m)
    x = carve(x, lambda f: sum(k * np.exp(-((f - c) / (w * 1.7)) ** 2) for c, w, k in VOWEL) + 0.30 * np.exp(-((f - f0) / (f0 * 0.25)) ** 2))
    x = x + np.stack([carve(hiss(d), band(2200, 7000))[: x.shape[-1]] for _ in range(2)]) * air * 0.05
    return x * edges(x.shape[-1], a, r) * 7.0


def brass(m, d, a=0.05, r=0.5):
    t = clock(d)
    x = saws(m, d, 5, 0.07, 0.04, 9)
    dark, light = carve(x, band(60, 420, 2)), carve(x, band(60, 2400, 1.6))
    k = np.clip(t / 0.10, 0, 1) * np.exp(-t / 1.1) * 0.9
    return np.tanh((dark * (1 - k) + light * k) * 5) * edges(len(t), a, r) * 0.75


@lru_cache(None)
def bell(m, d=3.2, bright=1.0):
    t = clock(d)
    f = hz(m)
    x = sum(a * np.sin(2 * np.pi * f * k * t + bright * 0.8 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t / 0.10)) * np.exp(-t / s)
            for k, a, s in ((1, 1, 1.3), (2.0, 0.45, 0.8), (2.997, 0.30, 0.5), (5.41, 0.16 * bright, 0.25), (8.2, 0.08 * bright, 0.12)) if f * k < 17000)
    return x * np.clip(t / 0.003, 0, 1) * edges(len(t), 0.001, 0.3) * 0.5


@lru_cache(None)
def glass(m, d=0.9):
    t = clock(d)
    f = hz(m)
    x = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.12) + 0.25 * np.sin(2 * np.pi * f * 4.02 * t) * np.exp(-t / 0.05)) * np.exp(-t / 0.24)
    return x * np.clip(t / 0.002, 0, 1) * 0.6


def falling(f0, f1, k, d):
    t = clock(d)
    return 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / k)) / SR, t


@lru_cache(None)
def taiko(size=1.0):
    d = 1.9
    ph, t = falling(150 / size, 56 / size, 0.045, d)
    x = np.sin(ph) * np.exp(-t / (0.42 * size)) + 0.45 * np.sin(ph * 1.62) * np.exp(-t / 0.13) + 0.24 * np.sin(ph * 2.31) * np.exp(-t / 0.08)
    x = x + top(carve(hiss(d), band(180, 1500))) * np.exp(-t / 0.035) * 0.9 + top(carve(hiss(d), band(1800, 6500))) * np.exp(-t / 0.010) * 0.6
    return top(np.tanh(x * 1.8))


def clap(d=0.9):
    t = clock(d)
    x = top(carve(hiss(d), band(700, 5200))) * (np.exp(-t / 0.05) + 0.4 * np.exp(-np.abs(t - 0.018) / 0.006)) + np.sin(2 * np.pi * 1180 * t) * np.exp(-t / 0.018) * 0.7
    return top(x)


@lru_cache(None)
def heart(f=52):
    ph, t = falling(f * 1.9, f, 0.03, 0.5)
    return np.tanh(np.sin(ph) * np.exp(-t / 0.10) * 1.6 + top(carve(hiss(0.5), band(40, 260))) * np.exp(-t / 0.03) * 0.3)


def sub(f0, f1, k, d, decay):
    ph, t = falling(f0, f1, k, d)
    return np.tanh((np.sin(ph) + 0.22 * np.sin(2 * ph)) * 1.7) * np.exp(-t / decay) * edges(len(t), 0.004, 0.3)


def crash(d=4.5, decay=1.5):
    t = clock(d)
    x = np.stack([top(carve(hiss(d), band(2600, 12500, 1.2))) for _ in range(2)])
    ring = sum(np.sin(2 * np.pi * f * t + p) * a for f, a, p in ((3137, 0.3, 0), (4391, 0.26, 1), (5903, 0.2, 2), (7411, 0.16, 3)))
    return (x * 0.85 + ring * 0.2) * np.exp(-t / decay) * np.clip(t / 0.002, 0, 1)


def gong(d=7.0, f=73.4):
    t = clock(d)
    r = np.random.default_rng(8)
    x = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0015 * np.sin(2 * np.pi * 0.7 * t + k)) + r.uniform(0, 6)) * a * np.exp(-t / s) * np.clip(t / w, 0, 1)
            for k, a, s, w in ((1, 1, 3.0, 0.01), (1.483, 0.7, 2.4, 0.02), (1.932, 0.55, 2.0, 0.04), (2.546, 0.5, 1.7, 0.08), (3.31, 0.4, 1.3, 0.13), (4.27, 0.32, 1.0, 0.18), (5.62, 0.24, 0.8, 0.22), (7.4, 0.16, 0.6, 0.26)))
    return top(x) * edges(len(t), 0.002, 1.5)


def swell(d, lo, hi, power=3.0):
    t = clock(d)
    u = t / d
    x = np.stack([hiss(d), hiss(d)])
    out = np.zeros_like(x)
    steps = 9
    for i in range(steps):
        c = lo * (hi / lo) ** (i / (steps - 1))
        w = np.exp(-((u * (steps - 1) - i) / 0.9) ** 2)
        out += carve(x, band(c * 0.6, c * 1.7)) * w * (c / lo) ** 0.12
    return top(out) * u ** power * np.clip((d - t) / 0.012, 0, 1)


def whoosh(d, lo, hi, mid=0.5):
    t = clock(d)
    u = t / d
    x = np.stack([hiss(d), hiss(d)])
    env = np.where(u < mid, (u / mid) ** 2, ((1 - u) / (1 - mid)) ** 1.6)
    side = np.stack([np.cos(u * np.pi / 2), np.sin(u * np.pi / 2)])
    return top(carve(x, band(lo, hi)) * env) * side * 1.3


def climb(d, base, octaves=1.0, width=1.3):
    t = clock(d)
    u = (t / d) ** 1.3
    out = np.zeros((2, len(t)))
    for v in range(7):
        pos = v - 3 + u * octaves
        f = hz(base) * 2.0 ** pos
        a = np.exp(-(pos / width) ** 2)
        ph = 2 * np.pi * np.cumsum(f) / SR
        out[0] += np.sin(ph + v) * a
        out[1] += np.sin(ph * 1.003 + v * 2) * a
    return top(out) * (0.25 + 0.75 * (t / d) ** 2)


def pluck(m, d=0.42, open_=1.0):
    t = clock(d)
    f = hz(m)
    ph = (f * t) % 1.0
    x = 2 * ph - 1 + np.where((f * 1.005 * t) % 1.0 < 0.5, 0.6, -0.6)
    soft, hard = carve(x, band(0, f * 2.2)), carve(x, band(0, f * 2 + 5200 * open_))
    k = np.exp(-t / 0.055)
    return (soft * (1 - k) + hard * k) * np.exp(-t / 0.16) * np.clip(t / 0.002, 0, 1) * 0.42


def drone(d, m=26):
    t = clock(d)
    f = hz(m)
    x = np.stack([np.sin(2 * np.pi * f * t + s) + 0.55 * np.sin(2 * np.pi * f * 2 * t * (1 + s * 0.0012)) + 0.25 * np.sin(2 * np.pi * f * 3 * t * (1 - s * 0.001) + np.sin(2 * np.pi * 0.13 * t)) for s in (0.0, 1.0)])
    air = np.stack([carve(hiss(d), band(90, 340)) for _ in range(2)])
    return x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.21 * t)) * 0.5 + top(air) * 0.12


D2, A2, D3 = 38, 45, 50
CHORDS = {"dm": (50, 57, 62, 64, 65), "bb": (46, 58, 62, 65, 69), "gm": (43, 55, 62, 65, 69), "a4": (45, 57, 62, 64, 69), "a": (45, 57, 61, 64, 69), "open": (50, 57, 62, 64, 69)}
THEME = [("drop", 0, 81, 2.0), ("drop", 2, 77, 1.0), ("drop", 3, 76, 1.0), ("drop", 4, 74, 1.5), ("drop", 5.5, 76, 0.5), ("drop", 6, 77, 1.0), ("drop", 7, 84, 1.0),
         ("flood", 0, 82, 2.0), ("flood", 2, 81, 1.0), ("flood", 3, 79, 1.0), ("flood", 4, 81, 1.0), ("flood", 5, 86, 1.0), ("flood", 6, 85, 1.7)]


def opening():
    d = AT["dark"] + 0.4
    put(drone(d) * edges(int(d * SR), 2.6, 0.5), 0.0, 0.50, 0, 0.25)
    for i, t in enumerate((0.6, 1.8, 3.0, 4.2, 5.4)):
        put(heart(), t, 0.40 + i * 0.07, 0, 0.12)
        put(heart(47), t + 0.24, 0.28 + i * 0.05, 0, 0.12)
    put(whoosh(0.95, 350, 2600), AT["veil"] - 0.15, 0.07, 0.2, 0.4)
    put(whoosh(0.72, 500, 6500, 0.80), AT["ignite"] - 0.62, 0.17, 0.3, 0.45)
    put(swell(0.70, 1500, 9000), AT["ignite"] - 0.70, 0.09, 0, 0.4)
    for m, lag, pan in ((86, 0, 0), (93, 0.05, -0.5), (100, 0.10, 0.5), (105, 0.17, -0.2), (98, 0.30, 0.4)):
        put(bell(m, 3.4), AT["ignite"] + lag, 0.15, pan, 0.8, 0.012)
    put(sub(90, 36, 0.10, 1.8, 0.6), AT["ignite"], 0.34, 0, 0.1)
    for m, k in ((74, 0.10), (76, 0.09), (81, 0.08)):
        put(choir(m, 3.0, 0.5, 1.2), AT["ignite"], k, 0, 0.6)
    put(taiko(1.25), 4.8, 0.44, 0, 0.35)
    for i, m in enumerate((62, 65, 68, 71)):
        put(strings(m, 1.85, 1.3, 0.05, 3800, 0.05), 5.0, 0.055 + i * 0.006, (i - 1.5) * 0.4, 0.4)
    put(clap(), AT["sign"], 0.62, 0, 0.6)
    put(taiko(1.0), AT["sign"], 0.66, 0, 0.4)
    put(gong(5.0, 98), AT["sign"], 0.26, 0, 0.5)
    for i in range(4):
        put(whoosh(0.16, 1400, 7600, 0.35), AT["sign"] + 0.10 + i * 0.16, 0.13, (-0.5, 0.4, -0.2, 0.6)[i], 0.4)
    put(swell(0.95, 260, 7000, 2.4), AT["dark"] - 0.95, 0.34, 0, 0.15)
    for i in range(6):
        put(taiko(0.8), AT["dark"] - 0.90 + i * 0.15, 0.10 + i * 0.05, (-1) ** i * 0.3, 0.2)
    put(sub(110, 27, 0.16, 2.6, 0.9), AT["dark"], 0.80, 0, 0.15)
    put(gong(4.0, 55), AT["dark"], 0.24, 0, 0.6)


def iris():
    a = AT["eye"]
    put(whoosh(1.3, 120, 900, 0.35), a + 0.05, 0.22, 0, 0.6)
    for m, k in ((50, 0.17), (57, 0.15), (62, 0.14), (64, 0.12), (69, 0.11)):
        put(choir(m, 2.7, 0.9, 0.35), a, k, 0, 0.65)
    for i, m in enumerate((86, 93, 88, 98, 91, 100)):
        put(bell(m, 2.2, 0.6), a + 0.45 + i * 0.30, 0.075, (-1) ** i * 0.6, 0.85, 0.01)
    put(heart(44), a + 0.6, 0.5, 0, 0.2)
    put(heart(40), a + 0.84, 0.36, 0, 0.2)
    put(climb(1.05, 57, 1.4), AT["dive"] - 0.02, 0.20, 0, 0.35)
    put(swell(1.05, 180, 8000, 2.2), AT["rush"] - 1.05, 0.34, 0, 0.2)
    put(sub(150, 34, 0.12, 1.4, 0.5), AT["rush"], 0.66, 0, 0.1)


def rush():
    a, b = AT["rush"], AT["still"]
    n = int(round((b - a) / (BEAT / 4)))
    line = (38, 38, 50, 38, 41, 38, 53, 38, 43, 38, 50, 38, 45, 38, 57, 50)
    for i in range(n):
        u = i / n
        put(pluck(line[i % 16] + (12 if i >= 24 and i % 2 else 0), 0.30, 0.15 + u * 1.2), a + i * BEAT / 4, 0.26 + 0.20 * u, (-1) ** i * 0.25, 0.14)
        if i % 2 == 0 or u > 0.55:
            put(glass((74, 77, 81, 84, 86, 81, 89, 93)[i % 8] + (12 if u > 0.66 else 0), 0.5), a + i * BEAT / 4, 0.03 + 0.08 * u, (-1) ** (i // 2) * 0.7, 0.6)
    for i in range(8):
        put(taiko(1.15), a + i * BEAT, 0.42 + 0.03 * i, 0, 0.22)
    roll, t = 0.30, a + 4 * BEAT
    while t < b - 0.03:
        u = (t - a) / (b - a)
        put(taiko(0.62), t, 0.06 + 0.34 * u ** 3, rng.uniform(-0.5, 0.5), 0.25)
        t += max(0.075, roll)
        roll *= 0.90
    for j, notes in enumerate(((50, 57, 62, 65), (53, 60, 65, 69), (55, 62, 67, 70), (57, 64, 69, 73))):
        d = (BEAT * 2 if j < 3 else b - a - BEAT * 6)
        for m in notes:
            put(strings(m, d + 0.12, 0.12, 0.10, 1800 + j * 900), a + j * BEAT * 2, 0.10 + 0.025 * j, 0, 0.35)
            put(choir(m + 12, d + 0.12, 0.16, 0.10), a + j * BEAT * 2, 0.035 + 0.022 * j, 0, 0.45)
    put(climb(b - a, 50, 3.0), a, 0.20, 0, 0.25)
    put(swell(b - a, 160, 11000, 3.2), a, 0.52, 0, 0.12)


def drop():
    a = AT["drop"]
    put(sub(190, 29, 0.20, 4.6, 1.9), a, 0.95, 0, 0.08)
    put(taiko(1.5), a, 0.95, 0, 0.4)
    put(crash(), a, 0.52, 0, 0.5)
    put(gong(6.5, 73.4), a, 0.30, 0, 0.55)
    for bar, name in enumerate(("dm", "bb", "gm", "a4")):
        s = a + bar * BAR
        rows = [(name, 0.0, BAR)] if name != "a4" else [("a4", 0.0, BAR / 2), ("a", BAR / 2, AT["pale"] - s - BAR / 2 + 0.15)]
        for chord, off, d in rows:
            notes = CHORDS[chord]
            for i, m in enumerate(notes):
                put(strings(m, d + 0.25, 0.06 if bar == 0 else 0.16, 0.25, 3000 + bar * 500), s + off, 0.145, (i - 2) * 0.25, 0.4)
                put(choir(m + 12 if m < 60 else m, d + 0.25, 0.10 if bar == 0 else 0.2, 0.25), s + off, 0.120, 0, 0.55)
            put(brass(notes[0], d, 0.02, 0.3), s + off, 0.30, 0, 0.3)
            put(brass(notes[1], d, 0.02, 0.3), s + off, 0.17, -0.2, 0.3)
            low = notes[0] - 12
            put(sub(hz(low) * 1.02, hz(low), 0.05, d, 3.0), s + off, 0.0 if bar == 0 else 0.36, 0, 0.05)
    for name, beat, m, d in THEME:
        t = AT[name] + beat * BEAT
        put(strings(m, d * BEAT + 0.16, 0.05, 0.16, 5200, 0.22), t, 0.20, -0.1, 0.45)
        put(strings(m - 12, d * BEAT + 0.16, 0.05, 0.16, 3800, 0.18), t, 0.15, 0.15, 0.4)
        put(bell(m + 12, 1.8, 0.7), t, 0.090, 0.35, 0.7, 0.009)
    for bar in range(4):
        s = a + bar * BAR
        busy = bar >= 2
        for beat, k, size in ((0, 0.72 if bar else 0.0, 1.2), (1.5, 0.40, 1.0), (2.75, 0.38, 1.0)) + (((0.75, 0.30, 0.9), (3.5, 0.42, 0.9)) if busy else ()):
            put(taiko(size), s + beat * BEAT, k, 0, 0.25)
        put(taiko(0.8), s + 2 * BEAT, 0.62, 0, 0.4)
        put(clap(), s + 2 * BEAT, 0.34, 0.05, 0.5)
        put(crash(2.0, 0.5), s, 0.16 if bar else 0.0, 0.3, 0.4)
        if busy:
            for i in range(16):
                put(glass((74, 81, 86, 89, 91, 89, 86, 81)[i % 8] + (0 if bar == 2 else (0, 0, 2, 0)[i % 4]), 0.6), s + i * BEAT / 4, 0.085, (-1) ** i * 0.75, 0.55)
                put(pluck(CHORDS["gm" if bar == 2 else "a"][i % 5] + 12, 0.3, 0.8), s + i * BEAT / 4, 0.10, (-1) ** (i // 2) * 0.5, 0.35)
                if bar == 3 and i >= 8:
                    put(taiko(0.62), s + i * BEAT / 4, 0.14 + 0.03 * (i - 8), (-1) ** i * 0.4, 0.25)
    put(whoosh(1.2, 200, 4200, 0.75), AT["hole"], 0.22, 0, 0.4)
    put(crash(3.0, 0.9), AT["flood"], 0.22, 0, 0.5)
    put(swell(1.5, 500, 12000, 2.6), AT["pale"] - 1.30, 0.44, 0, 0.35)


def hush():
    a = AT["reign"]
    put(gong(8.0, 73.4), AT["pale"] + 0.2, 0.26, 0, 0.8)
    put(sub(60, 36.7, 0.3, 5.0, 2.4), a - 0.3, 0.46, 0, 0.2)
    long = LONG - a - 1.2
    put(drone(long) * edges(int(long * SR), 1.0, 3.2), a - 0.2, 0.34, 0, 0.4)
    for m, k in ((50, 0.10), (57, 0.10), (62, 0.085), (64, 0.075), (69, 0.07)):
        put(choir(m, long, 1.6, 4.2), a - 0.2, k, 0, 0.8)
        put(strings(m, long, 2.0, 4.0, 1500, 0.06), a, k * 0.7, 0, 0.7)
    for t, m, k in ((0.0, 86, 0.20), (1.2, 88, 0.18), (2.4, 93, 0.20), (3.6, 81, 0.16), (4.2, 88, 0.14), (4.8, 86, 0.17), (7.2, 89, 0.11), (8.4, 88, 0.12), (9.6, 81, 0.13), (12.0, 86, 0.12)):
        put(bell(m, 3.2, 0.5), a + t, k, (-0.4 if int(t * 5) % 2 else 0.35), 0.9, 0.013)
        put(bell(m - 12, 3.2, 0.3), a + t, k * 0.7, 0, 0.8)
    for t in np.arange(1.2, 12.0, 1.2):
        put(heart(42), a + t, 0.26, 0, 0.2)
        put(heart(38), a + t + 0.24, 0.18, 0, 0.2)
    put(taiko(1.5), AT["lower"], 0.40, 0, 0.6)
    put(whoosh(1.1, 160, 2400, 0.7), AT["home"], 0.16, 0, 0.5)
    put(sub(80, 34, 0.12, 1.8, 0.7), AT["home"] + 1.1, 0.36, 0, 0.2)


def hall(x, d=4.2):
    t = clock(d)
    r = np.random.default_rng(99)
    ir = np.stack([r.standard_normal(len(t)) for _ in range(2)])
    low, high = carve(ir, band(140, 1800)), carve(ir, band(1800, 9000))
    ir = low * np.exp(-t / 1.15) + high * np.exp(-t / 0.55) * 0.8
    ir *= np.clip((t - 0.018) / 0.03, 0, 1)
    ir /= np.sqrt((ir ** 2).sum(-1, keepdims=True))
    n = 1 << int(np.ceil(np.log2(N + len(t))))
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[:, :N]


RIDE = [(0, 0.62), (AT["ignite"] - 0.05, 0.62), (AT["ignite"], 0.74), (AT["press"], 0.86), (AT["dark"], 0.80), (AT["eye"], 0.56), (AT["dive"], 0.62), (AT["rush"], 0.60), (AT["still"], 0.92), (AT["drop"], 0.96), (AT["pale"], 0.98),
        (AT["reign"] + 0.6, 0.46), (AT["home"], 0.44), (LONG, 0.40)]


def master():
    for part in (opening, iris, rush, drop, hush):
        part()
    mix = dry + hall(wet) * 0.95
    t = np.arange(N) / SR
    hole = 1 - 0.985 * np.clip((t - AT["still"]) / 0.02, 0, 1) * np.clip((AT["drop"] - t) / 0.004, 0, 1)
    mix = carve(mix * hole, lambda f: band(26, 17500)(f) * (1 - 0.42 * np.exp(-(np.log2(np.maximum(f, 1) / 70) / 1.1) ** 2)) * (1 + 1.7 / (1 + (3200 / np.maximum(f, 1)) ** 2)))
    mix = mix * np.interp(t, *zip(*RIDE))
    loud = np.sqrt(np.maximum(carve((mix ** 2).mean(0), lambda f: np.exp(-(f / 2.5) ** 2)), 1e-9))
    mix = mix * np.minimum(1, 0.34 / loud) ** 0.40
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix *= np.clip((LONG - t) / 1.6, 0, 1)
    return mix / np.abs(mix).max() * 0.92


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav")
    a = ap.parse_args()
    pcm = (master().T * 32767).astype("<i2").tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(a.wav or f"{tmp}/score.wav")
        with wave.open(str(path), "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes(pcm)
        if not a.wav:
            OUT.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-serial_offset", "0", str(OUT)], check=True)
            print(OUT.stat().st_size)


if __name__ == "__main__":
    main()
