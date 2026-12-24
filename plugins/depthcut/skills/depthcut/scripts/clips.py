"""One long recording -> several short videos.
python clips.py find podcast.mp4 -o clips [--words words.json] [--lang darija] [--min 20 --max 60] [--n 8]
    writes clips/transcript.txt (numbered lines with times: READ it, the best moments are found by reading) and clips/ideas.json (its own suggestions, scored)
python clips.py cut podcast.mp4 clips/words.json --take "120-214, 530-611" -o clips [--pace natural] [--hook "188-201"]
    cuts exactly those word ranges into clips/clip_01.mp4 + .words.json + .cuts.json, silences and stumbles removed, ready for analyze.py and prep.py
    a take can be a list of ranges joined by "+":  "120-160+188-214" (skips the middle);  --hook: one entry per take, words to open with (empty = none)
What makes a clip: one idea, understandable alone, opens on its strongest sentence, ends on a finished thought. 20 to 60 seconds."""
import argparse, pathlib, re, subprocess, sys
import numpy as np
from common import audio, levels, load, plain, probe, save, to_rgb, TAG_709, TO_709
HERE = pathlib.Path(__file__).resolve().parent
DANGLE = r"^(so|and|then|but|because|he|she|it|they|this|that|which|yes|no|et|donc|mais|alors|puis|parce|il|elle|ça|oui|non|و|ثم|لكن|بصح|هو|هي|هذا|لأن|على خاطر|ايه|واه)\b"
TURN = r"^(anyway|alright|all right|okay|ok|moving on|next question|let'?s (take|move|talk)|let us|we'?ll be back|we will be back|before we|bon,? |allez|passons|on va passer|prochaine question|يالله|صحا|نروحو|السؤال)"
def find(a):
    import analyze
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True); wf = out / "words.json"
    if a.words: save(wf, load(a.words))
    elif not wf.is_file(): subprocess.run([sys.executable, str(HERE / "transcribe.py"), a.video, str(wf), *(["--lang", a.lang] if a.lang else [])], check=True)
    W = load(wf); x = audio(a.video); db, lo, hi, th = levels(x); R = analyze.read(W, dict(spans=[])); S = [s for s in R["sentences"] if not s["drop"]]; vol = lambda s: float(np.mean(np.sort(db[int(s["start"] / .02):max(int(s["start"] / .02) + 1, int(s["end"] / .02))])[-20:])); V = np.array([vol(s) for s in S]); V = (V - np.median(V)) / (V.std() + 1e-6); C = []
    (out / "transcript.txt").write_text("\n".join(f"{int(s['start'] // 60):02d}:{s['start'] % 60:04.1f}  [{s['words'][0]}-{s['words'][1]}]  {s['text']}" for s in S), encoding="utf-8")
    for i, s in enumerate(S):
        if s["greeting"] or len(s["text"].split()) < 4: continue
        ideas = set(); best = None
        for j in range(i, len(S)):
            d = S[j]["end"] - s["start"]; ideas |= set(S[j]["show"])
            if d > a.max * 1.12: break
            if d < a.min: continue
            gap = (S[j + 1]["start"] - S[j]["end"]) if j + 1 < len(S) else 2; body = S[i + 1:j + 1]; v = 1.7 * s["hook"] - (2.2 if re.search(DANGLE, s["text"].lower()) else 0) + .55 * np.mean([q["hook"] for q in body] or [0]) + .35 * len(ideas) + .8 * float(np.mean(V[i:j + 1])) + .5 * float(np.max(V[i:j + 1])) + min(1.6, gap * 1.2) + (.8 if re.search(r"[.!؟?]$", S[j]["text"]) else -.6) - (1.2 if j + 1 < len(S) and re.search(DANGLE, S[j + 1]["text"].lower()) else 0) - abs(d - (a.min + a.max) / 2) / a.max - 1.5 * sum(q["greeting"] for q in body) - 3.2 * sum(bool(re.search(TURN, q["text"].lower())) for q in body) + (1.2 if j + 1 < len(S) and re.search(TURN, S[j + 1]["text"].lower()) else 0) - (max([q["start"] - p["end"] for p, q in zip(S[i:j], S[i + 1:j + 1])] or [0]) > 4) * 2
            if best is None or v > best[0]: best = (v, j, d)
        if best: v, j, d = best; C.append(dict(score=round(float(v), 2), take=f"{s['words'][0]}-{S[j]['words'][1]}", start=s["start"], end=S[j]["end"], seconds=round(d, 1), opens=s["text"], ends=S[j]["text"], hook=max(S[i:j + 1], key=lambda q: q["hook"])["text"], hook_words="-".join(map(str, max(S[i:j + 1], key=lambda q: q["hook"])["words"]))))
    C.sort(key=lambda c: -c["score"]); keep = []
    for c in C:
        if all(min(c["end"], k["end"]) - max(c["start"], k["start"]) < .25 * min(c["seconds"], k["seconds"]) for k in keep): keep.append(c)
        if len(keep) >= a.n: break
    save(out / "ideas.json", keep); print(f"\n{len(S)} sentences -> {out / 'transcript.txt'}\nMy suggestions (read the transcript before you trust them):")
    for k, c in enumerate(keep): print(f"{k + 1}. {c['score']:>5}  {int(c['start'] // 60):02d}:{int(c['start'] % 60):02d}  {c['seconds']:.0f}s  take {c['take']}\n     opens: {c['opens'][:110]}\n     ends:  {c['ends'][-110:]}" + (f"\n     stronger line inside: words {c['hook_words']}  {c['hook'][:90]}" if c["hook"] != c["opens"] else ""))
def cut(a):
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True); W = load(a.words_file); info = probe(a.video); fix = "" if plain(info) else f"{to_rgb(info)},{TO_709}"; takes = [t.strip() for t in a.take.split(",") if t.strip()]; hooks = [h.strip() for h in a.hook.split(",")] if a.hook else []; have = len(list(out.glob("clip_??.mp4"))) if a.add else 0
    for n, t in enumerate(takes):
        R = [tuple(map(int, r.split("-"))) if "-" in r else (int(r), int(r)) for r in t.replace(" ", "").split("+")]
        if any(not 0 <= b <= e < len(W) for b, e in R): raise SystemExit(f"take {t} is outside the words 0-{len(W) - 1}")
        i0, i1 = min(b for b, _ in R), max(e for _, e in R); s = max(0, W[i0]["start"] - .6); d = min(info["dur"], W[i1]["end"] + .8) - s; name = out / f"clip_{have + n + 1:02d}"; raw = name.with_suffix(".raw.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", a.video, "-t", f"{d:.3f}", *(["-vf", fix] if fix else []), "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p", *TAG_709, "-c:a", "aac", "-b:a", "256k", str(raw)], check=True)   # seeks, so an hour-long file is quick
        w = [{**q, "start": round(q["start"] - s, 3), "end": round(q["end"] - s, 3)} for q in W[i0:i1 + 1]]; save(name.with_suffix(".raw.words.json"), w); order = [(b - i0, e - i0) for b, e in R]; h = hooks[n] if n < len(hooks) else ""
        if h: hb, he = map(int, h.split("-")); hb, he = hb - i0, he - i0; order = [(hb, he)] + [q for b, e in order for q in ([(b, hb - 1), (he + 1, e)] if b <= hb and he <= e else [(b, e)]) if q[0] <= q[1]]
        print(f"\n{name.name}  {W[i0]['start']:.1f}-{W[i1]['end']:.1f}s"); subprocess.run([sys.executable, str(HERE / "autocut.py"), str(raw), str(name.with_suffix(".raw.words.json")), "-o", str(name.with_suffix(".mp4")), "--order", ",".join(f"{b}-{e}" for b, e in order), "--pace", a.pace, *(["--clean"] if a.clean else [])], check=True); raw.unlink(); name.with_suffix(".raw.words.json").unlink()
if __name__ == "__main__":
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); q = p.add_subparsers(dest="do", required=True); f = q.add_parser("find"); f.add_argument("video"); f.add_argument("--words"); f.add_argument("--lang"); f.add_argument("--min", type=float, default=20); f.add_argument("--max", type=float, default=60); f.add_argument("--n", type=int, default=8); f.add_argument("-o", "--out", default="clips")
    c = q.add_parser("cut"); c.add_argument("video"); c.add_argument("words_file"); c.add_argument("--take", required=True); c.add_argument("--hook", default=""); c.add_argument("--pace", default="natural", choices=["tight", "natural", "calm"]); c.add_argument("--clean", action="store_true"); c.add_argument("--add", action="store_true", help="keep the clips that are already there"); c.add_argument("-o", "--out", default="clips"); a = p.parse_args(); (find if a.do == "find" else cut)(a)
