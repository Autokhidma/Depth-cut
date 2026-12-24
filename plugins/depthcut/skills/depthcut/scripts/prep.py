"""Prepare a clip once; every render after that is fast.
python prep.py talk.mp4 --name main                 person cut-out + head position + camera track
python prep.py villa.mp4 --name villa --matte depth  words go behind the building, sky stays behind
python prep.py broll.mp4 --name broll --matte none   plain b-roll
The vertical crop follows the person by itself: it rests while they stay, glides when they walk, jumps only on a cut. Phone HDR becomes normal video with the right colours.
Options: --follow auto|left|right|off   --cropx 0.5 (fixed crop, 0 left .. 1 right)   --tight 1.2 (crop closer)   --vf "eq=gamma=1.2"   --fps 30   --start 2.0 --dur 6   --work work"""
import argparse, pathlib
import cv2, numpy as np
from common import session, frames as pictures, probe, save

p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("--name", default="main"); p.add_argument("--work", default="work")
p.add_argument("--fps", type=int, default=30); p.add_argument("--start", type=float, default=0); p.add_argument("--dur", type=float)
p.add_argument("--matte", choices=["person", "depth", "none"], default="person"); p.add_argument("--near", type=float, default=.10, help="depth mode: 0..1, higher = only very close things stay in front")
p.add_argument("--cropx", type=float); p.add_argument("--follow", choices=["auto", "left", "right", "off"], default="auto"); p.add_argument("--tight", type=float, default=1.0); p.add_argument("--size", default="1080x1920"); p.add_argument("--no-track", action="store_true"); p.add_argument("--vf", help="picture correction before anything else, e.g. the fix.vf that analyze.py suggests")
a = p.parse_args()
W, H = map(int, a.size.split("x")); info = probe(a.video)
out = pathlib.Path(a.work) / a.name; frames = out / "frames"; matte = out / "matte"
for d in (frames, matte):
    d.mkdir(parents=True, exist_ok=True)
    for f in d.iterdir(): f.unlink()

rvm = session("rvm.onnx") if a.matte == "person" else None
def rvm_run(bgr, rec):
    src = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None].astype(np.float32) / 255
    r = np.array([min(1.0, 512 / max(bgr.shape[:2]))], np.float32)
    fgr, pha, *rec = rvm.run(None, {"src": src, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": r})
    return fgr[0].transpose(1, 2, 0)[:, :, ::-1], pha[0, 0], rec
ZERO = [np.zeros((1, 1, 1, 1), np.float32)] * 4

# --- framing: a crop in the output shape that follows the person ------------
iw, ih = info["w"], info["h"]; ar = W / H
cw, ch = (int(ih * ar), ih) if iw / ih > ar else (iw, int(iw / ar)); cw, ch = int(cw / a.tight) // 2 * 2, int(ch / a.tight) // 2 * 2
sw = min(W, cw) // 2 * 2; sh = int(sw / ar) // 2 * 2; k = sw / cw; fw, fh = max(sw, round(iw * k)) // 2 * 2, max(sh, round(ih * k)) // 2 * 2      # the whole picture at crop scale
def body(ts):                                                                    # middle of the person where no face is visible
    if not rvm or not len(ts): return np.full(len(ts), np.nan)
    want = set(np.round(np.asarray(ts) * 6).astype(int)); out = {}; q = ZERO
    for i, f in enumerate(pictures(a.video, info, a.start, a.dur, 6, (384, int(384 * ih / iw) // 2 * 2))):
        _, pha, q = rvm_run(f[:, :, ::-1], q)
        if i in want: m = pha > .5; out[i] = np.nonzero(m)[1].mean() / m.shape[1] if m.mean() > .01 else np.nan
    return np.array([out.get(int(round(t * 6)), np.nan) for t in ts])
follow = None; cx = .5; cy = .5
if a.cropx is not None: cx = (cw / 2 + a.cropx * (iw - cw)) / iw
elif iw - cw > 8 and a.follow != "off" and a.matte == "person":
    import reframe
    ts, xs, shots, notes = reframe.path(a.video, info, a.start, a.dur, cw / iw, a.follow, body); [print("note:", q) for q in notes]; cx = float(np.median(xs))
    if np.ptp(xs) > .004: follow = (ts, xs, shots); print(f"crop follows the person ({np.ptp(xs) * iw / cw * 100:.0f}% of the crop width, {len(shots) - 1} cuts)")
if ih - ch > 8:                                                                  # tall source, wide output: keep the head in the upper part
    import faces
    y = [q["box"][len(q["box"]) // 2] for q in faces.tracks(a.video, a.start, min(a.dur or 6, 6), 2, info=info)["people"][:1]]; cy = float(np.clip(y[0]["y"] + y[0]["h"] / 2 + ch / ih * .12, ch / 2 / ih, 1 - ch / 2 / ih)) if y else .5
def window(i):
    x = cx
    if follow: t = i / a.fps; ts, xs, shots = follow; s0 = max([q for q in shots if q <= t + 1e-6] or [0]); s1 = min([q for q in shots if q > t + 1e-6] or [1e9]); m = (ts >= s0 - 1e-6) & (ts < s1 - 1e-6); x = float(np.interp(t, ts[m], xs[m])) if m.any() else cx
    return min(max(0., x * fw - sw / 2), fw - sw), min(max(0., cy * fh - sh / 2), fh - sh)
N = 0; crops = []
for i, rgb in enumerate(pictures(a.video, info, a.start, a.dur, a.fps, None, f"scale={fw}:{fh}:flags=lanczos" + (f",{a.vf}" if a.vf else ""), out=(fw, fh))):
    x, y = window(i); crops.append(round((x + sw / 2) / fw, 5))
    f = cv2.warpAffine(rgb, np.float32([[1, 0, -x], [0, 1, -y]]), (sw, sh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) if follow else rgb[int(y):int(y) + sh, int(x):int(x) + sw]
    cv2.imwrite(str(frames / f"{i + 1:05d}.jpg"), f[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); N += 1
files = sorted(frames.glob("*.jpg"))
if not N: raise SystemExit("no pictures in this part of the video")
if min(sw, sh) < 700: print(f"note: source is only {sw}x{sh} after the crop, it will look soft full screen")

# --- helpers ----------------------------------------------------------------
def head_box(al):
    m = al > .5; rows = m.mean(1); ys = np.nonzero(rows > .02)[0]
    if len(ys) < 10: return None
    top = ys[0]; widths = []; w0 = None
    for y in range(top, ys[-1]):
        xs = np.nonzero(m[y])[0]
        if len(xs) < 2: continue
        w = xs[-1] - xs[0]
        if len(widths) > 12 and w > 1.55 * np.median(widths[len(widths)//3:]): break
        widths.append(w)
        if len(widths) > .45 * m.shape[0]: break
    k = max(1, min(len(widths), int(1.25 * np.percentile(widths, 80))))
    xs = np.nonzero(m[top:top + k].any(0))[0]; band = m[top:top + max(1, k // 2)]
    c = np.nonzero(band)[1].mean()
    return [c / m.shape[1], top / m.shape[0], float(np.percentile(widths[:k], 85)) / m.shape[1], k / m.shape[0]]

depth = session("depth.onnx") if a.matte == "depth" else None
def disparity(bgr):
    x = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), (518, 518), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = depth.run(None, {depth.get_inputs()[0].name: x})[0].squeeze(); lo, hi = np.percentile(d, [1, 99])
    return np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)

rec = ZERO; heads = []; H_acc = np.eye(3); track = [H_acc.copy()]; prev = None; ema = None; every = 2 if N > 45 else 1
quality = []; pts_mask_prev = None; tw = 360; th = int(tw * sh / sw)
for i, f in enumerate(files):
    bgr = cv2.imread(str(f)); al = None
    if rvm:
        fgr, al, rec = rvm_run(bgr, rec); al = np.clip((al - .04) / .92, 0, 1)
        edge = ((al > .01) & (al < .97))[..., None]
        rgb = np.where(edge, np.clip(fgr * 255, 0, 255), bgr).astype(np.uint8)      # clean edge colour, no halo
        heads.append(head_box(al))
        cv2.imwrite(str(matte / (f.stem + ".webp")), np.dstack([rgb, (al * 255).astype(np.uint8)]), [cv2.IMWRITE_WEBP_QUALITY, 90])
    elif depth:
        if i % every == 0 or ema is None:
            d = disparity(bgr).astype(np.float32); ema = d if ema is None else .55 * d + .45 * ema
        m = np.clip((ema - a.near) / .06 + .5, 0, 1); m = cv2.resize(m, (sw, sh), interpolation=cv2.INTER_LINEAR)
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        if hasattr(cv2, "ximgproc"): m = cv2.ximgproc.guidedFilter(g, m, max(4, sw // 90), 1e-4)
        al = np.clip((m - .25) / .5, 0, 1)
        cv2.imwrite(str(matte / (f.stem + ".webp")), np.dstack([bgr, (al * 255).astype(np.uint8)]), [cv2.IMWRITE_WEBP_QUALITY, 90])
    if not a.no_track:                                                             # camera motion from the background only
        gray = cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), (tw, th))
        bgm = np.full((th, tw), 255, np.uint8)
        if rvm: bgm[cv2.dilate(cv2.resize(al, (tw, th)), np.ones((15, 15))) > .2] = 0
        if prev is not None:
            q = cv2.goodFeaturesToTrack(prev, 300, .01, 7, mask=pts_mask_prev); M = None
            if q is not None and len(q) >= 12:
                n, st, _ = cv2.calcOpticalFlowPyrLK(prev, gray, q, None, winSize=(21, 21), maxLevel=3)
                back, st2, _ = cv2.calcOpticalFlowPyrLK(gray, prev, n, None, winSize=(21, 21), maxLevel=3)
                ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm(back - q, axis=2).ravel() < .7)
                quality.append(int(ok.sum()))
                if ok.sum() >= 12 and np.median(np.linalg.norm((n - q)[ok], axis=2)) > .2:       # below that the camera is still
                    if ok.sum() >= 80: M, inl = cv2.findHomography(q[ok], n[ok], cv2.RANSAC, 1.5)
                    else:
                        M, inl = cv2.estimateAffinePartial2D(q[ok], n[ok], ransacReprojThreshold=1.5); M = None if M is None else np.vstack([M, [0, 0, 1]])
                    if M is not None and (inl.mean() < .5 or abs(np.linalg.det(M) - 1) > .2): M = None
            if M is not None: H_acc = M @ H_acc; H_acc /= H_acc[2, 2]
            track.append(H_acc.copy())
        prev, pts_mask_prev = gray, bgm
    if i % 60 == 0: print(f"{a.name}: {i}/{N}", flush=True)

meta = {"fps": a.fps, "frames": N, "matte": a.matte, "w": sw, "h": sh, "source": str(pathlib.Path(a.video)), "start": a.start, "hdr": info["hdr"], "crop": [round(cw / iw, 5), round(ch / ih, 5), round(cy, 5)], "cropx": crops if follow else crops[:1]}
good = [i for i, h in enumerate(heads) if h]
if good:
    A = np.array([np.interp(range(N), good, [heads[i][k] for i in good]) for k in range(4)]).T
    k = np.hanning(13); k /= k.sum(); A = np.stack([np.convolve(np.pad(A[:, j], 6, "edge"), k, "valid") for j in range(4)], 1)
    meta["head"] = np.round(A, 4).tolist()
if not a.no_track:
    D = np.diag([tw, th, 1.0])                                                       # store in 0..1 frame units
    meta["trackPoints"] = int(np.median(quality)) if quality else 0
    if meta["trackPoints"] < 25: print(f"note: weak camera track ({meta['trackPoints']} points). Fine for a locked-off camera; avoid \"track\" layers if the camera moves.")
    meta["track"] = [np.round((np.linalg.inv(D) @ M @ D).ravel(), 7).tolist() for M in track]
save(out / "meta.json", meta); print(f"done: {out} ({N} frames, {N/a.fps:.1f}s)")
