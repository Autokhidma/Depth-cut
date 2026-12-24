# What is inside, and what to add when needed
Checked December 2026. Licences matter if the user sells the videos or the skill.

## Used by the engine
| Part | Project | Licence |
|---|---|---|
| Person matte | Robust Video Matting | GPL-3.0 (downloaded, not bundled) |
| Building and scene depth | Depth Anything V2 **Small** | Apache-2.0 (Base and Large are non-commercial) |
| 552 transitions | gl-transitions 3.9, @vysmo/transitions 0.5 | MIT, two are BSD |
| 27 of the 52 effects | @vysmo/effects 0.5, pixi-filters 6.1 (licences in `assets/vendor/vfx`) | MIT |
| 693 sounds | SFX Kit by Wyzowl, Kenney, Ben Burnes, OpenGameArt and Freesound authors (every file listed in `assets/sfx/SOURCES.txt`) | CC0: free for client work, no credit needed |
| Hand tracking | MediaPipe Hands (downloaded) | Apache-2.0 |
| Who speaks | pyannote segmentation 3.0 (MIT) and NeMo TitaNet small through sherpa-onnx (downloaded) | see model pages |
| 3D objects | three.js | MIT |
| Speech | Darija, Arabic, mixed: Cohere Transcribe (Apache-2.0) + Meta Omnilingual ASR (Apache-2.0). European languages: Parakeet v3 (CC-BY-4.0). Others: faster-whisper (MIT). All through sherpa-onnx (Apache-2.0), downloaded | |
| Face finding | mtcnn-runtime 1.0 (bundled, `assets/vendor/face`) | Apache-2.0 |
| Tracking | OpenCV | Apache-2.0 |
| Fonts | Anton, Bebas Neue, Inter, Inter Tight, Michroma, Instrument Serif, Cormorant, Playfair, Pinyon Script, Mrs Saint Delafield, Caveat, Cairo, Gelasio, Abril Fatface, Cinzel, Archivo Expanded, JetBrains Mono, Amiri, Lalezar | SIL OFL |
| Icons | Lucide | ISC |

## Worth adding for a specific job
- **MatAnyone 2**: finer hair and edges than the built-in matte. Needs an NVIDIA GPU; check its licence before client work.
- **BiRefNet** (MIT, inside `rembg`): best still cut-outs for products.
- **HyperFrames** (HeyGen, Apache-2.0): renders any HTML page to video. Good for a website or app screen as a clip: render it, then `prep.py --matte none`.
- **Remotion**: React video. Free for individuals and small teams, paid licence for bigger companies.
- **auto-editor**: silence cutting with export to Premiere, Resolve or Final Cut, when the user wants to finish by hand.

Darija alternative for later: `khier12/800min_whisper_small_FT_Algerian_Dialect` on Hugging Face (Apache-2.0), convert it with `ct2-transformers-converter` and pass the folder: `transcribe.py --engine whisper --lang ar --model folder`. Not tested here. Cohere Transcribe 2.0 (December 2026) is newer; switch when sherpa-onnx offers it.

AI images, b-roll and sound services: `references/material.md`.
