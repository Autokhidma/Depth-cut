"""Check, correct, translate and export the spoken words.
python words.py sheet words.json                      -> words.lines.txt : one sentence per line. Correct spelling, names and numbers there
python words.py apply words.json words.lines.txt      puts the corrections back; every word keeps its time
python words.py sheet words.json --to fr              -> words.fr.txt : same lines, to be replaced by the translation (Claude writes it)
python words.py second words.fr.txt words.json        -> second.json : second caption language, use it with "second":"second.json" in edit.json
python words.py srt words.json [--second second.json] [--vtt] [-o subs.srt]      subtitle file for YouTube, TikTok, Facebook
python words.py text words.json                       plain text with times"""
import argparse, difflib, pathlib, re
from common import load, save
def sentences(W, most=16, gap=.55):
    if sum(bool(re.search(r"[.?!؟]$", w["w"])) for w in W) * 24 < len(W): most = min(most, 8)      # Arabic and Darija come without full stops: shorter lines, split at the small pauses
    out = [[]]
    for i, w in enumerate(W):
        out[-1].append(i); n = W[i + 1] if i + 1 < len(W) else None
        if n and (re.search(r"[.?!؟]$", w["w"]) or n["start"] - w["end"] > gap or len(out[-1]) >= most and (re.search(r"[,،]$", w["w"]) or n["start"] - w["end"] > .16) or len(out[-1]) >= most * 1.6): out.append([])
    return [s for s in out if s]
stamp = lambda t: f"{int(t // 60):02d}:{t % 60:04.1f}"
norm = lambda s: re.sub(r"[^\w]", "", s.lower())
def read(f): return {int(m[1]): m[2].strip() for m in (re.match(r"\s*(\d+)\s*\|[^|]*\|\s*(.*)$", q) for q in pathlib.Path(f).read_text(encoding="utf-8").splitlines()) if m}
def share(words, a, b):
    n = [len(w) + 1.5 for w in words]; out = []; t = a
    for w, k in zip(words, n): e = t + (b - a) * k / sum(n); out.append({"w": w, "start": round(t, 3), "end": round(e, 3)}); t = e
    return out
def pieces(words, most):
    """split a sentence into parts of about the same length, after a comma and never after a tiny word when possible"""
    n = max(1, -(-len(" ".join(words)) // most)); out = []; i = 0
    for k in range(n, 0, -1):
        rest = words[i:]; want = len(" ".join(rest)) / k
        if k == 1: out.append(rest); break
        best = min(range(1, len(rest) - k + 2), key=lambda j: abs(len(" ".join(rest[:j])) - want) - (7 if re.search(r"[,،;:.]$", rest[j - 1]) else 0) + (6 if len(norm(rest[j - 1])) < 4 else 0)) if len(rest) >= k else len(rest); out.append(rest[:best]); i += best
        if i >= len(words): break
    return [q for q in out if q]
def retime(old, text):
    """new wording on the old times: unchanged words keep theirs, changed ones share the gap they replace"""
    new = text.split(); out = []
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [norm(w["w"]) for w in old], [norm(w) for w in new], autojunk=False).get_opcodes():
        if tag == "equal": out += [{**o, "w": w} for o, w in zip(old[i0:i1], new[j0:j1])]
        elif j1 > j0:
            if i1 > i0: a, b = old[i0]["start"], old[i1 - 1]["end"]
            else:                                                                    # a word that was missed: take room from the pause, or from the neighbour
                a = out[-1]["end"] if out else old[0]["start"] - .2; b = old[i0]["start"] if i0 < len(old) else a + .25 * (j1 - j0)
                if b - a < .12 * (j1 - j0) and out: a = max(out[-1]["start"] + .1, a - .15 * (j1 - j0)); out[-1]["end"] = round(a, 3)
                b = max(b, a + .1 * (j1 - j0))
            out += share(new[j0:j1], max(0, a), b)
    return out
def main():
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("do", choices=["sheet", "apply", "second", "srt", "text"]); p.add_argument("a"); p.add_argument("b", nargs="?"); p.add_argument("--to"); p.add_argument("--second"); p.add_argument("--vtt", action="store_true"); p.add_argument("-o", "--out"); q = p.parse_args(); base = pathlib.Path(q.a)
    if q.do in ("sheet", "text"):
        W = load(q.a); L = [f"{n + 1:>3} | {stamp(W[s[0]]['start'])} | " + " ".join(W[i]["w"] for i in s) for n, s in enumerate(sentences(W))]
        if q.do == "text": return print("\n".join(L))
        f = pathlib.Path(q.out or base.with_name(f"{base.stem}.{q.to or 'lines'}.txt")); f.write_text((f"# Replace the text of every line by its {q.to} translation (short, spoken, same meaning). Keep the numbers.\n" if q.to else "# Correct the text. Keep the number at the start of each line. Write numbers the way they should appear on screen.\n") + "\n".join(L) + "\n", encoding="utf-8"); print(f"{len(L)} lines -> {f}"); print("\n".join(L))
    elif q.do == "apply":
        W = load(q.a); T = read(q.b); out = []; n = 0
        for k, s in enumerate(sentences(W)): old = [W[i] for i in s]; t = T.get(k + 1); new = old if t is None else retime(old, t) if t else []; n += [w["w"] for w in new] != [w["w"] for w in old]; out += new
        save(q.out or q.a, out); print(f"{n} lines changed, {len(W)} -> {len(out)} words -> {q.out or q.a}")
    elif q.do == "second":
        T = read(q.a); W = load(q.b or "words.json"); out = []
        for k, s in enumerate(sentences(W)):
            t = T.get(k + 1, "").split(); a, b = W[s[0]]["start"], W[s[-1]]["end"]
            if not t: continue
            P = [" ".join(c) for c in pieces(t, 46)]; out += [{"text": c["w"], "start": c["start"], "end": c["end"]} for c in share(P, a, b)]
        for c, d in zip(out, out[1:]): c["end"] = d["start"] if d["start"] - c["end"] < .8 else round(c["end"] + .4, 3)
        save(q.out or "second.json", out); print(f"{len(out)} captions -> {q.out or 'second.json'}")
    else:
        W = load(q.a); S = load(q.second) if q.second else []; sep = "." if q.vtt else ","; hms = lambda t: f"{int(t // 3600):02d}:{int(t // 60 % 60):02d}:{int(t % 60):02d}{sep}{int(round(t % 1 * 1000)) % 1000:03d}"; C = []
        for s in sentences(W, 12):
            for c in pieces([W[i]["w"] for i in s], 72): C.append(s[:len(c)]); s = s[len(c):]
        out = ["WEBVTT\n"] if q.vtt else []
        for n, c in enumerate(C):
            t = " ".join(W[i]["w"] for i in c); a, b = W[c[0]]["start"], W[c[-1]]["end"]; b = min(max(b + .15, a + .8), W[C[n + 1][0]]["start"] - .02 if n + 1 < len(C) else b + .5)
            if len(t) > 40: m = min((m.start() for m in re.finditer(" ", t)), key=lambda k: abs(k - len(t) / 2)); t = t[:m] + "\n" + t[m + 1:]
            z = " ".join(x["text"] for x in S if x["start"] < b - .15 and x["end"] > a + .15); out.append(f"{n + 1}\n{hms(a)} --> {hms(b)}\n{t}" + (f"\n{z}" if z else "") + "\n")
        f = pathlib.Path(q.out or base.with_suffix(".vtt" if q.vtt else ".srt")); f.write_text("\n".join(out), encoding="utf-8"); print(f"{len(C)} subtitles -> {f}")
if __name__ == "__main__": main()
