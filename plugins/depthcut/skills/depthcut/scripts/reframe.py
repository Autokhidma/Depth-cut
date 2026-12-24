"""Where the vertical crop looks at every moment. The camera rests while the person stays near the middle and glides when they walk away; it jumps only where the video itself cuts."""
import numpy as np
import faces
def gauss(v, s):
    if s < .3 or len(v) < 3: return v
    r = int(3 * s) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); return np.convolve(np.pad(v, r, "edge"), k / k.sum(), "valid")
def rest(c, dz):
    """a cameraman who moves only when the subject leaves the dead zone; forward and backward passes cancel the delay"""
    def walk(q):
        m = q[0]; out = []
        for v in q: m = v - dz if v > m + dz else v + dz if v < m - dz else m; m += (v - m) * .07; out.append(m)            # and slowly comes back to the middle
        return np.array(out)
    return (walk(c) + walk(c[::-1])[::-1]) / 2
def path(video, info, start, dur, crop, who="auto", mask_x=None, fps=6):
    """centre of the crop (0..1 of the source width) for every sample; crop = crop width as a share of the source width"""
    T = faces.tracks(video, start, dur, fps, info=info); n = T["n"]; ts = np.arange(n) / fps; c = np.full(n, np.nan); notes = []; edges = [round(s * fps) for s in T["shots"]] + [n]
    for a, b in zip(edges, edges[1:]):
        P = []
        for q in T["people"]:
            ix = [round(t * fps) for t in q["t"]]; k = [j for j, i in enumerate(ix) if a <= i < b]
            if len(k) >= 2: P.append(dict(i=np.array([ix[j] for j in k]), x=np.array([q["box"][j]["x"] for j in k]), w=np.median([q["box"][j]["w"] for j in k]), size=q["size"], n=len(k)))
        if not P: continue
        P.sort(key=lambda q: -q["size"] * q["n"]); main = P[0]; two = [q for q in P[1:] if q["size"] > .6 * main["size"] and q["n"] > .5 * main["n"]]
        if who in ("left", "right") and two: main = sorted([main] + two, key=lambda q: np.median(q["x"]))[0 if who == "left" else -1]
        g = np.arange(a, b); x = np.interp(g, main["i"], main["x"])
        if who == "auto" and two:
            o = two[0]; y = np.interp(g, o["i"], o["x"]); span = np.abs(x - y) + (main["w"] + o["w"]) * .9
            if np.median(span) < crop: x = (x + y) / 2
            else: notes.append(f"two people too far apart for one vertical crop ({a / fps:.1f}-{b / fps:.1f}s): following the bigger face. For a talk between two people use speakers.py")
        c[a:b] = x
    bad = np.isnan(c)
    if bad.any() and mask_x is not None: m = mask_x(ts[bad]); c[np.nonzero(bad)[0]] = m; bad = np.isnan(c)
    if bad.all(): return ts, np.full(n, .5), T["shots"], notes
    if bad.any(): c[bad] = np.interp(np.nonzero(bad)[0], np.nonzero(~bad)[0], c[~bad])
    out = np.zeros(n); half = crop / 2
    for a, b in zip(edges, edges[1:]):
        if b <= a: continue
        q = c[a:b]; q = np.array([np.median(q[max(0, i - 2):i + 3]) for i in range(len(q))]); lo, hi = np.percentile(q, [3, 97])
        out[a:b] = np.median(q) if hi - lo < .26 * crop else gauss(rest(q, .10 * crop), .55 * fps)
    return ts, np.clip(out, half, 1 - half), T["shots"], notes
