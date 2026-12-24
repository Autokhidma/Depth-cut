"""Find tempo and beats in a track.  python beats.py music.mp3 beats.json [--snap edit.json]
--snap moves every scene boundary to the nearest beat (writes edit.beat.json)."""
import argparse, pathlib
import numpy as np
from common import audio, save, load
def beats(x, sr=22050, hop=512):
    n = 2048; w = np.hanning(n); F = np.array([np.abs(np.fft.rfft(x[i:i + n] * w)) for i in range(0, len(x) - n, hop)])
    L = np.log1p(20 * F); on = np.maximum(0, np.diff(L, axis=0)).sum(1); on = np.maximum(0, on - np.convolve(on, np.ones(21) / 21, "same")); on /= on.std() + 1e-9
    fr = sr / hop; ac = np.correlate(on, on, "full")[len(on) - 1:]; lags = np.arange(int(fr * 60 / 200), int(fr * 60 / 60))
    pref = np.exp(-.5 * (np.log2(60 * fr / lags / 118) / .9) ** 2); lag = lags[np.argmax(ac[lags] * pref)]
    sc = on.copy(); bk = np.full(len(on), -1)                                       # dynamic-programming beat tracker
    for i in range(len(on)):
        r = np.arange(max(0, i - 2 * lag), i - lag // 2)
        if len(r): v = sc[r] - 100 * np.log((i - r) / lag) ** 2; j = np.argmax(v); sc[i] += max(0, v[j]); bk[i] = r[j] if v[j] > 0 else -1
    i = int(np.argmax(sc[-lag:]) + len(sc) - lag); out = []
    while i >= 0: out.append(i); i = bk[i]
    # +n/2: centre of the analysis window
    return 60 * fr / lag, [round(float(((b + 1) * hop + n / 2) / sr), 3) for b in out[::-1]]
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("music"); p.add_argument("out"); p.add_argument("--snap"); a = p.parse_args()
    bpm, B = beats(audio(a.music, 22050)); save(a.out, {"bpm": round(bpm, 1), "beats": B}); print(f"{bpm:.1f} bpm, {len(B)} beats")
    if a.snap:
        E = load(a.snap); near = lambda t: min(B, key=lambda b: abs(b - t))
        for i in range(1, len(E["scenes"])): t = near(E["scenes"][i]["start"]); E["scenes"][i]["start"] = E["scenes"][i - 1]["end"] = t
        o = pathlib.Path(a.snap).with_suffix(".beat.json"); save(o, E); print("->", o)
