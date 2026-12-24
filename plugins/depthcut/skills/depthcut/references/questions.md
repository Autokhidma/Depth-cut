# The 10 strategic questions
Ask them for every new video, after the analysis, before any cutting. They decide the edit; everything else you can decide yourself.

## How to ask
- Take them from `analysis/questions.json`: the options are already written for this clip (its best lines, its length, its three best styles). Correct anything the sheet shows to be wrong, translate them into the user's language, and rephrase options that sound mechanical.
- With a question tool (AskUserQuestion): send `first` (5 questions) in one card and `second` (5) in the next. If the tool allows only 4 per call, send 4 + 4 + 2. The recommended option comes first.
- Send `analysis/looks.jpg` before question 6, so the style is chosen by eye.
- Without such a tool: one message, numbered 1-10, options as A B C D, and "answer like 1A 2C, skip what you don't mind".
- Skipped answer: use the first option and say so. If the user says to skip all of them this time, use all recommendations and list them in two lines.
- Never ask the same thing twice. Things said in the request are already answered: drop that option set and replace the question with the most useful open point (deadline, second language, series look, what failed last time), so it stays ten.

## What each answer changes
| # | Question | It decides |
|---|---|---|
| 1 | Goal | the last 2 seconds (`--cta`, `pill`, `search`, `chat`), and how early the offer appears |
| 2 | Viewer | vocabulary on screen, examples, references, speed of explanation |
| 3 | Opening | `autocut --hook`, `enter`, the first key word. The first frame must carry it without sound |
| 4 | Message | the one `slam` or full-screen moment, the riser, the half second of silence after it |
| 5 | Length | `--order` with the highest-scoring sentences until the length fits; keep setup, turn and payoff |
| 6 | Style | `style`, `theme`, fonts, transitions, sound palette (`brain/styles.json`) |
| 7 | On screen | `captions` in every scene or only calm ones, `per`, second caption language (`references/speech.md`) |
| 8 | Material | photos, logo, screenshots into `image`, `device`, `tagcard`; AI pictures only through `references/material.md` (price first, then a yes); if only the clip: reframing, `clone`, `split`, type |
| 9 | Sound | `sfxVolume` 0.4 / 0.75 / 1, `music`, `bed.py` only as a clearly named placeholder |
| 10 | Limits | what `--drop` and `--order` may touch, no numbers, `person` always visible (no full-screen graphics) |

## Good follow-up, not an eleventh question
After the answers, state the plan: "20 seconds, opens on the twenty lost orders, editorial look in your green, 3 of your photos, ends on ORDER." Then work.

After the edit is approved, offer the extras in one line: three openings to test, three covers, the caption, subtitles (`references/posting.md`).
