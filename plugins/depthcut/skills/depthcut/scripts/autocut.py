"""The professional cut: removes silences, fillers, stutters and bad takes, can open on the best line, reorder, clean the sound and steady the picture.
python autocut.py talk.mp4 words.json -o cut.mp4 --plan analysis/report.json             uses the repeats and pace found by analyze.py
  --pace tight|natural|calm      how much air stays between words
  --drop 12-18,40                word numbers to remove (bad take, greeting)
  --hook 15-30                   these words open the video (moved from their place; --hook-twice also keeps them there)
  --order 15-30,41-64,106-126    paper edit: play exactly these word ranges, in this order
  --clean  --stabilize  --keep-fillers
Writes cut.mp4, cut.words.json (new times) and cut.cuts.json (cut points: scenes can punch in there to hide the jump)."""
import argparse, pathlib, re, subprocess, tempfile
import numpy as np
from common import audio, levels, load, save, run, plain, probe, speech_spans, to_rgb, TAG_709, TO_709
p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("video"); p.add_argument("words"); p.add_argument("-o", "--out", default="cut.mp4"); p.add_argument("--plan"); p.add_argument("--pace", choices=["tight", "natural", "calm"])
p.add_argument("--gap", type=float); p.add_argument("--pad", type=float); p.add_argument("--keep-fillers", action="store_true"); p.add_argument("--drop", default=""); p.add_argument("--hook", default=""); p.add_argument("--hook-twice", action="store_true"); p.add_argument("--order", default=""); p.add_argument("--clean", action="store_true"); p.add_argument("--stabilize", action="store_true"); p.add_argument("--fps", type=int, default=30); a = p.parse_args()
W = load(a.words); info = probe(a.video); dur = info["dur"]; plan = load(a.plan)["plan"]["cut"] if a.plan else {}
GAP, PAD = {"tight": (.20, .05), "natural": (.34, .08), "calm": (.62, .13)}[a.pace or plan.get("pace") or "natural"]; GAP = a.gap or GAP; PAD = a.pad or PAD
FILL = {"um", "uh", "uhm", "umm", "erm", "hmm", "mmm", "euh", "heu", "ben", "bah", "اممم", "امم", "آآ", "هممم", "اه"}; norm = lambda s: re.sub(r"[^\w]", "", s.lower())
def ranges(s):
    out = []
    for r in filter(None, s.replace(" ", "").split(",")): b, _, e = r.partition("-"); out.append((int(b), int(e or b)))
    for b, e in out:
        if not 0 <= b <= e < len(W): raise SystemExit(f"word range {b}-{e} is outside 0-{len(W) - 1}")
    return out
flat = lambda s: {i for b, e in ranges(s) for i in range(b, e + 1)}
drop = flat(a.drop) | flat(plan.get("drop", ""))
def usable(i): w = norm(W[i]["w"]); return i not in drop and (a.keep_fillers or w not in FILL) and not (i + 1 < len(W) and w == norm(W[i + 1]["w"]) and W[i + 1]["start"] - W[i]["end"] < .25 and i + 1 not in drop and not w.isdigit())
if a.order: seq = [i for b, e in ranges(a.order) for i in range(b, e + 1) if usable(i)]
else: hook = [i for b, e in ranges(a.hook) for i in range(b, e + 1) if usable(i)]; seq = hook + [i for i in range(len(W)) if usable(i) and (a.hook_twice or i not in set(hook))]
if not seq: raise SystemExit("nothing left to keep")
# --- true edges of every word, from the sound itself -------------------------------------------
x = audio(a.video) if info["audio"] else np.zeros(16000); db, lo, hi, th = levels(x); spans = speech_spans(x, gap=.12) if info["audio"] else []
def edges(w):
    s, e = w["start"], w["end"]; hit = [q for q in spans if q[1] > s + .02 and q[0] < e - .02]
    return (max(s, hit[0][0]) if hit and hit[0][0] < e else s), (min(e, hit[-1][1]) if hit and hit[-1][1] > s else e)
def quiet(t, r=.06):                                                                    # move a cut to the quietest moment close by
    if not info["audio"]: return t
    i0, i1 = max(0, int((t - r) / .02)), min(len(db), int((t + r) / .02) + 1); return t if i1 - i0 < 2 else (i0 + int(np.argmin(db[i0:i1]))) * .02 + .01
segs = []
for i in seq:
    s, e = edges(W[i]); s, e = max(0, s - PAD), min(dur, e + PAD)
    if segs and i == segs[-1]["last"] + 1 and s - segs[-1]["e"] < GAP - 2 * PAD: segs[-1]["e"] = max(e, segs[-1]["e"]); segs[-1]["last"] = i; segs[-1]["ids"].append(i)
    else: segs.append(dict(s=s, e=e, last=i, ids=[i], first=i))
for q in segs:
    before = max([W[j]["end"] for j in range(max(0, q["first"] - 1), q["first"])] or [0]); after = min([W[j]["start"] for j in range(q["last"] + 1, min(len(W), q["last"] + 2))] or [dur]); s0, e0 = edges(W[q["first"]])[0], edges(W[q["last"]])[1]
    q["s"] = min(max(quiet(q["s"]), min(before, s0 - .01) if before < s0 else s0 - .02), s0); q["e"] = max(min(quiet(q["e"]), max(after, e0 + .02)), e0)
# --- render ------------------------------------------------------------------------------------
src = a.video; fix = "" if plain(info) else f"{to_rgb(info)},{TO_709}"; info["hdr"] and print("phone HDR turned into normal video"); tmp = tempfile.TemporaryDirectory(); pre = []; have = lambda f: f" {f} " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
if a.stabilize:
    out = pathlib.Path(tmp.name) / "steady.mp4"; trf = pathlib.Path(tmp.name) / "t.trf"
    if have("vidstabdetect"): run("ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"vidstabdetect=shakiness=6:accuracy=12:result={trf.as_posix()}", "-f", "null", "-"); vf = f"vidstabtransform=input={trf.as_posix()}:smoothing=18:optzoom=1:interpol=bicubic,unsharp=5:5:0.4"
    else: vf = "deshake=rx=32:ry=32:edge=mirror,crop=iw*0.95:ih*0.95"
    run("ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf + (f",{fix}" if fix else ""), "-c:v", "libx264", "-crf", 14, "-preset", "fast", "-pix_fmt", "yuv420p", *TAG_709, "-c:a", "aac", "-b:a", "256k", out); src = str(out); fix = ""
chain = ""
if a.clean and info["audio"]:
    nr = 10 if hi - lo > 30 else 16 if hi - lo > 20 else 22; chain = f"highpass=f=78,bandreject=f=50:t=q:w=12,bandreject=f=100:t=q:w=14,bandreject=f=150:t=q:w=16,afftdn=nr={nr}:nt=w:tn=1,deesser=i=0.25"
t = 0; new = []; cuts = []; flt = []; F = a.fps
for n, q in enumerate(segs):
    s, e = round(q["s"] * F) / F, round(q["e"] * F) / F
    if e - s < 2 / F: e = s + 2 / F
    for i in q["ids"]: ws, we = edges(W[i]); new.append({"w": W[i]["w"], "start": round(max(0, ws - s) + t, 3), "end": round(min(we, e) - s + t, 3)})
    flt.append(f"[0:v]trim={s:.4f}:{e:.4f},setpts=PTS-STARTPTS{',' + fix if fix else ''}[v{n}];" + (f"[0:a]{chain + ',' if chain else ''}atrim={s:.4f}:{e:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, e - s - .014):.4f}:d=0.014[a{n}];" if info["audio"] else "")); t += e - s; cuts.append(round(t, 3))
if chain and len(segs) > 1:                                                             # clean once, then split
    flt = [q.replace("[0:a]" + chain + ",", f"[c{n}]") for n, q in enumerate(flt)]; flt.insert(0, f"[0:a]{chain},asplit={len(segs)}" + "".join(f"[c{n}]" for n in range(len(segs))) + ";")
flt.append("".join(f"[v{n}]" + (f"[a{n}]" if info["audio"] else "") for n in range(len(segs))) + f"concat=n={len(segs)}:v=1:a={int(info['audio'])}[v]" + ("[a]" if info["audio"] else ""))
o = pathlib.Path(a.out); run("ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", "".join(flt), "-map", "[v]", *(["-map", "[a]"] if info["audio"] else []), "-r", F, "-c:v", "libx264", "-crf", 15, "-preset", "fast", "-pix_fmt", "yuv420p", *TAG_709, "-c:a", "aac", "-b:a", "192k", o)
save(o.with_suffix(".words.json"), new); save(o.with_suffix(".cuts.json"), cuts[:-1]); print(f"{dur:.1f}s -> {t:.1f}s, {len(segs) - 1} cuts, {len(W) - len(set(seq))} words removed" + (", opens on the hook" if a.hook else "") + (", sound cleaned" if chain else "") + (", steadied" if a.stabilize else "")); print(" ".join(w["w"] for w in new))
