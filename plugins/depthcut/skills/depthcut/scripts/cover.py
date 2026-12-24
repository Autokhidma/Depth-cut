"""Cover images for the reel: finds the best frames of the speaker and puts the title on them in the style of the video.
python cover.py edit.json --title "20 orders lost" [--sub "every week"] [--time 12.4] [-o covers]
Writes covers/cover_1.jpg ... cover_3.jpg (1080x1920) and covers/sheet.jpg: how they look small in the profile grid (3:4 crop). Everything important stays inside that crop.
Title: 2 to 5 words, the promise or the tension, not the topic. It should not repeat the caption."""
import argparse, json, pathlib, shutil, subprocess, sys
import cv2, numpy as np
import faces
from common import load, save
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent
p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("edit"); p.add_argument("--title", required=True); p.add_argument("--sub", default=""); p.add_argument("--time", type=float, help="use the frame of the clip at this second"); p.add_argument("-o", "--out", default="covers"); a = p.parse_args()
path = pathlib.Path(a.edit).resolve(); root = path.parent; E = load(path); clip = next((c for c in [*E.get("clips", []), *[s.get("clip") for s in E["scenes"]]] if c), None); work = root / E.get("work", "work"); out = root / a.out; out.mkdir(parents=True, exist_ok=True); M = load(work / clip / "meta.json") if clip else None; F = sorted((work / clip / "frames").glob("*.jpg")) if clip else []; style = E.get("style", "luxe"); light = style in ("editorial", "bauhaus", "press", "vox", "mono", "atlas", "couture", "tonal", "bounce", "wide")
best = []
if a.time is not None and M: best = [min(len(F) - 1, int(a.time * M["fps"]))] * 3
elif F:
    R = []
    for i in np.linspace(3, len(F) - 4, min(len(F) - 6, 110)).astype(int) if len(F) > 12 else range(len(F)):
        im = cv2.imread(str(F[i])); s = cv2.resize(im, (540, int(540 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA); f = (faces.detect(s) or [None])[0]; g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY)
        if f: h, w = g.shape; q = g[max(0, int(f["y"] * h)):int((f["y"] + f["h"]) * h), max(0, int((f["x"] - f["w"] / 2) * w)):int((f["x"] + f["w"] / 2) * w)]; R.append(dict(i=int(i), sharp=cv2.Laplacian(q, cv2.CV_64F).var(), eyes=faces.open_eyes(g, f), front=1 - min(1, abs(f["yaw"]) * 2), tilt=f["pitch"], smile=f["smile"], light=float(q.mean()), size=f["h"]))
        elif M["matte"] != "person": R.append(dict(i=int(i), sharp=cv2.Laplacian(g, cv2.CV_64F).var(), eyes=0, front=0, tilt=0, smile=0, light=float(g.mean()), size=0, col=float(cv2.cvtColor(s, cv2.COLOR_BGR2HSV)[..., 1].mean())))
    if R:
        rank = lambda k: np.argsort(np.argsort([r.get(k, 0) for r in R])) / max(1, len(R) - 1); v = rank("sharp") + 1.6 * rank("eyes") + 1.3 * np.array([r["front"] for r in R]) + .3 * rank("light") + .3 * rank("size") + .5 * rank("col") + .7 * rank("smile") - 1.2 * np.clip(np.abs(np.array([r["tilt"] for r in R]) - np.median([r["tilt"] for r in R])) / .12, 0, 1.5) - 2.5 * (rank("eyes") < .45)
        for j in np.argsort(-v):                                                     # three different moments
            if all(abs(R[j]["i"] - b) > .08 * len(F) for b in best): best.append(R[j]["i"])
            if len(best) == 3: break
    best = (best * 3)[:3] or [len(F) // 2] * 3
T = a.title.strip(); W = T.split(); head = M["head"][best[0]] if M and M.get("head") else None; roomy = bool(head) and head[1] > (.15 if len(T) <= 11 and len(W) == 1 and not a.sub else .27); paper = {"editorial": "linen", "couture": "studio", "tonal": "studio", "bounce": "studio"}.get(style, "paper") if light else {"type": "void"}
half = lambda n: [" ".join(W[:n]), " ".join(W[n:])]; cutat = min(range(1, len(W)), key=lambda n: abs(len(half(n)[0]) - len(half(n)[1]))) if len(W) > 1 else 0; two = [t for t in (half(cutat) if cutat and len(T) > 9 else [T]) if t]
def stack(y, ink, size, depth=None, **o): return {"type": "stack", "y": y, "at": -3, **({"depth": depth} if depth else {}), "lines": ([{"text": a.sub, "size": 62, "color": ink}] if a.sub and depth else []) + [{"text": t, "size": size if i == len(two) - 1 else size * .8, "color": "accent" if i == len(two) - 1 else ink} for i, t in enumerate(two)] + ([{"text": a.sub, "size": 62, "color": ink}] if a.sub and not depth else []), **o}
base = dict(start=0, end=1, speed=0, camera={"from": 1.0, "to": 1.0}); at = lambda k: round(best[k] / M["fps"], 3) if M else 0; person = M and M["matte"] == "person"; S = []
if person:
    a1 = {**base, "clip": clip, "in": at(0), "layers": [{"type": "word", "text": T, "at": -3}] if roomy and len(T) <= 11 else [stack(None, "#ffffff", 230, "behind")] if roomy else [stack(.68, "#ffffff", 190)], "overlay": "scrim"}; a1["layers"] = [{k: v for k, v in L.items() if v is not None} for L in a1["layers"]]
    if a.sub and a1["layers"][0]["type"] == "word": a1["layers"].append({"type": "stack", "y": .74, "at": -3, "lines": [{"text": a.sub, "size": 76, "color": "#ffffff"}]})
    a2 = {**base, "clip": clip, "in": at(1), "grade": "punch", "overlay": {"type": "scrim", "h": .62, "alpha": .9}, "layers": [stack(.68, "#ffffff", 200)]}
    a3 = {**base, "clip": clip, "in": at(2), "bg": paper, "person": {"scale": 1.0, "y": 1.0 + max(0, (.40 if len(two) > 1 or a.sub else .32) - head[1]) if head else 1.1, "outline": 12}, "layers": [stack(None, "dark" if light else "light", 210, "behind", tuck=.02)]}; a3["layers"] = [{k: v for k, v in L.items() if v is not None} for L in a3["layers"]]; S = [a1, a2, a3]
elif M: S = [{**base, "clip": clip, "in": at(k), "grade": g, "overlay": {"type": "scrim", "h": .7, "alpha": .85}, "layers": [stack(y, "#ffffff", 210)]} for k, (g, y) in enumerate((("punch", .66), ("film", .5), ("dark", .4)))]
else: S = [{**base, "bg": b, "person": {"hide": True}, "layers": [stack(.46, "dark" if light else "light", 240)]} for b in (paper, {"type": "aurora"}, {"type": "studio"} if light else {"type": "stage", "glow": "accent"})]
made = []
for k, s in enumerate(S):
    X = {**{q: v for q, v in E.items() if q not in ("scenes", "words", "second", "voice", "music", "sfx")}, "voice": "none", "grain": .25, "scenes": [s]}; f = root / f".cover{k}.json"; save(f, X); r = subprocess.run([sys.executable, str(HERE / "render.py"), str(f), "--stills", "0.9"], capture_output=True, text=True); f.unlink()
    if r.returncode: print(f"cover {k + 1} failed:", (r.stderr.strip().splitlines() or ["?"])[-1][:200]); continue
    o = out / f"cover_{k + 1}.jpg"; shutil.copy(next((root / "stills").glob("0*.jpg")), o); made.append(o)
if not made: raise SystemExit("no cover could be drawn")
tiles = []
for o in made:                                                                       # full cover, then the small 3:4 tile people really see
    im = cv2.imread(str(o)); h, w = im.shape[:2]; c = int(w * 4 / 3); y = (h - c) // 2; big = cv2.resize(im, (405, 720), interpolation=cv2.INTER_AREA); cv2.rectangle(big, (0, int(y * 720 / h)), (404, int((y + c) * 720 / h)), (0, 230, 255), 2); small = cv2.resize(im[y:y + c], (180, 240), interpolation=cv2.INTER_AREA); col = np.full((720, 200, 3), 245, np.uint8); col[60:300, 10:190] = small; tiles += [big, col]
cv2.imwrite(str(out / "sheet.jpg"), np.hstack(tiles)); print(f"{len(made)} covers -> {out}   LOOK at {out / 'sheet.jpg'}: yellow box = what the grid shows, small picture = real size on a phone")
