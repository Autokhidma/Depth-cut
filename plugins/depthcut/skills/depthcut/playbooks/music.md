# Music

## Workflow
1. `beats.py track.mp3 beats.json` gives the tempo and every beat.
2. Prepare every clip short: `prep.py shot1.mp4 --name a --start 3 --dur 3 --matte none`.
3. Build the scenes from `templates/beatcut.json`, then `beats.py track.mp3 beats.json --snap edit.json` moves each cut onto the nearest beat.
4. `"musicStart"` chooses where the track begins. Start on the drop or 4 beats before it.

## Pattern
At 100-120 bpm: 2 beats, 2 beats, 1, 1, 4 (breath), then repeat with other shots. Cut on the kick, let the motion peak **on** the beat. Hold the last shot twice as long.

## Choosing shots
Sort by energy and direction. Next shot continues the movement: left pan into left pan, hand down into cup down. Alternate wide, detail, face, detail. Drop anything shaky or out of focus.

## Moves
- Speed ramp landing on the beat: `{"ramp":[[0,5],[0.45,0.6],[1,0.6]]}`.
- `flash` or `LightStreaks` on the drop only. Everything else is a hard cut.
- `night` style: small lowercase words with `difference` blend, one chrome script word per four bars.
- `overlay`: `leak` for travel, `bars` for cinema, `dust` for nostalgia.
- One colour grade for all shots.

## Words
Two to five in the whole video, the user's own. Do not put song lyrics on screen unless they hold the rights.

## Music rights
Use a track the user has licensed, or let them post with the app's own music: export with `bed.py` music at the same tempo, then add the track inside Instagram or TikTok and mute the original.
