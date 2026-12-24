# Talking Head

## Pick a look
| Look | Style | For |
|---|---|---|
| Playful, colourful | `bounce` (`templates/bounce.json`) | lifestyle, outdoor, travel |
| Marketing explainer | `violet` (`templates/coach.json`) | coaches, courses, agencies |
| Luxury | `luxe` | high-ticket, beauty, fashion |
| Comic, fast locations | `orbit` | storytelling, humour |
| Fashion, beauty, elegant | `couture` (`templates/fashion.json`) | the word takes the colour of the clothes |
| One room, very branded | `tonal` (`templates/room.json`) | founders, studios, hiring |

## Fast path
`analyze.py` → the 10 questions → `autocut.py` → `prep.py` → `scaffold.py --plan`. The scaffold already times every word to the voice. Your work is direction:
1. Keep one key word per beat. Delete the weak ones; not every sentence deserves a giant word.
2. For each remaining beat choose what **shows** the word (table in `references/style.md`).
3. Every fourth beat, leave the footage alone: `captions` plus a `punch`.
4. Once per reel, leave the person: a full-screen `nodes`, `chart` or `chat` scene with `"person":{"hide":true}`.

## Scene recipes
- **Opener:** `flash` on the person, key word at 0.1 s, `strip` in orbit mode at 0.4 s.
- **Objection:** two or three `comment` cards floating at different heights, person looks calm in the middle.
- **Claim:** `word` with `"in":"slam"`, camera shake, riser before it.
- **List:** `checklist`, or objects popping around the shoulders, one per spoken item.
- **Question:** `"person":{"circle":{"r":0.36}}` on a gradient, `search` typing the question.
- **Second me:** `clone` with `delay` or `mono` beside the speaker, or their photo in a `tagcard`.
- **Curved words:** `arc` around the head for short phrases, up to about 16 letters.
- **Call to action:** `pill` + `ribbon`, and say the word on screen.

## Framing matters
Best input: chest-up, head in the middle third, hands visible, about 20% empty space above the head, light from the front, plain or deep background. If the head is at the very top of the frame there is no room for the word: use `"person":{"scale":0.85}` on a designed background, or put words at chest height (`stack`, `y` 0.66, `"overlay":"scrim"`), or beside the head (`sides`). On a bright wall, light words need `"grade":"dark"` or a colour box.
