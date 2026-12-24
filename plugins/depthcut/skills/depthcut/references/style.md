# How good edits are built
From frame-by-frame study of about 78 motion reels from two editing studios and three other editors, more than 20 looks. Timings marked * were measured at 10-20 frames per second.

## 1. Rhythm
- One idea per scene, 1.3-2.6 s each. About 8-13 scenes in 20 s.
- Something new lands every 0.5-1 s: a word, an object, a push-in, a cut. Never more than 2.5 s without a change.
- Frame one is already moving. The first key word is up within 0.4 s. A white silhouette flash on the person (`flash`) is a strong opener.
- **Four strong first frames:** `enter:"focus"` (the picture is out of focus for 0.4 s* while the big word is already there), `enter:"lights"` (black room, person as a coloured silhouette for 3-4 frames*, then the light comes on), `flash`, or the object arriving from below.
- Breathe. After two busy scenes give one calm one: original footage, a slow push, small captions.
- Location or background changes reset attention better than any effect.

## 2. Type: three voices
1. **Lead-in:** 2-4 small connector words, light weight, quiet (`lead`). They appear when spoken.
2. **Key word:** one word, huge, fills the width, usually behind the head. It lands exactly on the spoken word (`keyAt`).
3. **Echo:** the rest of the phrase in italic serif or handwriting (`script`, `tail`).

**How words arrive.** The current professional standard is soft, not bouncy: each word goes from blurred to sharp in about 0.15 s*, moving up 10% of its height, one after the other 0.07 s apart. Boxes wipe left to right in 0.25 s* and the word turns white as the box passes. Key words behind the head rise letter by letter in 0.4 s*. Keep pops for playful brands.

**A headline is a small layout.** Line 1 small and light, line 2 three times bigger, almost touching (`gap` -0.05 to -0.12), often shifted to one side. Mix exactly two voices: serif + heavy grotesk (editorial), italic + didone (fashion), light + bold of the same family (tech).

**Colour of the word** comes from the picture: the dress, the room, the product. `analyze.py` measures it and keeps it readable. A tiny full stop in gold after the word is enough decoration.

Captions and a giant word never say the same thing at once. One type family for key words in the whole reel. Pull the word colour from the scene, or use white, chrome or one brand colour.

## 3. Depth
- The head covers at most a third of the key word. First and last letters stay visible. `--check` measures this.
- Use three depths in every scene: something behind, the person, something in front.
- Ribbons, orbits and photo carousels pass behind and in front of the body.
- Darken and desaturate the room, keep the person bright. That alone looks expensive.

- **Pixel or star sparks** (`sparks`) live 0.3-0.5 s* around a word as it lands, then disappear. Never leave them on.
- **Ghost word:** a huge blurred word leaving the frame at the bottom gives scale to a small object.

## 4. Show the word
| Says | Show |
|---|---|
| time, hours | hourglass, `timer`, `counter` |
| money, price | `counter`, coins, receipt |
| growth, results | `chart`, rising bars |
| steps, process | `nodes`, `steps`, `checklist` |
| messages, clients | `chat`, `notify` stack |
| place, area | map photo + `route` + `pin` |
| size | `measure`, `polygon`, `counter` with m² |
| idea, mind | brain or bulb cut-out |
| tool, app | interface card, `cursor`, `code` |

| choice, before/after | `split`, `sides` |
| many tools or features | `orb` with labels, `mosaic`, `tunnel` |
| idea that matters | `pagelock`, `quote` with a marked phrase |
| mistake, loss | word with `strike`, `fx` `negative` for one beat |
| memory, past | `flick`, `leak`, black and white |
| app result | `device` with the real screen, `toggles` |

One hero object plus two or three satellites. Real cut-outs or 3D beat icons. Everything floats a little.

## 5. Motion
- In: fast (0.25-0.5 s), small overshoot, motion blur. Out: faster.
- `slam` + shake at most twice per reel, for the biggest claims.
- Paper looks run at 12 frames per second (`step`), glossy looks run smooth. Do not mix.
- Camera always drifts: 1.00 to 1.05 is enough. Punch in on a jump cut to hide it.

- **Arrive soft, then shrink:** objects land blurred and are sharp after 0.13 s*, then get 3-5% smaller during the scene. It feels like a lens, not like a slide.
- **One idea, one camera move:** two or three compositions on one wide page with `camera.path` beat three separate slides.
- Full-screen graphics take 30-40% of a talking reel, never two in a row without the face.

## 6. Transitions
Match the look, and never use the same one twice in a row.
| Look | Good choices |
|---|---|
| Glossy, luxury | `WhipTilt`, `WhipPan`, `streak`, `LightStreaks`, `DefocusBlur`, `CrossZoom` |
| Paper | `tear`, `PaperTear`, `PosterPaste`, `BookFlip`, `PaperFold`, `Crumple` |
| Tech | `GlitchDisplace`, `streak`, `zoom`, `PixelStretch`, `ReededGlass` |
| Food, playful | `HoneyDrip`, `LiquidFill`, `WhipTilt`, `GooeyWipe`, `Bounce` |
| Film, mood | `FilmBurn`, `LightStreaks`, `flash`, hard cuts on the beat |
| Editorial, design | `burst` 0.35 s*, `pan`, `negative` for one beat 0.1-0.15 s* before the cut, `fill` (a circle grows and becomes the next page) |
| Interview | hard cut, `leak` to b-roll and back, `defocus` |
| Night studio | `blinds` 0.17 s* (4-5 bright striped frames), `flash` |
| Story moment | `carrier`: an object drives through and paints the next scene; `zoom` into a screen or object |

Most cuts inside one thought can be hard cuts. Save the big ones for a new idea. Avoid `zoom` while a face fills the frame.

## 7. Sound
- Every visible landing has a sound, 1-2 per second, quieter than the voice.
- Whoosh on moves, thud on words, pop on objects, typing on search bars, paper on tears, shimmer on ribbons.
- `riser` ending on the payoff, one `boom` or `impact` there, then half a second of almost nothing. Silence is an effect.
- Music ducks under the voice by itself. Cut on beats when there is no voice.
- Soft looks use `tap`, `soft`, `focus`, `paper`; loud looks use `pop`, `impact`, `glitch`. Do not mix the two families.
- Real recordings beat synthesised ones: files in `sfx/` (`whoosh_1.wav`, `impact.wav`) are used automatically.

## 8. Layout for vertical video
Captions of the quiet kind sit on the chest, 55-62 px, two or three words, lower case, no outline, on a soft dark fade (`"overlay":"scrim"`, also possible in the brand colour).

Keep words out of the top 7%, the bottom 16% and the right edge, where apps put buttons. Put cards around 0.70-0.80 of the height, key words around 0.12-0.30.

## 9. Structure that keeps people
Hook (0-2 s, the claim or the result) → proof something is happening (2-6 s) → 3 beats of value → payoff → one clear action. A last frame that connects to the first makes a loop.

## Mistakes that look cheap
Everything moving at once. Five fonts. Neon glow on everything. Word covering the mouth. The same whoosh ten times. Icons where a photo exists. Text on screen under 0.7 s. White words on a white wall. A graphic that repeats what the voice already shows. Every scene with the same layout.
