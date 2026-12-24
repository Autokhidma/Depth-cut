"""Royalty-free placeholder music, generated here. Good for timing and drafts; use a real licensed track for the final if you can.
python bed.py bed.wav --dur 20 --bpm 110 --mood dark|luxe|drive|warm"""
import argparse, numpy as np
from sfx import SR, shaped, norm, verb, save, pan, t_
p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--dur", type=float, default=20); p.add_argument("--bpm", type=float, default=110); p.add_argument("--mood", default="dark", choices=["dark", "luxe", "drive", "warm"]); a = p.parse_args()
CH = {"dark": [[45, 52, 57, 60], [41, 48, 53, 57], [48, 55, 60, 64], [43, 50, 55, 59]], "luxe": [[41, 53, 57, 60, 64], [43, 55, 59, 62, 66], [40, 52, 55, 59, 62], [45, 52, 57, 60, 67]], "drive": [[40, 52, 55, 59], [40, 52, 55, 60], [43, 50, 55, 59], [38, 50, 54, 57]], "warm": [[48, 55, 60, 64, 67], [45, 52, 57, 60, 64], [41, 53, 57, 60, 65], [43, 50, 55, 59, 65]]}[a.mood]
hz = lambda m: 440 * 2 ** ((m - 69) / 12); beat = 60 / a.bpm; N = int(SR * (a.dur + 2)); mix = np.zeros((N, 2)); duck = np.ones(N)
def put(x, at, g=1.0):
    i = int(at * SR)
    if i < N: x = x[: N - i]; mix[i:i + len(x)] += x * g
def env(n, at, rl): e = np.minimum(1, np.arange(n) / (at * SR + 1)); return e * np.minimum(1, (n - np.arange(n)) / (rl * SR + 1))
kt = t_(.32); kick = np.sin(2 * np.pi * np.cumsum(46 + 130 * np.exp(-kt * 34)) / SR) * np.exp(-kt * 10); hat = lambda d: norm(shaped(d, lambda k: 9000, lambda k: .5) * np.exp(-t_(d) * 5 / d), .5); clap = norm(shaped(.2, lambda k: 1900, lambda k: .8) * np.exp(-t_(.2) * 24), .6)
H = [hat(.06) for _ in range(4)]; O = hat(.2); bars = int(a.dur / (4 * beat)) + 1; full = {"dark": 1, "luxe": .55, "drive": 1, "warm": .6}[a.mood]
for b in range(bars):
    t0 = b * 4 * beat; c = CH[b % 4]; L = 4 * beat; tt = t_(L)
    for i, m in enumerate(c[1:]):
        x = sum(np.sin(2 * np.pi * hz(m + 12) * (1 + d) * tt + i) * w for d, w in ((-.002, 1), (.002, 1))) + .25 * np.sin(4 * np.pi * hz(m + 12) * tt); put(pan(norm(x * env(len(tt), .25, .5), .085), (-1) ** i * .5), t0)
    x = np.tanh(1.6 * np.sin(2 * np.pi * hz(c[0] - 12) * tt)) * env(len(tt), .01, .15); put(pan(norm(x, .22), 0), t0)
    for s in range(16):
        at = t0 + s * beat / 4
        if b >= 1 or a.dur < 9:
            if s in ((0, 6, 8) if a.mood == "dark" else (0, 4, 8, 12) if a.mood == "drive" else (0, 10)):
                put(pan(kick, 0), at, .62 * full); i = int(at * SR); n = int(.22 * SR); duck[i:i + n] = np.minimum(duck[i:i + n], np.linspace(.45, 1, n)[: len(duck[i:i + n])])
            if s in (4, 12): put(verb(clap, .5, .25), at, .34 * full)
        if s % 2 == 0 or a.mood == "drive": put(pan(H[s % 4], .3), at, .16 + .1 * (s % 4 == 2))
        if a.mood in ("luxe", "warm", "drive") and s in (0, 3, 6, 10, 13): m = c[1 + (s + b) % (len(c) - 1)] + 24; q = t_(.6); put(verb(norm(np.sin(2 * np.pi * hz(m) * q) * np.exp(-q * 8), .10), .9, .4), at)
mix *= duck[:, None]; mix = mix[: int(a.dur * SR)]; f = int(.6 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]; save(np.tanh(mix * 1.1) * .9, a.out); print("->", a.out, a.mood, a.bpm, "bpm")
