# Hooks, cover and caption

Offer this after the edit is approved, not before. The body is rendered once and reused, so three openings cost little time.

## Three openings of the same video
1. `python S/hooks.py propose edit.json` writes `hooks.json`: **A** the strongest spoken sentence, **B** a question or number on screen before anybody speaks, **C** a fast teaser of the best pictures.
2. **Rewrite it.** The draft is mechanical. The first frame must already say something without sound. B: 3 to 6 words, one tension ("20 commandes perdues. Chaque semaine."). C: only if the pictures are strong.
3. `python S/hooks.py build edit.json hooks.json`, then `--check --stills 0.1,0.5,1.0,1.8` on each, fix, and build again with `--render`.

The three must differ in idea, not in colour. Say which one you would post first and why. Testing: post one, keep the others for the repost or for ads; compare how many people stay past 3 seconds, not likes.

A claim in the hook must be answered in the video. No invented numbers.

## Cover
`python S/cover.py edit.json --title "20 orders lost" --sub "every week"` picks three good frames (open eyes, straight face, sharp) and sets the title three ways. **Look at `covers/sheet.jpg`:** the yellow box is what the profile grid shows, the small picture is the real size on a phone. Title 2-5 words, readable at that size. If the faces are poor, choose the second yourself with `--time 12.4`.

Do not repeat the caption's first line on the cover. For a series keep the same layout and change only words and face.

## Caption
Write it in the language of the audience, the way the user speaks. If the user has a skill for captions, scripts or humanizing text, use it for this part.
1. First line: a new reason to watch, under 100 characters (the rest is hidden).
2. Two to four short lines: the point, one concrete detail.
3. One action, the same as in the video.
4. 3 to 5 specific hashtags: topic, city, audience.

Also give: alt text in one sentence, and the first comment if the action needs a link. Give the caption as text in the chat, not on a picture.

## What to send
`final.mp4` (or the versions), the cover, the caption, and `.srt` if wanted. One finished mp4 per version is enough.
