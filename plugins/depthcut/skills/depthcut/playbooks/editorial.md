# Editorial

For a story, a portrait of a person or brand, a manifesto. It should feel like turning the pages of an expensive magazine.

## Two looks
- **Magazine** (`templates/magazine.json`, style `editorial`): cream page, black and white pictures with one kept colour, serif line above a heavy black word.
- **Swiss** (`templates/swiss.json`, style `bauhaus`): grey or black page, one violet circle or square, cut-outs, a giant blurred word leaving the frame.

## The recipe of a page
1. One subject: person cut-out or object, black and white. `look:"spot"` with `keep` for the one coloured thing (scarf, lipstick, cap, logo).
2. One headline (`stack`): small serif line, then the key word three times bigger, in the accent or in a colour box that wipes in.
3. One quiet detail: `marks` (cross lines, corners, dotted ring, barcode) or a `ghost` word at 10%.
4. Empty space, at least a third of the page.

## Moves
- The object arrives out of focus and is sharp after 4 frames, then shrinks 3-5% during the whole scene.
- **Camera travels over a big page:** `camera.path` and layers placed at `x` 1.4 or `y` 1.6. Two ideas, one take.
- **Memory burst:** `flick` with 5-8 pictures in 0.7 s, landing on the one that matters.
- **Locked word:** `pagelock` shuffles the user's own text around one word that never moves.
- **The payoff is printed:** `cover` (magazine or newspaper) with their photo and their real name.

## Colours
One accent on a neutral page. Take it from the clothes or product (`analyze.py` gives it). Never two accents.

## Sound
Paper, soft taps, one camera shutter, a low hit on the cover. Music slow, one instrument.

## Honest
A mock magazine or newspaper is a design element. Do not use a real publication's name or make a fake article about a real person look genuine.
