# Vox

## What makes the look
- Off-white paper with grain, two strong colours only (red + deep green by default).
- Tall condensed key word at the top, one hero object under it, two or three small satellites.
- Real photos cut out with a white edge (`sticker`), some in `halftone`.
- Movement at 12 frames per second, smooth camera.
- Every scene is a new composition. Objects come back at the end, all together.

Styles: `vox` (colour), `mono` (black and white, halftone, light beams), `atlas` (cream and navy, maps, history, property).

## Workflow
1. Write 60-90 words for 25-30 s. One image per sentence.
2. Voice: the user's recording, saved as `voice.wav`. Transcribe it for the timing.
3. **Object list** before anything else: scene → key word → hero object → satellites. Choose surprising but instantly readable things: a chess king for "few", a brain for "everyone", an open box for "already".
4. Get the objects: user photos, free-licence photos or generated images on white, then `cutout.py`. For real depth use `.glb` models with `model3d.py`.
5. Start from `templates/explainer.json`.

## Compositions to rotate
1. Coloured `disc` behind the hero, thin tilted `ring`, floor band in the second colour.
2. Hero on a 3D `block`, satellites in orbit.
3. Full colour background, halftone hero, `scribble` around the detail, `arrow`.
4. Rising bars with an object on top.
5. Torn photo or map with `route` and `pin`.
6. `beam` of light from the object with the word inside.
7. Final: `slab` word, all objects around it.

## Transitions
`tear`, `PaperTear`, `PosterPaste`, `BookFlip`, `zoom` into an object (a TV, an eye, a keyhole), `carrier` with an object. Never a glossy whip.

Sound: paper, thud, pop, click. A light rhythmic track at 100-115 bpm.
