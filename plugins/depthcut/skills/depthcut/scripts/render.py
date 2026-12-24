"""python render.py edit.json --check                 list problems (hidden words, covered face, app-bar overlap, dead time)
python render.py edit.json --stills 0.5,2,4.2      look before you render (stills/*.jpg + stills/sheet.jpg)
python render.py edit.json --stills auto           two frames per scene + the middle of every transition
python render.py --list transitions|effects|icons|styles   names you can use
python render.py edit.json -o final.mp4            full render   (--draft = half size, much faster;  --from 3 --to 6 = only a part)
Scenes that did not change are reused, so a small correction renders in seconds."""
import argparse, base64, hashlib, json, math, os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sfx, tracker
from common import TAG_709
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent
GL = json.loads((SKILL / "assets/vendor/gl/transitions.json").read_text(encoding="utf-8")); VFX = json.loads((SKILL / "assets/vendor/vfx/effects.json").read_text(encoding="utf-8")); ICONS = json.loads((SKILL / "assets/icons/icons.json").read_text(encoding="utf-8"))
if len(sys.argv) > 1 and sys.argv[1] == "--list":                    # python render.py --list transitions | icons | styles | effects
    import re; k = (sys.argv[2:] or ["transitions"])[0]
    if k == "icons": print("\n".join(sorted(ICONS)))
    elif k == "styles": print("\n".join(sorted(q.stem for q in (SKILL / "styles").glob("*.json"))))
    elif k == "effects":
        js = [(HERE / f).read_text(encoding="utf-8") for f in ("layers.js", "effects.js")]; print("built in: blur, " + ", ".join(re.findall(r"(\w+):", re.search(r"const FXK = {(.*?)}", js[0])[1]))); print("light and lens: " + ", ".join(re.findall(r"^  (\w+)\(g, a", js[1], re.M))); g = {}; [g.setdefault(v["g"], []).append(n + (f" ({', '.join(q[1].lower() + q[2:] for q in v['p'] if q not in ('uSeed', 'uTime', 'uPhase', 'uAspect'))})" if v["p"] else "")) for n, v in sorted(VFX.items())]; [print(f"{a}: {', '.join(b)}") for a, b in sorted(g.items())]
    else: print("\n".join(f"{n}: {', '.join(v.get('g', []))}" + (f"  options {v['p']}" if v.get("p") else "") for n, v in sorted(GL.items())))
    sys.exit()
p = argparse.ArgumentParser(); p.add_argument("spec"); p.add_argument("-o", "--out", default="final.mp4"); p.add_argument("--stills"); p.add_argument("--check", action="store_true"); p.add_argument("--draft", action="store_true")
p.add_argument("--from", dest="t0", type=float, default=0); p.add_argument("--to", dest="t1", type=float); p.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) // 2))); p.add_argument("--fresh", action="store_true", help="render every scene again"); p.add_argument("--sound-only", action="store_true", help="only the finished sound, as .m4a"); p.add_argument("--part", help=argparse.SUPPRESS); a = p.parse_args()
path = pathlib.Path(a.spec).resolve(); root = path.parent; spec = json.loads(path.read_text(encoding="utf-8")); fps = spec.get("fps", 30); total = max(s["end"] for s in spec["scenes"])
def style_of(n):
    if not n: return {}
    f = next((q for q in (root / f"{n}.style.json", root / n, SKILL / "styles" / f"{n}.json") if q.is_file()), None)
    if not f: sys.exit(f"unknown style '{n}'. Available: " + ", ".join(sorted(q.stem for q in (SKILL / "styles").glob("*.json"))))
    return json.loads(f.read_text(encoding="utf-8"))
style = style_of(spec.get("style")); work = root / spec.get("work", "work"); clips = list(spec.get("clips", [])); meta = {}
names = set(clips) | {s["clip"] for s in spec["scenes"] if s.get("clip")} | {s["bg"]["clip"] for s in spec["scenes"] if isinstance(s.get("bg"), dict) and s["bg"].get("clip")} | {L[k] for s in spec["scenes"] for L in s.get("layers", []) if L["type"] in ("video", "device", "clone") for k in ("clip", "wipe") if L.get(k)} | {q["clip"] for s in spec["scenes"] if isinstance(s.get("bg"), dict) for q in s["bg"].get("panels", []) if isinstance(q, dict) and q.get("clip")}
for n in names:
    f = work / n / "meta.json"
    if not f.is_file(): sys.exit(f"clip '{n}' is not prepared. Run: python prep.py <file> --name {n}")
    meta[n] = json.loads(f.read_text())
first = clips[0] if clips else None; words = json.loads((root / spec["words"]).read_text(encoding="utf-8")) if spec.get("words") else []
tracker.attach(spec, meta, work, first)
if any(L["type"] == "wave" for s in spec["scenes"] for L in s.get("layers", [])):      # voice level, 30 per second, for the wave layer
    v = root / spec["voice"] if spec.get("voice") else pathlib.Path(meta[first]["source"]) if first else None; v = v if not v or v.is_absolute() or v.is_file() else root / v
    if v and v.is_file():
        import numpy as np; from common import audio; x = audio(v); o = 0 if spec.get("voice") or not first else int(meta[first].get("start", 0) * 16000); x = x[o:]; e = np.array([np.sqrt((x[i:i + 800] ** 2).mean()) for i in range(0, max(1, len(x) - 800), 533)]) if len(x) > 1600 else np.zeros(1); spec["env"] = np.round(np.clip(e / (np.percentile(e, 96) + 1e-6), 0, 1) ** .7, 3).tolist()
second = json.loads((root / spec["second"]).read_text(encoding="utf-8")) if spec.get("second") else []
payload = {"second": second, "spec": spec, "style": style, "meta": meta, "words": words, "first": first, "gl": {n: {k: v for k, v in q.items() if k != "src"} for n, q in GL.items()}, "vfx": {n: {"p": q["p"], "t": q["t"]} for n, q in VFX.items()}}
TYPES = {".js": "text/javascript", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".glsl": "text/plain"}
from urllib.parse import unquote
def serve(route):
    rel = unquote(route.request.url.split("http://dc.local/", 1)[1].split("?")[0])
    if rel == "": return route.fulfill(content_type="text/html", body='<meta charset="utf-8"><canvas id="c"></canvas><script src="engine.js"></script><script src="layers.js"></script><script src="effects.js"></script>')
    head, _, tail = rel.partition("/")
    if head in ("gl", "vfx", "icons"): t = GL.get(tail[:-5], {}).get("src") if head == "gl" else VFX.get(tail[:-5], {}).get("src") if head == "vfx" else ICONS.get(tail[:-4]); return route.fulfill(body=t, content_type="text/plain") if t else route.fulfill(status=404)
    base = {"assets": SKILL / "assets/fonts", "work": work, "user": root}.get(head); f = (base / tail).resolve() if base else HERE / (rel if rel in ("layers.js", "effects.js") else "engine.js")
    if base and not (f.is_relative_to(base.resolve()) and f.is_file()): return route.fulfill(status=404)
    route.fulfill(body=f.read_bytes(), content_type=TYPES.get(f.suffix.lower(), "application/octet-stream"))
def page_(pw):
    br = pw.chromium.launch(args=["--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]); pg = br.new_page(); pg.route("http://dc.local/**", serve); pg.goto("http://dc.local/"); pg.on("console", lambda m: None if "GL Driver" in m.text else print("page:", m.text)); pg.evaluate("p => init(p)", payload)
    return br, pg, lambda t: base64.b64decode(pg.evaluate("t => render(t)", t).split(",", 1)[1])
from playwright.sync_api import sync_playwright
if a.check or a.stills:
    with sync_playwright() as pw:
        br, pg, grab = page_(pw)
        if a.check: r = pg.evaluate("() => check()"); print("\n".join("- " + x for x in r) if r else "check: no problems found")
        if a.stills:
            d = root / "stills"; d.mkdir(exist_ok=True); [f.unlink() for f in d.glob("*.jpg")]
            if a.stills == "auto": ts = sorted({round(x, 2) for i, s in enumerate(spec["scenes"]) for x in ([s["start"] + .18] if i and s.get("transition", "cut") != "cut" else []) + [s["start"] + (s["end"] - s["start"]) * .45, s["end"] - .12]})
            else: ts = [float(x) for x in a.stills.split(",")]
            for t in ts: (d / f"{t:07.2f}.jpg").write_bytes(grab(t))
            import cv2, numpy as np
            im = []
            for f in sorted(d.glob("0*.jpg")): x = cv2.imread(str(f)); x = cv2.resize(x, (int(560 * x.shape[1] / x.shape[0]), 560), interpolation=cv2.INTER_AREA); cv2.rectangle(x, (0, 0), (84, 26), (0, 230, 255), -1); cv2.putText(x, f"{float(f.stem):.2f}", (6, 19), 0, .6, (0, 0, 0), 2); im.append(x)
            c = min(len(im), 6 if im[0].shape[1] < 500 else 3); im += [np.zeros_like(im[0])] * (-len(im) % c); cv2.imwrite(str(d / "sheet.jpg"), np.vstack([np.hstack(im[i:i + c]) for i in range(0, len(im), c)])); print("stills ->", d / "sheet.jpg")
        br.close()
    sys.exit()
def encode(jobs):
    """jobs = [(first frame, last frame, file)]; one browser does them all"""
    W, H = spec.get("size", [1080, 1920]); vf = ["-vf", (f"scale={W//2}:{H//2}:" if a.draft else "scale=") + "in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p", *TAG_709]; done = 0; todo = sum(q - p for p, q, _ in jobs)
    with sync_playwright() as pw:
        br, pg, grab = page_(pw)
        for i0, i1, out in jobs:
            tmp = pathlib.Path(out).with_suffix(f".{os.getpid()}.mp4"); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", *vf, "-c:v", "libx264", "-preset", "veryfast" if a.draft else "medium", "-crf", "25" if a.draft else "19", "-maxrate", "6M" if a.draft else "14M", "-bufsize", "12M" if a.draft else "28M", "-g", str(fps), "-video_track_timescale", "30000", str(tmp)], stdin=subprocess.PIPE)
            for i in range(i0, i1):
                ff.stdin.write(grab(i / fps)); done += 1
                if done % 60 == 0: print(f"  {done}/{todo} frames", flush=True)
            ff.stdin.close()
            if ff.wait(): sys.exit("ffmpeg failed")
            tmp.replace(out)
        br.close()
if a.part: encode([tuple(q) for q in json.loads(pathlib.Path(a.part).read_text())]); sys.exit()
def assets(o):                                                                       # files a scene uses: a changed picture means a new render
    if isinstance(o, dict): return [q for v in o.values() for q in assets(v)]
    if isinstance(o, list): return [q for v in o for q in assets(v)]
    if isinstance(o, str) and 4 < len(o) < 200 and "." in o:
        f = root / o
        try: return [(o, f.stat().st_mtime_ns)] if f.is_file() else []
        except OSError: return []
    return []
CODE = hashlib.md5(b"".join((HERE / f).read_bytes() for f in ("engine.js", "layers.js", "effects.js"))).hexdigest(); GLOBAL = {k: v for k, v in spec.items() if k not in ("scenes", "words", "second", "voice", "music", "musicStart", "musicVolume", "sfx", "sfxVolume", "sounds", "env", "work")}
blend = lambda k: 0 if not k or spec["scenes"][k].get("transition", "cut") == "cut" else math.ceil(spec["scenes"][k].get("transitionTime", .8) * fps) + 1      # frames in which the previous scene is still visible
up = lambda t: math.ceil(t * fps - 1e-4)                                                # first frame of a scene
def key(k, f0, f1):
    """same key = same pixels: the scene, what it shows, the words spoken in it, and the previous scene when they blend"""
    def face(j):
        s = spec["scenes"][j]; o = s["start"]; q = {x: y for x, y in s.items() if x not in ("start", "end")}; cl = s.get("clip") or first; q["_d"] = round(s["end"] - o, 2); q["in"] = round(s.get("in", 0 if s.get("clip") and s["clip"] != first else o), 2)
        q["_w"] = [[w["w"], round(w["start"] - o, 2), round(w["end"] - o, 2)] for w in words if w["end"] > o - 1.2 and w["start"] < s["end"] + 1.2] if any(L["type"] == "captions" for L in s.get("layers", [])) else 0; q["_s"] = [[w["text"], round(w["start"] - o, 2), round(w["end"] - o, 2)] for w in second if w["end"] > o and w["start"] < s["end"]] if q["_w"] else 0
        q["_c"] = [[c, (work / c / "meta.json").stat().st_mtime_ns] for c in sorted({cl, *[x for x in names if json.dumps(x) in json.dumps(s)]} - {None})]; q["_e"] = spec.get("env") and [spec["env"][int(o * 30):int(s["end"] * 30)]] if any(L["type"] == "wave" for L in s.get("layers", [])) else 0; return q
    s = spec["scenes"][k]; n = up(s["start"]); return hashlib.md5(json.dumps([CODE, GLOBAL, style, first, a.draft, k == 0, face(k), [face(k - 1), assets(spec["scenes"][k - 1])] if k and f0 < n + blend(k) else 0, f0 - n, f1 - n, abs(round(s["start"] * fps - n, 1)), assets(s), fps], sort_keys=True, default=str).encode()).hexdigest()[:18]
t1 = min(a.t1 or total, total); f0, f1 = round(a.t0 * fps), round(t1 * fps); out = pathlib.Path(a.out).resolve()
def sound(tmp, video):
    """voice, effects and music mixed to -14 LUFS, put under the picture"""
    print("sound effects:", sfx.write(spec, style, total, tmp / "fx.wav", root)); has = lambda f: bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip())
    voice = spec.get("voice"); vs = 0.0
    if voice is None and first and all(s.get("clip", first) != first or ("in" not in s and "speed" not in s) for s in spec["scenes"]): voice = os.path.relpath(pathlib.Path(meta[first]["source"]) if pathlib.Path(meta[first]["source"]).is_file() else root / meta[first]["source"], root); vs = meta[first].get("start", 0)
    inp = [*(["-i", str(video)] if video else ["-f", "lavfi", "-i", "color=s=16x16:r=5"]), "-ss", str(a.t0), "-i", str(tmp / "fx.wav")]; ch = [f"[1:a]volume={spec.get('sfxVolume', .75)}[fx]"]; mix = ["[fx]"]; k = 2
    if voice and (root / voice).is_file() and has(root / voice): inp += ["-ss", str(vs + a.t0), "-i", str(root / voice)]; ch.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=75,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=6:release=120:makeup=2,asplit=2[v][key]"); mix.append("[v]"); k += 1
    if spec.get("music"):
        inp += ["-stream_loop", "-1", "-ss", str(spec.get("musicStart", 0) + a.t0), "-i", str(root / spec["music"])]; vol = spec.get("musicVolume", .28 if "[v]" in mix else .7); ch.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},afade=t=out:st={max(0, t1 - a.t0 - 1):.2f}:d=1[m0]"); mix.append("[m]"); ch.append("[m0][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=280[m]" if "[v]" in mix else "[m0]anull[m]")
    elif "[v]" in mix: ch.append("[key]anullsink")
    ch.append("".join(mix) + f"amix=inputs={len(mix)}:duration=longest:normalize=0,loudnorm=I=-14:TP=-2:LRA=11,aresample=192000,alimiter=limit=0.70:level=0:attack=2:release=40,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(ch), *(["-map", "0:v", "-c:v", "copy"] if video else []), "-map", "[a]", "-t", f"{(f1 - f0) / fps:.3f}", "-c:a", "aac", "-b:a", "256k" if video else "64k", "-movflags", "+faststart", str(out)], check=True)
if a.sound_only:
    with tempfile.TemporaryDirectory() as tmp: sound(pathlib.Path(tmp), None)
    sys.exit()
cache = work / ".cache"; cache.mkdir(parents=True, exist_ok=True); parts = []; todo = []
for k, s in enumerate(spec["scenes"]):
    p0 = max(f0, up(s["start"])); p1 = f1 if k == len(spec["scenes"]) - 1 else min(f1, up(s["end"])); m = min(p1, max(p0, up(s["start"]) + blend(k))); m = p1 if p1 - m < 12 else m
    for g0, g1 in ((p0, m), (m, p1)):
        n = max(1, round((g1 - g0) / 75))
        for j in range(n):
            q0, q1 = g0 + (g1 - g0) * j // n, g0 + (g1 - g0) * (j + 1) // n
            if q1 > q0: f = cache / f"{key(k, q0, q1)}.mp4"; parts.append(f); (a.fresh or not f.is_file()) and f not in [t[2] for t in todo] and todo.append((q0, q1, f))
if len(parts) > len(todo): print(f"{len(parts) - len(todo)} of {len(parts)} pieces are unchanged and reused")
n = max(1, min(a.workers, len(todo), sum(q - p for p, q, _ in todo) // 30 or 1))
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    if todo:
        lots = [[] for _ in range(n)]; [min(lots, key=lambda l: sum(q - p for p, q, _ in l)).append((p, q, str(f))) for p, q, f in sorted(todo, key=lambda t: t[0] - t[1])]
        if n == 1: encode(lots[0])
        else:
            for i, l in enumerate(lots): (tmp / f"{i}.json").write_text(json.dumps(l))
            ps = [subprocess.Popen([sys.executable, __file__, str(path), *(["--draft"] if a.draft else []), "--part", str(tmp / f"{i}.json")]) for i in range(n)]
            if any([q.wait() for q in ps]): sys.exit("render failed")
    [os.utime(f) for f in parts]; old = sorted(cache.glob("*.mp4"), key=lambda f: -f.stat().st_mtime); [f.unlink() for f in old[600:]]
    (tmp / "l.txt").write_text("".join(f"file '{q.as_posix()}'\n" for q in parts)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"), "-c", "copy", str(tmp / "v.mp4")], check=True)
    sound(tmp, tmp / "v.mp4")
print("done ->", out)
