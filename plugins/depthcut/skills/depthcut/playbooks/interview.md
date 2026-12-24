# Interview

Clips where the words of the person are the content: interviews, expert answers, testimonials with permission. Template `templates/interview.json`, style `press`.

## The quiet formula
1. Speaker graded a little darker, `"overlay":"scrim"`, small light captions word by word at chest height (`look:"soft"`, 2-3 words at a time).
2. Every 5-8 s one cut-away: white page, one picture, one phrase in a colour box. 1.5-2.5 s, then back to the face.
3. One strong word per answer in the accent, bigger, over the chest. Not behind the head.
4. `nameplate` in the first 3 s, once.

## Moves
- **Leak** in and out of a memory or b-roll: the picture burns to white and becomes the other place.
- **Split:** speaker above, what they describe below (`bg` `split`, `"sync":true` keeps the speaker in time).
- **Emphasis:** a slow push to 105% over the whole answer; the punch belongs to the last word.
- **Highlight captions:** `look:"box"` with `marks` for the two or three words that count.

## Two people
`speakers.py` (`references/longform.md`) cuts to whoever talks, from one wide shot or from separate cameras. `--split always` shows both. A silent reaction of 0.6 s is worth more than a graphic.

## Choose the answer
Start on the answer, not the question. Drop "so", "well", "I think" at the start. Do not join two answers into one claim.

## Sound
`sfxVolume` about 0.4. Soft taps, one swipe on the cut-away. Music very low and warm, or none.
