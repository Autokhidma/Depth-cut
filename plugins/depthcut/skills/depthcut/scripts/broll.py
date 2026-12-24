"""Pictures and b-roll for the moments that need them, from the user's own files or from an AI generator.
python broll.py plan edit.json [--n 6]             -> shots.json : where a picture helps, what is said there, how long, and a prompt in the look of the edit. Rewrite the prompts, they are drafts
python broll.py place edit.json 3 villa.jpg        puts a file into shot 3:  a photo becomes a slow 3D camera move, a video becomes a full-screen cutaway
     --as full|card|cutout      full screen (default), floating card beside the speaker, or cut-out object (transparent PNG or a photo to cut out)
     --start 1.5  --speed 1.2   for videos        --move push|pull|left|right|orbit   for photos        --mark "AI image"   small honest label
Nothing here generates or spends anything. Read references/material.md before you generate."""
import argparse, copy, pathlib, re, shutil, subprocess, sys
from common import load, probe, save
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent
LOOK = dict(luxe="dark room, cool blue rim light, soft haze, premium", editorial="warm paper tones, soft window light, 35mm film, quiet", bauhaus="flat strong colours, hard light, graphic shapes", press="documentary photo, neutral light, honest detail", noir="low key, hard side light, deep black, metal highlights", neon="night, magenta and blue neon, wet reflections", vox="object on plain light background, even light, easy to cut out", mono="black and white, strong contrast, grain", atlas="aerial or map-like view, muted earth colours", couture="fashion editorial, soft daylight, fabric texture", tonal="one colour family, soft studio light", bounce="bright playful studio, saturated colours", violet="violet and pink gradient light, glossy", orbit="dark space, one bright object, glow", keynote="product on black, one soft key light, very clean", flow="clean modern workspace, soft gradient light", documentary="old film feeling, dust, warm low light", product="macro detail, soft reflections, studio", appetite="close food shot, steam, warm light, shallow focus", night="city night, moving lights, grain", wide="cinematic wide shot, natural light")
IDEA = dict(time="a clock or phone at night showing it is late", money="hands counting cash at a shop counter", message="a phone on a table lighting up with a new message, screen unreadable", order="a paper bag handed over a counter", growth="a busy shop seen from outside, people going in", loss="an empty table in a closed restaurant", steps="hands writing a short list on paper", place="the street front of a small shop", people="a small group of customers talking", phone="a hand holding a phone, screen turned away", ai="a quiet desk with a glowing screen, nobody there, work happening by itself", idea="a lamp switched on in a dark room", food="a fresh dish placed on the pass of a kitchen", health="a calm doctor's office, morning light", fast="a scooter courier leaving fast, motion blur", night="a dark bedroom, phone glowing on the night table", film="a camera on a tripod filming in a room", choice="two doors side by side, one lit", quote="an empty chair with a spotlight", no="a hand closing a laptop")
def plan(a):
    path = pathlib.Path(a.edit).resolve(); E = load(path); W = load(path.parent / E["words"]) if E.get("words") else []; cues = load(SKILL / "brain/cues.json"); from common import about
    R = []
    for i, s in enumerate(E["scenes"]):
        d = s["end"] - s["start"]; say = [w["w"] for w in W if w["start"] >= s["start"] - .1 and w["start"] < s["end"] - .1]; ids = [c["idea"] for c in cues if any(about(w, c["words"]) for w in say)]; T = [L["type"] for L in s.get("layers", [])]; own = any(t in ("image", "object3d", "video", "mosaic", "device", "strip") for t in T) or isinstance(s.get("bg"), dict) and s["bg"].get("type") in ("photo3d", "photo", "clip")
        if own or d < 1.1 or i == 0: continue
        R.append(dict(v=(2.2 if ids else 0) + (1.6 if "tile" in T else 1.1 if T in (["captions"], []) else 0) + min(1.2, d * .4) - (1.5 if "counter" in T or "checklist" in T else 0), i=i, d=d, say=" ".join(say), ids=ids))
    R.sort(key=lambda r: -r["v"]); keep = []
    for r in R:
        if all(abs(r["i"] - k["i"]) > 1 for k in keep): keep.append(r)                 # the speaker must come back between two pictures
        if len(keep) >= a.n: break
    look = LOOK.get(E.get("style"), "natural light, honest"); S = []
    for k, r in enumerate(sorted(keep, key=lambda r: r["i"])):
        idea = next((IDEA[q] for q in r["ids"] if q in IDEA), "a real situation that shows: " + r["say"]); S.append(dict(shot=k + 1, scene=r["i"], seconds=round(r["d"], 1), says=r["say"], kind="video" if r["d"] > 1.8 and k % 2 == 0 else "image", prompt=f"{idea[0].upper() + idea[1:]}. {look}. Vertical 9:16, main subject in the middle third, calm space at the bottom for captions. No text, no logos, no watermark, no recognisable person.", file=""))
    save(path.parent / "shots.json", dict(edit=path.name, look=look, shots=S)); print(f"{len(S)} moments -> shots.json"); [print(f"  {s['shot']}. scene {s['scene'] + 1}, {s['seconds']}s, {s['kind']}: \"{s['says'][:70]}\"\n     {s['prompt'][:150]}") for s in S]
def place(a):
    path = pathlib.Path(a.edit).resolve(); root = path.parent; E = load(path); D = load(root / "shots.json"); s = next((q for q in D["shots"] if q["shot"] == a.shot), None)
    if not s: raise SystemExit("no such shot in shots.json")
    src = pathlib.Path(a.file).resolve(); folder = root / "broll"; folder.mkdir(exist_ok=True); name = f"shot{a.shot}"; vid = src.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv", ".m4v"); f = folder / (name + src.suffix.lower()); f.resolve() == src or shutil.copy(src, f); sc = E["scenes"][s["scene"]]; d = sc["end"] - sc["start"]; rel = f.relative_to(root).as_posix(); run = lambda *c: subprocess.run([sys.executable, *map(str, c)], check=True, cwd=root)
    if vid:
        have = probe(f)["dur"] - a.start; need = d * a.speed + .3
        if have < need: a.speed = round(max(.5, (have - .1) / d), 2); print(f"the video is short, playing it at {a.speed}x speed")
        run(HERE / "prep.py", f, "--name", name, "--matte", "none", "--no-track", "--start", a.start, "--dur", round(d * a.speed + .5, 2), "--work", root / E.get("work", "work"))
    sc["layers"] = [L for L in sc.get("layers", []) if L["type"] not in ("tile", "orb", "dial", "pagelock")]; words = [L for L in sc["layers"] if L["type"] in ("captions", "stack", "script", "counter")]
    if a.how == "full":
        if vid: sc["bg"] = {"type": "clip", "clip": name, "in": 0, "speed": a.speed}
        else: run(HERE / "depth.py", f); sc["bg"] = {"type": "photo3d", "src": rel, "move": a.move}
        sc["person"] = {"hide": True}; sc["overlay"] = "scrim"; sc["layers"] = words or [{"type": "captions"}]; [L.update(color="#ffffff") for L in sc["layers"] if L["type"] == "script"]
        for L in sc["layers"]:
            if L["type"] == "stack": L["y"] = .70; [q.update(color="#ffffff") for q in L["lines"] if isinstance(q, dict) and q.get("color") in ("dark", "light", None)]
        sc.pop("camera", None)
    elif a.how == "card": sc["layers"].append({"type": "video", "clip": name, "w": .52, "x": .5, "y": .70, "at": .15, "ratio": 1.0} if vid else {"type": "image", "src": rel, "w": .48, "x": .5, "y": .72, "at": .15, "frame": "round", "depth": "front"})
    else:
        import cv2; im = cv2.imread(str(f), -1)
        if im.ndim < 3 or im.shape[2] < 4 or im[..., 3].min() > 250: run(HERE / "cutout.py", f); rel = (folder / f"{name}.cut.png").relative_to(root).as_posix()
        sc["layers"].append({"type": "image", "src": rel, "w": .44, "x": .72, "y": .60, "at": .15, "depth": "front"})
    if a.mark: sc["layers"].append({"type": "text", "text": a.mark, "x": .5, "y": .115, "size": 26, "color": "#ffffff", "alpha": .75, "at": 0, "sfx": None})
    s["file"] = rel; save(root / "shots.json", D); save(path, E); print(f"shot {a.shot} is in scene {s['scene'] + 1} ({sc['start']:.1f}-{sc['end']:.1f}s) as {a.how}. Look: python render.py {path.name} --stills {(sc['start'] + sc['end']) / 2:.2f}")
if __name__ == "__main__":
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); q = p.add_subparsers(dest="do", required=True); x = q.add_parser("plan"); x.add_argument("edit"); x.add_argument("--n", type=int, default=6); x = q.add_parser("place"); x.add_argument("edit"); x.add_argument("shot", type=int); x.add_argument("file"); x.add_argument("--as", dest="how", choices=["full", "card", "cutout"], default="full"); x.add_argument("--start", type=float, default=0); x.add_argument("--speed", type=float, default=1); x.add_argument("--move", default="push"); x.add_argument("--mark"); a = p.parse_args(); (plan if a.do == "plan" else place)(a)
