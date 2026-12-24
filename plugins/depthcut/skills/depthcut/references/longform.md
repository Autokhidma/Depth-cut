# Long recordings, two people, hands

## A long recording into short clips
1. `python S/clips.py find podcast.mp4 -o clips --min 20 --max 60` (add `--lang darija`). An hour takes a while: say so before starting.
2. **Read `clips/transcript.txt` yourself.** The scores find numbers, questions and strong openings; only reading finds the story, the joke, the honest answer. Use `ideas.json` as a second opinion.
3. A clip needs: one idea, clear without the rest of the talk, a first sentence that makes a stranger stop, an end that lands. Reject anything that starts with "so, as I said".
4. Propose 3 to 6 with their first line, length and why, and let the user pick (question card). Then `python S/clips.py cut podcast.mp4 clips/words.json --take "120-214,530-611" --hook "188-201,"`. `120-160+188-214` skips a middle part.
5. Every `clip_01.mp4` is a new video: `analyze.py clip_01.mp4 --words clip_01.words.json`. Ask the 10 questions once for the whole set, not once per clip; all clips of one recording share the look.

Never cut so that an answer belongs to another question.

## Two people talking
`python S/speakers.py interview.mp4 -o switched.mp4` for one wide shot, or give it each camera: `speakers.py camA.mp4 camB.mp4 wide.mp4 --sound camA.mp4`. It lines the cameras up by sound, hears who speaks, checks it on the lips, and cuts a moment before the new voice. Short "yes" and "hmm" do not trigger a cut; long answers get one look at the listener.
- **Look at `switched.jpg`** (one picture per shot). Wrong person? `--set "12.4-15:B"`. Also `wide` and `split` (both on screen).
- `--split always` for a reaction or debate look, `--min 2` for calm talks, `--react 0` for no listener shots, `--tight 1.3` closer.
- Do this first, on the original. Then transcribe, cut and style `switched.mp4` like any clip. Give `switched.cuts.json` to `scaffold.py --cuts` only when nothing was cut in between.
- One wide 1080p shot gives soft close-ups. 4K gives sharp ones. Tell the user for next time.
- Three or more people: `--people 3`. Laughter and people talking over each other confuse it; check those moments.

## Graphics that follow the hands
`python S/hands.py main` after `prep.py`. It prints when every gesture happens. Then on any layer:
- `"follow":"hand"` sits just above the most active hand, `"hand:left"` / `"hand:right"` as seen on screen, `"finger"` at the index tip, `"hands"` between both hands, with `"stretch":true` it grows when they open.
- `x`, `y` become offsets: `"y":-0.12` higher. It fades out by itself when the hand goes away or hangs down.

Use it when the gesture means something: an open palm presents the object (`image`, `tile`), two hands apart show a number or a size (`counter`, `hands`), a pointing finger places a `pill`. One or two moments per video. Start the layer 0.1 s after the gesture begins, with a `pop`. Blurred fast hands are guessed; check the stills.

## The crop follows the person
`prep.py` does it by itself on wide footage: rests, glides when they walk, jumps only on a cut. `--follow left|right` chooses a person, `--follow off` or `--cropx 0.4` fixes it, `--tight 1.2` comes closer.
