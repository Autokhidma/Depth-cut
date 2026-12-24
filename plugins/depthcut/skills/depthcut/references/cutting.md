# The cut
Longer than about three minutes, or two people talking: `references/longform.md` first.

A good edit is 70% decided here. Graphics cannot save a slow cut.

## 1. Paper edit
Read the sentence list from `analyze.py`. Each line has word numbers, a hook score and tags. Decide:
- **Open** on the line that makes a stranger ask "wait, what?": a number, a loss, a contradiction. Usually not the first sentence. Greetings and "today I want to talk about" go.
- **Turn:** the sentence where it changes ("so I built...").
- **Proof:** one concrete detail beats three claims.
- **End** on the action or on a line that loops into the opening.
- Cut anything said twice, unless the second time is better. The last take is usually the best: the tool keeps that one.

`--order 15-30,41-64,106-126` plays exactly those words. Keep cause before effect, never join two halves into a sentence nobody said.

## 2. Rhythm
| Energy | Pace | Air between words | Scene |
|---|---|---|---|
| calm, serious | `calm` | up to 0.6 s | 2.2-3.4 s |
| normal | `natural` | 0.34 s | 1.7-2.5 s |
| fast, young | `tight` | 0.2 s | 1.2-1.9 s |

- Keep the breath before an important line. Keep the silence after it.
- Never cut inside a gesture that has started; cut as it lands.
- A steady rhythm becomes invisible after four cuts. Break it: three short, one long.

## 3. Hide the jump
1. Punch in: `camera.punch` at the cut (`scaffold.py --cuts` places them), 100% to 107%.
2. Cover it with a full-screen graphic, `split` or b-roll while the voice continues.
3. Change side or size: `person.scale`, `x`.
4. `blinds`, `negative` or `leak` for 4-6 frames when the cut is also a new thought.

The voice is one continuous track, so pictures may change 0.1-0.3 s before the sentence ends. That overlap feels professional: start the next scene on the last word of the previous one.

## 4. Framing
Vertical crop follows the person by itself, also when they walk. Eyes at about one third from the top. Leave 15-20% above the head if words go behind it; with less room put words at chest height (`stack`, `y` 0.66 with `"overlay":"scrim"`) or beside the head (`sides`).

## 5. Sound first
`--clean` when the voice is less than about 24 dB above the room, or when there is a hum. Listen once with eyes closed: clipped words, doubled breaths, a cut that arrives too early.

iPhone HDR footage is turned into normal video with correct colours by itself; nothing to set.

## 6. No speech
Pick the best second of each shot, not the whole shot. Order by movement: wide, closer, detail, wide. Match direction from cut to cut. With music, `beats.py --snap` puts cuts on the beat; leave one long shot on the drop.
