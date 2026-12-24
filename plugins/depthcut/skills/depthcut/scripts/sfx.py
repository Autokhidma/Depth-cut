"""Sound design with a real library: 693 free sounds (CC0, 373 of them recorded), levelled, and each one knows its own hit point, so it lands on the frame.
  python sfx.py find "paper tear"        search; every id can be used as "kind" in edit.json
  python sfx.py play rec-paper-a out.wav one sound, or several ids in a row
  python sfx.py demo out.wav             every standard kind
In edit.json: {"at":2.4,"kind":"whoosh"} standard kind, {"kind":"rec-zipper-a"} exact sound, {"kind":"scissors"} best match, {"kind":"whoosh+thud"} two together,
{"at":3,"kind":"rain","dur":4} a room or nature sound that lasts, with soft ends. The same kind never plays the same file twice in a row.
Your own pack wins: put  sfx/whoosh.wav, sfx/impact_1.wav, ...  next to edit.json. "sounds":"synth" in edit.json goes back to the built-in generated sounds."""
import json, pathlib, subprocess, wave
import numpy as np
from scipy.signal import fftconvolve, istft, stft
SR = 48000
R = np.random.default_rng(11)
t_ = lambda d: np.arange(int(SR * d)) / SR
def shaped(d, centre, width, seed=None):
    """noise with a moving band: centre/width are functions of 0..1 in Hz / octaves"""
    n = int(SR * d); f, tt, Z = stft(R.standard_normal(n + 4096), SR, nperseg=1024); k = np.clip(tt / d, 0, 1)
    c = np.asarray([centre(x) for x in k]); w = np.asarray([width(x) for x in k]); g = np.exp(-.5 * (np.log2(np.maximum(f, 20)[:, None] / c) / w) ** 2)
    return istft(Z * g, SR, nperseg=1024)[1][:n]
def sweep(f0, f1, d, curve=1.0): k = (t_(d) / d) ** curve; return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** k) / SR)
norm = lambda x, p: x / (np.abs(x).max() + 1e-9) * p
def verb(x, d=1.1, wet=.22, dark=3500):
    n = int(SR * d); e = np.exp(-np.arange(n) / SR * 6.5 / d); L, Q = (shaped(d, lambda k: dark * (1 - .6 * k) + 200, lambda k: 1.3) * e for _ in range(2)); x = np.pad(np.atleast_2d(x.T).T if x.ndim == 2 else np.stack([x, x], 1), ((0, n), (0, 0)))
    w = np.stack([fftconvolve(x[:, i], h)[:len(x)] for i, h in enumerate((L, Q))], 1); return x + norm(w, wet * np.abs(x).max())
def pan(x, a, b=None): # -1 left .. 1 right, optionally moving
    p = np.linspace(a, a if b is None else b, len(x)); return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * 1.3
def fade(x, a=.003, r=.01): n = len(x); e = np.minimum(1, np.minimum(np.arange(n) / (a * SR + 1), (n - np.arange(n)) / (r * SR + 1))); return x * (e if x.ndim == 1 else e[:, None])

def whoosh(d=.5, hi=4200, peak=.55): b = lambda k: np.sin(np.pi * min(1, k ** .85)) ; x = shaped(d, lambda k: 260 + hi * b(k) ** 2, lambda k: .95) * np.sin(np.pi * t_(d) / d) ** 1.8; s = sweep(90, 210, d) * np.sin(np.pi * t_(d) / d) ** 2; return pan(fade(norm(norm(x, 1) + .35 * s, peak)), -.7, .7)
def swipe(): return whoosh(.24, 7000, .36)
def deep(): x = shaped(.85, lambda k: 120 + 900 * np.sin(np.pi * k), lambda k: 1.1) * np.sin(np.pi * t_(.85) / .85) ** 1.5; return verb(pan(norm(x, .55), .6, -.6), .9, .3, 1800)
def pop(f=560): t = t_(.13); x = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * np.exp(-t * 70))) / SR) * np.exp(-t * 36); return verb(norm(x + .15 * shaped(.13, lambda k: 5000, lambda k: .6) * np.exp(-t * 200), .4), .25, .1)
def bubble(): t = t_(.12); return pan(norm(np.sin(2 * np.pi * np.cumsum(300 + 900 * (t / .12) ** 2) / SR) * np.sin(np.pi * t / .12) ** .8, .3), .2)
def impact(): t = t_(.9); b = np.sin(2 * np.pi * np.cumsum(44 + 130 * np.exp(-t * 26)) / SR) * np.exp(-t * 5.2); c = shaped(.9, lambda k: 2600 * np.exp(-6 * k) + 200, lambda k: 1.5) * np.exp(-t * 24); return verb(norm(np.tanh(1.8 * (b + .8 * norm(c, 1))), .85), 1.3, .26, 2200)
def thud(): t = t_(.28); b = np.sin(2 * np.pi * np.cumsum(62 + 120 * np.exp(-t * 40)) / SR) * np.exp(-t * 15); c = shaped(.28, lambda k: 1500, lambda k: 1.2) * np.exp(-t * 60); return verb(fade(norm(b + .35 * norm(c, 1), .5)), .35, .1)
def boom(): t = t_(1.9); return verb(norm(np.sin(2 * np.pi * np.cumsum(30 + 55 * np.exp(-t * 3)) / SR) * np.exp(-t * 2.1), .8), 1.5, .2, 900)
def riser(d=1.3): t = t_(d); k = t / d; x = norm(shaped(d, lambda q: 350 + 7000 * q ** 2.2, lambda q: .9), 1) + .3 * sweep(150, 1200, d, 1.6) + .15 * sweep(226, 1800, d, 1.6); return verb(pan(norm(x * k ** 2.4, .55), -.3, .3), .5, .15)
def reverse(): x = impact()[:int(SR * .8)][::-1]; return fade(norm(x, .4), .05, .004)
def click(): t = t_(.03); return pan(norm(shaped(.03, lambda k: 3200, lambda k: .5) * np.exp(-t * 260) + .4 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 300), .4), 0)
def typing(n=9):
    out = np.zeros((int(SR * (n * .058 + .1)), 2))
    for i in range(n): c = shaped(.035, lambda k, q=R.uniform(1800, 4200): q, lambda k: .6) * np.exp(-t_(.035) * R.uniform(150, 260)); j = int(SR * (i * .058 + R.uniform(0, .012))); c = pan(norm(c, R.uniform(.14, .3)), R.uniform(-.3, .3)); out[j:j + len(c)] += c
    return out
def ticks(n=16):
    out = np.zeros((int(SR * 1.25), 2))
    for i in range(n): j = int(SR * 1.15 * (1 - (1 - i / n) ** 2.2)); c = click()[:, 0] * (.35 + .5 * i / n); out[j:j + len(c)] += c[:, None]
    return out
def ding(f=1320): t = t_(1.1); x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) for a, r, q in [(1, 1, 5), (.5, 2.01, 7), (.28, 3.02, 11), (.2, 1.5, 6)]); return verb(fade(norm(x, .26)), 1.0, .3, 5000)
def notify(): a, b = ding(1175)[:int(SR * .9)], ding(1568)[:int(SR * .9)]; o = np.zeros((int(SR * 1.05), 2)); o[:len(a)] += a * .8; j = int(SR * .11); o[j:j + len(b)] += b; return fade(o, .002, .2)
def shimmer(): t = t_(1.1); x = sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * (3 + i * .6)) * np.minimum(1, np.maximum(0, t - i * .035) * 80) for i, f in enumerate([1047, 1319, 1568, 2093, 2637, 3136])); return verb(pan(fade(norm(x, .22)), -.5, .5), 1.2, .4, 6000)
def paper(): d = .42; t = t_(d); x = shaped(d, lambda k: 3200 + 1800 * np.sin(9 * k), lambda k: .9); g = np.repeat(R.uniform(.1, 1, 60) ** 2, len(t) // 60 + 1)[:len(t)]; g = np.convolve(g, np.ones(300) / 300, "same"); return pan(norm(x * g * np.sin(np.pi * t / d) ** .7, .5), -.4, .4)
def shutter(): o = np.zeros(int(SR * .2)); [o.__setitem__(slice(j, j + 2880), o[j:j + 2880] + norm(shaped(.06, lambda k: 2600, lambda k: 1.0) * np.exp(-t_(.06) * 110), a)) for j, a in ((0, .4), (int(SR * .075), .3))]; return verb(o, .3, .12)
def glitch(): d = .3; t = t_(d); x = np.sign(np.sin(2 * np.pi * 90 * t)) * shaped(d, lambda k: 2500, lambda k: 1.3); g = np.repeat(R.integers(0, 2, 24), len(t) // 24 + 1)[:len(t)]; return pan(norm(x * g, .3), -.6, .6)
def static(): t = t_(.4); return pan(norm(shaped(.4, lambda k: 4000, lambda k: 1.6) * np.sin(np.pi * t / .4) ** .5, .26), 0)
def heartbeat(): o = np.zeros(int(SR * .7)); b = thud()[:, 0]; o[:len(b)][:len(o)] += b[:len(o)]; j = int(SR * .2); m = min(len(b), len(o) - j); o[j:j + m] += .7 * b[:m]; return pan(o, 0)
def bass(): t = t_(.6); return pan(fade(norm(np.tanh(3 * np.sin(2 * np.pi * np.cumsum(41 + 40 * np.exp(-t * 18)) / SR)) * np.exp(-t * 3.5), .5)), 0)
def tap(): t = t_(.09); x = np.sin(2 * np.pi * np.cumsum(180 + 420 * np.exp(-t * 90)) / SR) * np.exp(-t * 55) + .35 * norm(shaped(.09, lambda k: 2200, lambda k: .8) * np.exp(-t * 150), 1); return verb(norm(x, .42), .3, .12)
def soft(): d = .34; t = t_(d); x = norm(shaped(d, lambda k: 700 - 420 * k, lambda k: 1.0) * np.exp(-t * 11) * np.minimum(1, t * 60), 1) + .7 * np.sin(2 * np.pi * np.cumsum(70 + 50 * np.exp(-t * 20)) / SR) * np.exp(-t * 14); return verb(fade(norm(x, .38)), .7, .28, 2400)
def neon(): d = .42; t = t_(d); g = np.repeat((R.random(14) > .38).astype(float), len(t) // 14 + 1)[:len(t)]; g[int(len(t) * .55):] = 1; g = np.convolve(g, np.ones(90) / 90, "same"); x = np.tanh(3 * sum(np.sin(2 * np.pi * 100 * k * t) / k for k in (1, 2, 3, 5, 7, 12))) + .5 * norm(shaped(d, lambda k: 5200, lambda k: .7), 1); return pan(fade(norm(x * g * np.exp(-t * 3.2), .24), .002, .12), -.2, .2)
def cash(): o = np.zeros((int(SR * 1.2), 2)); a = shutter(); o[:len(a)][:len(o)] += a[:len(o)] * .8; [o.__setitem__(slice(j, j + len(b)), o[j:j + len(b)] + b) for j, b in ((int(SR * .09), ding(2093)[:int(SR * .8)] * .8), (int(SR * .16), ding(2637)[:int(SR * .8)] * .7))]; return fade(o, .001, .2)
def focus(): d = .3; t = t_(d); x = shaped(d, lambda k: 1400 + 2600 * k, lambda k: .45) * np.sin(np.pi * t / d) + .12 * np.sin(2 * np.pi * np.cumsum(620 + 240 * t / d) / SR) * np.sin(np.pi * t / d); return pan(norm(x, .26), 0)
def toggle(): o = np.zeros((int(SR * .14), 2)); a = click(); o[:len(a)] += a; j = int(SR * .055); o[j:j + len(a)] += a * .7; return o
def chalk(): d = .5; t = t_(d); g = np.abs(np.sin(np.pi * 4 * t / d)) ** .6 * (.6 + .4 * R.random(len(t) // 400 + 1).repeat(400)[:len(t)]); return pan(norm(shaped(d, lambda k: 3400 + 900 * np.sin(20 * k), lambda k: .5) * g, .3), -.2, .25)
def flicker(): d = .18; t = t_(d); g = (np.sin(2 * np.pi * 34 * t) > 0).astype(float); return pan(norm(shaped(d, lambda k: 6000, lambda k: 1.2) * np.convolve(g, np.ones(40) / 40, "same"), .34), -.5, .5)
def drone(d=4.0): t = t_(d); e = np.minimum(1, t / 1.2) * np.minimum(1, (d - t) / 1.6); x = sum(a * np.sin(2 * np.pi * f * t + 2 * np.sin(2 * np.pi * .13 * i * t)) for i, (f, a) in enumerate([(41.2, 1), (61.8, .6), (82.4, .4), (123.6, .22), (164.8, .12)], 1)) + .5 * norm(shaped(d, lambda k: 260, lambda k: .8), 1); return verb(norm(x * e, .38), 1.4, .35, 1200)
KINDS = {f.__name__: f for f in (tap, soft, neon, cash, focus, toggle, chalk, flicker, drone, whoosh, swipe, deep, pop, bubble, impact, thud, boom, riser, reverse, click, typing, ticks, ding, notify, shimmer, paper, shutter, glitch, static, heartbeat, bass)}
TAIL = {"riser", "reverse"}                                       # these END on the cue
LAYER = dict(word="thud", image="pop", object3d="whoosh", card="pop", pill="bubble", disc="pop", block="thud", search="typing", code="typing", ribbon="shimmer", strip="shutter", chat="bubble", comment="bubble", notify="notify", menu="swipe", checklist="click", counter="ticks", timer="ticks", chart="swipe", nodes="bubble", steps="click", progress="ticks", streak="click", slab="impact", arc="swipe", wall="deep", script=None, text=None, captions=None, ring=None, arrow="swipe", scribble="marker", callout="click", measure="click", polygon="shimmer", route="swipe", pin="thud", specs="pop", video="whoosh", timeline="swipe", beam="deep", particles=None, cursor=None, stack="tap", ghost=None, sides="impact", pagelock="typing", led="glitch", quote="typing", marks=None, sparks=None, dial="ticks", cover="page", note="paper", tagcard="pop", flick="shutter", mosaic="whoosh", device="whoosh", toggles="toggle", tile="shimmer", orb="shimmer", nav="notify", nameplate="swipe", wave=None, clone="soft", fx="glitch", lens="focus")
FXS = dict(negative="impact", blinds="flicker", burst="deep", crt="static", spot=None, blur="soft", halftone="shutter", poster="shutter", sketch="chalk", fluted="swipe", duotone=None, pixelate="glitch", rgb="glitch", vhs="static", tube="static", datamosh="glitch", pixelsort="glitch", rgbshift="glitch", ascii="typing", shake="thud", shockwave="boom", strobe="flicker", zoompulse="swipe", speedlines="whoosh", lightleak="shimmer", swirl="deep", bulge="swipe", zoomblur="deep", radialblur="deep", threshold="shutter", posterize="shutter", edges="scan", crosshatch="pencil", oilpaint="marker", water="splash", motionblur="whoosh")
ENTER = dict(focus="focus", lights="boom", leak="shimmer")
TRANS = dict(whip="whoosh", zoom="deep", flash="shutter", streak="whoosh", iris="whoosh", tear="paper", carrier="deep", blinds="flicker", burst="deep", defocus="focus", fill="whoosh", leak="shimmer", negative="impact", blocks="glitch", pan="swipe")
def trans(n):
    if n in (None, "cut"): return None
    if n in TRANS: return TRANS[n]
    l = n.lower()
    for keys, k in ((("shatter", "glass"), "shatter"), (("ink", "liquid", "melt", "swirl", "portal", "singular", "gravity"), "deep"), (("paper", "tear", "fold", "page", "book"), "paper"), (("glitch", "static", "vhs", "tv", "datamosh"), "static"), (("burn", "light", "flash", "leak"), "shutter"), (("zoom", "warp", "tunnel", "headlong", "shock"), "deep")):
        if any(q in l for q in keys): return k
    return "whoosh"
def events(spec, style):
    ev = []; m = {**LAYER, **(style.get("sfx") or {})}
    for sc in spec["scenes"]:
        k = sc.get("transitionSfx", trans(sc.get("transition")))
        if k: ev.append((sc["start"], k, .9))
        if sc.get("enter"): e = sc["enter"]; k = e.get("sfx", ENTER.get(e.get("type"))) if isinstance(e, dict) else ENTER.get(e); k and ev.append((sc["start"], k, .7))
        for L in sc.get("layers", []):
            if L["type"] == "stack" and "sfx" not in L and m.get("stack"):                       # one soft hit per big line
                Q = [q for q in L["lines"] if isinstance(q, dict)]; big = max([q.get("size", 60) for q in Q] or [0]); [ev.append((sc["start"] + L.get("at", 0) + q.get("at", 0) + .05, m["stack"], .9)) for q in Q if q.get("size", 60) >= big * .7]; continue
            if L["type"] == "fx": L = {**L, "sfx": L.get("sfx", FXS.get(L["kind"]))}
            if L["type"] == "flick": [ev.append((sc["start"] + L.get("at", 0) + i / L.get("rate", 9), "shutter", .5)) for i in range(len(L["images"]))]; continue
            k = L.get("sfx", "impact" if L.get("in") == "slam" else m.get(L["type"])); at = sc["start"] + L.get("at", 0) + L.get("keyAt", 0)
            if not k: continue
            n = {"chat": len(L.get("messages", [])), "checklist": len(L.get("items", [])), "nodes": len(L.get("points", [])), "toggles": sum(1 for q in L.get("items", []) if not (isinstance(q, dict) and q.get("on") is False)) if L["type"] == "toggles" else 0}.get(L["type"], 1); st = L.get("step", {"chat": .55, "checklist": .35, "nodes": .45, "toggles": .35}.get(L["type"], 0))
            for i in range(max(1, n)): ev.append((at + (.1 if k == "impact" else .02) + i * st + (.2 if n > 1 else 0), k, L.get("gain", 1.0)))
        for q in (sc.get("camera") or {}).get("punch", []): ev.append((sc["start"] + q, "swipe", .7))
    ev += [(e["at"], e["kind"], e.get("gain", 1.0), e.get("dur")) for e in spec.get("sfx", [])]; return sorted(ev, key=lambda q: (q[0], str(q[1])))
LIB = pathlib.Path(__file__).resolve().parent.parent / "assets/sfx"
_index = None; _raw = {}
def index():
    global _index
    if _index is None: f = LIB / "index.json"; _index = json.loads(f.read_text(encoding="utf-8")) if f.is_file() and (LIB / "ambience.ogg").is_file() else {}
    return _index
# standard kind -> the takes that are rotated (recorded ones first)
REAL = {k: v.split() for k, v in dict(whoosh="rec-whoosh-fast-1 whoosh-medium-medium rec-whoosh-fast-3 whoosh-fast-medium rec-whoosh-fast-2 whoosh-medium-hard", swipe="rec-swish-1 swipe-fast-soft rec-swish-2 swish-medium swipe-medium-soft swish-soft", deep="whoosh-slow-hard whoosh-slow-medium",
    pop="pop-medium-in rec-pop-1 pop-small-in pop-large-in", bubble="pop-small-bubble pop-medium-bubble rec-pop-2 pop-small-out", impact="cinematic-slam-big impact-heavy-hard cinematic-drum-big", thud="rec-hit-low-1 impact-medium-soft rec-hit-low-2 impact-light-firm", boom="cinematic-drum-massive boom-hit-strong bass-sub-drop-medium",
    riser="riser-1s-strong riser-2s-strong", reverse="reverse-whoosh-medium-strong reverse-whoosh-long-strong reverse-whoosh-short-strong", click="rec-click-1 click-mouse-medium rec-click-2 click-button-soft rec-click-3", typing="rec-typing-1 rec-typing-3 keyboard-typing-quick-medium", ticks="data-countup-medium data-countup-short",
    ding="rec-ding-1 tone-ding-mid rec-ding-2 rec-ding-3", notify="notification-message-in-clear notification-message-in-soft", shimmer="shimmer-medium-bright shimmer-medium-sparkle shimmer-medium-soft", paper="rec-paper-a rec-page-turn-a rec-paper-b rec-page-turn-b rec-paper-c", shutter="rec-camera-a rec-camera-b rec-camera-c mechanical-shutter-light",
    glitch="digital-glitch-clear digital-corrupt digital-glitch-subtle", static="digital-static digital-interference", heartbeat="rec-heartbeat-a rec-heartbeat-b", bass="bass-808-medium bass-808-short", tap="click-tap-firm click-clap-soft click-tap-medium", soft="impact-deep-soft boom-hit-soft", cash="rec-cash-register-1 money-register rec-cash-register-2",
    toggle="click-toggle-on-firm rec-toggle-1 click-toggle-on-medium", chalk="writing-chalk-draw writing-chalk-write", focus="move-zoom-in",
    applause="rec-applause-a celebration-applause-big celebration-applause-small", confetti="celebration-confetti celebration-popper", fireworks="celebration-fireworks", win="notification-success-fanfare rec-victory-1", success="notification-success-chime rec-correct-1 notification-success-clear", fail="notification-failure-fall rec-wrong-3 notification-error-clear", page="rec-page-turn-a rec-page-turn-b rec-page-turn-c props-page-turn", tear="rec-paper-tear-1 rec-paper-tear-2", marker="writing-marker-draw writing-highlighter writing-marker-write", pencil="rec-pencil-a writing-pencil-write rec-pencil-write-3", stamp="rec-stamp-1 rec-stamp-2",
    coin="rec-coin-1 money-coin-drop rec-coin-2", coins="money-coins-pour rec-coins-pour-1", notes="money-notes", card="money-card-tap foley-card-slide", door="rec-door-open-1 rec-door-close-1", keys="rec-keys-1", knock="rec-knock-1 rec-knock-2", bell="props-shop-bell rec-bell-a", doorbell="rec-doorbell-a props-doorbell", clock="rec-clock-tick-a time-clock", countdown="time-countdown", phone="phone-ring-modern", vibrate="phone-vibrate-table phone-vibrate-hand",
    typewriter="rec-typewriter-a rec-typewriter-b rec-typewriter-c", scissors="rec-scissors-a rec-scissors-b", spray="rec-spray-a rec-spray-b", splash="rec-splash-a rec-splash-b props-splash", pour="rec-pour-a rec-water-pour-1", sizzle="rec-frying-sizzle-a rec-frying-sizzle-b", chop="rec-chop-food-a rec-chop-food-b rec-chop-food-c", bite="rec-eat-a rec-eat-b", sip="rec-drink-a rec-drink-b", dishes="rec-dishes-a rec-dishes-b", glass="rec-cup-clink-2 rec-cup-clink-3", shatter="rec-glass-break-1 rec-glass-break-2", hammer="rec-hammer-a rec-hammer-b", drill="rec-drill-a rec-drill-b", saw="rec-sawing-a", steps="rec-footsteps-1 rec-footsteps-2 rec-footsteps-3", car="rec-car-start-a", horn="rec-car-horn-a",
    punch="rec-punch-1 rec-punch-2 rec-punch-3", explosion="rec-explosion-1 rec-explosion-2", thunder="rec-thunder-1", laugh="rec-laugh-track-1 rec-laugh-track-2", boing="rec-boing-3 rec-boing-4", drumroll="rec-drumroll-a", gong="rec-gong-1", faller="faller-1s-strong faller-2s-strong", powerup="rec-power-up-1 digital-power-up", powerdown="digital-power-down rec-power-down-1", scan="digital-scan-clear", zap="rec-zap-1 rec-zap-2", logo="sting-minimal-short sting-warm-short sting-bright-short").items()}
LEVEL = dict(tap=-21.1, soft=-18.4, neon=-19.7, cash=-21.0, focus=-23.7, toggle=-29.2, chalk=-25.8, flicker=-23.9, drone=-15.1, whoosh=-16.4, swipe=-21.3, deep=-17.1, pop=-19.3, bubble=-15.4, impact=-4.2, thud=-15.3, boom=-5.3, riser=-17.1, reverse=-12.0, click=-31.5, typing=-30.7, ticks=-26.1, ding=-20.1, notify=-19.3, shimmer=-21.4, paper=-23.1, shutter=-25.2, glitch=-24.5, static=-24.0, heartbeat=-15.6, bass=-9.0,
    applause=-24, page=-21, marker=-24, pencil=-25, coin=-22, bell=-23, clock=-25, typewriter=-22, sizzle=-26, laugh=-22, steps=-24, vibrate=-24, phone=-24, countdown=-24, sip=-24, logo=-18)      # loudness of each kind in the mix (dB, 80 ms)
LAND = dict(whoosh=.20, swipe=.10, deep=.26, paper=.12, page=.12, pop=.03, bubble=.03, focus=.10)      # when the loudest moment falls, after the event starts
def decode(i):
    if i not in _raw:
        v = index()[i]; r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{v['o']:.4f}", "-t", f"{v['d']:.3f}", "-i", str(LIB / f"{v['f']}.ogg"), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True); _raw[i] = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    return _raw[i]
def search(text, n=12):
    """ids whose description holds the words; recorded sounds and short names first"""
    I = index(); q = [w for w in text.lower().replace("-", " ").replace("_", " ").split() if w]; same = lambda a, b: a == b or len(a) > 3 and len(b) > 3 and (a.startswith(b[:5]) and b.startswith(a[:4])); out = []
    for i, v in I.items():
        W = v["w"].split(); hit = sum(2 if w in W else 1 if any(same(w, x) for x in W) else 0 for w in q)
        if hit: out.append((-hit, -v["r"], len(i), i))
    return [i for *_, i in sorted(out)][:n]
def rms(x): n = int(.08 * SR); e = np.pad((x ** 2).mean(1), n); c = np.cumsum(e); return 10 * np.log10((c[n:] - c[:-n]).max() / n + 1e-12)
def level(x, k, amb=False): return x * min(10 ** ((LEVEL.get(k, -34 if amb else -19) - rms(x)) / 20), .95 / (np.abs(x).max() + 1e-9))
def own(root, kind):
    fs = sorted(pathlib.Path(root, "sfx").glob(f"{kind}*.*")); out = []
    for f in fs:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
        if r.returncode == 0 and r.stdout: out.append((np.frombuffer(r.stdout, np.float32).reshape(-1, 2) * .7, None))
    return out
def takes(root, kind, synth=False):
    """[(samples, hit point in seconds or None)] for a kind, an exact id or a word"""
    mine = own(root, kind)
    if mine: return mine
    I = index(); ids = [kind] if kind in I else [i for i in REAL.get(kind, []) if i in I]
    if kind in KINDS and (synth or not ids): return [(KINDS[kind](), None) for _ in range(1 if kind in ("impact", "boom", "riser", "notify", "ding", "drone", "cash") else 3)]
    if not ids: ids = [f"amb-{kind}-{k}" for k in range(1, 5) if f"amb-{kind}-{k}" in I]
    if not ids: f = search(kind, 4); ids = [i for i in f if I[i]["g"] == I[f[0]]["g"]] if f else []
    if not ids: raise SystemExit(f"unknown sound: {kind}. Standard kinds: {', '.join(sorted({*KINDS, *REAL}))}. Search the library with: python sfx.py find \"{kind}\"")
    return [(i, I[i]["s"]) for i in ids]
def sustain(x, dur):
    """repeat a room sound with crossfades until it is long enough"""
    n = int(dur * SR); f = min(int(.6 * SR), len(x) // 3); k = np.linspace(0, 1, f)[:, None]; y = x.copy()
    while len(y) < n: y = np.concatenate([y[:-f], y[-f:] * (1 - k) + x[:f] * k, x[f:]])
    y = y[:n]; e = min(int(.5 * SR), n // 3); y[:e] *= np.linspace(0, 1, e)[:, None]; y[-e:] *= np.linspace(1, 0, e)[:, None]; return y
def write(spec, style, duration, path, root="."):
    ev = events(spec, style); mix = np.zeros((int(SR * (duration + 3)), 2)); bank = {}; last = {}; used = {}; synth = spec.get("sounds") == "synth"
    for at, k0, g, *more in ev:
        for k in str(k0).split("+"):
            k = k.strip()
            if at - last.get("*", -1) < .05 and k in ("pop", "click", "bubble", "thud", "tap", "soft"): continue  # no machine-gun stacking
            if k not in bank: bank[k] = takes(root, k, synth)
            n = used.get(k, 0); used[k] = n + 1; x, hit = bank[k][n % len(bank[k])]; amb = isinstance(x, str) and index()[x]["g"] == "ambience"
            if isinstance(x, str): x = level(decode(x), k, amb)
            dur = (more[0] if more else None) or (4 if amb else None); x = (sustain(x, dur) if dur else x) * g * (.92 + .16 * ((n * 7919) % 10) / 10); last["*"] = at
            i = int((at - (hit if hit is not None else len(x) / SR) if k in TAIL else at if hit is None or dur else at + LAND.get(k, 0) - hit) * SR); x = x[-i:] if i < 0 else x; i = max(0, i); x = x[: len(mix) - i]; mix[i:i + len(x)] += x
    mix = np.tanh(mix[: int(SR * duration)] * 1.05); save(mix, path); return len(ev)
def save(x, path):
    with wave.open(str(path), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
if __name__ == "__main__":
    import sys; A = sys.argv[1:]; I = index()
    if A[:1] == ["find"]:
        f = search(" ".join(A[1:]), 24); print("\n".join(f"{i:<34}{I[i]['d']:>5}s  {'recorded' if I[i]['r'] else 'designed'}  {I[i]['by']}" for i in f) or "nothing found; try one simple English word"); sys.exit()
    if A[:1] == ["groups"]: g = {}; [g.setdefault(v["g"], []).append(i) for i, v in I.items()]; [print(f"{k}: {', '.join(v)}") for k, v in sorted(g.items())]; sys.exit()
    if A[:1] == ["play"]: L = A[1:-1]
    else: L = sorted({*KINDS, *REAL}, key=lambda k: (k not in KINDS, k))
    out = []
    for k in L: x, _ = takes(".", k)[0]; x = level(decode(x), k) if isinstance(x, str) else x; out += [x, np.zeros((int(SR * .35), 2))]; print(f"{sum(map(len, out)) / SR:6.1f}s after {k}")
    save(np.concatenate(out), A[-1])
