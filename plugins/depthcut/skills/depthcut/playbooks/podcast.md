# Podcast

## Two looks
- **Noir** (`templates/noir.json`, style `noir`): one speaker, dark room, chrome capitals behind the head, `captions` in caps, italic serif for the emotional words.
- **Neon** (`templates/nightcast.json`, style `neon`): coloured night room, warm glowing capitals, pixel sparks, `blinds` between thoughts. Needs a dark room or `"grade":"dark"`.
- **Poster** (`templates/poster.json`, style `wide`): wide two-person shot as a stage. Extended type plus handwriting in the empty wall, one big object between the speakers, `carrier` transition.

## Choosing the clip
From a long episode use `clips.py` (`references/longform.md`), then look for 20-45 s that work alone: a claim that surprises, a number, a story turn. Start on the strongest sentence, even if it comes later in the talk. Cut the question unless it is needed. Do not splice sentences so that the speaker says something they did not mean.

## Recipes
- **Key word:** 1 per 2-3 s, capitals, 4-8 letters. `shine` on the first one.
- **Explaining a process:** leave the speaker for 2-3 s: `"bg":{"type":"reeded"}` + `nodes` with labels only, then come back.
- **Data:** small `chart` or `streak` card at 0.74.
- **Two speakers:** `speakers.py` first, it makes one vertical video that cuts to whoever talks.
- **Emphasis:** `punch` on the word instead of another graphic.
- **Money line:** `riser`, hard cut, `slam`, then a full second with nothing.

## Restraint
Two graphics per scene at most. Dark, few colours, slow drift. The voice is the content.

## Sound
Lower `sfxVolume` to about 0.5. Low hits and soft whooshes; no pops, no confetti.
