"""Shows the recommended styles on the user's own picture, so they choose with their eyes.
python looks.py talk.mp4 --plan analysis/report.json -o analysis/looks.jpg [--styles luxe,press,editorial]
Prepares one second of the clip and renders one frame per style."""
import argparse, json, pathlib, re, subprocess, sys, tempfile
import cv2, numpy as np
from common import load, save
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent
p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("--plan", required=True); p.add_argument("-o", "--out", default="analysis/looks.jpg"); p.add_argument("--styles"); a = p.parse_args()
R = load(a.plan); D = R["plan"]; names = a.styles.split(",") if a.styles else [s["style"] for s in D["styles"]]; I = load(SKILL / "brain/styles.json"); person = R["person"]["seen"] > .3; hook = (R.get("hooks") or [{"text": "Your best line here", "start": 1, "end": 3}])[0]
STOP = set("the a an and or but so to of in on at for with is are was were be it they we you i he she my your our their this that never not no le la les un une des de et ou mais il elle on nous vous je tu est sont que qui pas في من على إلى هذا".split()); clean = lambda w: re.sub(r"^[^\w%$€]+|[^\w%$€]+$", "", w); ws = [clean(w) for w in hook["text"].split() if clean(w)]; sc = lambda i: (9 if re.search(r"\d", ws[i]) else 0) + min(9, len(ws[i])) - (20 if ws[i].lower() in STOP else 0) - (3 if len(ws[i]) > 11 else 0); k = max(range(min(len(ws), 9)), key=sc); kw = ws[k] + (" " + ws[k + 1] if ws[k].isdigit() and k + 1 < len(ws) else ""); lead = " ".join(ws[max(0, k - 3):k])
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); mid = min(max(0, (hook["start"] + hook["end"]) / 2 - .5), max(0, R["file"]["dur"] - 1.1)); kind = "person" if person else "depth" if D["kind"] in ("place", "montage") else "none"
    subprocess.run([sys.executable, str(HERE / "prep.py"), str(pathlib.Path(a.video).resolve()), "--name", "look", "--work", str(tmp / "work"), "--start", f"{mid:.2f}", "--dur", "1", "--matte", kind, "--no-track", *(["--vf", D["fix"]["vf"]] if D.get("fix", {}).get("vf") else [])], check=True, stdout=subprocess.DEVNULL)
    save(tmp / "w.json", [dict(w=w, start=round(i * .12, 2), end=round(i * .12 + .11, 2)) for i, w in enumerate(ws)]); wall = R["person"]["wall"] or "#808080"; bright = sum(q * int(wall[i:i + 2], 16) / 255 for q, i in ((.3, 1), (.59, 3), (.11, 5))) > .5; f = R["person"]["face"]; big = f and f[2] * max(1, R["file"]["w"] / (R["file"]["h"] * 9 / 16)) > .42; tight = person and (R["person"]["top"] < .15 or big and len(kw) < 8); im = []
    for n in names:
        st = load(SKILL / "styles" / f"{n}.json"); soft = I[n]["captions"] == "soft"; ink = "#17151A" if bright and n not in ("neon", "luxe", "noir", "press", "documentary", "keynote") else "#ffffff"; L = []; scn = {"start": 0, "end": 1, "layers": L}
        if tight: L.append({"type": "stack", "y": .66, "lines": ([{"text": lead, "size": 66, "color": "#ffffff"}] if lead else []) + [{"text": kw, "size": 200, "color": "glow" if n in ("couture", "editorial", "press", "tonal", "luxe") else "#ffffff"}]}); scn["overlay"] = "scrim"
        elif soft and n not in ("neon", "keynote", "product", "bauhaus", "tonal"): L.append({"type": "stack", "depth": "behind", "lines": ([{"text": lead, "size": 90, "color": "accent" if n == "couture" else ink, **({"font": "italic"} if n == "couture" else {})}] if lead else []) + [{"text": kw, "size": 230, "color": "accent" if n != "documentary" else "light"}]})
        else: L.append({"type": "word", "text": kw, **({"lead": lead, "leadColor": ink} if lead else {})})
        if n == "luxe" and not tight: L.append({"type": "ribbon"})
        if n in ("editorial", "couture", "bauhaus"): L.append({"type": "marks", "kind": "cross", "px": .88, "py": .12, "line": 2})
        if bright and n in ("neon", "violet", "orbit", "keynote", "flow", "documentary"): scn["grade"] = "dark"
        save(tmp / f"{n}.json", {"style": n, "clips": ["look"], "voice": "none", "words": "w.json", "scenes": [scn], **({"theme": D["theme"]} if n == names[0] and D.get("theme") else {})}); r = subprocess.run([sys.executable, str(HERE / "render.py"), str(tmp / f"{n}.json"), "--stills", "0.94"], capture_output=True, text=True)
        if r.returncode: print(n, "failed:", r.stderr.strip().splitlines()[-1][:200]); continue
        x = cv2.imread(str(next((tmp / "stills").glob("0*.jpg")))); x = cv2.resize(x, (540, int(540 * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA); bar = np.full((70, 540, 3), 24, np.uint8); cv2.putText(bar, f"{len(im) + 1}  {n}", (18, 46), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2, cv2.LINE_AA); im += [np.vstack([bar, x])]
    o = np.hstack([q for z in im for q in (z, np.full((z.shape[0], 12, 3), 24, np.uint8))][:-1]); pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(a.out, o, [cv2.IMWRITE_JPEG_QUALITY, 90]); print("looks ->", a.out)
