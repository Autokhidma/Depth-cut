"""Study a clip before touching it: picture, person, light, colours, sound, speech, best hook, bad takes. Then recommend an edit.
python analyze.py talk.mp4 [--words words.json] [--lang ar] [-o analysis] [--kind talk] [--topic money]
Writes analysis/report.json (everything), analysis/words.json, analysis/questions.json (the 10 questions) and analysis/sheet.jpg (LOOK at it).
--kind talk|interview|agent|screen|place|food|product|montage|words   say what it is if the guess is wrong; same for --topic"""
import argparse, colorsys, difflib, json, math, pathlib, re, subprocess, sys, tempfile
import cv2, numpy as np
from common import about, audio, levels, load, probe, save, session, speech_spans, stem, to_rgb
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; BRAIN = SKILL / "brain"
r2 = lambda v, n=2: round(float(v), n)
hexc = lambda rgb: "#%02X%02X%02X" % tuple(int(max(0, min(255, round(float(c))))) for c in rgb)
norm = lambda s: re.sub(r"[^\w%$€]", "", s.lower())

# ------------------------------------------------------------------ picture
def look(path, info):
    """every ~1/8 s: light, colour, sharpness, movement; and where the shots change"""
    cap = cv2.VideoCapture(str(path)); fps = cap.get(cv2.CAP_PROP_FPS) or 30; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); step = max(1, round(fps / 8)); S = []; i = 0; pg = ph = None; k = 200 / max(info["w"], info["h"], 1)
    while cap.grab():
        if i % step == 0:
            ok, f = cap.retrieve()
            if not ok: break
            s = cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); h = cv2.normalize(cv2.calcHist([hsv], [0, 1, 2], None, [12, 6, 6], [0, 180, 0, 256, 0, 256]), None, 1, 0, cv2.NORM_L1)
            big = cv2.cvtColor(f if f.shape[1] <= 960 else cv2.resize(f, (960, int(f.shape[0] * 960 / f.shape[1])), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
            d = dict(t=i / fps, lum=g.mean() / 255, lo=np.percentile(g, 3) / 255, hi=np.percentile(g, 97) / 255, sat=hsv[..., 1].mean() / 255, sharp=cv2.Laplacian(big, cv2.CV_64F).var(), edges=(cv2.Canny(g, 60, 140) > 0).mean(), dx=0., dy=0., diff=0., cut=0.)
            if pg is not None:
                (dx, dy), conf = cv2.phaseCorrelate(np.float32(pg), np.float32(g)); d["diff"] = cv2.absdiff(pg, g).mean() / 255; d["cut"] = 1 - cv2.compareHist(ph, h, cv2.HISTCMP_INTERSECT)
                if conf > .12: d["dx"], d["dy"] = dx / g.shape[1], dy / g.shape[0]
            S.append(d); pg, ph = g, h
        i += 1
    cap.release(); dur = i / fps if i else info["dur"]
    c = np.array([s["cut"] for s in S]); df = np.array([s["diff"] for s in S]); med = np.median(c) if len(c) else 0; cuts = [S[j]["t"] for j in range(1, len(S)) if c[j] > max(.30, med * 4) and df[j] > max(.045, np.median(df) * 3)]
    cuts = [t for j, t in enumerate(cuts) if j == 0 or t - cuts[j - 1] > .3]; edges = [0.] + [r2(t) for t in cuts] + [r2(dur)]
    return S, fps, dur, [[a, b] for a, b in zip(edges, edges[1:]) if b - a > .05]

def light(path, info, folder):
    """small copy with correct colours (phone HDR folded into normal video): everything below reads this one"""
    f = pathlib.Path(folder) / "small.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-map", "0:v:0", "-vf", f"scale='min(960,iw)':-2:flags=area,{to_rgb(info)},scale=out_color_matrix=bt601:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-colorspace", "smpte170m", str(f)], check=True); return f

def grab(path, times):
    cap = cv2.VideoCapture(str(path)); out = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000 * t); ok, f = cap.read(); out.append(f if ok else None)
    cap.release(); return out

def people(frames):
    """person mask + faces on a few frames"""
    rvm = session("rvm.onnx"); Z = [np.zeros((1, 1, 1, 1), np.float32)] * 4; det = None
    try: sys.path.insert(0, str(SKILL / "assets/vendor/face")); from detector import MTCNN; det = MTCNN()
    except Exception as e: print("face detector unavailable:", type(e).__name__)
    out = []
    for f in frames:
        if f is None: out.append(None); continue
        k = min(1, 720 / max(f.shape[:2])); s = cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); src = cv2.cvtColor(s, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None].astype(np.float32) / 255
        _, pha, *_ = rvm.run(None, {"src": src, "r1i": Z[0], "r2i": Z[1], "r3i": Z[2], "r4i": Z[3], "downsample_ratio": np.array([min(1., 512 / max(s.shape[:2]))], np.float32)}); m = pha[0, 0]; h, w = m.shape; F = []
        if det is not None:
            try: B, P = det.detect(s, min_face_size=max(24, h * .05), thresholds=[.6, .7, .88])
            except Exception: B, P = [], []
            for b, p in zip(B, P):
                x0, y0, x1, y1 = b[:4]; eye = max(1, p[1] - p[0]); F.append(dict(x=(x0 + x1) / 2 / w, y=y0 / h, w=(x1 - x0) / w, h=(y1 - y0) / h, yaw=float((p[2] - (p[0] + p[1]) / 2) / eye), px=(y1 - y0) / k, score=float(b[4])))
        out.append(dict(img=s, mask=m, cover=float((m > .5).mean()), faces=sorted(F, key=lambda q: -q["h"])))
    return out

def kmeans(px, k):
    if len(px) < 60: return []
    px = np.float32(px[np.random.default_rng(3).choice(len(px), min(6000, len(px)), False)]); lab = cv2.cvtColor(np.uint8(px)[None], cv2.COLOR_BGR2LAB)[0].astype(np.float32)
    _, lb, c = cv2.kmeans(lab, k, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS); n = np.bincount(lb.ravel(), minlength=k); bgr = cv2.cvtColor(np.uint8(np.clip(c, 0, 255))[None], cv2.COLOR_LAB2BGR)[0]
    return [(hexc(bgr[i][::-1]), r2(n[i] / n.sum())) for i in np.argsort(-n)]
rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
lumi = lambda h: sum(k * (c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4) for k, c in zip((.2126, .7152, .0722), rgb(h)))
contrast = lambda a, b: (max(lumi(a), lumi(b)) + .05) / (min(lumi(a), lumi(b)) + .05)
satur = lambda h: colorsys.rgb_to_hls(*rgb(h))[2] * (1 - abs(2 * colorsys.rgb_to_hls(*rgb(h))[1] - 1))
def readable(c, wall, want=2.7):
    """same hue, lighter or darker until it can be read on the wall"""
    h, l, s = colorsys.rgb_to_hls(*rgb(c)); d = -.03 if lumi(wall) > .22 else .03; s = min(.9, s * 1.15)
    while contrast(hexc([255 * q for q in colorsys.hls_to_rgb(h, l, s)]), wall) < want and .08 < l < .92: l += d
    return hexc([255 * q for q in colorsys.hls_to_rgb(h, l, s)])

# ------------------------------------------------------------------ sound
def listen(path, info):
    if not info["audio"]: return None, None
    x = audio(path)
    if len(x) < 8000 or np.abs(x).max() < 1e-3: return x, dict(silent=True)
    db, lo, hi, th = levels(x); on = db > th; sp = speech_spans(x); e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "a:0", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; find = lambda k: (lambda m: float(m[-1]) if m else None)(re.findall(k + r":\s*(-?[\d.]+)", e))
    quiet = x[: len(db) * 320].reshape(-1, 320)[~on].ravel(); hum = 0.; flat = 1.
    if len(quiet) > 16000: P = np.abs(np.fft.rfft(quiet[:16000 * 8] * np.hanning(len(quiet[:16000 * 8])))) ** 2; f = np.fft.rfftfreq(len(quiet[:16000 * 8]), 1 / 16000); band = lambda a, b: P[(f >= a) & (f < b)].mean() + 1e-20; hum = 10 * math.log10((band(48, 52) + band(98, 102)) / (band(60, 90) + band(110, 140))); q = P[(f > 200) & (f < 4000)]; flat = float(np.exp(np.log(q + 1e-20).mean()) / q.mean())
    f0 = []
    for a, b in sp:
        for i in range(int(a * 16000), int(b * 16000) - 640, 1600):
            w = x[i:i + 640]; w = w - w.mean() if len(w) else np.zeros(640); c = np.correlate(w, w, "full")[639:]
            if len(c) < 240 or c[0] < 1e-3: continue
            k = 40 + int(np.argmax(c[40:230])); c[k] / c[0] > .45 and f0.append(16000 / k)
    st = 12 * np.log2(np.array(f0) / np.median(f0)) if len(f0) > 12 else np.zeros(1); st = st[np.abs(st) < 9]
    return x, dict(silent=False, lufs=find("I"), peak=find("Peak"), snr=r2(hi - lo, 1), clipped=r2((np.abs(x) > .985).mean() * 100, 3), hum=r2(hum, 1), bed=bool(hi - lo < 16 and flat < .25), pitch=r2(np.median(f0), 0) if f0 else 0, melody=r2(st.std()), voice=r2(sum(b - a for a, b in sp) / (len(x) / 16000)), spans=[[r2(a), r2(b)] for a, b in sp], swing=r2(db[on].std() if on.any() else 0, 1))

# ------------------------------------------------------------------ words
STOP = dict(en="the and is to of you i it that in this for a we they he she my your are was not have with on be do".split(), fr="le la les et est de des un une je tu il elle nous vous que qui pas pour dans ce sur avec mais c'est du au en ne se".split())
GREET = r"^(hi|hey|hello|welcome|what'?s up|good (morning|evening)|guys|bonjour|salut|coucou|bienvenue|السلام|مرحبا|اهلا|أهلا|واش راكم|صباح الخير|مساء الخير|today (i|we)|in this video|so today|aujourd'?hui (on|je|nous)|dans cette vid|اليوم|ليوم)"
POW = r"\b(stop|never|secret|nobody|no one|mistake|truth|lose|lost|losing|why|how|only|free|worst|best|wrong|instead|imagine|problem|jamais|personne|erreur|vérité|perd\w*|pourquoi|comment|seul|gratuit|pire|meilleur|imagine|problème)\b|لا أحد|أبدا|خطأ|غلط|سر |لماذا|علاش|كيفاش|كيف|تخسر|خسر|مشكل|حذاري|ما ?كاش|حتى واحد|باطل|بلاش|مجان|الحقيقة|وحدك|ما ?تدير"
CTA = r"\b(follow|subscribe|comment|link in|click|book|send me|dm me|call|visit|sign up|download|message me|abonne\w*|commente\w*|envoie\w*|envoyez|contacte\w*|appel\w*|réserve\w*|cliqu\w*)\b|تابع|اتصل|راسل|أرسل|ارسل|اكتب|ابعث|أبعث|بعثلي|كومونت|عيطلي|كليكي|أبوني|لينك"
def read(W, snd):
    text = " ".join(w["w"] for w in W); ar = len(re.findall(r"[\u0600-\u06ff]", text)); low = [norm(w["w"]) for w in W]; lang = "ar" if ar > len(text) * .3 else max(STOP, key=lambda k: sum(w in STOP[k] for w in low))
    drop = set(); why = []; i = 0
    while i < len(low):                                                                # the same words said twice: keep the last try
        hit = next((n for n in range(min(12, (len(low) - i) // 2), 1, -1) if low[i:i + n] == low[i + n:i + 2 * n] and (n > 2 or W[i + n]["start"] - W[i + n - 1]["end"] > .3)), 0)
        if hit: drop |= set(range(i, i + hit)); why.append([i, i + hit - 1, "said again right after"]); i += hit
        else: i += 1
    sents = []; cur = []; dots = sum(bool(re.search(r"[.?!؟]$", w["w"])) for w in W); plain = dots * 24 <= len(W); far = 1.15 if not plain else float(np.clip(np.percentile([max(0, b["start"] - a["end"]) for a, b in zip(W, W[1:])] or [0], 88), .16, .5)); most = 14 if plain else 26      # no full stops (Arabic, Darija): the longer pauses decide, also after the cut
    for i, w in enumerate(W):
        cur.append(i); nx = W[i + 1] if i + 1 < len(W) else None
        if not nx or re.search(r"[.?!؟]$", w["w"]) and len(cur) > 1 or nx["start"] - w["end"] > far or len(cur) > most or i + 1 in drop and i not in drop or i in drop and i + 1 not in drop: sents.append(cur); cur = []
    for a, b in zip(sents, sents[1:]):                                                 # a sentence started again in other words
        A, B = [low[i] for i in a], [low[i] for i in b]; n = min(len(A), len(B), 6)
        if n >= 3 and a[0] not in drop and (A[:4] == B[:4] or difflib.SequenceMatcher(None, A, B[:len(A) + 1]).ratio() > .78) and W[b[0]]["start"] - W[a[-1]]["end"] > .15: drop |= set(a); why.append([a[0], a[-1], "same sentence started again"])
    cues = load(BRAIN / "cues.json"); rows = []
    for s in sents:
        t = " ".join(W[i]["w"] for i in s); l = t.lower(); a, b = W[s[0]]["start"], W[s[-1]]["end"]; n = len(s); tags = [c["idea"] for c in cues if any(about(W[i]["w"], c["words"]) for i in s)]
        num = bool(re.search(r"\d", t)) or bool(re.search(r"\b(two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|fifty|hundred|thousand|million|deux|trois|cinq|dix|vingt|cent|mille)\b|عشر|عشرين|مئة|مية|ألف|الف|مليون|خمس|ثلاث|اربع|سبع|ثمن|تسع|زوج", l)); hook = (2.4 if num else 0) + (1.4 if re.search(r"[?؟]", t) else 0) + 1.4 * min(2, len(re.findall(POW, l))) + (.8 if re.search(r"\b(you|your|vous|votre|tu|ton)\b", l) else 0) + (1 if 5 <= n <= 14 else -1.5 if n > 20 else -1 if n < 4 else 0) - (3.2 if re.search(GREET, l) else 0) - (1.6 if re.search(r"^(so|and|then|but|by then|he|she|it|this|that|they|et|donc|alors|il|elle|ça)\b", l) else 0) - (1.8 if re.search(CTA, l) else 0)
        rows.append(dict(words=[s[0], s[-1]], start=r2(a), end=r2(b), text=t, hook=r2(hook, 1), number=num, cta=bool(re.search(CTA, l)), greeting=bool(re.search(GREET, l)), show=tags[:3], drop=s[0] in drop))
    talk = sum(w["end"] - w["start"] for w in W); wpm = 60 * len(W) / max(1, talk + .12 * len(W)); sp = (snd or {}).get("spans") or []; gaps = [[a[1], b[0]] for a, b in zip(sp, sp[1:]) if b[0] - a[1] > .4]; fill = [i for i, w in enumerate(low) if w in {"um", "uh", "uhm", "umm", "erm", "hmm", "euh", "heu", "ben", "bah"}]
    lex = dict(money="money price sale revenue client customer profit business order argent vente chiffre بيع نبيع زبون كليان دراهم سومة ربح", property="house villa apartment property rent agent listing maison appartement immobilier بيت شقة عقار دار كراء برطمة قطعة", food="restaurant food eat menu kitchen pizza burger coffee manger cuisine مطعم مطاعم أكل ماكلة كوزينة قهوة بيتزا", tech="app software code automation system website data application site logiciel تطبيق برنامج نظام سيستام موقع", ai="ai robot chatgpt claude agent automation ia ذكاء", fashion="dress style fashion wear outfit robe mode tenue", beauty="skin hair makeup salon beauty peau cheveux beauté جمال", health="health body sleep doctor pain gym santé corps sommeil صحة", motivation="dream success discipline goal fear life rêve succès vie نجاح حياة", history="war king century empire history ancient guerre roi siècle histoire تاريخ", education="learn course study student teach apprendre cours étudiant تعلم قراية دراسة جامعة", story="told story remember childhood years histoire souvenir قصة")
    top = {k: sum(any(w.startswith(stem(q)) for q in v.split()) for w in map(stem, low) if len(w) > 2) for k, v in lex.items()}; top = [k for k, v in sorted(top.items(), key=lambda q: -q[1]) if v][:3]
    return dict(lang=lang, wpm=r2(wpm, 0), words=len(W), sentences=rows, pauses=gaps, fillers=fill, repeats=why, drop=",".join(f"{a}-{b}" for a, b, _ in sorted(why)), topics=top)

# ------------------------------------------------------------------ decide
def decide(a, R):
    P, S, T, V = R["person"], R["sound"], R["speech"], R["picture"]; talk = bool(T and T["words"] > 8); face = P["seen"]
    if a.kind: kind = a.kind
    elif talk and face > .45: kind = "interview" if P["faces"] > 1 or (abs(P["yaw"]) > .33 and P["yawing"] > .6) else "talk"
    elif V["edges"] > .12 and V["still"] and face < .2 and V["flat"] > .35: kind = "screen"
    elif face > .45: kind = "montage"
    elif V["camera"] == "moving" and V["edges"] > .05: kind = "place"
    elif V["still"] and not talk: kind = "product"
    else: kind = "explain" if talk else "montage"
    e = .5
    if talk: e = float(np.clip(.45 * (T["wpm"] * (1.4 if T["lang"] == "ar" else 1) - 120) / 85 + .25 * (S["melody"] - 1.4) / 2.6 + .15 * (S["swing"] - 4) / 6 + .15 * min(1, V["motion"] * 14), 0, 1))
    elif V["motion"]: e = float(np.clip(V["motion"] * 16 + len(R["shots"]) / max(1, R["file"]["dur"]) * .8, .1, 1))
    topics = [a.topic] if a.topic else (T or {}).get("topics", []); topics += {"place": ["travel", "property"], "food": ["food"], "product": ["product"]}.get(kind, []); I = load(BRAIN / "styles.json"); rank = []
    for n, s in I.items():
        lo, hi = s["energy"]; v = (3 if kind in s["kinds"] else -2) + sum((1.3, .8, .5)[min(j, 2)] for j, t in enumerate(topics) if t in s["topics"]) + (1.2 if lo <= e <= hi else -4 * min(abs(e - lo), abs(e - hi))) + (0 if s["room"] == "any" else 1 if s["room"] == V["room"] else -1.2)
        if n == "couture" and P["clothes"] and satur(P["clothes"]) > .28: v += .9
        if n == "tonal" and V["accent_room"] and satur(V["accent_room"]) > .3: v += .8
        if n == "wide" and P["faces"] > 1: v += .8
        if P["seen"] > .3 and P["top"] < .06 and n in ("luxe", "couture", "tonal", "neon", "noir"): v -= .6                # no room above the head
        rank.append((r2(v), n))
    rank.sort(reverse=True); top = [rank.pop(0)]                                          # three real alternatives, not three versions of one idea
    while len(top) < 3: rank.sort(key=lambda q: -(q[0] - 1.1 * sum(I[q[1]]["play"] == I[t[1]]["play"] for t in top) - .5 * sum(I[q[1]]["room"] == I[t[1]]["room"] != "any" for t in top))); top.append(rank.pop(0))
    rank = top; pick = [dict(style=n, score=v, why=I[n]["why"], type=I[n]["type"], playbook=I[n]["play"]) for v, n in rank[:3]]; s = I[pick[0]["style"]]
    st = load(SKILL / "styles" / f"{pick[0]['style']}.json"); wall = P["wall"] or (V["palette"][0][0] if V["palette"] else "#808080"); src = next((c for c in (P["clothes"], V["accent_room"]) if c and satur(c) > .24), None); theme = {}
    if src and pick[0]["style"] in ("couture", "tonal", "press", "editorial", "luxe", "keynote", "neon"): theme["accent"] = readable(src, "#EFE9DD" if pick[0]["style"] == "editorial" else wall)
    scene = [1.3, 1.9] if e > .66 else [1.7, 2.5] if e > .33 else [2.2, 3.4]; cut = dict(pace="tight" if e > .66 else "natural" if e > .33 else "calm", drop=(T or {}).get("drop", ""))
    if talk:
        ok = [q for q in T["sentences"] if not q["drop"]]; best = sorted(ok, key=lambda q: -q["hook"])[:3]; R["hooks"] = best; first = next((q for q in ok), None)
        if best and first and best[0] is not first and best[0]["hook"] - first["hook"] > 1.2: cut["hook"] = f"{best[0]['words'][0]}-{best[0]['words'][1]}"
        cut["greeting"] = ",".join(f"{q['words'][0]}-{q['words'][1]}" for q in ok if q["greeting"])
    warn = []; fix = {}; f = R["file"]; w916 = min(f["w"], f["h"] * 9 / 16)
    if w916 < 700: warn.append(f"soft picture: only {int(w916)} px wide after a vertical crop. Prefer cards, frames or a smaller speaker over full screen")
    if f.get("hdr"): warn.append("phone HDR video: autocut and prep turn it into normal video by themselves, nothing to do")
    if P["face_light"] and P["face_light"] < .40: g = min(1.45, math.log(P["face_light"]) / math.log(.50)); fix["vf"] = f"eq=gamma={g:.2f}:saturation=1.05"; warn.append(f"the face is dark ({P['face_light']:.2f}); lift it with prep.py --vf \"{fix['vf']}\"")
    if V["blown"] > .3: warn.append("highlights are burned out; avoid white cards right after this shot")
    if V["shake"] > .0045: fix["stabilize"] = True; warn.append("shaky camera: use autocut.py --stabilize")
    if P["seen"] > .4 and P["top"] < .07: warn.append(f"little room above the head ({P['top'] * 100:.0f}%): use sides, stack at chest height, or a smaller speaker (person.scale) instead of a tall word behind the head")
    if P["busy"] > .11: warn.append("the wall behind is busy: darken it (grade) or put words in a colour box so they stay readable")
    if S and not S.get("silent"):
        if not talk: S = dict(S, snr=99, hum=0, clipped=0, bed=False); warn.append("no speech, but the clip has sound: listen to it, keep it only if it is wanted (natural sound) and licensed (music)")
        if S["snr"] < 24: fix["clean"] = True; warn.append(f"noisy sound (voice only {S['snr']:.0f} dB above the room): use autocut.py --clean")
        if S["hum"] > 9: fix["clean"] = True; warn.append("electric hum: autocut.py --clean removes it")
        if S["clipped"] > .02: warn.append("the voice is distorted in the loudest moments; that cannot be repaired, keep effects away from it")
        if S["bed"]: warn.append("music or loud noise seems to be under the voice already: do not add another track, and cut only on pauses")
    if not talk and kind in ("talk", "interview"): warn.append("no speech found: check that the clip has its sound")
    return dict(kind=kind, energy=r2(e), topics=topics[:3], styles=pick, playbook=pick[0]["playbook"], fonts=st["fonts"], captions=s["captions"], theme=theme, transitions=s["tr"], music=dict(mood=s["music"][0], bpm=s["music"][1]), sfx=s["sfx"], scene=scene, cut=cut, fix=fix), warn

# ------------------------------------------------------------------ the ten questions
def ask(R):
    D, T, dur = R["plan"], R["speech"], R["file"]["dur"]; short = lambda s, n=44: s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"; talk = T and T["words"] > 8; net = sum(q["end"] - q["start"] for q in T["sentences"] if not q["drop"]) if talk else dur; O = lambda l, d="": {"label": l, "description": d} if d else {"label": l}
    who = {"property": ["People looking to buy", "Owners who want to sell", "Investors"], "food": ["Hungry locals", "Restaurant owners", "Families"], "money": ["Business owners", "Freelancers", "Beginners"], "ai": ["Business owners", "Tech curious people", "Developers"], "tech": ["Business owners", "Tech curious people", "Beginners"], "beauty": ["Clients for the salon", "Beauty lovers", "Other professionals"], "health": ["People with this problem", "Patients", "Professionals"], "fashion": ["Shoppers", "Style lovers", "Boutique owners"]}.get(next(iter(D["topics"]), ""), ["Business owners", "Local customers", "People new to this"]); hk = R.get("hooks", [])
    opts = [O(short("“" + q["text"] + "”"), f"at {q['start']:.0f} s, strongest line" if i == 0 else f"at {q['start']:.0f} s") for i, q in enumerate(hk[:2])] + [O("Show the result first", "open on the outcome, then explain"), O("Keep the original start")] if talk else [O("Most striking shot"), O("The final result first"), O("A question on screen"), O("Keep the original start")]
    msg = [O(short(q["text"])) for q in sorted([q for q in T["sentences"] if not q["drop"] and not q["greeting"] and not q["cta"]], key=lambda q: -(q["hook"] + .1 * min(12, q["words"][1] - q["words"][0])))[1:4]] if talk else []
    L = [15, 25, 40] if net > 45 else [12, 18, 30] if net > 26 else [int(max(8, net * .6)), int(max(10, net * .85))]; L = [n for n in L if n < net * .97]
    Q = [dict(header="Goal", question="What should a viewer do right after watching?", options=[O("Send a message or DM"), O("Follow the account"), O("Visit, book or buy"), O("Just remember the name")]),
         dict(header="Viewer", question="Who must stop scrolling for this one?", options=[O(w) for w in who]),
         dict(header="Opening", question="Which first two seconds?", options=opts[:4]),
         dict(header="Message", question="If they remember one thing, what is it?", options=msg if len(msg) >= 2 else [O("The offer"), O("The name or brand"), O("The result people get"), O("The feeling of the place")]),
         dict(header="Length", question="How long should the final cut be?", options=([O(f"About {n} seconds", "only the strongest parts" if i == 0 else "") for i, n in enumerate(L)] + [O(f"Keep it all, tightened ({net:.0f} s)")])[-4:]),
         dict(header="Style", question="Which look fits your brand?", options=[O(s["style"].capitalize() + (" (Recommended)" if i == 0 else ""), s["why"]) for i, s in enumerate(D["styles"])]),
         dict(header="On screen", question="How much text, and in which language?", options=[O("Big key words + captions"), O("Key words only", "cleaner, needs sound on"), O("Captions only, very quiet"), O("Two languages at once", "say which, for example Darija + French")]),
         dict(header="Material", question="What can I put on screen besides the clip?", multiSelect=True, options=[O("My logo and colours"), O("Photos or screenshots I send"), O("Graphics you make", "icons, cards, 3D, charts"), O("AI images or b-roll", "uses your credits, I ask before each batch")]),
         dict(header="Sound", question="What should it sound like?", options=[O("Voice first, light effects"), O("Full sound design"), O("I will send a music track"), O("No music at all")]),
         dict(header="Limits", question="What must I respect?", multiSelect=True, options=[O("Keep every sentence"), O("You may reorder sentences"), O("No prices or numbers shown"), O("Keep the face always visible")])]
    for q in Q: q.setdefault("multiSelect", False)
    return dict(title="Before I edit your video", first=Q[:5], second=Q[5:])

# ------------------------------------------------------------------ picture of the analysis
def sheet(R, shots, info, x, out):
    W = 1600; A = [q for q in shots if q[1]]; n = min(8, len(A)); im = np.full((760, W, 3), 24, np.uint8); tw = W // max(1, n) - 10; put = lambda s, x_, y_, k=.5, c=(235, 235, 235), t=1: cv2.putText(im, s, (int(x_), int(y_)), cv2.FONT_HERSHEY_SIMPLEX, k, c, t, cv2.LINE_AA)
    for i, (t, p) in enumerate(A[:: max(1, len(A) // max(1, n))][:n]):
        f = p["img"].copy(); h, w = f.shape[:2]; cw = min(w, h * 9 // 16); cx = int((w - cw) * R["person"]["cropx"]); over = f.copy(); m = p["mask"] > .5; over[m] = (over[m] * .55 + np.array([20, 120, 245]) * .40).astype(np.uint8); f = cv2.addWeighted(over, .75, f, .25, 0); cv2.rectangle(f, (cx, 0), (cx + cw, h - 1), (0, 220, 255), 2)
        for q in p["faces"][:3]: cv2.rectangle(f, (int((q["x"] - q["w"] / 2) * w), int(q["y"] * h)), (int((q["x"] + q["w"] / 2) * w), int((q["y"] + q["h"]) * h)), (90, 255, 90), 2)
        k = min(tw / w, 330 / h); f = cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); X = 5 + i * (tw + 10); im[40:40 + f.shape[0], X:X + f.shape[1]] = f; put(f"{t:.1f}s", X + 4, 30, .55, (0, 230, 255), 2)
    put("yellow = vertical crop   orange = person   green = face", 10, 392, .45, (170, 170, 170)); y0, h0, dur = 480, 60, R["file"]["dur"]; X = lambda t: 10 + (W - 20) * t / max(.1, dur)
    if x is not None and len(x):
        e = np.array([np.abs(c).max() if len(c) else 0 for c in np.array_split(x, W - 20)]); e = e / (np.percentile(e, 99) + 1e-6)
        for i, v in enumerate(np.clip(e, 0, 1)): cv2.line(im, (10 + i, int(y0 - v * h0)), (10 + i, int(y0 + v * h0)), (150, 150, 150), 1)
    T = R["speech"]
    if T:
        for a, b in T["pauses"]: cv2.rectangle(im, (int(X(a)), y0 - h0), (int(X(b)), y0 + h0), (60, 60, 200), -1)
        for q in T["sentences"]:
            c = (60, 140, 255) if q["drop"] else (70, 70, 70); best = R.get("hooks") and q is R["hooks"][0]; cv2.rectangle(im, (int(X(q["start"])), y0 + h0 + 8), (int(X(q["end"])) - 2, y0 + h0 + 26), (80, 220, 90) if best else c, -1)
    for a, b in R["shots"][1:]: cv2.line(im, (int(X(a)), y0 - h0 - 10), (int(X(a)), y0 + h0 + 30), (0, 230, 255), 2)
    put("red = pause   orange bar = bad take   green bar = best hook   yellow line = shot change", 10, 590, .45, (170, 170, 170)); xx = 10
    for lab, cs in (("room", R["picture"]["palette"]), ("clothes", [[R["person"]["clothes"], 1]] if R["person"]["clothes"] else []), ("accent", [[R["plan"]["theme"].get("accent"), 1]] if R["plan"]["theme"].get("accent") else [])):
        put(lab, xx, 640, .5)
        for c, s in cs[:5]: b = [int(255 * v) for v in rgb(c)][::-1]; cv2.rectangle(im, (xx, 655), (xx + 84, 715), b, -1); put(c, xx + 4, 735, .4); xx += 92
        xx += 34
    put("  ".join(f"{i + 1}. {s['style']}" for i, s in enumerate(R["plan"]["styles"])), xx, 690, .8, (80, 220, 90), 2); cv2.imwrite(str(out), im, [cv2.IMWRITE_JPEG_QUALITY, 90])

def main():
    p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("--words"); p.add_argument("--lang"); p.add_argument("-o", "--out", default="analysis"); p.add_argument("--kind"); p.add_argument("--topic"); a = p.parse_args(); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True); info = probe(a.video)
    if not info["w"]: sys.exit("no picture in this file")
    tmp = tempfile.TemporaryDirectory(); clip = light(a.video, info, tmp.name); S, fps, dur, shots = look(clip, info); info["dur"] = dur; k = max(1, min(14, max(len(shots), int(dur / 4) + 3))); ts = sorted({r2(s[0] + (s[1] - s[0]) * f) for s in shots for f in ((.5,) if len(shots) > 6 else (.2, .5, .8))}); ts = [ts[i] for i in np.linspace(0, len(ts) - 1, min(k, len(ts))).astype(int)]; Q = list(zip(ts, people(grab(clip, ts)))); ok = [q for _, q in Q if q]; has = [q for q in ok if q["cover"] > .04 and (q["faces"] or q["cover"] > .12)]; F = [q["faces"][0] for q in has if q["faces"]]
    x, snd = listen(a.video, info); W = []
    if a.words: W = load(a.words)
    elif snd and not snd.get("silent") and snd["voice"] > .08:
        print("listening to the speech (the first time a speech model is downloaded)...", flush=True)
        wf = out / "words.json"; r = subprocess.run([sys.executable, str(HERE / "transcribe.py"), a.video, str(wf), *(["--lang", a.lang] if a.lang else [])], capture_output=True, text=True); W = load(wf) if r.returncode == 0 and wf.is_file() else []; r.returncode and print("no transcript:", (r.stderr.strip().splitlines() or ["?"])[-1][:200])
    g = lambda key: np.array([s[key] for s in S]) if S else np.zeros(1); sp = 8 * np.hypot(g("dx"), g("dy")); jit = np.hypot(np.diff(g("dx"), prepend=0), np.diff(g("dy"), prepend=0)); ma = lambda v: np.convolve(v, np.ones(8) / 8, "same"); drift = float(np.median(np.hypot(ma(g("dx")), ma(g("dy"))))) * 8; body = len(has) / max(1, len(ok)); cam = "moving" if drift > .02 or (body < .3 and np.median(g("diff")) > .012) else "still" if np.median(sp) < .006 else "handheld"
    room = []; cloth = []; wall = []; flight = []; tops = []; crop = []; busy = []
    for q in ok:
        m, im = q["mask"], q["img"]; h, w = m.shape; room.append(im[(m < .05)][::37]); f = q["faces"][0] if q["faces"] else None; yy = np.arange(h)[:, None] * np.ones((1, w)); ys = np.nonzero((m > .5).mean(1) > .02)[0]; top = ys[0] / h if len(ys) > 8 else 1
        if not any(q is z for z in has): continue
        tops.append(top); crop.append(f["x"] if f else np.nonzero(m > .5)[1].mean() / w); up = (m < .05) & (yy < h * max(.12, (f["y"] + f["h"] * .6) if f else .4)); wall.append(im[up][::23]); ed = cv2.Canny(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 60, 140); busy.append((ed[up] > 0).mean() if up.any() else 0)
        c = (m > .9) & (yy > h * ((f["y"] + f["h"] * 1.35) if f else top + .3)); px = im[c]
        if len(px) > 50:
            hsv = cv2.cvtColor(px[None], cv2.COLOR_BGR2HSV)[0]; skin = (hsv[:, 0] < 24) & (hsv[:, 1] > 40) & (hsv[:, 1] < 170) & (hsv[:, 2] > 90); cloth.append(px[~skin][::11] if (~skin).mean() > .25 else px[::11])
        if f: x0, x1, y0, y1 = int((f["x"] - f["w"] * .3) * w), int((f["x"] + f["w"] * .3) * w), int((f["y"] + f["h"] * .25) * h), int((f["y"] + f["h"] * .8) * h); z = im[max(0, y0):y1, max(0, x0):x1]; z.size and flight.append(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY).mean() / 255)
    cat = lambda L: np.concatenate(L) if L else np.zeros((0, 3), np.uint8); pal = kmeans(cat(room), 5); cl = kmeans(cat(cloth), 3); wl = kmeans(cat(wall), 2); lum = float(g("lum").mean()); med = lambda L, d=0.: float(np.median(L)) if len(L) else d; acc = max(pal, key=lambda c: satur(c[0]) * c[1] ** .35)[0] if pal else None; cx = med(crop, .5); cw = min(1., info["h"] * 9 / 16 / info["w"]); fh = med([f["h"] for f in F])
    R = dict(file=dict(name=pathlib.Path(a.video).name, w=info["w"], h=info["h"], fps=r2(fps), dur=r2(dur), hdr=info["hdr"], shape="vertical" if info["h"] > info["w"] else "landscape" if info["w"] > info["h"] else "square"), shots=shots,
             picture=dict(light=r2(lum), room="dark" if lum < .33 else "bright" if lum > .55 else "medium", sat=r2(g("sat").mean()), sharp=r2(np.median(g("sharp")), 0), edges=r2(g("edges").mean(), 3), flat=r2(pal[0][1] if pal else 0), blown=r2((g("hi") > .985).mean()), camera=cam, still=cam == "still", shake=r2(np.percentile(jit, 70), 4), motion=r2(np.median(g("diff")), 4), palette=pal, accent_room=acc),
             person=dict(seen=r2(len(has) / max(1, len(ok))), faces=int(round(med([len([f for f in q["faces"] if f["h"] > .45 * q["faces"][0]["h"]]) for q in has if q["faces"]]))), size="none" if not has else "close-up" if fh > .34 else "medium" if fh > .16 else "full body or far", top=r2(med(tops, 1)), left=r2(max(0, cx - med([f["w"] for f in F], .3) * .75)), face=[r2(cx), r2(med([f["y"] for f in F])), r2(med([f["w"] for f in F])), r2(fh)] if F else None, yaw=r2(med([f["yaw"] for f in F])), yawing=r2(np.mean([abs(f["yaw"]) > .28 for f in F])) if F else 0, face_light=r2(med(flight)) if flight else None, clothes=(max(cl, key=lambda c: (satur(c[0]) + .06) * c[1] ** .5)[0] if cl else None), wall=wl[0][0] if wl else None, busy=r2(med(busy), 3), cropx=r2(np.clip((cx - cw / 2) / max(1e-6, 1 - cw), 0, 1)) if cw < .99 else .5),
             sound=snd, speech=read(W, snd) if len(W) > 2 else None)
    R["plan"], R["warnings"] = decide(a, R); qs = ask(R); save(out / "report.json", R); save(out / "questions.json", qs); W and save(out / "words.json", W); sheet(R, Q, info, x, out / "sheet.jpg")
    P, V, D, T = R["person"], R["picture"], R["plan"], R["speech"]; say = print; say(f"\n{R['file']['name']}  {info['w']}x{info['h']} {R['file']['shape']}, {fps:.0f} fps, {dur:.1f} s, {len(shots)} shot(s)"); say(f"picture   light {V['light']} ({V['room']} room), camera {cam}, palette {' '.join(c for c, _ in V['palette'])}")
    say("person    " + (f"{P['size']}, {P['faces']} face(s), {'to camera' if abs(P['yaw']) < .28 else 'looking aside'}, room above head {P['top'] * 100:.0f}%, clothes {P['clothes']}, wall {P['wall']}, crop x {P['cropx']}" if has else "nobody in the picture"))
    if snd and not snd.get("silent"): say(f"sound     {snd['lufs']} LUFS, voice {snd['snr']:.0f} dB above the room, talking {snd['voice'] * 100:.0f}% of the time")
    else: say("sound     none")
    if T:
        say(f"speech    {T['lang']}, {T['words']} words, {T['wpm']:.0f} words/min, {len(T['pauses'])} long pauses, {len(T['fillers'])} fillers, repeats to drop: {T['drop'] or 'none'}"); say("best hooks"); [say(f"  {q['hook']:>5}  {q['start']:6.1f}s  words {q['words'][0]}-{q['words'][1]}  {q['text']}") for q in R["hooks"]]; say("sentences"); [say(f"  {q['start']:6.1f}s {'DROP ' if q['drop'] else 'HELLO' if q['greeting'] else 'CTA  ' if q['cta'] else '     '} [{q['words'][0]}-{q['words'][1]}] {q['text']}   -> {', '.join(q['show']) or '-'}") for q in T["sentences"]]
    say(f"\nLooks like: {D['kind']}, energy {D['energy']}, topics {D['topics']}"); [say(f"  {i + 1}. {s['style']:<12}{s['score']:>5}  {s['why']}  (playbook {s['playbook']})") for i, s in enumerate(D["styles"])]; say(f"plan      fonts {D['fonts']}, captions {D['captions']}, theme {D['theme']}, scenes {D['scene'][0]}-{D['scene'][1]} s, music {D['music']['mood']} {D['music']['bpm']} bpm\n          transitions {D['transitions']}, sounds {D['sfx']}, cut {D['cut']}"); [say("!  " + w) for w in R["warnings"]]; say(f"\nNow LOOK at {out / 'sheet.jpg'}, correct --kind or --topic if the guess is wrong, then ask the 10 questions in {out / 'questions.json'}.")
if __name__ == "__main__": main()
