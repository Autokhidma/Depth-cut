# Real Estate

## Three formats
| Format | Template | Style | Needs |
|---|---|---|---|
| **Agent** talks to camera | `templates/agent.json` | luxe | 1 clip + 3-4 property photos |
| **Listing** without a person | `templates/listing.json` | luxe | 2-4 clips, or photos only |
| **Story** on paper, with voice-over | `templates/story.json` | atlas | photos, a map image, a voice file |

## Only have photos?
That is enough. `depth.py photo.jpg` for each, then `"bg":{"type":"photo3d","src":"photo.jpg","move":"push"}`. Use `push` for rooms, `left`/`right` for wide facades, `orbit` for details. Change the move every scene.

## Preparing clips
- Facade, drone, garden: `prep.py villa.mp4 --name drone --matte depth`. Key words then sit behind the roof and trees. If the sky covers the word, lower `--near` (0.06); if the house does not hide it, raise it (0.15).
- Interiors: `--matte none`. Agent: default.

## Structure (10-15 s)
1. **Hook, 0-2.5 s:** the best shot first, with the number or the view as the word: "the view", "320 m²", "5 min to the sea".
2. **Outside:** one wide shot, two tracked callouts.
3. **Inside:** two rooms, one feature each. Never list everything.
4. **Proof:** `specs` card (beds, baths, surface) or lot `polygon` from the drone.
5. **Price or teaser:** `counter`, or hide the price and ask for a DM.
6. **Action:** one `pill`: "Send VILLA in DM".

## Signature moves
- **Word behind the roof:** `word`, white, `y` about 0.34-0.40 so the roof cuts the bottom of the letters.
- **Label on a real feature:** `callout` with `"track":true` on window frames, slats, tiles, furniture. Not on water, sky or glass.
- **Lot outline:** `polygon` with `track` on a slow top-down drone shot, then `counter` for m².
- **Photos around the agent:** `strip` with `"mode":"orbit"`.
- **Speed ramp into the house:** `"speed":{"ramp":[[0,4],[0.55,0.9],[1,0.9]]}`.
- **Paper story:** torn map, dotted `route`, `pin`, then `PaperTear` into the room photo.

## Look
Blue, white or gold on a slightly dark grade for luxury. Warm grade and cream paper for family homes. Lowercase key words feel expensive, capitals feel like an advert.

## Must be true
Surface, price, distance and photos must match the property. Label anything staged or rendered as such.

## Tell the user to film
Slow gimbal push at the entrance, one lateral slide per room, a window reveal, a 5-second top-down drone hold, and the agent at chest height with space above the head.
