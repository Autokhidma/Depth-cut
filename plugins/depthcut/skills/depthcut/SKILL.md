---
name: depthcut
description: "Professional short-form video editor (Reels, TikTok, Shorts). Studies the clip, asks 10 strategic questions, cuts it, then builds the edit with words behind the speaker, 3D objects, tracked labels, effects and real sound design. Speaks Darija, French and English, makes two-language captions, clips from long recordings, two-speaker camera switching, three hook versions, covers and a preview page to adjust by hand. Use when the user gives an mp4 or mov, says DepthCut, or asks to edit, cut, caption, clip or restyle a talking head, interview, podcast, property, product, food, fashion, documentary, app demo or music video, or wants a motion reel from a script."
---

# DepthCut 4

Every frame is a stack: **background → behind layers → person or building → front layers**. That depth is the signature. Everything lives in this one skill: the engine in `scripts/`, 14 chapters in `playbooks/`, 21 looks in `styles/`, 22 starting points in `templates/`.

## Every new video starts the same way
Never open the editor before these three steps, even when the request sounds complete.

1. **Study it.** `python S/analyze.py clip.mp4 -o analysis` (add `--lang darija`, `--lang fr` or `--lang en` when you know it). It reads the picture, light, colours, person, framing, sound, speech, bad takes and best hook, and recommends styles, fonts, sounds, pace and cuts. Then **open `analysis/sheet.jpg` and look**: the numbers cannot tell a pizza from a watch. If the kind or topic is wrong, run it again with `--kind` or `--topic`.
2. **Show three looks on their own picture.** `python S/looks.py clip.mp4 --plan analysis/report.json -o analysis/looks.jpg`, send the image.
3. **Ask the 10 strategic questions,** every time, for every new video. They are in `analysis/questions.json`, written for this clip. Read `references/questions.md` first: how to ask, and what each answer changes. Then tell the user in two or three lines what you saw and what you will make, and start. No further approval needed.

Several clips for one video: analyse each, ask once.

**Before step 1, look at what you were given.** Longer than about three minutes: `clips.py` first. Two people talking: `speakers.py` first. Both in `references/longform.md`.

## Choose the chapter
| The video is | Read `playbooks/` | Styles |
|---|---|---|
| Someone talking to camera | `talkinghead.md` | luxe, couture, tonal, bounce, violet, orbit |
| Interview, news, documentary subject | `interview.md` | press, noir, wide |
| Podcast, authority | `podcast.md` | noir, neon, wide |
| Story, brand or person portrait, design-led | `editorial.md` | editorial, bauhaus |
| History, true story, place with a past | `documentary.md` | documentary, atlas |
| Launch, app or idea in few words | `keynote.md` | keynote |
| App, automation, AI demo | `saas.md` | flow, keynote |
| Explainer with cut-outs | `vox.md` | vox, mono, atlas |
| Property, agent, Airbnb | `realestate.md` | luxe, atlas |
| Product to sell | `product.md` | product, editorial |
| Restaurant, café, food | `food.md` | appetite |
| Cut to music, mood | `music.md` | night |
| Only words, no footage | `type.md` | vox, mono, bauhaus |
| Before and after of an edit | `showcase.md` | flow |

Then `references/style.md` (how good edits are built, with measured timings), `references/cutting.md` (the cut) and `references/spec.md` (every layer and option). Then when needed: `references/speech.md` (Darija, French, English, word check, two languages on screen), `references/longform.md` (long recordings, two people, hands), `references/material.md` (photos, b-roll, AI images), `references/posting.md` (hooks, cover, caption), `references/libraries.md` (tools and licences).

## Setup, once
Python 3.10+ and ffmpeg (Windows: `winget install Gyan.FFmpeg`). `pip install -r scripts/requirements.txt`, then `python -m playwright install chromium`. Models download on first use: person matte 15 MB, depth 99 MB, speech 490 MB for French and English, 1.9 GB for Darija and Arabic, hands 13 MB, speakers 47 MB. Tell the user once before a big download.

## The edit
Work in a new project folder, never overwrite the user's files. `S` = this folder's `scripts`.

1. **Words.** `analysis/words.json` already holds them. `python S/words.py sheet analysis/words.json`, correct the lines, `python S/words.py apply ...` (`references/speech.md`). They go on screen: names, prices and Darija spelling must be right. Ask the user about the words you are not sure of.
2. **Cut.** `python S/autocut.py clip.mp4 analysis/words.json -o cut.mp4 --plan analysis/report.json` plus what the answers ask for: `--hook 15-30`, `--order 15-30,41-64`, `--drop 0-14`, `--pace tight`, `--clean`, `--stabilize`. Read the printed text aloud in your head: does it still say what the person meant?
3. **Prepare.** `python S/prep.py cut.mp4 --name main` (add the `--vf` the analysis suggests for dark faces). Buildings and drone: `--matte depth`. Plain b-roll: `--matte none`. Phone HDR is converted and the crop follows the person by itself. If the hands talk too: `python S/hands.py main`.
4. **Draft.** `python S/scaffold.py cut.words.json --plan analysis/report.json --clip main -o edit.json --cuts cut.cuts.json --cta "..."`. No speech: start from a template of the chapter.
5. **Direct it.** The draft is correct but generic. Swap icons for the user's photos, screens and objects. Delete weak key words. Make one moment nobody expects. `broll.py plan` finds the moments that need a picture; `cutout.py`, `model3d.py`, `depth.py` prepare assets. Choose real sounds for real things (`sfx.py find`), and one light or film effect for the whole look (`render.py --list effects`).
6. **Check, look, fix.** `python S/render.py edit.json --check --stills auto`. It measures hidden words, covered faces, unreadable colours, app-bar overlap, dead time. Fix each warning, **open `stills/sheet.jpg`** and judge: one idea per frame? readable in one second? different from the frame before? would you stop at frame one?
7. **Render.** `-o draft.mp4 --draft` for timing, then the final. A part only: `--from 3 --to 6`. Unchanged scenes are reused, so corrections render in seconds.
8. **Before sending:** length, voice in sync, a contact sheet of the final file. Say what you cut and why in two lines.
9. **Let them touch it.** `python S/studio.py export edit.json -o preview.html` makes one page where the user plays the edit, drags, resizes, retypes and recolours things, on a phone too. Send the file, or publish it as a private page if this chat can. They paste the changes back: save the text and `python S/studio.py apply edit.json changes.txt`, check, render. On the user's own computer: `studio.py open edit.json`.
10. **When it is approved,** offer the extras (`references/posting.md`): three openings, three covers, caption, subtitles.

Changes later: edit `edit.json`, render again. Steps 1-3 do not repeat.

## Tools
| Script | Does |
|---|---|
| `analyze.py` `looks.py` | studies a clip, recommends the edit, writes the 10 questions; the styles on the user's own frame |
| `transcribe.py` `words.py` | words with times (Darija, Arabic, French, English, 90 more); check, correct, translate, subtitles |
| `clips.py` `speakers.py` | long recording to short clips; two people, camera switching |
| `autocut.py` | the cut: silences, fillers, bad takes, hook first, paper edit, clean sound, steady picture |
| `prep.py` `hands.py` | frames, person cut-out, following crop, camera track; hands and gestures |
| `scaffold.py` `broll.py` | first draft with a fitting graphic per idea; pictures for the moments that need them |
| `render.py` | `--check`, `--stills`, draft, final, `--list transitions, effects, icons or styles` |
| `studio.py` | preview page to adjust the edit by hand |
| `hooks.py` `cover.py` | three openings of the same video; cover images |
| `sfx.py` | `find "word"` in 693 free sounds, `play`, `demo` |
| `cutout.py` `model3d.py` `depth.py` | object cut-outs, 3D models, photo to 3D move |
| `beats.py` `bed.py` | cut on the beat, placeholder music |

`brain/styles.json` says when each style fits, with its transitions, music and sounds. `brain/cues.json` links spoken ideas to visuals in English, French and Arabic. Add the user's own words there.

## Rules that keep it honest and safe
- Numbers, prices, reviews, messages and "orders" on screen must be real, or clearly marked as an example. Never invent a testimonial or a quote.
- Cutting and reordering must not change what the person meant.
- Use only images, music, models and faces the user may use. Learn from other creators, never copy their artwork, logo or characters.
- Do not make a real person appear to say or do something they did not.
- AI pictures: show the list and the price, wait for a yes, every batch. Never show them as the client's real product, place or customer.
- Ask before any step that costs money or credits.
