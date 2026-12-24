"""Faces through a whole clip: who is where, when. Used for the crop that follows a person, the camera switch and the cover.
python faces.py talk.mp4      prints the people it finds"""
import pathlib, sys
import cv2, numpy as np
from common import frames, probe
VENDOR = pathlib.Path(__file__).resolve().parent.parent / "assets/vendor/face"
_det = None
def detect(bgr, small=.05):
    """[{x, y, w, h (0..1, x = centre, y = top), eyes, nose, mouth, yaw, score}] biggest first"""
    global _det
    if _det is None: sys.path.insert(0, str(VENDOR)); from detector import MTCNN; _det = MTCNN()
    h, w = bgr.shape[:2]
    try: B, P = _det.detect(bgr, min_face_size=max(20, h * small), thresholds=[.6, .7, .88])
    except Exception: return []
    out = []
    for b, p in zip(B, P):
        x0, y0, x1, y1 = map(float, b[:4]); e = max(1., p[1] - p[0]); out.append(dict(x=(x0 + x1) / 2 / w, y=y0 / h, w=(x1 - x0) / w, h=(y1 - y0) / h, yaw=float((p[2] - (p[0] + p[1]) / 2) / e), mouth=[float((p[3] + p[4]) / 2 / w), float((p[8] + p[9]) / 2 / h), float((p[4] - p[3]) / w)], pitch=float((p[7] - (p[5] + p[6]) / 2) / max(1., (p[8] + p[9]) / 2 - (p[5] + p[6]) / 2)), smile=float((p[4] - p[3]) / e), eyes=[[float(p[0] / w), float(p[5] / h)], [float(p[1] / w), float(p[6] / h)]], score=float(b[4])))
    return sorted(out, key=lambda q: -q["h"])
def open_eyes(gray, f):
    """how open the eyes are: an open eye has a tall dark iris, a closed one only a thin line"""
    h, w = gray.shape; v = []
    for x, y in f["eyes"]:
        r = f["h"] * h * .085; q = cv2.getRectSubPix(gray, (max(9, int(2.4 * r)), max(9, int(2 * r))), (x * w, y * h)).astype(np.float32); q = cv2.resize(q, (48, 40)); skin = np.percentile(q, 80) + 1; dark = np.clip(1 - q / skin, 0, 1); mid = dark[:, 14:34]; v.append(float(np.sort(mid.mean(1))[-16:].mean()))          # darkness that is tall, not just wide
    return float(np.mean(v))
def hist(bgr): return cv2.normalize(cv2.calcHist([cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 6, 6], [0, 180, 0, 256, 0, 256]), None, 1, 0, cv2.NORM_L1)
def tracks(video, start=0, dur=None, fps=6, width=640, info=None, keep=False, on=None):
    """people = [{id, t: [..], box: [..], size, share}], shots = times where the picture cuts, n = samples"""
    info = info or probe(video); W = min(width, info["w"]) // 2 * 2; H = int(W * info["h"] / info["w"]) // 2 * 2; live = []; done = []; shots = [0.]; ph = pg = None; ds = []; n = 0; pics = []
    if H > 960: W, H = int(960 * W / H) // 2 * 2, 960
    for i, rgb in enumerate(frames(video, info, start, dur, fps, (W, H))):
        im = rgb[:, :, ::-1].copy(); t = i / fps; n += 1; hh = hist(cv2.resize(im, (160, int(160 * H / W)))); g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (96, 96)); cut = False
        if ph is not None: c = 1 - cv2.compareHist(ph, hh, cv2.HISTCMP_INTERSECT); d = cv2.absdiff(pg, g).mean() / 255; cut = c > max(.32, 3.5 * np.median(ds or [0])) and d > .05; ds.append(c)
        ph, pg = hh, g; F = detect(im)
        if on: on(i, t, im, F)
        if keep: pics.append(im)
        if cut: shots.append(t); done += live; live = []
        used = set()
        for f in F:
            best = min((q for q in live if id(q) not in used), key=lambda q: abs(q["box"][-1]["x"] - f["x"]) + abs(q["box"][-1]["y"] - f["y"]) + .5 * abs(q["box"][-1]["h"] - f["h"]), default=None); far = .9 * max(f["w"], f["h"]) + .02
            if best and abs(best["box"][-1]["x"] - f["x"]) + abs(best["box"][-1]["y"] - f["y"]) < far * (1 + min(3, (t - best["t"][-1]) * 1.5)): best["t"].append(t); best["box"].append(f); used.add(id(best))
            else: q = dict(t=[t], box=[f]); live.append(q); used.add(id(q))
        done += [q for q in live if t - q["t"][-1] > 2.5]; live = [q for q in live if t - q["t"][-1] <= 2.5]
    done += live; done = [q for q in done if len(q["t"]) >= max(2, fps * .5)]
    for q in done: q["size"] = float(np.median([b["h"] for b in q["box"]])); q["share"] = len(q["t"]) / max(1, n); q["x"] = float(np.median([b["x"] for b in q["box"]]))
    done.sort(key=lambda q: -q["size"] * q["share"]); return dict(people=done, shots=shots, n=n, fps=fps, dur=n / fps, pics=pics)
if __name__ == "__main__":
    r = tracks(sys.argv[1]); print(len(r["shots"]), "shot(s)"); [print(f"person at x {q['x']:.2f}, face height {q['size']:.2f}, {q['t'][0]:.1f}-{q['t'][-1]:.1f}s, visible {q['share'] * 100:.0f}%") for q in r["people"]]
