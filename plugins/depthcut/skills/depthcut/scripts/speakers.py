"""Two people, one vertical video: finds who is talking and cuts to them like a live director.
python speakers.py interview.mp4 -o switched.mp4                         one wide shot with both people (the crop jumps between them)
python speakers.py camA.mp4 camB.mp4 [wide.mp4] -o switched.mp4 --sound camA.mp4      two or three cameras; they are lined up by their sound first
  --size 1080x1920   --people 2   --min 1.2 (shortest shot)   --split auto|never|always (both on screen, one above the other)   --react 9 (after so many seconds show the listener)   --tight 1.15   --plan-only
Writes the video, <out>.cuts.json (scene changes for scaffold.py --cuts) and <out>.speakers.json (who talks when). Look at <out>.jpg and fix wrong shots with --set "12.4-15:B, 20-22:wide"."""
import argparse, itertools, pathlib, subprocess, tarfile, urllib.request
import cv2, numpy as np
import faces, reframe
from common import audio, frames, levels, probe, save, speech_spans, CACHE, TAG_709, TO_709
REL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
def diarise(x, n):
    """[start, end, speaker] from the voices alone"""
    import sherpa_onnx as so
    d = CACHE / "sherpa-onnx-pyannote-segmentation-3-0"; e = CACHE / "nemo_en_titanet_small.onnx"; CACHE.mkdir(parents=True, exist_ok=True)
    if not (d / "model.onnx").exists(): print("downloading speaker models (47 MB, first run only)...", flush=True); t = CACHE / "seg.tar.bz2"; urllib.request.urlretrieve(REL + "speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2", t); tarfile.open(t).extractall(CACHE, filter="data"); t.unlink()
    if not e.exists(): urllib.request.urlretrieve(REL + "speaker-recongition-models/nemo_en_titanet_small.onnx", e.with_suffix(".part")); e.with_suffix(".part").rename(e)
    c = so.OfflineSpeakerDiarizationConfig(segmentation=so.OfflineSpeakerSegmentationModelConfig(pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(d / "model.onnx"))), embedding=so.SpeakerEmbeddingExtractorConfig(model=str(e)), clustering=so.FastClusteringConfig(num_clusters=n, threshold=.5), min_duration_on=.25, min_duration_off=.3)
    return [[r.start, r.end, r.speaker] for r in so.OfflineSpeakerDiarization(c).process(x).sort_by_start_time()]
def lips(i, t, im, F):
    """keep a tiny normalised picture of every mouth (long interviews must fit in memory)"""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); h, w = g.shape
    for b in F: s = b["h"] * h * .24; m = cv2.resize(cv2.getRectSubPix(g, (max(6, int(2 * s)), max(6, int(1.7 * s))), (b["mouth"][0] * w, b["mouth"][1] * h + s * .15)), (32, 28)).astype(np.float32); b["lip"] = ((m - m.mean()) / (m.std() + 6)).astype(np.float16)
def mouths(T, fps):
    """how much every person's mouth moves, sample by sample"""
    M = np.zeros((len(T["people"]), T["n"])); k = np.ones(5) / 5
    for q, v in zip(T["people"], M):
        for (t0, b0), (t1, b1) in zip(zip(q["t"], q["box"]), zip(q["t"][1:], q["box"][1:])):
            if t1 - t0 < 1.6 / fps: v[min(T["n"] - 1, round(t1 * fps))] = np.abs(b1["lip"].astype(np.float32) - b0["lip"]).mean()
    return np.stack([np.convolve(v, k, "same") for v in M]) if len(M) else M
def shift(x, y, sr=2000):
    """seconds that y starts later than x (same talk, other microphone)"""
    f = lambda a: (lambda e: (e - e.mean()) / (e.std() + 1e-9))(np.log(np.convolve(np.abs(a), np.ones(8) / 8, "same")[::8][: 16000 // 8 * 600] + 1e-4)); a, b = f(x), f(y); n = 1 << int(np.ceil(np.log2(len(a) + len(b)))); c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n); k = int(np.argmax(c)); k = k - n if k > n // 2 else k; return k * 8 / 16000, float(c.max() / min(len(a), len(b)))
def shots(turns, dur, least, react, split, names):
    """turns -> the list of shots a director would call"""
    g = np.full(int(dur * 20) + 1, -1); both = np.zeros(len(g), bool)
    for a, b, s in turns: i, j = int(a * 20), int(b * 20); o = g[i:j]; both[i:j] |= (o >= 0) & (o != s); g[i:j] = s
    S = []
    for i, v in enumerate(g):
        if v < 0: v = S[-1][2] if S else next((q for q in g if q >= 0), 0)
        if S and S[-1][2] == v: S[-1][1] = (i + 1) / 20
        else: S.append([i / 20, (i + 1) / 20, int(v)])
    k = 0
    while len(S) > 1 and k < len(S):                                                    # "yes", "hmm": do not cut for that
        if S[k][1] - S[k][0] < least:
            j = k - 1 if k else 1; S[min(j, k)][1] = S[max(j, k)][1]; S[min(j, k)][2] = S[j][2]; S.pop(max(j, k))
            if min(j, k) + 1 < len(S) and S[min(j, k)][2] == S[min(j, k) + 1][2]: S[min(j, k)][1] = S[min(j, k) + 1][1]; S.pop(min(j, k) + 1)
            k = max(0, k - 2)
        else: k += 1
    out = []
    for i, (a, b, s) in enumerate(S):
        if i: a = max(out[-1][0] + .4, a - .12); out[-1][1] = a                          # cut a little before the new voice
        out.append([a, b, names[s]])
    if split != "never":                                                                 # both talk at once for a while
        i = 0
        while i < len(both):
            if both[i]:
                j = i
                while j < len(both) and both[j:j + 8].any(): j += 1
                if j - i > 24 or split == "always": out = put(out, i / 20, j / 20, "split")
                i = j
            else: i += 1
        if split == "always": out = [[0, dur, "split"]]
    if react and len(set(names)) > 1:                                                    # long answer: show the other one listening
        more = []
        for a, b, w in out:
            t = a + react * .75
            while w in names and b - t > react * .5: more.append((t, t + 1.6, next(n for n in names if n != w))); t += react
        for m in more: out = put(out, *m)
    return out
def put(S, a, b, w):
    out = []
    for s, e, v in S:
        if e <= a or s >= b: out.append([s, e, v]); continue
        if a - s > .3: out.append([s, a, v])
        if not out or out[-1][2] != w: out.append([max(a, s) if a - s > .3 else s, min(b, e), w])
        else: out[-1][1] = min(b, e)
        if e - b > .3: out.append([b, e, v])
        else: out[-1][1] = max(out[-1][1], e)
    return out
def main():
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("video", nargs="+"); p.add_argument("-o", "--out", default="switched.mp4"); p.add_argument("--sound"); p.add_argument("--size", default="1080x1920"); p.add_argument("--people", type=int, default=2); p.add_argument("--min", type=float, default=1.2); p.add_argument("--split", default="auto", choices=["auto", "never", "always"]); p.add_argument("--react", type=float, default=9); p.add_argument("--tight", type=float, default=1.15); p.add_argument("--fps", type=int, default=30); p.add_argument("--set", default=""); p.add_argument("--plan-only", action="store_true"); a = p.parse_args()
    W, H = map(int, a.size.split("x")); V = a.video; I = [probe(v) for v in V]; snd = a.sound or next((v for v, i in zip(V, I) if i["audio"]), None); fps = 10
    if not snd: raise SystemExit("no sound: I cannot hear who is talking")
    x = audio(snd); off = [0.] * len(V)
    for k, v in enumerate(V):
        if v != snd and I[k]["audio"]: off[k], c = shift(x, audio(v)); print(f"{pathlib.Path(v).name}: starts {off[k]:+.2f}s against the sound" + ("  (weak match, check the lips)" if c < .25 else ""))
    dur = min(len(x) / 16000, min(i["dur"] + o for i, o in zip(I, off))); cams = []                    # cams: name -> which file, which face
    T = [faces.tracks(v, fps=fps, info=i, width=960, on=lips) for v, i in zip(V, I)]; M = [mouths(t, fps) for t in T]
    if len(V) == 1:
        P = T[0]["people"]; spots = []                                                  # one seat = one person, also when the face was lost for a moment
        for k, q in enumerate(P):
            s = next((s for s in spots if abs(s["x"] - q["x"]) < .6 * np.median([b["w"] for b in q["box"]]) + .04), None)
            if s: s["ids"].append(k)
            else: spots.append(dict(x=q["x"], ids=[k]))
        spots.sort(key=lambda s: -sum(P[k]["share"] * P[k]["size"] ** .5 for k in s["ids"])); spots = sorted(spots[:a.people], key=lambda s: s["x"])
        if len(spots) < 2: raise SystemExit("only one face found in this shot. For one person use prep.py, or give me the other camera too")
        for s in spots: bx = [b for k in s["ids"] for b in P[k]["box"]]; cams.append(dict(file=0, x=s["x"], y=float(np.median([b["y"] + b["h"] / 2 for b in bx])), h=float(np.median([b["h"] for b in bx])), way=sorted((t, b["x"]) for k in s["ids"] for t, b in zip(P[k]["t"], P[k]["box"])), move=np.max([M[0][k] for k in s["ids"]], 0)))
    else:
        for f, t in enumerate(T):
            if len([q for q in t["people"] if q["share"] > .3]) == 1 or len(cams) < 2 and f < 2: q = (t["people"] or [None])[0]; cams.append(dict(file=f, x=q["x"] if q else .5, y=float(np.median([b["y"] + b["h"] / 2 for b in q["box"]])) if q else .42, h=q["size"] if q else .25, way=[(t, b["x"]) for t, b in zip(q["t"], q["box"])] if q else [], move=M[f][0] if q else np.zeros(t["n"])))
        cams = cams[:a.people]
    names = [chr(65 + k) for k in range(len(cams))]; wide = next((f for f in range(len(V)) if f not in [c["file"] for c in cams]), 0 if len(V) == 1 else None)
    try: D = diarise(x, len(cams))
    except Exception as e: print(f"voice model unavailable ({type(e).__name__}), using the lips only"); D = []
    n = int(dur * fps); L = np.stack([np.interp(np.arange(n) / fps - off[c["file"]], np.arange(len(c["move"])) / fps, c["move"]) for c in cams]); L = (L - np.median(L, 1, keepdims=True)) / (L.std(1, keepdims=True) + 1e-6); talk = np.zeros(n, bool)
    for s, e in speech_spans(x, gap=.3): talk[int(s * fps):int(e * fps) + 1] = True
    ids = sorted({s for *_, s in D}); mover = L.argmax(0)
    if len(ids) >= 2:                                                                   # which voice belongs to which mouth
        score = np.array([[np.mean([L[c, int(s * fps):int(e * fps) + 1].mean() * (e - s) for s, e, q in D if q == i and int(e * fps) < n] or [0]) for c in range(len(cams))] for i in ids]); best = max(itertools.permutations(range(len(cams)), min(len(ids), len(cams))), key=lambda o: sum(score[k, c] for k, c in enumerate(o))); who = {i: best[k] if k < len(best) else 0 for k, i in enumerate(ids)}; turns = [[s, min(e, dur), who[i]] for s, e, i in D if s < dur]
        agree = np.mean([mover[int(s * fps):int(e * fps) + 1].tolist().count(w) / max(1, int(e * fps) + 1 - int(s * fps)) for s, e, w in turns if e - s > .8] or [0]); print(f"{len(ids)} voices, lips agree with the voices {agree * 100:.0f}% of the time")
        if agree < .5: print("note: voices and lips do not match well; look at the picture sheet and swap with --set if A and B are reversed")
    else:
        k = np.ones(9) / 9; sm = np.stack([np.convolve(v, k, "same") for v in L]).argmax(0); turns = []; i = 0
        while i < n:
            j = i
            while j < n and talk[j] == talk[i] and sm[j] == sm[i]: j += 1
            if talk[i]: turns.append([i / fps, j / fps, int(sm[i])])
            i = j
    S = shots(turns, dur, a.min, a.react, a.split, names)
    for q in filter(None, a.set.replace(" ", "").split(",")): r, w = q.split(":"); s, e = map(float, r.split("-")); S = put(S, s, e, w)
    S = [q for q in S if q[1] - q[0] > .05]; S[-1][1] = dur; out = pathlib.Path(a.out)
    print("\n".join(f"  {s:6.1f}-{e:6.1f}  {w}" for s, e, w in S)); save(out.with_suffix(".cuts.json"), [round(s, 3) for s, *_ in S[1:]]); save(out.with_suffix(".speakers.json"), dict(people={n: dict(x=round(c["x"], 3), file=V[c["file"]]) for n, c in zip(names, cams)}, turns=[dict(start=round(s, 2), end=round(e, 2), who=names[w]) for s, e, w in turns], shots=[dict(start=round(s, 2), end=round(e, 2), show=w) for s, e, w in S]))
    if a.plan_only: return
    # ---- picture
    def middle(c, a0, b0, crop):
        """where this person is during the shot: still if they sit still, following if they move"""
        W_ = [q for q in c["way"] if a0 - .2 <= q[0] + off[c["file"]] <= b0 + .2]
        if len(W_) < 3: return lambda t: c["x"]
        T_ = np.arange(a0, b0 + .1, .1); X_ = np.interp(T_, [q[0] + off[c["file"]] for q in W_], [q[1] for q in W_]); X_ = np.array([np.median(X_[max(0, i - 2):i + 3]) for i in range(len(X_))])
        if np.ptp(np.percentile(X_, [5, 95])) < .24 * crop: m = float(np.median(X_)); return lambda t: m
        P_ = reframe.gauss(reframe.rest(X_, .09 * crop), 5); return lambda t: float(np.interp(t, T_, P_))
    def view(c, w, h, t=0):                                                                  # crop box in source pixels for one person
        i = I[c["file"]]; ar = w / h; ch = min(i["h"], max(c["h"] * i["h"] * 3.4, i["h"] / a.tight)); cw = ch * ar
        if cw > i["w"]: cw = i["w"]; ch = cw / ar
        key = (id(c), k, w, h)
        if key not in ways: ways[key] = middle(c, S[k][0], S[k][1], cw / i["w"])
        return cw, ch, float(np.clip(ways[key](t) * i["w"] - cw / 2, 0, i["w"] - cw)), float(np.clip(c["y"] * i["h"] - ch * .40, 0, i["h"] - ch))
    need = sorted({c["file"] for c in cams} | ({wide} if wide is not None else set())); G = {f: frames(V[f], I[f], max(0, -off[f]), None, a.fps) for f in need}; cur = {}; lead = {f: max(0, off[f]) for f in need}
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-i", str(snd), "-map", "0:v", "-map", "1:a", "-vf", TO_709, "-c:v", "libx264", "-preset", "fast", "-crf", "16", *TAG_709, "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", str(out)], stdin=subprocess.PIPE); thumbs = []; ways = {}; cut = lambda im, b, w, h: cv2.warpAffine(im, np.float32([[w / b[0], 0, -b[2] * w / b[0]], [0, h / b[1], -b[3] * h / b[1]]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) if b[1] < h * 1.3 else cv2.resize(im[int(b[3]):int(b[3] + b[1]), int(b[2]):int(b[2] + b[0])], (w, h), interpolation=cv2.INTER_AREA); k = 0
    for i in range(int(dur * a.fps)):
        t = i / a.fps
        for f in need:
            if t >= lead[f] - 1e-6: nx = next(G[f], None); cur[f] = nx if nx is not None else cur.get(f)
        while k + 1 < len(S) and t >= S[k + 1][0] - 1e-6: k += 1
        w = S[k][2]; pic = lambda c: cur.get(c["file"]) if cur.get(c["file"]) is not None else np.zeros((I[c["file"]]["h"], I[c["file"]]["w"], 3), np.uint8)
        if w == "split": h = H // 2; o = np.vstack([cut(pic(c), view(c, W, h, t), W, h) for c in cams[:2]]); o[h - 4:h + 4] = 255
        elif w == "wide": im = cur.get(wide); h = int(W * im.shape[0] / im.shape[1]); o = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (W // 8, H // 8)), (0, 0), 9), (W, H)); y = max(0, (H - h) // 2 - H // 14); o = (o * .45).astype(np.uint8); o[y:y + h] = cv2.resize(im, (W, h), interpolation=cv2.INTER_AREA)[: H - y]
        else: c = cams[names.index(w)]; o = cut(pic(c), view(c, W, H, t), W, H)
        ff.stdin.write(o.tobytes())
        if len(thumbs) <= k and t >= (S[k][0] + S[k][1]) / 2 - .5 / a.fps: b = cv2.resize(o, (180, int(180 * H / W)), interpolation=cv2.INTER_AREA)[:, :, ::-1].copy(); cv2.putText(b, f"{S[k][0]:.1f} {w}", (5, 20), 0, .55, (0, 230, 255), 2); thumbs.append(b)
    ff.stdin.close()
    if ff.wait(): raise SystemExit("ffmpeg failed")
    c = 10; thumbs += [np.zeros_like(thumbs[0])] * (-len(thumbs) % c) if len(thumbs) > c else []; cv2.imwrite(str(out.with_suffix(".jpg")), np.vstack([np.hstack(thumbs[i:i + c]) for i in range(0, len(thumbs), c)])); print(f"done: {out} ({dur:.1f}s, {len(S) - 1} switches). Look at {out.with_suffix('.jpg')}")
if __name__ == "__main__": main()
