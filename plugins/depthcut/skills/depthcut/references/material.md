# Pictures and b-roll, own or AI

## Order of preference
1. The user's own photos and videos. Always ask first: real beats perfect, and customers recognise the place.
2. Graphics from the engine (cards, counters, device screens, 3D).
3. AI images or video, for things nobody filmed: a mood, a metaphor, an object, a "before".

## Where they go
`python S/broll.py plan edit.json --n 6` lists the moments that need a picture, with the spoken words, the length and a draft prompt in the look of the edit. Rewrite the prompts: name the concrete thing being said. Never cover the hook, the main claim or the last line; the face carries those. The speaker returns after every picture.

`python S/broll.py place edit.json 3 file.jpg` puts a file in: a photo becomes a slow 3D move, a video a cutaway, `--as card` floats it, `--as cutout` cuts the object out.

## AI generation: ask before every batch
If an image or video generator is connected (Higgsfield, or another one):
1. Prepare the full list first: shot, one-line description, image or video.
2. Ask its cost tool for the price of exactly that list, and check the balance. For Higgsfield: `estimate_image_cost`, `estimate_video_cost`, `balance`.
3. Show the user the list with the price in credits and **wait for a yes**. A yes covers that list only. More tries, more shots or a video instead of an image: ask again.
4. Generate images first, at low cost. Turn an image into video only when movement adds something and the image was approved.
5. Look at every result before placing it: hands, text, logos, eyes, wrong country, wrong product. Throw bad ones away and say so.
6. Download into the project (`broll/`), then `broll.py place`.

No generator connected: offer the prompts so the user can make them elsewhere, or use engine graphics. Never wait silently.

## Prompt that cuts well
Subject + what happens + place + light + lens + "vertical 9:16, subject in the middle third, calm space at the bottom, no text, no logos". One idea per picture. Same light words in every prompt of a video, or it looks like five videos. For cut-outs: "single object, centred, plain white background, soft studio light, no text".

Algerian subjects: say it ("small shop in an Algerian street", "Algiers") or the model invents Paris.

## Honest use
- Never make a real person look like they did or said something, never put a real person's face on AI material.
- Never show an AI picture as the client's real product, dish, property, result or customer. Mark it (`--mark "AI image"`) or keep it clearly symbolic.
- Realistic AI scenes: remind the user to switch on the AI label when posting; Instagram and TikTok ask for it.
- Stock photos, music and brand logos need a licence the user has.

## Sounds
The library has 693 sounds with a free licence (CC0), so there is normally nothing to buy. `python S/sfx.py find "coffee pour"` searches it; `play` writes one to a file. A user's own pack goes into `sfx/` next to edit.json. If a sound service is connected, search it only when the library has nothing, and check its licence and price.
