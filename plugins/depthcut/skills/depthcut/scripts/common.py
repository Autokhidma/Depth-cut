import json, os, pathlib, subprocess, sys, urllib.request
CACHE = pathlib.Path(os.environ.get("DEPTHCUT_CACHE", pathlib.Path.home() / ".depthcut"))
MODELS = {
    "rvm.onnx": "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx",
    "depth.onnx": "https://github.com/fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits.onnx",
}
def model(name):
    f = CACHE / name
    if not f.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"downloading {name} (first run only)...", flush=True)
        tmp = f.with_suffix(".part"); urllib.request.urlretrieve(MODELS[name], tmp); tmp.rename(f)
    return str(f)
def session(name):
    import onnxruntime as ort
    return ort.InferenceSession(model(name), providers=ort.get_available_providers())
def run(*cmd): subprocess.run([str(c) for c in cmd], check=True)
def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,pix_fmt,color_space,color_transfer,color_primaries,color_range:format=duration:stream_side_data=rotation", "-of", "json", str(f)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout); v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    w, h = v.get("width", 0), v.get("height", 0)
    rot = next((abs(int(x.get("rotation", 0))) for x in v.get("side_data_list", []) if "rotation" in x), 0)
    if rot in (90, 270): w, h = h, w
    return {"w": w, "h": h, "dur": float(d["format"].get("duration", 0)), "audio": any(s["codec_type"] == "audio" for s in d["streams"]), "hdr": {"arib-std-b67": "hlg", "smpte2084": "pq"}.get(v.get("color_transfer")), "wide": v.get("color_primaries") == "bt2020" or str(v.get("color_space", "")).startswith("bt2020"), "matrix": v.get("color_space"), "full": v.get("color_range") == "pc" or str(v.get("pix_fmt", "")).startswith("yuvj"), "rgb": str(v.get("pix_fmt", "")).startswith(("rgb", "bgr", "gbr", "arg", "pal"))}
def hdr_lut(kind):
    """3D table that turns phone HDR (HLG or PQ, BT.2020) into normal video: normal tones stay, only the brightest part is folded in"""
    import numpy as np
    f = CACHE / f"hdr-{kind}-2.cube"
    if f.exists(): return f
    CACHE.mkdir(parents=True, exist_ok=True); n = 41; g = np.linspace(0, 1, n); b, G, r = np.meshgrid(g, g, g, indexing="ij"); x = np.stack([r, G, b], -1).reshape(-1, 3)
    if kind == "hlg":
        a, bb, c = .17883277, .28466892, .55991073; lin = np.where(x <= .5, x ** 2 / 3, (np.exp((x - c) / a) + bb) / 12); y = lin @ [.2627, .6780, .0593]; nits = 1000 * lin * np.maximum(y, 1e-9)[:, None] ** .2
    else: m1, m2, c1, c2, c3 = .1593017578125, 78.84375, .8359375, 18.8515625, 18.6875; p = x ** (1 / m2); nits = 10000 * (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1)
    v = nits / 203 * 1.06; m = np.maximum(v.max(1, keepdims=True), 1e-9); k = .62; t = np.where(m <= k, m, k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k)))); v = v * t / m                 # white paper = 203 nits
    v = v @ np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]]).T; y = v @ [.2126, .7152, .0722]; low = v.min(1); s = np.where(low < 0, y / np.maximum(y - low, 1e-9), 1); v = y[:, None] + (v - y[:, None]) * s[:, None]
    v = np.clip(v, 0, 1) ** (1 / 2.4); tmp = f.with_suffix(".part"); tmp.write_text(f"LUT_3D_SIZE {n}\n" + "\n".join("%.5f %.5f %.5f" % tuple(q) for q in v) + "\n"); tmp.replace(f); return f
def to_rgb(info):
    """ffmpeg filters: any source -> correct RGB (right matrix, right range, HDR folded into normal video)"""
    if info.get("rgb"): return "format=rgb24"
    m = info.get("matrix"); m = "bt2020" if m and m.startswith("bt2020") or info.get("hdr") else "bt709" if m == "bt709" else "bt601" if m in ("smpte170m", "bt470bg") else "bt709" if min(info["w"], info["h"]) >= 700 else "bt601"; r = "full" if info.get("full") else "tv"
    if info.get("hdr"): return f"scale=in_color_matrix={m}:in_range={r}:out_range=full:flags=bicubic+accurate_rnd+full_chroma_int,format=gbrp10le,lut3d=file='{str(hdr_lut(info['hdr'])).replace(chr(92), '/').replace(':', chr(92) + ':')}':interp=tetrahedral,format=rgb24"
    return f"scale=in_color_matrix={m}:in_range={r}:out_range=full:flags=bicubic+accurate_rnd+full_chroma_int,format=rgb24"
TO_709 = "scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p"        # RGB -> video
TAG_709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
def plain(info): return not info.get("hdr") and not info.get("wide") and info.get("matrix") == "bt709" and not info.get("full")
def frames(f, info=None, start=0, dur=None, fps=None, size=None, vf=None, out=None):
    """yields RGB pictures (numpy) with correct colours; size=(w, h) for a fast small version, or your own vf plus the size it gives (out)"""
    import numpy as np
    info = info or probe(f); w, h = size or (info["w"], info["h"]); chain = ([f"fps={fps}"] if fps else []) + ([f"scale={w}:{h}:flags=area"] if size else []) + [to_rgb(info)] + ([vf, "format=rgb24"] if vf else [])
    p = subprocess.Popen(["ffmpeg", "-v", "fatal", "-ss", str(start), *(["-t", str(dur)] if dur else []), "-i", str(f), "-map", "0:v:0", "-vf", ",".join(chain), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); n = w * h * 3
    if out: w, h = out; n = w * h * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally: p.stdout.close(); p.kill(); p.wait()
def audio(f, sr=16000):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)
def levels(x, sr=16000, hop=.02):
    """loudness of the voice band in dB every 20 ms, and the level that separates speech from room noise"""
    import numpy as np
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); X[(f < 110) | (f > 5200)] = 0; v = np.fft.irfft(X, len(x)); n = int(sr * hop); m = max(1, len(v) // n)
    db = 10 * np.log10((v[:m * n].reshape(-1, n) ** 2).mean(1) + 1e-10); lo, hi = np.percentile(db, [8, 95]); return db, float(lo), float(hi), float(max(lo + 6, min(hi - 22, lo + .42 * (hi - lo))))
def speech_spans(x, sr=16000, gap=.18, least=.10):
    """[start, end] of every stretch of voice, pauses shorter than `gap` are bridged"""
    db, lo, hi, th = levels(x, sr); on = db > th; out = []; i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            a, b = i * .02, j * .02
            if out and a - out[-1][1] < gap: out[-1][1] = b
            elif b - a >= least: out.append([a, b])
            i = j
        else: i += 1
    return [[max(0, a - .03), b + .05] for a, b in out]
def stem(w):
    """lower case, no punctuation; Arabic without the glued-on article and small prepositions"""
    import re
    w = re.sub(r"[^\w%$€]", "", w.lower()); w = re.sub("[\u064b-\u0652]", "", w)
    if re.match("[\u0600-\u06ff]", w) and len(w) > 4: w = re.sub("^(وال|بال|فال|كال|لل|ال)", "", w) if len(w) > 4 else w
    return w
def about(word, keys):
    """does a word belong to an idea? keys are word beginnings; very short keys must match exactly"""
    w = stem(word); return any(w.startswith(k) if len(k) > 3 or "\u0600" <= k[0] <= "\u06ff" and len(k) > 2 else w in (k, k + "s") for k in map(stem, keys))
def load(f): return json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
def save(f, d): pathlib.Path(f).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
