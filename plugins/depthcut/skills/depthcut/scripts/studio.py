"""Adjust an edit by hand: play it, drag things, change words, sizes, colours, times, transitions, style.
python studio.py export edit.json -o preview.html      ONE file that opens in any browser, phone too (small pictures, real layout and sound). Send it to the user, or publish it as a private page.
                                                       They press "Copy changes" and paste the text into the chat
python studio.py apply edit.json changes.txt           puts those changes into edit.json (keeps edit.before.json), then render again: only changed scenes are rendered
python studio.py open edit.json [--port 8765]          full quality on this computer, with a Save button"""
import argparse, base64, hashlib, json, math, pathlib, re, shutil, subprocess, sys, tempfile
import cv2, numpy as np
from common import load, save
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent
def js(): return "\n;\n".join((HERE / f).read_text(encoding="utf-8") for f in ("engine.js", "layers.js", "effects.js"))
safe = lambda s: s.replace("</script", "<\\/script")
def strings(o): return [q for v in (o.values() if isinstance(o, dict) else o) for q in strings(v)] if isinstance(o, (dict, list)) else [o] if isinstance(o, str) else []
def style(root, n): f = next((q for q in (root / f"{n}.style.json", root / n, SKILL / "styles" / f"{n}.json") if q.is_file()), None); return load(f) if f else {}
def gather(edit):
    path = pathlib.Path(edit).resolve(); root = path.parent; E = load(path); work = root / E.get("work", "work"); every = {s for s in strings(E["scenes"])} | set(E.get("clips", [])); clips = [c for c in sorted(every) if (work / c / "meta.json").is_file()]; meta = {c: load(work / c / "meta.json") for c in clips}; first = (E.get("clips") or [None])[0]
    sys.path.insert(0, str(HERE)); import tracker; tracker.attach(E, meta, work, first); G = load(SKILL / "assets/vendor/gl/transitions.json"); V = load(SKILL / "assets/vendor/vfx/effects.json")
    D = dict(file=path.name, key=hashlib.md5(path.read_bytes()).hexdigest()[:10], spec=E, words=load(root / E["words"]) if E.get("words") else [], second=load(root / E["second"]) if E.get("second") else [], meta=meta, first=first, style=style(root, E.get("style")), styles={f.stem: load(f) for f in sorted((SKILL / "styles").glob("*.json"))}, gl={n: {k: v for k, v in q.items() if k != "src"} for n, q in G.items()}, vfx={n: dict(p=q["p"], t=q["t"]) for n, q in V.items()}); D["styles"].setdefault(E.get("style"), D["style"]); return path, root, work, E, D, G, V
def mix(path, out): subprocess.run([sys.executable, str(HERE / "render.py"), str(path), "--sound-only", "-o", str(out)], check=True, capture_output=True)
def used(spec, meta, clip, first):
    """which source frames of a clip the edit really shows"""
    import tracker; n = set(); fps = meta[clip]["fps"]
    for s in spec["scenes"]:
        for q in [s, *([{**s, "clip": s["bg"]["clip"], "in": s["bg"].get("in", 0), "speed": s["bg"].get("speed", 1)}] if isinstance(s.get("bg"), dict) and s["bg"].get("clip") else [])]:
            if (q.get("clip") or first) == clip: a, b = tracker.src_time(q, s["start"], first), tracker.src_time(q, s["end"], first); n |= set(range(int(min(a, b) * fps) - 8, int(max(a, b) * fps) + 9))
        if any(L["type"] in ("video", "device", "clone") and clip in strings(L) for L in s.get("layers", [])) or isinstance(s.get("bg"), dict) and clip in strings(s["bg"].get("panels", [])): n |= set(range(meta[clip]["frames"]))
    return {i for i in n if 0 <= i < meta[clip]["frames"]}
def export(a):
    path, root, work, E, D, G, V = gather(a.edit); F = {}; uri = lambda b, t: f"data:{t};base64," + base64.b64encode(b).decode(); need = {c: used(E, D["meta"], c, D["first"]) for c in D["meta"]}; secs = sum(len(v) / D["meta"][c]["fps"] for c, v in need.items()); pf, wide = next(((f, w) for f, w in ((12, 360), (10, 360), (10, 300), (8, 300), (8, 252), (6, 252), (5, 216)) if secs * f * w * w * .20 < a.mb * 1e6), (4, 200)); size = 0
    for c, m in D["meta"].items():
        step = m["fps"] / pf; n = int(m["frames"] / step); pick = [min(m["frames"] - 1, round(i * step)) for i in range(n)]; h = int(wide * m["h"] / m["w"]) // 2 * 2; keep = {i for i, p in enumerate(pick) if any(q in need[c] for q in range(int(p - step), int(p + step) + 1))}
        for i in keep:
            im = cv2.resize(cv2.imread(str(work / c / "frames" / f"{pick[i] + 1:05d}.jpg")), (wide, h), interpolation=cv2.INTER_AREA); b = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 66])[1].tobytes(); F[f"work/{c}/frames/{i + 1:05d}.jpg"] = uri(b, "image/jpeg"); size += len(b); mt = work / c / "matte" / f"{pick[i] + 1:05d}.webp"
            if m["matte"] != "none" and mt.is_file(): b = cv2.imencode(".webp", cv2.resize(cv2.imread(str(mt), -1), (wide, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 45])[1].tobytes(); F[f"work/{c}/matte/{i + 1:05d}.webp"] = uri(b, "image/webp"); size += len(b)
        for k in ("head", "track", "hands"):
            if m.get(k): m[k] = [m[k][min(len(m[k]) - 1, p)] for p in pick]
        m.pop("cropx", None); lo = min(keep) if keep else 0; m["fps"], m["frames"] = pf, n
        for s in E["scenes"]:
            for L in s.get("layers", []):
                if L.get("_trk") and (s.get("clip") or D["first"]) == c: t = L["_trk"]; L["_trk"] = dict(f0=round(t["f0"] / step), m=[t["m"][min(len(t["m"]) - 1, round(j * step))] for j in range(max(1, int(len(t["m"]) / step)))])
    for s in sorted(set(strings(E["scenes"]))):
        f = root / s
        if re.search(r"\.(png|jpe?g|webp)$", s, re.I) and f.is_file():
            for g in (f, f.with_name(re.sub(r"\.\w+$", ".depth.png", f.name))):
                if g.is_file(): im = cv2.imread(str(g), -1); k = min(1, 720 / max(im.shape[:2])); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); F["user/" + g.relative_to(root).as_posix()] = uri(cv2.imencode(".webp", im, [cv2.IMWRITE_WEBP_QUALITY, 72])[1].tobytes(), "image/webp")
        t = work / s / "turn"
        if t.is_dir():
            for g in sorted(t.glob("*.webp")): F[f"work/{s}/turn/{g.name}"] = uri(cv2.imencode(".webp", cv2.resize(cv2.imread(str(g), -1), (320, 320), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 60])[1].tobytes(), "image/webp")
    for f in (SKILL / "assets/fonts").glob("*.woff2"): F["assets/" + f.name] = uri(f.read_bytes(), "font/woff2")
    I = load(SKILL / "assets/icons/icons.json"); src = json.dumps(E["scenes"]); names = {s for s in strings(E["scenes"]) if s in I} | {q for q in re.findall(r"'([a-z0-9-]+)'", js()) if q in I}; [F.__setitem__(f"icons/{n}.svg", I[n]) for n in names]; tr = {s.get("transition", "cut").replace("gl:", "") for s in E["scenes"]} | {"WhipPan", "WhipTilt", "DefocusBlur", "LightLeak", "FilmBurn2", "GlassShatter", "PrismSplit", "KineticBands", "PortalDive", "CrossZoom", "Mosaic"}; tr &= set(G); [F.__setitem__(f"gl/{n}.glsl", G[n]["src"]) for n in tr]; [F.__setitem__(f"vfx/{n}.glsl", q["src"]) for n, q in V.items()]; D["gl"] = {n: D["gl"][n] for n in tr}; D["glnames"] = sorted(tr)
    with tempfile.TemporaryDirectory() as tmp: s = pathlib.Path(tmp) / "s.m4a"; mix(path, s); D["audio"] = uri(s.read_bytes(), "audio/mp4")
    D["embedded"] = True; shim = """window.DC=%s;const FILES_=%s;const OF=window.fetch?.bind(window);window.fetch=async(u,o)=>{const k=String(u);if(k in FILES_)return new Response(FILES_[k]);if(/^(gl|vfx|icons)\\//.test(k))return new Response('',{status:404});return OF(u,o)};const OI=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get(){return OI.get.call(this)},set(v){let k=v;if(!(k in FILES_)&&/^work\\/.*\\/\\d+\\.\\w+$/.test(k)){const m=/^(.*\\/)(\\d+)(\\.\\w+)$/.exec(k);for(let d=1;d<400;d++){for(const s of[-d,d]){const q=m[1]+String(+m[2]+s).padStart(5,'0')+m[3];if(q in FILES_){k=q;d=1e9;break}}}}OI.set.call(this,FILES_[k]??v)}});const OFF=window.FontFace;window.FontFace=function(n,s,d){const m=/url\\((.*?)\\)/.exec(s);return new OFF(n,m&&FILES_[m[1]]?`url(${FILES_[m[1]]})`:s,d)};""" % (json.dumps(D, ensure_ascii=False, separators=(",", ":")), json.dumps(F, ensure_ascii=False, separators=(",", ":")))
    html = (SKILL / "assets/studio/studio.html").read_text(encoding="utf-8").replace("/*DATA*/", safe(shim)).replace("/*ENGINE*/", safe(js())); out = pathlib.Path(a.out); out.write_text(html, encoding="utf-8"); print(f"{out} ({out.stat().st_size / 1e6:.1f} MB, {pf} pictures per second, {wide} px wide; the final render stays full quality)")
def apply(a):
    path = pathlib.Path(a.edit).resolve(); E = load(path); t = pathlib.Path(a.changes).read_text(encoding="utf-8") if pathlib.Path(a.changes).is_file() else a.changes; C = json.loads(t[t.index("{"):t.rindex("}") + 1]); key = hashlib.md5(path.read_bytes()).hexdigest()[:10]
    if C.get("key") and C["key"] != key: print("note: edit.json changed after this preview was made; check that the scene numbers still fit")
    shutil.copy(path, path.with_suffix(".before.json")); n = 0
    def put(o, s):
        for k, v in s.items(): o.pop(k, None) if v is None else o.__setitem__(k, v)
    if C.get("style"): E["style"] = C["style"]; n += 1
    for s in C.get("scenes", []):
        sc = E["scenes"][s["i"]]; put(sc, s.get("set", {})); n += len(s.get("set", {}))
        for l in s.get("layers", []): put(sc["layers"][l["i"]], l.get("set", {})); n += 1
        gone = {l["i"] for l in s.get("layers", []) if l.get("remove")}; sc["layers"] = [L for j, L in enumerate(sc["layers"]) if j not in gone]
    if C.get("words") and E.get("words"): f = path.parent / E["words"]; W = load(f); [W[w["i"]].__setitem__("w", w["w"]) for w in C["words"]]; save(f, W); n += len(C["words"])
    save(path, E); print(f"{n} changes applied to {path.name}. Now: python render.py {path.name} --check, then render")
def serve(a):
    import http.server, threading, webbrowser
    path, root, work, E, D, G, V = gather(a.edit); I = load(SKILL / "assets/icons/icons.json"); tmp = tempfile.TemporaryDirectory(); s = pathlib.Path(tmp.name) / "s.m4a"; mix(path, s); D["audio"] = "/sound"; D["glnames"] = sorted(G); page = (SKILL / "assets/studio/studio.html").read_text(encoding="utf-8").replace("/*DATA*/", safe("window.DC=" + json.dumps(D, ensure_ascii=False))).replace("/*ENGINE*/", safe(js())).encode(); types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2"}
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def send(self, b, t="text/plain", c=200): self.send_response(c); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            from urllib.parse import unquote
            u = unquote(self.path.split("?")[0]).lstrip("/"); h, _, t = u.partition("/")
            if not u: return self.send(page, "text/html; charset=utf-8")
            if u == "sound": return self.send(s.read_bytes(), "audio/mp4")
            if h == "gl": return self.send(G.get(t[:-5], {}).get("src", "").encode()) if t[:-5] in G else self.send(b"", c=404)
            if h == "vfx": return self.send(V[t[:-5]]["src"].encode()) if t[:-5] in V else self.send(b"", c=404)
            if h == "icons": return self.send(I[t[:-4]].encode()) if t[:-4] in I else self.send(b"", c=404)
            base = {"work": work, "user": root, "assets": SKILL / "assets/fonts"}.get(h); f = (base / t).resolve() if base else None
            self.send(f.read_bytes(), types.get(f.suffix.lower(), "application/octet-stream")) if f and f.is_relative_to(base.resolve()) and f.is_file() else self.send(b"", c=404)
        def do_POST(self):
            if self.path != "/save" or self.headers.get("Origin", f"http://127.0.0.1:{a.port}") not in (f"http://127.0.0.1:{a.port}", f"http://localhost:{a.port}"): return self.send(b"", c=403)
            b = self.rfile.read(int(self.headers["Content-Length"])); f = root / "changes.json"; f.write_bytes(b); self.send(f.name.encode()); print(f"changes saved: {f}\nNext: python studio.py apply {path.name} changes.json", flush=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), H); url = f"http://127.0.0.1:{a.port}"; print(f"open {url}   (Ctrl+C to stop)", flush=True); a.quiet or threading.Timer(.5, webbrowser.open, [url]).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
if __name__ == "__main__":
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); q = p.add_subparsers(dest="do", required=True); x = q.add_parser("export"); x.add_argument("edit"); x.add_argument("-o", "--out", default="preview.html"); x.add_argument("--mb", type=float, default=7, help="size of the pictures inside"); x = q.add_parser("apply"); x.add_argument("edit"); x.add_argument("changes"); x = q.add_parser("open"); x.add_argument("edit"); x.add_argument("--port", type=int, default=8765); x.add_argument("--quiet", action="store_true"); a = p.parse_args(); dict(export=export, apply=apply, open=serve)[a.do](a)
