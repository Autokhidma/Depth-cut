# Credits and licences

DepthCut is built on other people's open work. Thank you to all of them.

Parts marked **bundled** are in this repository with their licence text next to them. Parts marked **downloaded** are fetched from their own source the first time they are needed.

## Engine

| Part | Project | Licence | |
|---|---|---|---|
| Person cut-out | [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting) | GPL-3.0 | downloaded |
| Depth of buildings and rooms | [Depth Anything V2, Small](https://github.com/DepthAnything/Depth-Anything-V2) | Apache-2.0 | downloaded |
| 3D objects | [three.js](https://github.com/mrdoob/three.js) | MIT | bundled |
| Transitions | [gl-transitions](https://github.com/gl-transitions/gl-transitions) and @vysmo/transitions | MIT, two are BSD | bundled |
| Live effects (27 of the 52) | @vysmo/effects and [PixiJS filters](https://github.com/pixijs/filters) | MIT | bundled |
| Face finding | mtcnn-runtime | Apache-2.0 | bundled |
| Hand tracking | [MediaPipe Hands](https://github.com/google-ai-edge/mediapipe) | Apache-2.0 | downloaded |
| Tracking and images | [OpenCV](https://github.com/opencv/opencv) | Apache-2.0 | installed with pip |

## Speech

| Part | Project | Licence | |
|---|---|---|---|
| Darija, Arabic, mixed speech | Cohere Transcribe and Meta Omnilingual ASR | Apache-2.0 | downloaded |
| French, English, European languages | NVIDIA Parakeet v3 | CC BY 4.0 | downloaded |
| Other languages | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT | installed with pip |
| Runtime | [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Apache-2.0 | installed with pip |
| Who is speaking | pyannote segmentation 3.0 (MIT) and NVIDIA NeMo TitaNet | see their model pages | downloaded |

## Sounds, type and icons

| Part | From | Licence |
|---|---|---|
| 693 sounds | SFX Kit by Wyzowl, Kenney, Ben Burnes, The Motion Monkey, OpenGameArt and Freesound authors. [Every file is listed here](plugins/depthcut/skills/depthcut/assets/sfx/SOURCES.txt) | CC0 1.0 |
| Fonts | Abril Fatface, Amiri, Anton, Archivo, Bebas Neue, Cairo, Caveat, Cinzel, Cormorant Garamond, Gelasio, Instrument Serif, Inter, Inter Tight, JetBrains Mono, Lalezar, Michroma, Mrs Saint Delafield, Pinyon Script, Playfair Display | SIL Open Font License |
| 256 icons | [Lucide](https://github.com/lucide-icons/lucide) | ISC |

## Pictures and videos on the project page

- People: [Intel sample videos](https://github.com/intel-iot-devkit/sample-videos), CC BY 4.0. Cropped, cut out and edited with DepthCut. The people shown have no connection with this project and do not endorse it.
- Avocado, bottle and camera models: [Khronos glTF sample assets](https://github.com/KhronosGroup/glTF-Sample-Assets), CC0 1.0.
- House, rooms, maps, music and everything else: made for this project.
