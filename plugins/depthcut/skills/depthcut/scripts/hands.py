"""Finds the speaker's hands in a prepared clip, so graphics can sit in a palm or follow a pointing finger.
python hands.py main [--work work]        run after prep.py; prints WHEN each gesture happens, so you can time a graphic to it
Then in edit.json, on any layer:  "follow":"hand"  (the most active hand)   "hand:left" / "hand:right" (as seen on screen)   "finger" (index tip)
   "x","y" become an offset from the hand (-.12 = higher); default sits just above the palm. The layer fades while the hand is away.
Gestures: open (flat palm), point, fist, pinch, thumb, count1-count5, both (two open hands apart: put the graphic between them with "follow":"hands")"""
import argparse, base64, json, pathlib, tarfile, urllib.request
import numpy as np
from common import load, save, CACHE
URL = "https://registry.npmjs.org/@mediapipe/hands/-/hands-0.4.1675469240.tgz"
def files():
    d = CACHE / "mphands"
    if not (d / "package/hands.js").exists(): CACHE.mkdir(parents=True, exist_ok=True); print("downloading the hand model (13 MB, first run only)...", flush=True); t = CACHE / "h.tgz"; urllib.request.urlretrieve(URL, t); tarfile.open(t).extractall(d, filter="data"); t.unlink()
    return d / "package"
PAGE = """<meta charset=utf-8><script src="/h/hands.js"></script><script>
let H, R; async function init(){H=new Hands({locateFile:f=>'/h/'+f});H.setOptions({maxNumHands:2,modelComplexity:1,minDetectionConfidence:.45,minTrackingConfidence:.45});H.onResults(r=>{R=r});await H.initialize()}
async function look(u){const i=new Image();i.src=u;await i.decode();const c=document.createElement('canvas'),k=Math.min(1,960/Math.max(i.width,i.height));c.width=i.width*k;c.height=i.height*k;c.getContext('2d').drawImage(i,0,0,c.width,c.height);R=null;await H.send({image:c});return (R.multiHandLandmarks||[]).map((l,n)=>({s:(R.multiHandedness[n]||{}).score||0,l:l.map(p=>[p.x,p.y])}))}</script>"""
def gesture(P, ar):
    """which fingers are stretched; P = 21 points in 0..1 of the frame, ar = height / width"""
    Q = np.array(P) * [1, ar]; d = lambda a, b: float(np.linalg.norm(Q[a] - Q[b])); size = max(1e-6, d(0, 9)); up = [d(0, t) > 1.22 * d(0, m) and d(0, t) > 1.05 * d(0, t - 1) for t, m in ((8, 5), (12, 9), (16, 13), (20, 17))]; th = d(4, 17) > 1.12 * d(3, 17) and d(4, 5) > .55 * size
    if d(4, 8) < .32 * size and sum(up[1:]) >= 2: return "pinch"
    if sum(up) == 4: return "open" if th else "count4"
    if up[0] and not any(up[1:]): return "point" if not th else "count2"
    if not any(up): return "thumb" if th and Q[4][1] < Q[3][1] - .15 * size else "fist"
    return f"count{sum(up) + th}"
def main():
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("clip"); p.add_argument("--work", default="work"); a = p.parse_args(); d = pathlib.Path(a.work) / a.clip; meta = load(d / "meta.json"); F = sorted((d / "frames").glob("*.jpg")); ar = meta["h"] / meta["w"]; root = files(); T = {".js": "text/javascript", ".wasm": "application/wasm"}
    from playwright.sync_api import sync_playwright
    def serve(r):
        u = r.request.url.split("http://dc.local/", 1)[1].split("?")[0]
        if not u: return r.fulfill(content_type="text/html", body=PAGE)
        f = root / u[2:] if u.startswith("h/") else d / "frames" / u[2:]; r.fulfill(body=f.read_bytes(), content_type=T.get(f.suffix, "application/octet-stream" if u.startswith("h/") else "image/jpeg")) if f.is_file() else r.fulfill(status=404)
    raw = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]); g = b.new_page(); g.route("http://dc.local/**", serve); g.goto("http://dc.local/"); g.evaluate("init()")
        step = 1 if len(F) < 150 else 2                                             # long clips: every second frame, the rest is interpolated
        for i, f in enumerate(F):
            raw.append(g.evaluate("u=>look(u)", f"/f/{f.name}") if i % step == 0 else [])
            if i % 60 == 0: print(f"hands: {i}/{len(F)}", flush=True)
        b.close()
    # ---- two steady tracks (left and right on screen), small gaps bridged, smoothed
    N = len(raw); tr = [[None] * N, [None] * N]; last = [None, None]
    for i, R in enumerate(raw):
        H = [dict(p=np.array(q["l"])) for q in R if q["s"] > .5]
        for h in H: h["c"] = h["p"][[0, 5, 9, 13, 17]].mean(0)
        if len(H) == 2 and np.linalg.norm(H[0]["c"] - H[1]["c"]) < .04: H = H[:1]
        known = [k for k in (0, 1) if last[k] and i - last[k][0] < meta["fps"] * .6]
        if len(H) == 2: H.sort(key=lambda h: h["c"][0]); o = (0, 1) if len(known) < 2 or sum(np.linalg.norm(H[k]["c"] - last[k][1]) for k in (0, 1)) <= sum(np.linalg.norm(H[k]["c"] - last[1 - k][1]) for k in (0, 1)) else (1, 0); put = list(zip(o, H))
        elif H: h = H[0]; k = min(known, key=lambda k: np.linalg.norm(h["c"] - last[k][1])) if known else int(h["c"][0] > (meta["head"][min(i, len(meta["head"]) - 1)][0] if meta.get("head") else .5)); put = [(k, h)]
        else: put = []
        for k, h in put: tr[k][i] = h; last[k] = (i, h["c"])
    out = []; K = np.hanning(9)[1:-1]; K /= K.sum()
    for k in (0, 1):
        ix = [i for i in range(N) if tr[k][i]]; row = [None] * N
        if len(ix) > 3:
            V = np.array([[*tr[k][i]["c"], *tr[k][i]["p"][8], *tr[k][i]["p"][12], float(np.linalg.norm((tr[k][i]["p"][0] - tr[k][i]["p"][9]) * [1, ar]))] for i in ix]); A = np.stack([np.interp(range(N), ix, V[:, j]) for j in range(7)], 1); A = np.stack([np.convolve(np.pad(A[:, j], 3, "edge"), K, "valid") for j in range(7)], 1); near = np.min(np.abs(np.arange(N)[:, None] - np.array(ix)[None]), 1); G = {i: gesture(tr[k][i]["p"], ar) for i in ix}
            for i in range(N):
                j = min(ix, key=lambda q: abs(q - i)) if near[i] else i; win = [G[q] for q in range(i - 3, i + 4) if q in G] or [G[j]]
                if near[i] <= meta["fps"] * .3: row[i] = [*np.round(A[i], 4).tolist(), max(set(win), key=win.count)]
        out.append(row)
    meta["hands"] = [[out[0][i], out[1][i]] for i in range(N)]; save(d / "meta.json", meta); fps = meta["fps"]; seen = np.mean([bool(out[0][i] or out[1][i]) for i in range(N)]); print(f"hands visible {seen * 100:.0f}% of the time")
    for k, name in ((0, "left"), (1, "right")):
        i = 0
        while i < N:
            q = out[k][i]; j = i
            while j < N and out[k][j] and q and out[k][j][7] == q[7]: j += 1
            if q and j - i > fps * .3: print(f"  {i / fps:6.2f}-{j / fps:6.2f}s  {name:<5} {q[7]:<7} at x {q[0]:.2f} y {q[1]:.2f}")
            i = max(j, i + 1)
if __name__ == "__main__": main()
