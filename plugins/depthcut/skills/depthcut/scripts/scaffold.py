"""First draft of an edit from the words.
python scaffold.py cut.words.json --plan analysis/report.json --clip main -o edit.json --cuts cut.cuts.json
python scaffold.py cut.words.json --style editorial --clip main -o edit.json          (without a plan)
  --second second.json (a second caption language in every scene)
  --energy calm|natural|tight   --no-cutaways   --cta "Write ORDER"   --bw 0.4 (share of full-screen graphics)
Splits the speech into beats, finds the key word of each, times everything to the voice, shows each idea with a fitting layer (brain/cues.json), and rotates layouts, backgrounds and transitions of the style.
It is a draft: replace generic graphics with the user's own photos and objects, and cut what does not help."""
import argparse, pathlib, re
from common import about, load, save, stem
SKILL = pathlib.Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("words"); p.add_argument("--plan"); p.add_argument("--style"); p.add_argument("--clip", default="main"); p.add_argument("-o", "--out", default="edit.json"); p.add_argument("--min", type=float); p.add_argument("--max", type=float); p.add_argument("--cuts"); p.add_argument("--energy", choices=["calm", "natural", "tight"]); p.add_argument("--no-cutaways", action="store_true"); p.add_argument("--bw", type=float, default=.34); p.add_argument("--cta"); p.add_argument("--second", help="second caption language (second.json from words.py)"); a = p.parse_args()
W = load(a.words); cuts = load(a.cuts) if a.cuts else []; R = load(a.plan) if a.plan else {}; plan = R.get("plan", {}); style = a.style or (plan.get("styles") or [{"style": "luxe"}])[0]["style"]; I = load(SKILL / "brain/styles.json").get(style, {}); CUES = load(SKILL / "brain/cues.json"); P = R.get("person") or {}
lo, hi = {"calm": (2.2, 3.4), "natural": (1.6, 2.5), "tight": (1.2, 1.9)}[a.energy] if a.energy else plan.get("scene", (1.5, 2.6)); lo, hi = a.min or lo, a.max or hi
STOP = set("""a an the and or but if so to of in on at by for with from as is are was were be been being am do does did have has had i you he she it we they me him her us them my your his its our their this that these those there here what which who whom when where why how not no yes just very really then than too also can could will would should may might must get got go going gonna want like know think about into over out up down all any some more most one ones thing things says said told send already because while
le la les un une des du de d et ou mais si donc car que qui quoi dont où ce cet cette ces je tu il elle on nous vous ils elles me te se lui leur mon ton son ma ta sa mes tes ses notre votre nos vos leurs est sont était être avoir a ai as ont avait fait faire va vais pas ne plus très bien tout tous toute avec sans pour par dans sur sous en au aux y c'est j'ai qu'on qu'il d'un d'une comme aussi alors voilà
في من على إلى عن هذا هذه الذي التي و أو ثم لا ما كل مع هو هي أنا أنت نحن كان يكون قد لم لن إن أن راني راك راه راهي رانا راكم راهم تاع نتاع متاع باش بصح ولا كيما هاد هادي برك ثاني تاني واش وين كي ديال ليك ليا بلي اللي الي غير حنا نتا نتي هوما""".split())
norm = lambda s: re.sub(r"^[^\w%$€]+|[^\w%$€]+$", "", s); low = lambda s: norm(s).lower(); CAPS = I.get("captions") == "caps" and style != "night"
SPLIT = {"and", "but", "that", "so", "because", "with", "in", "to", "for", "when", "if", "et", "mais", "que", "parce", "avec", "dans", "pour", "quand", "si"}
def edge(i):                                                                            # how natural is a break after word i
    w = W[i]["w"]
    if i + 1 >= len(W): return 3
    g = W[i + 1]["start"] - W[i]["end"]; return (3.2 if re.search(r"[.?!؟]$", w) else 1.6 if re.search(r"[,;:،]$", w) else 0) + min(1.2, g * 3) - (2 if low(w) in STOP else 0) + (.6 if low(W[i + 1]["w"]) in SPLIT else 0)
best = [0.] + [1e9] * len(W); prev = [0] * (len(W) + 1)                                  # best way to cut the whole talk into beats
for n in range(1, len(W) + 1):
    for m in range(max(0, n - 26), n):
        d = (W[n]["start"] if n < len(W) else W[n - 1]["end"] + .3) - W[m]["start"]; mid = sum(bool(re.search(r"[.?!؟]$", W[q]["w"])) for q in range(m, n - 1)); c = best[m] + .5 * abs(d - (lo + hi) / 2) + 5 * max(0, lo * .75 - d) + 2.6 * max(0, d - hi) + 1.7 * mid - edge(n - 1)
        if c < best[n]: best[n], prev[n] = c, m
beats = []; n = len(W)
while n: beats.append(W[prev[n]:n]); n = prev[n]
beats.reverse()
def key(b):
    def score(i): s = norm(b[i]["w"]); l = s.lower(); return -9 if l in STOP or stem(l) in STOP or (len(l) < 2 and not l.isdigit()) else (12 if re.search(r"\d", l) else 0) + min(len(l), 9) + (1.5 if i >= len(b) - 2 else 0) + (3 if s[:1].isupper() and i else 0) - (3 if len(l) > 11 else 0) + (2 if any(about(l, c["words"]) for c in CUES) else 0) - (3 if i and b[-1]["end"] - b[i]["start"] < .55 and len(b) > 4 else 0)
    return max(range(len(b)), key=score)
def ideas(b): return [c for c in CUES if any(about(w["w"], c["words"]) for w in b)]
PAGE = {"editorial": "linen", "bauhaus": "paper", "press": "paper", "vox": "paper", "mono": "paper", "atlas": "paper", "couture": "studio", "tonal": "studio", "bounce": "studio", "keynote": {"type": "aurora"}, "flow": {"type": "aurora"}, "violet": {"type": "aurora"}, "neon": {"type": "stage", "glow": "second"}, "noir": {"type": "reeded"}, "luxe": {"type": "void"}, "documentary": {"type": "stage", "glow": "glow"}, "orbit": {"type": "void"}, "wide": "paper", "night": {"type": "void"}}
LIGHTPAGE = style in ("editorial", "bauhaus", "press", "vox", "mono", "atlas", "couture", "tonal", "bounce", "wide"); ink = "dark" if LIGHTPAGE else "light"; bigfont = {"noir": "condensed", "neon": "condensed", "vox": "condensed", "mono": "condensed"}.get(style)
PRON = {"he", "she", "i", "we", "it", "they", "you", "one", "if", "when", "there", "il", "elle", "je", "nous", "on", "si", "هو", "هي", "أنا", "إذا"}
rgb = lambda c: [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]; walllight = sum(k * v for k, v in zip((.3, .59, .11), rgb(P["wall"]))) if P.get("wall") else .3; onwall = "#17151A" if walllight > .56 else "#ffffff"
def around(b, k, n=5):                                                                  # the short phrase around the key word, without loose ends
    c = next(([w for w in q] for q in phrases(b) if b[k] in q), b); j = c.index(b[k]) if b[k] in c else 0; i0, i1 = max(0, j - n + 2), min(len(c), max(0, j - n + 2) + n)
    while i1 - 1 > j and low(c[i1 - 1]["w"]) in STOP: i1 -= 1
    while i0 < j and i1 - i0 > 2 and low(c[i0]["w"]) in STOP - {"no", "not", "never", "pas", "sans"}: i0 += 1
    return c[i0:i1]
say = lambda q: " ".join(norm(w["w"]) if k == len(q) - 1 else w["w"] for k, w in enumerate(q))
def phrases(b):                                                                         # "takes the order, sends it to the kitchen" -> a list
    out = [[]]
    for w in b: out[-1].append(w); (re.search(r"[,،]$", w["w"]) or w is not b[-1] and low(b[b.index(w) + 1]["w"]) in ("and", "et", "و")) and out.append([])
    out = [[w for w in q if not (q.index(w) == 0 and low(w["w"]) in ("and", "et", "that", "و"))] for q in out]; return [q for q in out if q]
def graphic(b, k, t, end):
    """layers for a full-screen moment that SHOWS what is said; None when nothing fits"""
    ids = {c["idea"]: c for c in ideas(b)}; at = lambda w: max(.05, round(w["start"] - t - .05, 2)); kw = norm(b[k]["w"]); num = re.fullmatch(r"([$€]?)(\d[\d ,.]*)(%|k|K|M)?", kw); ph = phrases(b); title = lambda q, y, size=120, **o: {"type": "stack", "y": y, "at": at(q[0]), "lines": [{"text": say(q), "size": size, "color": ink, **o}]}; head, tail = b[:k], b[k + 1:]
    if num and num[2].strip().replace(" ", "").replace(",", "").isdigit():
        L = [{"type": "counter", "to": int(re.sub(r"\D", "", num[2])), "prefix": num[1], "suffix": num[3] or "", "color": "accent", "y": .46, "at": max(.05, round(at(b[k]) - .25, 2)), "time": .8}]
        if tail: L.append(title(tail[:6], .63, 84))
        if head: L.append(title(head[-5:], .29, 70))
        return L, "counter"
    if 2 <= len(ph) <= 4 and all(2 <= len(q) <= 6 and low(q[0]["w"]) not in PRON for q in ph): st = [at(q[0]) for q in ph]; step = max(.2, round((st[-1] - st[0]) / max(1, len(ph) - 1), 2)); return [{"type": "checklist", "items": [say(q)[:1].upper() + say(q)[1:] for q in ph], "at": max(.05, round(st[0] - .15, 2)), "step": step, "y": .47, "w": .82}], "list"
    if "quote" in ids and len(b) > 5 and re.search(r"[.?!؟]$", b[-1]["w"]): return [{"type": "quote", "text": say(b) + ".", "mark": kw.lower(), "y": .45, "textColor": ink}], "quote"
    if "time" in ids and head: return [{"type": "dial", "px": .02, "py": .72, "at": .05, "ink": ink}, title(head[-4:], .3, 76), {"type": "stack", "x": .56, "y": .56, "at": at(b[k]), "lines": [{"text": kw, "size": 170, "color": "accent", **({"font": bigfont} if bigfont else {})}], "width": .7}], "dial"
    if "ai" in ids or "message" in ids or "order" in ids or "money" in ids: c = ids.get("ai") or ids.get("message") or ids.get("order") or ids["money"]; return [{"type": "tile", "icon": c["icon"], "at": max(.05, round(at(b[k]) - .2, 2)), "py": .42}, title(around(b, k), .66, 84)], "tile"
    if "idea" in ids and end - t > 1.5: return [{"type": "pagelock", "text": kw, "at": 0, "time": min(1.4, end - t - .5)}], "page"
    if "loss" in ids: return ([title(head[-5:], .40, 74)] if head else []) + [{"type": "stack", "y": .52, "at": at(b[k]), "lines": [{"text": kw, "size": 200, "color": "accent", "strike": True, "markColor": ink, **({"font": bigfont} if bigfont else {})}]}], "strike"
    return None
TR = (plan.get("transitions") if plan and not a.style else None) or I.get("tr") or ["streak", "WhipTilt", "flash", "cut"]; MULTI = style == "bounce"; room = P.get("top", .2) if P.get("seen") else .2; roomy = room > (.185 if style in ("couture", "editorial", "press", "documentary") else .15); FI = R.get("file") or {"w": 9, "h": 16}; facew = P["face"][2] * max(1, FI["w"] / (FI["h"] * 9 / 16)) if P.get("face") else .3; scenes = []; table = []; t = 0.; nt = 0; last = None; shown = 0.; used = {}
for i, b in enumerate(beats):
    end = beats[i + 1][0]["start"] - .06 if i + 1 < len(beats) else b[-1]["end"] + .6; k = key(b); kw = norm(b[k]["w"]); k0 = k; kw, k = (kw + " " + norm(b[k + 1]["w"]), k + 1) if re.fullmatch(r"\d+", kw) and k + 1 < len(b) and low(b[k + 1]["w"]) not in STOP else (kw, k); lead = " ".join(norm(w["w"]) for w in b[max(0, k0 - 4):k0]); lead = lead if len(lead) > 2 else ""; tail = " ".join(norm(w["w"]) for w in b[k + 1:k + 5]); at = max(.05, round(min(b[k0]["start"] - t - .05, max(b[k0]["start"] - t - .35, end - t - .95)), 2)); L = []; s = {"start": round(t, 3), "end": round(end, 3)}; g = None
    if i and not a.no_cutaways and last != "cutaway" and end - t > 1.1 and (shown + end - t) / max(end, 1) < a.bw + .06: g = graphic(b, k0, t, end)
    if g and used.get(g[1], 0) < 2 and not (g[1] in used and table and table[-1][2] == g[1]): used[g[1]] = used.get(g[1], 0) + 1; s["bg"] = PAGE.get(style, "studio"); s["person"] = {"hide": True}; L = g[0]; last = "cutaway"; shown += end - t; what = g[1]
    elif last == "calm" or i == 0 or i % 3 != 2:
        what = "word"; last = "word"; big = {"at": at}
        if i == 0: s["enter"] = "lights" if style == "tonal" else "focus" if I.get("captions") == "soft" else None
        if not roomy or (facew > .4 and len(kw) < 8): L.append({"type": "stack", "y": .66, "at": max(.05, round(b[max(0, k0 - 4)]["start"] - t, 2)), "lines": ([{"text": lead, "size": 64, "color": "#ffffff"}] if lead else []) + [{"text": kw, "size": 190, "color": "glow" if style in ("press", "couture", "editorial", "tonal") else "#ffffff", "at": round(max(.1, at - max(.05, b[max(0, k0 - 4)]["start"] - t)), 2) if lead else 0}]}); s["overlay"] = "scrim"
        elif style in ("couture", "editorial", "press", "documentary") and lead: a0 = max(.05, round(b[max(0, k0 - 4)]["start"] - t, 2)); L.append({"type": "stack", "depth": "behind", "at": a0, "lines": [{"text": lead, "size": 100 if style == "couture" else 70, "color": "accent" if style == "couture" else onwall, **({"font": "italic"} if style == "couture" else {})}, {"text": kw + ("." if style == "couture" else ""), "size": 230, "color": "accent" if style != "documentary" else "light", "at": round(max(.1, at - a0), 2)}]})
        else:
            w = {"type": "word", "text": kw, "at": at}
            if lead and len(lead) < 30: a0 = max(.05, round(b[max(0, k0 - 4)]["start"] - t, 2)); w.update(lead=lead.upper() if CAPS else lead, leadColor=onwall if LIGHTPAGE and I.get("captions") != "caps" else None, at=a0, keyAt=round(max(.12, at - a0), 2))
            if MULTI: w["color"] = ["accent", "second", "glow"][i % 3]
            L.append(w)
        ta = round(max(at + .25, b[min(len(b) - 1, k + 1)]["start"] - t), 2)
        if tail and roomy and len(tail) < 26 and end - t - ta > .6 + .03 * len(tail): L.append({"type": "stack", "y": .72, "at": ta, "lines": [{"text": tail, "size": 70, "color": "#ffffff"}]}) if I.get("captions") == "soft" else L.append({"type": "script", "text": tail, "y": .72, "at": ta})
        if style in ("luxe",) and i % 4 == 0: L.append({"type": "ribbon", "at": round(min(.5, at + .3), 2)})
        if any(c["idea"] in ("no", "loss") for c in ideas(b)) and end - t - at > .5 and used.get("neg", 0) < 1 and style in ("bauhaus", "press", "neon", "editorial", "noir"): used["neg"] = 1; L.append({"type": "fx", "kind": "negative", "at": round(at + .12, 2), "until": round(at + .25, 2)})
    else: what = "captions"; last = "calm"; L = [{"type": "captions"}]; s["overlay"] = "scrim"
    if i + 1 == len(beats) and a.cta: L = [q for q in L if q["type"] not in ("captions", "script")][:2]; L.append({"type": "pill", "text": a.cta, "y": .76, "at": round(max(.2, end - t - 1.6), 2), "bg": "accent", "color": "#ffffff", "size": 50})
    if not s.get("bg") and walllight > .5 and style in ("neon", "violet", "orbit", "keynote", "flow"): s["grade"] = "dark"          # light words need a dark wall
    s["layers"] = [{q: v for q, v in l.items() if v is not None} for l in L]; s = {q: v for q, v in s.items() if v is not None}
    if i:
        big = what not in ("captions",) or s.get("bg"); s["transition"] = TR[nt % len(TR)] if big and (s.get("bg") or scenes[-1].get("bg") or i % 2 == 0) else "cut"; nt += s["transition"] != "cut"
        if s["transition"] != "cut" and s["transition"] == scenes[-1].get("transition"): s["transition"] = "cut"
    inside = [round(c - t, 2) for c in cuts if t + .25 < c < end - .25][:2]
    if not s.get("bg") and (what == "captions" or inside or end - t > 2.6):
        hit = [l.get("at", 0) + l.get("keyAt", 0) for l in L] or [0]; free = max(b[len(b) // 2]["start"] - t, (max(hit) + 1.0) if end - t > 2.6 and max(hit) + 1.5 < end - t else 0); s["camera"] = {"punch": inside or [round(min(free, end - t - .3), 2)]}
    scenes.append(s); table.append((t, end, what, kw, say(b))); t = end
E = {"style": style, "clips": [a.clip], "words": pathlib.Path(a.words).name if pathlib.Path(a.words).parent.resolve() == pathlib.Path(a.out).parent.resolve() else a.words, "marks": sorted({x[3] for x in table if x[2] == "captions"}), "scenes": scenes}
if a.second:
    E["second"] = a.second
    for s in scenes:
        if not any(l["type"] == "captions" for l in s["layers"]): s["layers"].append({"type": "captions", "only": "second", "y": .80})
if plan.get("theme") and not a.style: E["theme"] = plan["theme"]
save(a.out, E); print(f"style {style}\n{'time':>12}  {'shows':<9} {'key word':<15} speech"); [print(f"{s:5.1f}-{e:5.1f}  {w:<9} {k[:14]:<15} {x}") for s, e, w, k, x in table]; print(f"\n{len(scenes)} scenes, {shown / t * 100:.0f}% full-screen graphics -> {a.out}.  Next: swap generic graphics for the user's own photos, objects and screens; check every word on screen.")
