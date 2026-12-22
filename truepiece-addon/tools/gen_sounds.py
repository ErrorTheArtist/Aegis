#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from gen_awakening import BEATS, DROP, ECHO, LENGTH, SPLIT, data
from tp_kit import RP

SR = 44100
OUT = RP / "sounds" / "truepiece" / "awakening.ogg"
DEFS = RP / "sounds" / "sound_definitions.json"
SOUND_ID = "truepiece.awakening"
B = SPLIT

THEME = [(74, 2), (76, 1), (78, 1), (81, 3), (78, 1), (76, 2), (74, 1), (71, 1), (69, 4),
         (69, 1), (71, 1), (74, 2), (76, 1), (78, 1), (81, 2), (83, 2), (81, 1), (78, 1), (76, 2), (74, 4)]
MYST = [(69, 3), (72, 1), (74, 4), (77, 2), (74, 2), (72, 4), (69, 8)]
RUN = [74, 76, 78, 81, 83, 81, 78, 76, 78, 81, 83, 86, 83, 81, 78, 81, 74, 76, 78, 81]
CLIMB = [74, 76, 78, 81, 83, 86, 88, 90, 93, 95, 98]
BOUNCE = [74, 69, 78, 69, 76, 69, 74, 71]
MINOR = [86, 89, 91, 93, 96]

rng = np.random.default_rng(2026)
cache = {}


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return rng.standard_normal(int(d * SR))


def peak(x):
    return x / (np.abs(x).max() + 1e-9)


def spectral(x, fn):
    n = 1 << int(np.ceil(np.log2(len(x) + 1)))
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, n) * fn(f), n)[:len(x)]


def band(lo, hi, soft=1.5):
    def fn(f):
        g = np.ones_like(f)
        if lo:
            g = g / (1 + (lo / np.maximum(f, 1.0)) ** (2 * soft))
        if hi:
            g = g / (1 + (f / hi) ** (2 * soft))
        return g
    return fn


def glide(f0, f1, k, d):
    t = tt(d)
    return np.cumsum(2 * np.pi * (f1 + (f0 - f1) * np.exp(-t / k)) / SR), t


def drum(f0, f1, k, decay, d, partial, pdecay, click, lo, hi, skin=0.0):
    ph, t = glide(f0, f1, k, d)
    s = np.sin(ph) * np.exp(-t / decay) + 0.35 * np.sin(ph * partial) * np.exp(-t / (decay * pdecay))
    for r, a in ((2.14, 0.45), (2.65, 0.3), (3.5, 0.18)):
        s = s + skin * a * np.sin(ph * r) * np.exp(-t / (decay * 0.35))
    s = s + skin * 0.6 * peak(spectral(noise(d), band(150, 1200))) * np.exp(-t / 0.04)
    s = s + peak(spectral(noise(d), band(lo, hi))) * np.exp(-t / 0.012) * click
    return peak(np.tanh(1.4 * s))


def rim():
    t = tt(0.12)
    s = np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.018) + 0.6 * np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.01)
    s = s + peak(spectral(noise(0.12), band(2000, 6000))) * np.exp(-t / 0.008) * 0.7
    return peak(s)


def boom():
    ph, t = glide(120, 32, 0.08, 2.5)
    s = np.sin(ph) * np.exp(-t / 0.9) + peak(spectral(noise(2.5), band(20, 300))) * np.exp(-t / 0.35) * 0.5
    return np.tanh(1.5 * s) / np.tanh(1.5)


def crash(d=3.0, decay=1.1):
    t = tt(d)
    metal = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28))
                for f, a in ((3150, 0.3), (4420, 0.25), (5310, 0.2), (6870, 0.15), (8120, 0.1)))
    s = (peak(spectral(noise(d), band(2500, 14000, 1.0))) * 0.9 + metal * 0.3) * np.exp(-t / decay)
    return peak(s * (1 - np.exp(-t / 0.002)))


def crack():
    d = 2.2
    t = tt(d)
    spikes = np.zeros(len(t))
    spikes[rng.integers(0, int(0.25 * SR), 40)] = rng.uniform(-1, 1, 40)
    s = (peak(spectral(noise(d), band(1500, 9000))) * np.exp(-t / 0.035)
         + peak(spectral(spikes, band(800, 6000))) * 0.6 * np.exp(-t / 0.2)
         + peak(spectral(noise(d), band(25, 180))) * 0.9 * np.exp(-t / 0.7) * (1 - np.exp(-t / 0.05)))
    return peak(s)


def bell(m, d=2.5, bright=1.0):
    key = ("bell", m, d, bright)
    if key not in cache:
        t = tt(d)
        f = midi(m)
        s = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dec)
                for r, a, dec in ((1.0, 1.0, 1.2), (2.76, 0.5 * bright, 0.6), (5.4, 0.25 * bright, 0.3),
                                  (8.93, 0.12 * bright, 0.15)) if f * r < 16000)
        cache[key] = peak(s * (1 - np.exp(-t / 0.002)))
    return cache[key]


def ping(m, d=0.5):
    t = tt(d)
    f = midi(m)
    s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 0.18)
    return s * np.clip(t / 0.003, 0, 1)


def flute(m, d, vib=0.006, breath=0.12):
    f = midi(m)
    t = tt(d + 0.12)
    depth = vib * np.clip((t - 0.15) / 0.3, 0, 1)
    fr = f * (1 - 0.018 * np.exp(-t / 0.04)) * (1 + depth * np.sin(2 * np.pi * 5.3 * t))
    ph = np.cumsum(2 * np.pi * fr / SR)
    env = np.clip(t / 0.04, 0, 1) * np.clip((d + 0.12 - t) / 0.12, 0, 1)
    air = peak(spectral(noise(d + 0.12), band(f * 1.5, f * 4))) * (0.8 * np.exp(-t / 0.06) + 0.2)
    return (np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph)) * env + air * breath * env


def marimba(m, d=0.5):
    t = tt(d)
    f = midi(m)
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.28) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
         + 0.1 * np.sin(2 * np.pi * 9.9 * f * t) * np.exp(-t / 0.015))
    return s * np.clip(t / 0.002, 0, 1)


def bass(m, d=0.6):
    t = tt(d)
    f = midi(m)
    s = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) + 0.3 * np.sin(6 * np.pi * f * t)
         + 0.15 * np.sin(8 * np.pi * f * t)) * np.clip(t / 0.005, 0, 1) * np.exp(-t / 0.35)
    return np.tanh(1.3 * s)


def vowel(f):
    return sum(a * np.exp(-((f - c) / w) ** 2) for c, w, a in ((700, 160, 1.0), (1220, 200, 0.6), (2600, 300, 0.25)))


def pad(ms, d, attack=1.5, release=1.5, bright=6, choir=False):
    t = tt(d)
    s = np.zeros(len(t))
    for m in ms:
        f = midi(m)
        for k in range(1, 13):
            if k * f > 6000:
                break
            a = (1 / k ** 1.3) * (0.3 if k > bright else 1.0) * (0.15 + vowel(k * f) if choir else 1.0)
            for det in (-0.004, 0.004):
                s += a * np.sin(2 * np.pi * f * k * (1 + det) * t + rng.uniform(0, 6.28))
    env = np.clip(t / attack, 0, 1) * np.clip((d - t) / release, 0, 1) * (1 + 0.08 * np.sin(2 * np.pi * 0.23 * t))
    return peak(s) * env


def brass(ms, d=1.2, attack=0.015):
    t = tt(d)
    shut = 1 - 0.75 * np.clip(t / 0.06, 0, 1) * (0.7 + 0.3 * np.exp(-t / 0.3))
    s = np.zeros(len(t))
    for m in ms:
        f = midi(m)
        for k in range(1, 16):
            if k * f > 7000:
                break
            s += np.sin(2 * np.pi * f * k * t + 0.3 * k) / k * np.exp(-k * shut * 0.9)
    s *= np.clip(t / attack, 0, 1) * np.exp(-np.maximum(t - max(0.3, attack), 0) / 0.5)
    return np.tanh(1.6 * peak(s)) / np.tanh(1.6)


def boing(f=180, d=0.8):
    t = tt(d)
    fr = f * (1 + 0.45 * np.exp(-t / 0.18) * np.sin(2 * np.pi * 11 * t)) * (1 + 0.3 * np.exp(-t / 0.05))
    return peak(np.tanh(2.2 * np.sin(np.cumsum(2 * np.pi * fr / SR))) * np.exp(-t / 0.35) * np.clip(t / 0.004, 0, 1))


def stretch(d=0.75):
    t = tt(d)
    fr = 110 * 2 ** (2.3 * np.clip(t / 0.5, 0, 1)) * (1 + 0.04 * np.sin(2 * np.pi * 23 * t))
    env = np.clip(t / 0.05, 0, 1) * np.clip((d - t) / 0.15, 0, 1)
    return peak(np.tanh(1.8 * np.sin(np.cumsum(2 * np.pi * fr / SR))) * env)


def bonk():
    t = tt(0.25)
    return peak(np.sin(2 * np.pi * 620 * t) * np.exp(-t / 0.04) + 0.6 * np.sin(2 * np.pi * 1730 * t) * np.exp(-t / 0.015))


def clap():
    d = 0.25
    t = tt(d)
    env = sum(np.where(t >= o, np.exp(-(t - o) / 0.006), 0) for o in (0.0, 0.011, 0.022))
    env = env + np.where(t >= 0.03, 0.6 * np.exp(-(t - 0.03) / 0.06), 0)
    return peak(spectral(noise(d), band(900, 3500))) * env / env.max()


def riser(d):
    t = tt(d)
    u = t / d
    s = (peak(spectral(noise(d), band(150, 900))) * (1 - u) + peak(spectral(noise(d), band(2000, 10000))) * u) * u ** 2
    ph = np.cumsum(2 * np.pi * 110 * 2 ** (3 * u) / SR)
    return peak(s + 0.35 * np.sin(ph) * u ** 1.5 + 0.2 * np.sin(2.01 * ph) * u ** 2)


def whoosh(d=1.2):
    t = tt(d)
    return peak(spectral(noise(d), band(300, 2500, 1.0))) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2


def drone(d):
    t = tt(d)
    s = (np.sin(2 * np.pi * 36.71 * t) + 0.6 * np.sin(2 * np.pi * 55.0 * t + 1) + 0.35 * np.sin(2 * np.pi * 73.6 * t)
         + 0.25 * np.sin(2 * np.pi * 73.2 * t)) / 2.2
    wind = peak(spectral(noise(d), band(80, 700, 1.0))) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + 1.3))
    env = np.clip(t / 6, 0, 1)
    return s * env, wind * env


def impulse(d=2.6, rt=2.2):
    t = tt(d)
    ir = spectral(rng.standard_normal(len(t)), band(120, 6500, 1.0)) * np.exp(-6.9 * t / rt)
    k = int(0.012 * SR)
    ir[:k] *= np.linspace(0, 1, k)
    return ir / np.sqrt(np.sum(ir ** 2))


def tilt(f):
    lo = 1 / (1 + (25 / np.maximum(f, 1.0)) ** 2)
    shelf = 1 - 0.3 / (1 + (f / 90) ** 2)
    presence = 1 + 0.45 * np.exp(-(np.log2(np.maximum(f, 1.0) / 2800) / 1.1) ** 2)
    return lo * shelf * presence


class Mix:
    def __init__(self, length):
        self.n = int(length * SR)
        self.dry = np.zeros(self.n + 3 * SR)
        self.wet = np.zeros(self.n + 3 * SR)

    def put(self, sig, t, gain=1.0, rev=0.25):
        i = int(round(t * SR))
        if i < 0:
            sig, i = sig[-i:], 0
        j = min(len(self.dry), i + len(sig))
        if j <= i:
            return
        self.dry[i:j] += sig[:j - i] * gain
        self.wet[i:j] += sig[:j - i] * gain * rev

    def line(self, notes, t0, step, gain, rev=0.35, inst=flute, double=None):
        t = t0
        for m, n in notes:
            if m:
                self.put(inst(m, n * step), t, gain, rev)
                if double:
                    self.put(bell(m + 12, 1.2, 0.6), t, double, 0.4)
            t += n * step
        return t

    def master(self):
        ir = impulse()
        n = 1 << int(np.ceil(np.log2(len(self.wet) + len(ir))))
        rev = np.fft.irfft(np.fft.rfft(self.wet, n) * np.fft.rfft(ir, n), n)[:len(self.wet)]
        x = spectral(self.dry + 0.5 * rev, tilt)[:self.n]
        x = np.tanh(0.9 * x / np.percentile(np.abs(x), 99.95))
        x = 0.89 * x / np.abs(x).max()
        k = int(0.15 * SR)
        x[-k:] *= np.linspace(1, 0, k)
        return x


def kit():
    return {
        "taiko": [drum(150, 60 + 4 * i, 0.03, 0.45, 1.4, 1.48, 0.45, 0.3, 100, 2500, 0.8) for i in range(3)],
        "mid": [drum(260, 125 + 6 * i, 0.02, 0.22, 0.8, 1.52, 0.5, 0.35, 200, 3500, 0.6) for i in range(3)],
        "shime": [drum(720, 500 + 15 * i, 0.01, 0.06, 0.3, 1.6, 0.6, 0.7, 1500, 7000) for i in range(3)],
        "heart": [drum(70, 40, 0.04, 0.16, 0.6, 2.0, 0.3, 0.08, 60, 400, 0.7)],
        "rim": [rim()],
        "clap": [clap(), clap()],
        "boom": [boom()],
        "crash": [crash()],
        "crack": [crack(), crack(), crack()],
        "bonk": [bonk()],
    }


def events(d):
    fx = d["fx"]
    return {
        "bolts": [e["t"] for e in fx if e["id"] == "truepiece:haki"],
        "twinkles": [e["t"] for e in fx if e["id"] == "truepiece:twinkle"],
        "steam": sorted({e["t"] for e in fx if e["id"] == "truepiece:steam" and e["t"] < 69.0}),
        "pows": [e["t"] for e in fx if e["id"] == "truepiece:pow"],
        "laughs": [g["t"] for g in d["gear"] if g.get("head") == "laugh"],
        "cycle": [x["t"] for x in d["titles"] if B + 18.8 <= x["t"] < B + 22.85],
        "swirl": [x["t"] for x in d["fades"] if 49.3 <= x["t"] <= 51.1],
    }


def arrange():
    mx = Mix(LENGTH)
    K = kit()
    hits = {k: 0 for k in K}

    def hit(name, t, gain, rev=0.25):
        v = K[name]
        mx.put(v[hits[name] % len(v)], t, gain, rev)
        hits[name] += 1

    def groove(t0, t1, step, pattern, grow=(1.0, 1.0)):
        i = 0
        t = t0
        while t < t1 - 1e-6:
            k = grow[0] + (grow[1] - grow[0]) * (t - t0) / max(t1 - t0, 1e-6)
            for name, gain, off in pattern(i):
                if t + off * step < t1:
                    hit(name, t + off * step, gain * k)
            i += 1
            t = t0 + i * step

    ev = events(data())

    body, wind = drone(DROP + 0.6)
    mx.put(body, 0.0, 0.2, 0.2)
    mx.put(wind, 0.0, 0.1, 0.4)
    mx.put(pad([50, 57, 62], DROP - 1.5, attack=6.0, release=3.0, bright=3), 1.5, 0.05, 0.6)
    for b in BEATS:
        hit("heart", b, 0.55, 0.15)
        hit("heart", b + ECHO, 0.38, 0.15)
    t = 19.0
    while t < DROP - 0.5:
        mx.put(bell(MINOR[int(rng.integers(0, len(MINOR)))], 2.0), t, 0.045, 0.6)
        t += float(rng.uniform(0.45, 0.9))
    mx.put(riser(3.9), DROP - 3.95, 0.3, 0.3)
    mx.put(crash()[::-1][-int(1.5 * SR):], DROP - 1.5, 0.12, 0.3)
    for s in ev["steam"]:
        mx.put(whoosh(), s - 0.1, 0.05, 0.5)

    hit("boom", DROP, 0.9, 0.2)
    hit("taiko", DROP, 0.8)
    hit("crash", DROP, 0.35, 0.4)
    groove(DROP, 40.0, 0.389, lambda i: [("taiko", 0.7, 0)] * (i % 4 == 0) + [("mid", 0.45, 0)] * (i % 4 == 2)
           + [("shime", 0.12, 0)] + [("rim", 0.1, 0.5)] * (i % 2 == 1))
    for i in range(0, int((40.0 - DROP) / 0.389), 4):
        mx.put(bass(38), DROP + i * 0.389, 0.35)
    a = 29.84
    while a < 39.5:
        for j, (name, g) in enumerate((("mid", 0.45), ("mid", 0.5), ("mid", 0.55), ("taiko", 0.8))):
            hit(name, a + j * 0.13, g)
        a += 2.723
    mx.put(pad([50, 53, 57], 11.6), DROP, 0.10, 0.5)

    hit("crash", 40.0, 0.3, 0.4)
    hit("boom", 40.0, 0.4)
    mx.put(bell(86, 3.0), 40.0, 0.15, 0.5)
    groove(40.0, 48.0, 0.259, lambda i: [("shime", 0.16, 0)] + [("mid", 0.4, 0)] * (i % 3 == 0)
           + [("taiko", 0.6, 0)] * (i % 6 == 0) + [("rim", 0.12, 0)] * (i % 3 == 2))
    for i in range(0, 31, 6):
        mx.put(bass(38), 40.0 + i * 0.259, 0.3)
    t = mx.line(MYST, 40.6, 0.259, 0.2)
    mx.line(MYST[:4], t, 0.259, 0.18)
    mx.put(pad([50, 53, 57, 60], 8.4), 40.0, 0.10, 0.5)

    groove(48.0, 56.5, 0.519, lambda i: [("taiko", 0.6, 0)] + [("mid", 0.3, 0.5)] * (i != 1))
    for i in range(17):
        mx.put(bass(38 if i % 4 < 2 else 33), 48.0 + i * 0.519, 0.3)
    hit("boom", 48.9, 0.7)
    hit("taiko", 48.9, 0.8)
    hit("crash", 48.9, 0.35, 0.4)
    for k, s in enumerate(ev["swirl"]):
        mx.put(bell(MINOR[k % 5] + 12 * (k // 5), 1.6), s, 0.16, 0.5)
    mx.put(pad([50, 53, 57], 8.6), 48.0, 0.12, 0.5)

    for b in ev["bolts"]:
        hit("crack", b, 0.42 if b < 89.5 else 0.36, 0.35)

    groove(56.5, 65.8, 0.259, lambda i: [("shime", 0.18, 0)] + [("mid", 0.35, 0)] * (i % 2 == 1)
           + [("taiko", 0.65, 0)] * (i % 4 == 0) + [("clap", 0.25, 0)] * (i % 8 == 4))
    groove(65.8, 69.4, 0.259, lambda i: [("shime", 0.2, 0), ("mid", 0.3, 0.5)] + [("taiko", 0.6, 0)] * (i % 2 == 0),
           grow=(0.7, 1.4))
    for i in range(0, 50, 4):
        mx.put(bass(38 if i % 8 == 0 else 33), 56.5 + i * 0.259, 0.35)
    mx.put(brass([62, 66, 69, 74]), 58.27, 0.5, 0.35)
    hit("crash", 58.27, 0.3, 0.4)
    hit("boom", 58.27, 0.3)
    mx.line(THEME, 58.8, 0.259, 0.28, double=0.05)
    for j in range(4):
        hit("mid", 61.07 - 0.52 + j * 0.13, 0.4 + 0.08 * j)
    hit("crash", 61.07, 0.28, 0.4)
    mx.put(riser(3.55), 65.8, 0.35, 0.3)
    mx.put(pad([50, 54, 57], 11.4), 58.27, 0.10, 0.5)

    hit("boom", 69.4, 0.9, 0.2)
    hit("taiko", 69.4, 0.9)
    hit("crash", 69.4, 0.45, 0.5)
    mx.put(pad([50, 57, 62, 66], 11.0, attack=0.8, choir=True), 69.4, 0.18, 0.6)
    groove(69.4, 80.0, 0.519, lambda i: [("taiko", 0.62, 0), ("mid", 0.3, 0.5), ("shime", 0.08, 0.25),
                                         ("shime", 0.08, 0.75)])
    for i in range(21):
        mx.put(bass(38), 69.4 + i * 0.519, 0.4)
    mx.line(THEME[:9], 70.0, 0.519, 0.25)

    groove(80.0, 88.5, 0.259, lambda i: [("shime", 0.2, 0)] + [("mid", 0.4, 0)] * (i % 2 == 1)
           + [("taiko", 0.7, 0)] * (i % 4 == 0) + [("clap", 0.22, 0)] * (i % 4 == 2), grow=(0.8, 1.2))
    for i in range(0, 33, 4):
        mx.put(bass(38 if i % 8 == 0 else 45), 80.0 + i * 0.259, 0.38)
    mx.line(THEME, 80.0, 0.259, 0.28, double=0.05)
    mx.put(stretch(), 85.5, 0.45, 0.3)
    mx.put(boing(200), 86.05, 0.35, 0.3)
    t, gap = 88.5, 0.16
    while t < B - 0.03:
        hit("mid", t, 0.5 + 0.4 * (t - 88.5))
        t += gap
        gap = max(0.05, gap * 0.85)
    mx.put(pad([50, 54, 57, 62], 9.6), 80.0, 0.10, 0.5)

    hit("crash", B, 0.4, 0.4)
    hit("boom", B, 0.6)
    hit("taiko", B, 0.85)
    groove(B, B + 10.5, 0.519, lambda i: [("taiko", 0.7, 0), ("mid", 0.4, 0.5), ("shime", 0.15, 0.25),
                                          ("shime", 0.15, 0.75), ("rim", 0.12, 0.75)] + [("clap", 0.25, 0)] * (i % 2 == 1))
    for i in range(21):
        mx.put(bass([38, 38, 33, 35][i % 4]), B + i * 0.519, 0.4)
    mx.line(THEME, B + 1.0, 0.259, 0.3, double=0.06)
    for s in ev["twinkles"]:
        mx.put(bell(93, 1.5), s, 0.12, 0.5)
    mx.put(pad([50, 54, 57], 11.0), B, 0.10, 0.5)

    mx.put(pad([50, 57, 62, 66], 3.2, attack=0.6, choir=True), B + 10.5, 0.14, 0.6)
    mx.put(crash()[::-1][-int(0.6 * SR):], B + 11.3, 0.15, 0.3)
    letters = [B + 11.9, B + 13.2, B + 14.7, B + 16.1, B + 17.5]
    for k, t in enumerate(letters):
        hit("taiko", t, 0.8)
        hit("boom", t, 0.35)
        mx.put(bass(38), t, 0.4)
        mx.put(bell([86, 88, 90, 93, 98][k], 2.0), t, 0.25, 0.5)
    hit("crash", letters[-1], 0.3, 0.4)
    groove(B + 13.0, B + 18.9, 0.299, lambda i: [("shime", 0.15, 0)] + [("mid", 0.3, 0)] * (i % 2 == 0))
    mx.line([(m, 1) for m in RUN], B + 13.0, 0.299, 0.2)
    groove(B + 18.9, B + 22.85, 0.299, lambda i: [("shime", 0.2, 0), ("shime", 0.14, 0.5)]
           + [("taiko", 0.7, 0)] * (i % 2 == 0) + [("mid", 0.45, 0)] * (i % 2 == 1), grow=(0.9, 1.4))
    for i in range(0, 14, 2):
        mx.put(bass(38), B + 18.9 + i * 0.299, 0.4)
    mx.put(riser(3.9), B + 22.85 - 3.9, 0.32, 0.3)
    for k, t in enumerate(ev["cycle"]):
        hit(["mid", "shime", "rim", "taiko"][k % 4], t, 0.35 + 0.35 * k / max(1, len(ev["cycle"])))
        mx.put(ping(CLIMB[min(k // 2, len(CLIMB) - 1)]), t, 0.24, 0.4)
    hit("boom", B + 22.9, 0.9)
    hit("taiko", B + 22.9, 0.9)
    hit("crash", B + 22.9, 0.5, 0.45)
    mx.put(bell(98, 2.0), B + 23.4, 0.3, 0.5)

    groove(B + 23.4, B + 28.2, 0.469, lambda i: [("taiko", 0.6, 0), ("shime", 0.18, 0.25), ("clap", 0.3, 0.5),
                                                  ("shime", 0.15, 0.75)] + [("mid", 0.4, 0.5)] * (i % 2 == 1))
    for i in range(0, 11, 2):
        mx.put(bass([38, 45][i // 2 % 2]), B + 23.4 + i * 0.469, 0.4)
    mx.line(THEME[:9], B + 23.6, 0.2345, 0.2)
    t, k = B + 23.4, 0
    while t < B + 28.1:
        mx.put(marimba(BOUNCE[k % len(BOUNCE)]), t, 0.4, 0.3)
        t += 0.2345 * (1.15 if k % 2 == 0 else 0.85)
        k += 1
    for t in ev["laughs"]:
        mx.put(boing(190), t, 0.4, 0.3)
    mx.put(boing(150), B + 25.7, 0.3, 0.3)
    for t in ev["pows"]:
        hit("bonk", t, 0.4, 0.2)
        mx.put(boing(240), t + 0.05, 0.25, 0.3)

    hit("crash", B + 28.2, 0.3, 0.4)
    hit("taiko", B + 28.2, 0.6)
    hit("boom", B + 28.5, 0.9)
    hit("taiko", B + 28.5, 0.9)
    hit("crash", B + 28.5, 0.4, 0.4)
    mx.put(brass([62, 66, 69, 74]), B + 28.5, 0.55, 0.35)
    for t in (B + 28.6, B + 28.7, B + 28.8):
        hit("shime", t, 0.25)
        hit("rim", t + 0.05, 0.2)
    mx.put(brass([62, 69, 74], 0.75, attack=0.5), B + 29.0, 0.45, 0.35)
    mx.put(riser(0.7), B + 29.0, 0.25, 0.3)
    hit("boom", B + 29.7, 1.0)
    hit("taiko", B + 29.7, 1.0)
    hit("crash", B + 29.7, 0.5, 0.5)
    mx.put(brass([50, 57, 62, 66, 69, 74], 1.6), B + 29.7, 0.6, 0.4)
    mx.put(bell(98, 2.0), B + 29.7, 0.25, 0.5)
    for t in (B + 30.17, B + 30.51):
        hit("taiko", t, 0.85)
        hit("mid", t, 0.4)
    mx.put(pad([50, 54, 57, 62], 1.6, attack=0.05, release=1.0), B + 30.51, 0.12, 0.5)
    return mx.master()


def write_ogg(x, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "score.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "4", str(out)], check=True)


def definitions():
    return {"format_version": "1.20.20", "sound_definitions": {
        SOUND_ID: {"category": "ui", "sounds": [{"name": "sounds/truepiece/awakening", "stream": True, "is3D": False,
                                                 "volume": 1.0, "load_on_low_memory": True}]}}}


def main():
    x = arrange()
    if "--wav" in sys.argv:
        with wave.open(sys.argv[sys.argv.index("--wav") + 1], "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        return
    write_ogg(x, OUT)
    DEFS.write_text(json.dumps(definitions(), indent=2) + "\n")
    print(f"score: {len(x) / SR:.1f}s, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
