"""Three openings for the same video, to post or test which one holds people.
python hooks.py propose edit.json                 -> hooks.json : A strongest sentence first, B question or number on screen, C fast teaser of what comes. A draft: rewrite the texts
python hooks.py build edit.json hooks.json [--render] [--draft] [-o out]    -> edit.A.json, edit.B.json, edit.C.json (+ final.A.mp4 ...). The body is rendered once and reused
hooks.json: {"hooks":[{"name":"A","why":"...","scenes":[ scenes with their own time from 0 ],"voice":[12.4,15.1],"drop":0,"join":"whip"}]}
  voice: these seconds of the edited talk are heard under the opening (leave out for music and effects only).  drop: skip the first n scenes of the body.  join: transition into the body"""
import argparse, copy, json, pathlib, re, subprocess, sys, tempfile
from common import load, probe, save
from words import pieces
HERE = pathlib.Path(__file__).resolve().parent
def parts(edit):
    root = pathlib.Path(edit).resolve().parent; E = load(edit); W = load(root / E["words"]) if E.get("words") else []; first = (E.get("clips") or [None])[0]; M = load(root / E.get("work", "work") / first / "meta.json") if first else {}
    v = E.get("voice"); src, off = (None, 0) if v == "none" else (root / v, 0) if v else (pathlib.Path(M.get("source", "")), M.get("start", 0)); src = src if src is None or src.is_file() else root / src; return root, E, W, first, src, off
def propose(a):
    import analyze
    root, E, W, first, src, off = parts(a.edit); S = [s for s in analyze.read(W, dict(spans=[]))["sentences"] if not s["drop"]] if len(W) > 6 else []; order = sorted([s for s in S if not s["greeting"] and not s["cta"]], key=lambda s: -s["hook"]); H = []; fps = E.get("fps", 30); snap = lambda t: round(round(t * fps) / fps, 6)
    def spoken(s, most=3.8):
        i0, i1 = s["words"]; j = i1
        while j > i0 + 2 and W[j]["end"] - W[i0]["start"] > most: j -= 1
        if j < i1: c = [k for k in range(i0 + 2, j + 1) if re.search(r"[,،;:]$", W[k]["w"]) or W[k + 1]["start"] - W[k]["end"] > .15]; j = c[-1] if c else j
        return i0, j
    B = E["scenes"]; hello = max([q["end"] for q in S if q["greeting"] and q["start"] < 6] or [0]); drop = next((i for i, b in enumerate(B) if b["start"] >= hello - .35), 0) if hello else 0       # nobody needs the greeting after a strong opening
    if order:
        s = next((q for q in order if q is not S[0]), order[0]); near = s["start"] - B[drop]["start"] < 1; i0, i1 = spoken(s, 6 if near else 3.8); t0 = max(0, W[i0]["start"] - .06); t1 = W[i1]["end"] + .12
        with tempfile.TemporaryDirectory() as tmp:
            M = load(root / E.get("work", "work") / first / "meta.json") if first else {}; hd = M.get("head"); m = [sorted(q[k] for q in hd)[len(hd) // 2] for k in range(4)] if hd else [.5, .2, .3, .22]; save(pathlib.Path(tmp) / "p.json", dict(person=dict(seen=1, top=m[1], face=[m[0], m[1], m[2] * .8, m[3]]), file=dict(w=9, h=16)))      # how much room is above the head
            save(pathlib.Path(tmp) / "w.json", [{**w, "start": round(w["start"] - t0, 3), "end": round(w["end"] - t0, 3)} for w in W[i0:i1 + 1]]); subprocess.run([sys.executable, str(HERE / "scaffold.py"), str(pathlib.Path(tmp) / "w.json"), "--plan", str(pathlib.Path(tmp) / "p.json"), "--style", E["style"], "--clip", first or "main", "--no-cutaways", "--energy", "tight", "-o", str(pathlib.Path(tmp) / "e.json")], check=True, capture_output=True); sc = load(pathlib.Path(tmp) / "e.json")["scenes"]
        end = snap(t1 - t0)
        for q in sc: q["start"], q["end"] = snap(q["start"]), snap(q["end"])
        sc = [q for q in sc if q["start"] < end - .2]; sc[-1]["end"] = end; H.append(dict(name="A", why="opens on the strongest sentence: " + s["text"][:90], voice=[round(t0, 3), round(t1, 3)], scenes=sc, drop=next((i for i, b in enumerate(B) if b["start"] >= t1 - .3), drop) if near else drop))      # never say the same line twice in a row
        s = next((q for q in order if "?" in q["text"] or "؟" in q["text"]), None) or next((q for q in order if q["number"] and q["text"] not in H[0]["why"]), None) or order[min(1, len(order) - 1)]; w = [q.strip(".,;:!") for q in s["text"].split()][:9]; w = w[:next((k for k in range(len(w), 2, -1) if w[k - 1].lower() not in "a an the in on of to for and or their your my his her its with that is are de la le les un une des et du en dans pour avec leur leurs votre في من على و إلى تاع".split()), len(w))]; L = [" ".join(q) for q in pieces(w, 17)][:3]; big = max(range(len(L)), key=lambda i: (bool(re.search(r"\d", L[i])), len(L[i])))
        H.append(dict(name="B", why="question or number on screen before anybody speaks. Shorten it to 3-6 strong words", scenes=[{"start": 0, "end": snap(1.9), "clip": first, "in": round(max(0, s["start"]), 2), "bg": {"type": "original", "blur": 26, "grade": "dark"}, "person": {"hide": True}, "layers": [{"type": "stack", "y": .46, "at": .05, "lines": [{"text": t, "size": 150 if i == big else 96, "color": "accent" if i == big else "#ffffff", "at": round(i * .22, 2)} for i, t in enumerate(L)]}, {"type": "fx", "kind": "zoompulse", "at": 0, "until": .5, "sfx": "impact"}]}], drop=drop))
    busy = lambda s: sum(3 if L["type"] in ("counter", "chart", "image", "object3d", "video", "device", "mosaic", "tile", "checklist", "chat", "slab") else 1 if L["type"] != "captions" else 0 for L in s.get("layers", [])) + (1 if s.get("bg") else 0); pick = sorted(sorted(range(1, len(B)), key=lambda i: -busy(B[i]))[:4]); sc = []; t = 0
    for i in pick:
        s = copy.deepcopy(B[i]); d = s["end"] - s["start"]; o = round(max(0, min(d - .45, d * .6)), 3); s.pop("transition", None); s.pop("enter", None); s.pop("camera", None); s["layers"] = [L for L in s["layers"] if L["type"] not in ("captions", "fx", "script")]
        for L in s["layers"]: L["at"] = round(L.get("at", 0) - o, 3); L.update({"until": round(L["until"] - o, 3)} if "until" in L else {}); L["sfx"] = None
        s["layers"] = [L for L in s["layers"] if L.get("until", 1) > .2 and L["at"] < .3]
        if (s.get("clip") or first) == first: s["in"] = round(s.get("in", B[i]["start"]) + o, 3)
        s["start"], s["end"] = snap(t), snap(t + .42); s["camera"] = {"from": 1.08, "to": 1.0}; t = s["end"]; sc.append(s)
    if len(sc) >= 2: H.append(dict(name="C", why="fast teaser of the best pictures that come later", scenes=sc, sfx=[{"at": s["start"], "kind": "shutter"} for s in sc] + [{"at": t, "kind": "riser"}], drop=drop))
    save(root / "hooks.json", dict(hooks=H)); print(f"{len(H)} openings -> {root / 'hooks.json'}"); [print(f"  {h['name']}  {h['scenes'][-1]['end']:.1f}s  {h['why']}" + (f"   (skips the first {h['drop']} scenes)" if h.get("drop") else "")) for h in H]
def build(a):
    root, E, W, first, src, off = parts(a.edit); stem = pathlib.Path(a.edit).stem; fps = E.get("fps", 30); snap = lambda t: round(round(t * fps) / fps, 6); two = load(root / E["second"]) if E.get("second") else []; made = []; out = pathlib.Path(a.out or root); out.mkdir(parents=True, exist_ok=True)
    for h in load(a.hooks)["hooks"]:
        n = h.get("drop", 0); B = copy.deepcopy(E["scenes"][n:]); b0 = B[0]["start"]; O = copy.deepcopy(h["scenes"]); d = snap(O[-1]["end"]); O[-1]["end"] = d; v = h.get("voice"); X = {k: x for k, x in E.items() if k not in ("scenes", "words", "voice", "second", "sfx")}; name = h["name"]; total = E["scenes"][-1]["end"]
        for s in O:
            if (s.get("clip") or first) == first and "in" not in s and first and not (s.get("person", {}).get("hide") and s.get("bg")): s["in"] = round((v[0] if v else 0) + s["start"], 4)
        for s in B:
            if (s.get("clip") or first) == first and "in" not in s and first: s["in"] = s["start"]
            s["start"], s["end"] = round(s["start"] - b0 + d, 6), round(s["end"] - b0 + d, 6)
        if two and v: [s["layers"].append({"type": "captions", "only": "second", "y": .80}) for s in O if not any(L["type"] == "captions" for L in s.get("layers", []))]
        if h.get("join", "auto") != "cut": B[0]["transition"] = h.get("join") or next((s["transition"] for s in E["scenes"] if s.get("transition", "cut") != "cut"), "whip")
        move = lambda L, edge=.02: [{**w, "start": round(max(0, w["start"] - v[0]), 3), "end": round(min(w["end"], v[1]) - v[0], 3)} for w in L if v and (w["start"] >= v[0] - .02 or edge > 1 and w["end"] > v[0] + .25) and w["start"] < v[1] - .05] + [{**w, "start": round(w["start"] - b0 + d, 3), "end": round(w["end"] - b0 + d, 3)} for w in L if w["start"] >= b0 - .15]
        X["scenes"] = O + B; X["sfx"] = h.get("sfx", []) + [{**q, "at": round(q["at"] - b0 + d, 3)} for q in E.get("sfx", []) if q["at"] >= b0]
        if W: save(root / f"words.{name}.json", move(W)); X["words"] = f"words.{name}.json"
        if two: save(root / f"second.{name}.json", move(two, 9)); X["second"] = f"second.{name}.json"
        X["voice"] = "none"
        if src and src.is_file() and probe(src)["audio"]:
            a0, a1 = (off + v[0], off + v[1]) if v else (off, off + .01); f = f"[0:a]aformat=channel_layouts=stereo:sample_rates=48000,asplit=2[x][y];[x]atrim={a0:.4f}:{a1:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(0, a1 - a0 - .03):.3f}:d=0.03" + (",volume=0" if not v else "") + f",apad,atrim=0:{d:.4f}[o];[y]atrim={off + b0:.4f}:{off + total:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01[b];[o][b]concat=n=2:v=0:a=1[a]"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", f, "-map", "[a]", str(root / f"voice.{name}.wav")], check=True); X["voice"] = f"voice.{name}.wav"
        e = root / f"{stem}.{name}.json"; save(e, X); made.append((name, e, d)); print(f"{name}: {e.name}, opening {d:.1f}s, whole video {X['scenes'][-1]['end']:.1f}s   {h.get('why', '')[:80]}")
    for name, e, d in made:
        if a.render: subprocess.run([sys.executable, str(HERE / "render.py"), str(e), "-o", str(out / f"final.{name}.mp4"), *(["--draft"] if a.draft else [])], check=True)
    if not a.render: print("Check every opening: python render.py edit.A.json --check --stills 0.2,0.8,1.5   then build again with --render")
if __name__ == "__main__":
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); q = p.add_subparsers(dest="do", required=True); x = q.add_parser("propose"); x.add_argument("edit"); x = q.add_parser("build"); x.add_argument("edit"); x.add_argument("hooks"); x.add_argument("--render", action="store_true"); x.add_argument("--draft", action="store_true"); x.add_argument("-o", "--out"); a = p.parse_args(); (propose if a.do == "propose" else build)(a)
