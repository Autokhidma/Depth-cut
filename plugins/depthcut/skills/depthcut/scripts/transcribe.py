"""Word-level timestamps.  python transcribe.py talk.mp4 words.json [--lang en|fr|ar|darija|mixed|es|...]
no --lang         listens first: English, French and other European languages go to parakeet, anything with Arabic goes to the darija engine
darija (= mixed, ar)  Darija or Arabic with French and English inside, even in one sentence. Finds where the language changes, writes each part with
                  the model made for it, and takes the word times from a second model that hears every letter. 1.9 GB on first use
--engine light    same, from the small model alone (280 MB): more spelling mistakes, same times
--engine parakeet | whisper | whisper-offline    force one engine;  --model for whisper: base, small, medium, turbo, large-v3 or a path
--fix words.txt   lines like  "restorant = restaurant"  applied to the result (names, brands, places). words.txt next to the video is used by itself
Then read the text once and correct it:  python words.py sheet words.json"""
import argparse, difflib, os, pathlib, re, sys, tarfile, urllib.request
import numpy as np
from common import audio, levels, save, speech_spans, CACHE
CPU = max(1, min(4, os.cpu_count() or 2))
EURO = "en fr es it de pt nl pl cs sk sl hr bg da sv fi et lv lt hu ro el mt ru uk".split()
SCRIPT = lambda s: len(re.findall("[\u0600-\u06ff]", s)) - len(re.findall("[A-Za-z\u00c0-\u024f]", s))

def fetch(name, probe):
    d = CACHE / name
    if not (d / probe).exists():
        CACHE.mkdir(parents=True, exist_ok=True); print(f"downloading speech model {name.split('sherpa-onnx-')[-1][:28]} (first run only)...", flush=True)
        t = CACHE / f"{name[:40]}.tar.bz2"; urllib.request.urlretrieve(f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{name}.tar.bz2", t)
        with tarfile.open(t) as z: z.extractall(CACHE, filter="data")
        t.unlink()
    return d
def recog(kind, **o):
    import sherpa_onnx; R = sherpa_onnx.OfflineRecognizer
    if kind == "omni": d = fetch("sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-v2-int8-2026-02-05", "tokens.txt"); return R.from_omnilingual_asr_ctc(str(d / "model.int8.onnx"), str(d / "tokens.txt"), num_threads=CPU)
    if kind == "cohere": d = fetch("sherpa-onnx-cohere-transcribe-14-lang-int8-2026-04-01", "tokens.txt"); return R.from_cohere_transcribe(str(d / "encoder.int8.onnx"), str(d / "decoder.int8.onnx"), str(d / "tokens.txt"), num_threads=CPU, language=o["lang"])
    if kind == "parakeet": d = fetch("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", "tokens.txt"); return R.from_transducer(*[str(d / f"{x}.int8.onnx") for x in ("encoder", "decoder", "joiner")], str(d / "tokens.txt"), model_type="nemo_transducer", num_threads=CPU)
    m = o["model"]; d = fetch(f"sherpa-onnx-whisper-{m}", f"{m}-tokens.txt"); f = lambda k: str(next(q for q in (d / f"{m}-{k}.int8.onnx", d / f"{m}-{k}.onnx") if q.exists())); return R.from_whisper(f("encoder"), f("decoder"), str(d / f"{m}-tokens.txt"), language=o.get("lang") or "", num_threads=CPU)
def hear(r, x, pad=0.):
    s = r.create_stream(); z = np.zeros(int(16000 * pad), np.float32); s.accept_waveform(16000, np.concatenate([z, x, z]) if pad else x); r.decode_stream(s); return s.result
def blocks(x, longest=14., gap=.3):
    """speech between pauses, joined up to a comfortable length"""
    out = []
    for a, b in speech_spans(x, gap=gap):
        while b - a > longest: m = a + quietest(x, a + longest * .6, a + longest) - a; out.append([a, m]); a = m
        if out and a - out[-1][1] < .45 and min(b - a, out[-1][1] - out[-1][0]) < 1.1 and b - out[-1][0] < longest * .7: out[-1][1] = b
        else: out.append([a, b])
    return out
def quietest(x, a, b): i, j = int(a * 16000), int(b * 16000); s = x[i:j]; n = 800; e = [float((s[k:k + n] ** 2).mean()) for k in range(0, max(1, len(s) - n), 160)]; return a + (int(np.argmin(e)) * 160 + n / 2) / 16000

# ------------------------------------------------------------------ Darija, French and English in one breath
FOLD = str.maketrans({**dict.fromkeys("أإآ", "ا"), "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", **dict.fromkeys("éèêë", "e"), **dict.fromkeys("àâä", "a"), **dict.fromkeys("îï", "i"), "ô": "o", **dict.fromkeys("ùûü", "u"), "ç": "c"})
def plain(s): return re.sub("[\u064b-\u0652\u0640]", "", s.lower()).translate(FOLD)
def letters(q, off):
    """[(letter, time)] and the words the small model heard: [text, start, end]"""
    L = [(t, off + s) for t, s in zip(q.tokens, q.timestamps)]; W = []; cur = None
    for c, t in L:
        if not c.strip(): cur = None; continue
        if cur is None: cur = [c, t, t]; W.append(cur)
        else: cur[0] += c; cur[2] = t
    return L, W
def runs(W):
    """groups of words in one alphabet; a single short word inside the other language stays with its neighbours"""
    G = []
    for w in W:
        k = SCRIPT(w[0]) >= 0 if len(w[0]) > 2 else None                       # 1-2 letters say little
        if G and (k is None or G[-1]["ar"] == k): G[-1]["w"].append(w)
        else: G.append(dict(ar=True if k is None else k, w=[w]))
    span = lambda g: g["w"][-1][2] - g["w"][0][1]; n = lambda g: sum(len(w[0]) for w in g["w"])
    while len(G) > 1:
        i = min(range(len(G)), key=lambda j: span(G[j]) + .05 * n(G[j]))
        if span(G[i]) > .42 and n(G[i]) > 5: break
        j = i - 1 if i and (i + 1 == len(G) or n(G[i - 1]) >= n(G[i + 1])) else i + 1; a, b = sorted((i, j)); big = G[a] if n(G[a]) >= n(G[b]) else G[b]; G[a:b + 1] = [dict(ar=big["ar"], w=G[a]["w"] + G[b]["w"])]
        M = [G[0]]
        for g in G[1:]:
            if g["ar"] == M[-1]["ar"]: M[-1]["w"] += g["w"]
            else: M.append(g)
        G = M
    return G
def spelled(text, heard):
    """the big model drops the dots of ة and the hamza; where the small one heard the same word, keep its full spelling"""
    A, B = text.split(), heard.split(); full = lambda w: len(re.findall("[ةأإآؤئى]", w))
    for m in difflib.SequenceMatcher(None, [plain(w) for w in A], [plain(w) for w in B], autojunk=False).get_matching_blocks():
        for k in range(m.size):
            if full(B[m.b + k]) > full(A[m.a + k]): A[m.a + k] = B[m.b + k]
    return " ".join(A)
def timed(text, L, a, b):
    """put the heard letter times on the words of the better text"""
    words = [w for w in text.split() if re.search(r"\w", w)]; H = [(plain(c), t) for c, t in L if c.strip() and a - .05 <= t <= b + .05]
    if not words: return []
    A = "".join(c[:1] or " " for c, _ in H); own = []; B = ""
    for i, w in enumerate(words): p = re.sub(r"\W", "", plain(w)) or "x"; own += [(i, k) for k in range(len(p))]; B += p
    pos = [None] * len(B)
    for m in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
        for k in range(m.size): pos[m.b + k] = H[m.a + k][1]
    known = [i for i, p in enumerate(pos) if p is not None]; t0, t1 = (H[0][1], H[-1][1]) if H else (a, b); xs = [-1] + known + [len(B)]; ys = [t0 - .06] + [pos[i] for i in known] + [t1 + .06]; pos = np.interp(np.arange(len(B)), xs, ys); out = []; n = 0
    for i, w in enumerate(words): k = sum(1 for q, _ in own if q == i); out.append([w, float(pos[n]) - .05, float(pos[n + k - 1]) + .09]); n += k
    for p, q in zip(out, out[1:]): p[2] = min(max(p[2], p[1] + .06), max(q[1], p[1] + .06)); q[1] = max(q[1], p[1] + .06)
    return [dict(w=w, start=round(max(a - .02, s), 3), end=round(min(max(e, s + .08), b + .1), 3)) for w, s, e in out]
def darija(x, light=False, latin="fr"):
    omni = recog("omni"); B = blocks(x); heard = []
    for a, b in B: L, W = letters(hear(omni, x[int(a * 16000):int(b * 16000)]), a); heard.append((a, b, L, W))
    del omni; parts = []
    for a, b, L, W in heard:
        if not W: continue
        G = runs(W); edge = [a] + [quietest(x, max(p["w"][-1][1], p["w"][-1][2] - .06), q["w"][0][1] + .05) if q["w"][0][1] + .05 - p["w"][-1][2] + .06 > .06 else (p["w"][-1][2] + q["w"][0][1]) / 2 for p, q in zip(G, G[1:])] + [b]
        for i, g in enumerate(G): parts.append(dict(a=edge[i], b=edge[i + 1], ar=g["ar"], L=L, heard=" ".join(w[0] for w in g["w"]), last=i == len(G) - 1, first=i == 0))
    if not light:
        for ar in (True, False):                                                # one model in memory at a time
            P = [p for p in parts if p["ar"] == ar]
            if not P: continue
            r = recog("cohere", lang="ar" if ar else latin)
            for p in P: p["text"] = hear(r, x[int(p["a"] * 16000):int(p["b"] * 16000)], .15).text.strip()
            del r
    words = []
    for p in parts:
        t = p.get("text") or p["heard"]
        if len(t) < .35 * len(p["heard"]) and len(p["heard"]) > 12: t = p["heard"]                  # it skipped most of it
        if p["ar"]: t = spelled(t, p["heard"])
        if not p["ar"] and not p["last"]: t = re.sub(r"[.!?]+$", "", t)
        if not p["ar"] and not p["first"] and not re.match(r"[A-Z]{2}|I\b", t): t = t[:1].lower() + t[1:]
        words += timed(t, p["L"], p["a"], p["b"])
    return words

# ------------------------------------------------------------------ the other engines
def parakeet(x):
    r = recog("parakeet"); words = []
    for a, b in blocks(x, 26, .6):
        o = max(0, a - .1); q = hear(r, x[int(o * 16000):int((b + .2) * 16000)])
        for k, (tok, ts, du) in enumerate(zip(q.tokens, q.timestamps, q.durations)):
            if tok.startswith((" ", "\u2581")) or k == 0: words.append({"w": tok.strip(" \u2581"), "start": round(o + ts, 3), "end": round(o + ts + du, 3)})
            else: words[-1]["w"] += tok; words[-1]["end"] = round(o + ts + du, 3) if tok not in ".,?!;:" else words[-1]["end"]
    return [w for w in words if w["w"].strip(".,?!;: ")]
def whisper(video, lang, model):
    from faster_whisper import WhisperModel
    segs, info = WhisperModel(model, compute_type="int8").transcribe(video, language=lang, word_timestamps=True, vad_filter=True)
    return [{"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for s in segs for w in s.words]
def whisper_offline(x, lang, model):
    r = recog("whisper", lang=lang, model=model); omni = recog("omni"); words = []
    for a, b in blocks(x, 9): y = x[int(a * 16000):int(b * 16000)]; words += timed(hear(r, y).text, letters(hear(omni, y), a)[0], a, b)
    return words
def corrections(words, files):
    rules = []
    for f in files:
        for line in pathlib.Path(f).read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"): k, v = line.split("=", 1); rules.append((k.split(), v.split()))
    norm = lambda s: re.sub(r"[^\w]", "", plain(s)); n = 0
    for k, v in sorted(rules, key=lambda q: -len(q[0])):
        i = 0
        while k and i + len(k) <= len(words):
            if [norm(w["w"]) for w in words[i:i + len(k)]] == [norm(q) for q in k]:
                a, b = words[i]["start"], words[i + len(k) - 1]["end"]; end = (re.search(r"[.,!?؟،]+$", words[i + len(k) - 1]["w"]) or [""])[0]; words[i:i + len(k)] = [{"w": q + (end if j == len(v) - 1 else ""), "start": round(a + (b - a) * j / len(v), 3), "end": round(a + (b - a) * (j + 1) / len(v), 3)} for j, q in enumerate(v)]; n += 1; i += len(v)
            else: i += 1
    if n: print(n, "corrections from your word list")
    return words
def language(x):
    """listen to a few places: does anybody speak Arabic here?"""
    omni = recog("omni"); B = [q for q in blocks(x, 10) if q[1] - q[0] > 1] or blocks(x, 10); B = B[:: max(1, len(B) // 6)][:7]; T = [hear(omni, x[int(a * 16000):int(b * 16000)]).text for a, b in B]; ar = sum(len(re.findall("[\u0600-\u06ff]", t)) for t in T); return "darija" if ar > .12 * max(1, len("".join(T))) else None
def main():
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("video"); p.add_argument("out"); p.add_argument("--lang"); p.add_argument("--model"); p.add_argument("--latin", default="fr", help="language of the non-Arabic parts: fr (also hears English) or en"); p.add_argument("--fix")
    p.add_argument("--engine", default="auto", choices=["auto", "darija", "light", "whisper", "whisper-offline", "parakeet"]); a = p.parse_args(); x = audio(a.video); lang = (a.lang or "").lower(); eng = a.engine
    if eng == "auto":
        lang = lang or language(x) or "euro"; eng = "darija" if lang in ("darija", "mixed", "ar", "arabic", "dz") else "parakeet" if lang == "euro" or lang[:2] in EURO else "whisper"; print(f"language: {lang}, engine: {eng}")
    if eng in ("darija", "light"): words = darija(x, eng == "light", a.latin)
    elif eng == "parakeet": words = parakeet(x)
    elif eng == "whisper-offline": words = whisper_offline(x, lang[:2] if lang != "euro" else "", a.model or "base")
    else:
        try: words = whisper(a.video, lang[:2] or None, a.model or "large-v3-turbo")
        except Exception as e: print(f"whisper unavailable ({type(e).__name__}), using whisper-offline"); words = whisper_offline(x, lang[:2], a.model if a.model in ("tiny", "base", "small", "medium", "turbo") else "turbo")
    f = [q for q in (a.fix, pathlib.Path(a.video).parent / "words.txt", pathlib.Path(a.out).parent / "words.txt") if q and pathlib.Path(q).is_file()][:1]; words = corrections(words, f) if f else words
    save(a.out, words); print(len(words), "words ->", a.out); print(" ".join(w["w"] for w in words)); print("Check names, brands and numbers: python words.py sheet", a.out)
if __name__ == "__main__": main()
