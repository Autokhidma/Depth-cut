# edit.json reference

```json
{"style":"luxe", "clips":["main"], "words":"cut.words.json", "fps":30, "size":[1080,1920],
 "theme":{"accent":"#4FA8F0"}, "fonts":{"word":"grotesk"},
 "music":"music.mp3", "musicVolume":0.28, "sfxVolume":0.75,
 "sfx":[{"at":9.8,"kind":"riser"},{"at":4,"kind":"rain","dur":3}], "second":"second.json",
 "scenes":[{"start":0,"end":2.4,"layers":[{"type":"word","text":"villa","lead":"inside this","at":0.1}]}]}
```
- Scenes are back to back. `at` and `until` are seconds from the scene start. `x`,`y`,`px`,`py` are 0..1 of the frame. Paths are relative to edit.json.
- `clips`: names from `prep.py`. The first one is the base: it plays in sync with the timeline and its sound is the voice, as long as no scene gives it `in` or `speed`. Otherwise set `"voice":"file.wav"`.
- No clips at all = graphics-only reel. Landscape: `"size":[1920,1080]` (prepare clips with `--size 1920x1080`).
- `style`: bounce, luxe, noir, violet, orbit, wide, vox, atlas, mono, night, appetite, flow, product, editorial, bauhaus, keynote, couture, tonal, neon, press, documentary. Your own: `my.style.json` next to edit.json, `"style":"my"`.
- Colours: any hex, or theme names accent, second, glow, light, dark, paper. Fills also accept `chrome`, `gold`, `fade`, `{"gradient":["#fff","#4af"]}`.

## Scene
| Field | |
|---|---|
| `clip`, `in`, `speed` | which clip, from which second, `1` or `{"ramp":[[0,4],[0.5,1],[1,0.8]]}` (fast parts get motion blur) |
| `bg` | `original`, `photo3d` {src, move: push pull left right up orbit, amount}, `photo` {src, blur}, `clip` {clip}, `paper`, `studio`, `void` {glow}, `reeded` {colors}, `grid`, `gradient` {colors}, `solid` {color}. Extra: `floor`, `floorHeight`, `dim`, `blur`, `grade` |
| `bg`, more | `aurora` {colors, light}, `silk`, `liquid`, `clouds` {colors}, `linen`, `board` {kind: chalk or blueprint}, `stage` {glow, lamps}, `horizon` {color, floor2, y}, `tunnel` {images, speed}, `split` {panels: [{clip, sync or in, src, color, label, zoom}], layout: rows cols grid, sizes, gap, color} |
| `enter` | focus, lights {color}, leak: how the scene opens |
| `grade` | none, punch, dark, noir, luxe, warm, teal, night, mono, food, clean, interview, documentary, film, sepia |
| `person` | `scale`, `x`, `y`, `hide`, `outline` (px), `circle` {r, x, y, color}, `backlight` (colour), `echo` (ghost copies), `flash`, `grade` |
| `camera` | `from`, `to`, `ease`, `focus` ([x,y] or "head"), `punch` [times], `shake` [times], `handheld`, `path` [{t,x,y,z,r,ease}]: travel over a page bigger than the frame (put layers at x 1.4, y -0.6 ...) |
| `overlay` | beams, leak, dust, bars, scrim or {type: scrim, color, h, alpha} (one or a list) |
| `spot` | darken around the focus point |
| `transition` | `cut`, own: whip {dir}, zoom {focus, power}, tear, iris, flash, streak, carrier {image, angle, size}, blinds, burst {focus}, defocus, fill {from, to, color}, leak, negative, blocks {cols, color}, pan {dir}. Or any of 552 more (new: `LightLeak`, `FilmBurn2`, `GlassShatter`, `PrismSplit`, `LiquidChrome`, `InkBloom`, `EmberScatter`, `PortalDive`, `KineticBands`), also `WhipPan`, `CrossZoom`, `PaperTear`: `python render.py --list transitions` prints names, tags and options. `transitionTime`, `transitionOptions` |

## Fields every layer accepts
`at`, `until`, `x`, `y`, `rotate`, `alpha`, `blend` (screen, multiply, overlay, difference), `depth` (behind, front), `in` (pop, rise, drop, left, right, slam, fade, blur, spin, flip, swing, none), `inTime`, `out` (fade, shrink, up, down, left, right, blur, none), `outTime`, `float` {amp, speed, tilt} or false, `orbit` {rx, ry, speed, phase}, `follow`:"head", "hand", "hand:left", "hand:right", "finger", "hands" (run `hands.py` first; `x`,`y` are then offsets; `stretch`:true with "hands"), `scale` (size of the whole layer), `drift` [x,y], `grow`, `keys` [{t,x,y,s,r,a,ease}], `tilt` {rx, ry, rz, from:{}, time, sway}, `track`:true, `glow`, `shadow`, `sfx` (name or null), `gain`, `fps`, `sparks` (pixels, stars, plus or {kind, count, colors, at}), `reflect`, `glow` with `glowColor` (neon).

`track`:true sticks the layer to the picture on a moving shot. Labels follow their point; words lie on the surface. Attach to something with detail, not to water or plain sky.

Leave `y` out on key words and they tuck behind the head by themselves (`tuck` 0..0.4 = how deep).

## Text
| type | fields |
|---|---|
| word | text, lead, lead2, tail, keyAt, color, font, size, width, stretch, case, letters (rise, slide, drop, type, none), shine |
| script | text, size, color, font, time (handwriting draws itself with fonts hand, luxe, marker) |
| text | text, size, width, align |
| arc | text, r, angle (-90 top, 90 bottom), size: words bent around the head |
| wall | text, rows, rotate, color, color2, speed |
| captions | look (soft, pop, box, mix, caps), per, size, highlight, marks [words to colour] (needs `words`; `marks` can also sit at the top of edit.json). Second language below: `"second":"second.json"` at the top of edit.json; `second`:false, `secondColor`, `secondSize`, `secondFont` per layer |
| **stack** | lines: [{text, font, size, color, at, dx, align, letters (blur, reveal, rise, wipe, type, fade, none), box (colour or true), handles, strike, under, circle, markColor, outline, fill, colors}], align, gap, width, look (chalk). The headline builder: every line has its own voice and time. `depth`:"behind" tucks it behind the head |
| sides | left, right, rightAt, height: tall words in the free space beside the head |
| ghost | text, gy, gx, pan, blur, outline, strength, rows: giant word leaving the frame |
| quote | text, mark (phrase that gets highlighted), by, markAt |
| pagelock | text, page, rate, time: pages flick past, one word stays |
| led | text, cols, rows, scroll, h, color: dot-matrix sign |
| nameplate | name, role |
| counter | to, from, prefix, suffix, decimals, label, time |
| slab | text or src, thick, side, tilt: real 3D extruded word or logo |

Fonts: condensed, tall, grotesk, black, bolditalic, light, wide, expanded, serif, roman, romanitalic, italic, elegant, playfair, didone, capitals, luxe, hand, marker, mono, body. Arabic: arabic (Cairo), amiri (book), lalezar (poster); each style picks one (`fonts.arabic`), words animate whole, lines run right to left.

## Objects
| type | fields |
|---|---|
| image | src, w, sticker (px), look (mono, halftone, spot with `keep` colour), frame (paper, torn, round) |
| object3d | src (name from model3d.py), w, spin (turns/s), angle |
| strip | images, mode (row, orbit, film), w, ratio, speed |
| ribbon | color, turns, rx, height, thickness |
| disc, ring, block | r / rx, ry, dash, sweep, spin, dot / w, h, depth3d |
| particles | kind (dust, confetti, snow), count, colors |
| beam | px, py, angle, spread, color |
| flick | images, rate, w, ratio, look, cut (true for cut-outs): fast picture change, ends on the last |
| mosaic | images, cols, w, ratio, speed, tilt: wall of pictures |
| tagcard | src, tag, icon, w, color, frame, look: photo card with a name pill |
| cover | title, src, lines, kind (magazine, newspaper), head, date, w |
| note | lines (text, circle, strike), kind (pad, sticky), step |
| clone | delay, dx, dy, scale, color, mono, flip: the person a second time |
| marks | kind (corners, cross, plus, barcode, dots, dotring, curves, micro), px, py, w, h, text, strength |
| sparks | px, py, w, h, kind, loop |
| dial | px, py, r, from, to (degrees), ink: clock hand on an arc |
| orb | labels, px, py, r, color, step: dotted globe with rings |
| arrow, scribble | from, to, curve / rx, ry: hand-drawn |

## Interface
card {text, sub, icon, avatar} · pill {text, icon} · search {text} · comment {name, text} · chat {title, messages:[{me, text}], step} · notify {title, text, icon} · menu {title, items, pick} · checklist {items} · timer {from, to} · chart {kind: line or bars, values, labels, title} · nodes {points:[{x, y, icon, label, side}], links, step} · steps {items, active} · progress {label, value} · streak {days, count} · code {lines} · toggles {items: [text or {text, on}], step} · tile {icon, text, px, py, color, trails} · wave {bars, h}: follows the voice · device {kind: phone, laptop, tablet, browser, tv; src or clip, scroll, scrollAt, url, tilt} · cursor {path:[[t,x,y]], click, label}

Icons: house, bed, bath, bot, send, zap, ... (`python render.py --list icons`), or a path to the user's PNG.

## Places
callout {px, py, dx, dy, text, sub, icon} · measure {from, to, text} · polygon {points, text} · route {points} · pin {text} · specs {items:[{icon, value, label}]} · nav {turn: left right straight arrived, street, distance, eta, sub, arrive}

## Live effects (act on everything drawn before them)
`{"type":"fx","kind":"halation","amount":1,"at":0,"until":0.6}` with `region` [x,y,w,h], `focus` [x,y], `inTime`, `outTime`. `render.py --list effects` prints all 52 with their options.

| For | kinds |
|---|---|
| Light, film (whole scene, amount 0.4-0.8) | halation (red glow around bright edges), glow, promist (soft dreamy), lightleak, anamorphic (blue streaks), bokeh, godrays, oldfilm, tiltshift. `threshold` 0.6-0.9 sets how bright a thing must be to glow |
| Hit on a word (0.1-0.4 s) | shake, zoompulse, shockwave, burst, negative, strobe, rgbshift, aberration, blinds, speedlines |
| Glitch, screen, retro | vhs, tube, scanlines, datamosh, pixelsort, dither, ascii, crt, rgb, pixelate |
| Graphic look (a moment, or a frozen frame) | duotone, gradientmap {shadow, midtone, highlight}, halftone, threshold, posterize, poster, edges, crosshatch, sketch, oilpaint, spot (keeps one `color`) |
| Lens, distortion | lens, bulge, swirl, fluted, wave, water, heat, zoomblur, radialblur, motionblur, blur, sharpen |

One effect per idea, at most three kinds in a video. Strobe stays at three flashes per second or less (`rate` 6 is the limit) because of viewers with epilepsy, and never runs long.

lens {from, to, r, zoom, time}: magnifying glass

## Showcase
video {clip, w, label, mono, wipe, wipeAt, start} · timeline {time}

## Sounds
Layers, transitions and effects bring their own sound; `sfx` changes or removes it (`null`). Every sound lands with its loudest moment on the event.

Standard: whoosh swipe deep pop bubble impact thud boom riser reverse click typing ticks ding notify shimmer paper shutter glitch static heartbeat bass tap soft neon cash focus toggle chalk flicker drone. `riser` and `reverse` end on their time.
Real things: applause bell bite boing car card chop clock coin coins confetti countdown dishes door doorbell drill drumroll explosion fail fireworks glass gong hammer horn keys knock laugh logo marker notes page pencil phone pour powerup powerdown punch saw scan scissors shatter sip sizzle splash spray stamp steps success tear thunder typewriter vibrate win zap.
Room and nature, with `dur`: rain wind forest ocean-wave crowd campfire cooking water-flow crickets.
Any id from `python S/sfx.py find "word"`, two together with `whoosh+thud`, `gain` for louder or softer.

Use real sounds for real things (scissors in a barber shop, sizzle for food, keys for a flat) and designed ones for graphics. When the clip has its own good sound, keep that and add nothing.
