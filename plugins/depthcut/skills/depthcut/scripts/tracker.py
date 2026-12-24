"""Local motion tracking: follows the exact part of the picture a layer is attached to ("track": true).
Called by render.py. Results are cached in work/<clip>/track-*.json"""
import hashlib, json, pathlib
import cv2, numpy as np
WID = 540
def region(L):
    if L.get("px") is not None: return [L["px"] - .10, L["py"] - .07, L["px"] + .10, L["py"] + .07]
    P = L.get("points") or ([L["from"], L["to"]] if isinstance(L.get("from"), list) and isinstance(L.get("to"), list) else None)
    if P: xs, ys = zip(*P); return [min(xs) - .03, min(ys) - .02, max(xs) + .03, max(ys) + .02]
    x, y, w = L.get("x", .5), L.get("y", .5) if isinstance(L.get("y", .5), (int, float)) else .3, L.get("width", .6); return [x - w / 2, y - .09, x + w / 2, y + .09]
def follow(folder, f0, f1, box, planar):
    """3x3 matrices (0..1 frame units) mapping positions in frame f0 to frames f0..f1"""
    fr = lambda i: folder / "frames" / f"{i+1:05d}.jpg"; mt = lambda i: folder / "matte" / f"{i+1:05d}.webp"
    a = cv2.imread(str(fr(f0)), 0); h = int(WID * a.shape[0] / a.shape[1]); S = np.array([WID, h], np.float32); person = json.loads((folder / "meta.json").read_text())["matte"] == "person"
    get = lambda i: cv2.resize(cv2.imread(str(fr(i)), 0), (WID, h), interpolation=cv2.INTER_AREA); prev = get(f0); M = np.eye(3); out = [np.eye(3)]; corners = np.float32([[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]]) * S; lost = 0
    for i in range(f0 + 1, f1 + 1):
        cur = get(i); quad = cv2.perspectiveTransform(corners[None], M)[0]; q = None
        for grow in (1, 1.6, 2.6, 4.5):                                              # widen the search only when the spot has no texture
            c = quad.mean(0); m = np.zeros((h, WID), np.uint8); cv2.fillConvexPoly(m, np.int32(c + (quad - c) * grow), 255)
            if person: al = cv2.imread(str(mt(i - 1)), -1)[:, :, 3]; m[cv2.dilate(cv2.resize(al, (WID, h)), np.ones((13, 13))) > 50] = 0
            q = cv2.goodFeaturesToTrack(prev, 160, .008, 5, mask=m)
            if q is not None and len(q) >= 14: break
        D = None
        if q is not None and len(q) >= 5:
            n, s1, _ = cv2.calcOpticalFlowPyrLK(prev, cur, q, None, winSize=(23, 23), maxLevel=4); b, s2, _ = cv2.calcOpticalFlowPyrLK(cur, prev, n, None, winSize=(23, 23), maxLevel=4)
            ok = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm(b - q, axis=2).ravel() < .6); A, B = q[ok], n[ok]
            if len(A) >= 5:
                if planar and len(A) >= 40: D, inl = cv2.findHomography(A, B, cv2.RANSAC, 1.0)
                else: D, inl = cv2.estimateAffinePartial2D(A, B, ransacReprojThreshold=1.0); D = None if D is None else np.vstack([D, [0, 0, 1]])
                if D is None or abs(np.linalg.det(D[:2, :2]) - 1) > .15: d = np.median((B - A)[:, 0], 0); D = np.float64([[1, 0, d[0]], [0, 1, d[1]], [0, 0, 1]])
        if D is None: lost += 1; D = np.eye(3)
        M = D @ M; M /= M[2, 2]; out.append(M.copy()); prev = cur
    K = np.diag([WID, h, 1.0]); Ki = np.linalg.inv(K); R = np.array([(Ki @ m @ K).ravel() for m in out])
    if len(R) > 7: k = np.array([1, 2, 3, 2, 1]) / 9; P = np.pad(R, ((2, 2), (0, 0)), "edge"); E = np.stack([np.convolve(P[:, j], k, "valid") for j in range(9)], 1); E[0] = R[0]; R = E
    return np.round(R, 7).tolist(), lost
def src_time(sc, t, first):
    u = t - sc["start"]; base = sc.get("in", 0 if sc.get("clip") and sc["clip"] != first else sc["start"]); sp = sc.get("speed", 1)
    if not isinstance(sp, dict): return base + u * sp
    r = sp["ramp"]; d = sc["end"] - sc["start"]; n = 40; s = 0
    for i in range(n):
        p = (i + .5) / n * u / d; v = r[-1][1]
        for a, b in zip(r, r[1:]):
            if p <= b[0]: k = min(1, max(0, (p - a[0]) / ((b[0] - a[0]) or 1))); v = a[1] + (b[1] - a[1]) * k * k * (3 - 2 * k); break
        s += v * u / n
    return base + s
def attach(spec, meta, work, first):
    for sc in spec["scenes"]:
        cl = sc.get("clip") or first
        for L in sc.get("layers", []):
            if not L.get("track") or not cl: continue
            fps, N = meta[cl]["fps"], meta[cl]["frames"]; idx = lambda t: max(0, min(N - 1, round(src_time(sc, t, first) * fps))); f0 = idx(sc["start"] + L.get("at", 0)); f1 = max(f0, idx(sc["end"]))
            box = region(L); planar = L["type"] in ("word", "slab", "polygon", "text", "counter", "image"); key = hashlib.md5(json.dumps([f0, f1, box, planar, meta[cl]["source"], N]).encode()).hexdigest()[:10]; f = work / cl / f"track-{key}.json"
            if f.is_file(): R = json.loads(f.read_text())
            else:
                R, lost = follow(work / cl, f0, f1, box, planar); f.write_text(json.dumps(R))
                if lost > .2 * len(R): print(f"note: weak track for {L['type']} \"{L.get('text','')}\" in {cl}: attach it to a spot with more detail")
            L["_trk"] = {"f0": f0, "m": R}
