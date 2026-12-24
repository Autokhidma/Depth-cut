<p align="center">
  <img src="docs/media/hero.webp" width="100%" alt="DepthCut: five edited vertical videos floating in front of the word DEPTHCUT">
</p>

<h1 align="center">DepthCut</h1>

<p align="center">
  <b>A short-form video editor that lives inside Claude.</b><br>
  Give it an mp4. It studies the clip, asks you 10 questions, cuts it,<br>and hands back a finished Reel, TikTok or Short.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-4.0.0-5AA2FF?style=flat-square&labelColor=0b0d14" alt="Version 4.0.0">
  <img src="https://img.shields.io/badge/Claude-plugin-ff7a2e?style=flat-square&labelColor=0b0d14" alt="Claude plugin">
  <img src="https://img.shields.io/badge/Python-3.10%2B-5AA2FF?style=flat-square&labelColor=0b0d14" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/speech-Darija%20%C2%B7%20Fran%C3%A7ais%20%C2%B7%20English-ff7a2e?style=flat-square&labelColor=0b0d14" alt="Speech: Darija, French, English">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#your-first-edit">First edit</a> ·
  <a href="#what-it-does">What it does</a> ·
  <a href="#looks">Looks</a> ·
  <a href="#requirements">Requirements</a> ·
  <a href="docs/media/showreel.mp4"><b>Watch the showreel</b></a>
</p>

<table>
  <tr>
    <td width="25%"><img src="docs/media/loop-person.webp" alt="Large words sitting behind a speaker"></td>
    <td width="25%"><img src="docs/media/loop-food.webp" alt="A spinning avocado with labels that follow it"></td>
    <td width="25%"><img src="docs/media/loop-house.webp" alt="A villa with a title behind the building"></td>
    <td width="25%"><img src="docs/media/loop-story.webp" alt="A torn-paper transition into a map"></td>
  </tr>
  <tr>
    <td align="center"><sub>Words behind the speaker</sub></td>
    <td align="center"><sub>3D products, tracked labels</sub></td>
    <td align="center"><sub>Titles behind the building</sub></td>
    <td align="center"><sub>Paper, maps, torn cuts</sub></td>
  </tr>
</table>

## Install

**In Claude Code** (2.1.275 or newer), one line:

```
/plugin install depthcut --marketplace Autokhidma/Depth-cut
```

<details>
<summary>Older version? Use these two lines</summary>

```
/plugin marketplace add Autokhidma/Depth-cut
/plugin install depthcut@depth-cut
```
</details>

<details>
<summary>From a terminal, without opening a session</summary>

```bash
claude plugin marketplace add Autokhidma/Depth-cut
claude plugin install depthcut@depth-cut
```
</details>

**In the Claude app**: open **Customize → Plugins → Add marketplace**, paste `https://github.com/Autokhidma/Depth-cut`, then click **Install** on DepthCut.

Then get the tools it draws with. You can ask Claude to do this for you: *"set up DepthCut on this computer"*.

| System | ffmpeg | Python 3.10+ |
|---|---|---|
| Windows | `winget install Gyan.FFmpeg` | `winget install Python.Python.3.12` |
| macOS | `brew install ffmpeg` | `brew install python` |
| Linux | `sudo apt install ffmpeg` | already there on most systems |

<details>
<summary>Update or remove</summary>

```
/plugin marketplace update depth-cut
/plugin update depthcut@depth-cut
/plugin uninstall depthcut@depth-cut
```
</details>

## Your first edit

```
/depthcut:edit my_clip.mp4 for a restaurant, 20 seconds, in French
```

You can also just drop a video in the chat and say *"edit this with DepthCut"*.

```mermaid
flowchart LR
  A([Your clip]) --> B[Studies it<br/>light, sound, speech,<br/>best hook, bad takes]
  B --> C[Shows 3 looks<br/>on your own picture]
  C --> D[Asks<br/>10 questions]
  D --> E[Cuts and<br/>designs]
  E --> F[Checks itself<br/>hidden words, covered faces,<br/>dead time]
  F --> G([Finished video])
  G --> H[You adjust it<br/>on a preview page]
  H --> E
```

| Command | What you get |
|---|---|
| `/depthcut:edit video` | The whole edit, start to finish |
| `/depthcut:clips long_video` | The best short clips out of a podcast, a live or a long interview |
| `/depthcut:post edit.json` | 3 different openings, 3 covers, the caption and subtitle files |
| `/depthcut:study video` | Only the analysis: best hook, bad takes, light, sound, style advice |
| `/depthcut:check edit.json` | A review of an edit before you render it |

## What it does

### It builds in depth

Every frame is a stack: background, words, person, objects, light. DepthCut cuts the person (or the building) out of the picture, so type and 3D objects can pass behind them and in front of them.

<p align="center"><img src="docs/media/depth.webp" width="100%" alt="One frame taken apart into its four layers"></p>

### It cuts like an editor

- Removes silences, filler words and repeated takes, and keeps the best one
- Puts your strongest line first
- Finds the best short clips in a long recording
- Switches the camera to whoever is talking when two people share the frame
- Keeps the crop on the person when they move

<table>
  <tr>
    <td width="50%"><img src="docs/media/speakers.webp" alt="Two people in one frame, cut into a close-up of each and a split screen"></td>
    <td width="50%"><img src="docs/media/hands.webp" alt="An icon that follows a moving hand"></td>
  </tr>
  <tr>
    <td align="center"><sub>One wide shot in, camera switching out</sub></td>
    <td align="center"><sub>Graphics can follow the hands</sub></td>
  </tr>
</table>

### It speaks your language, and a second one

Darija, Arabic, French and English, even mixed in one sentence. Captions can carry a translation underneath, and Arabic runs right to left with its own fonts.

<p align="center"><img src="docs/media/captions.webp" width="100%" alt="Four caption styles in Arabic with French, in French with English, and in English"></p>

### It has real tools

**52 live effects**, from film halation to VHS, ASCII and godrays.

<p align="center"><img src="docs/media/effects.webp" width="100%" alt="Twelve of the live effects"></p>

**552 transitions**, plus 15 of its own.

<p align="center"><img src="docs/media/transitions.webp" width="100%" alt="Twelve of the transitions, caught in the middle"></p>

**693 sounds**, 373 of them recorded from real things: scissors, a frying pan, keys, a cash register. All CC0, so they are free for client work.

### You keep the last word

Every edit comes with a preview page. Play it, drag a title, fix a spelling, change a colour, on a computer or a phone. Copy the changes back to Claude and only the scenes you touched are rendered again.

<p align="center"><img src="docs/media/preview.webp" width="100%" alt="The preview page with a title selected and its controls"></p>

## Looks

21 looks, each with its own type, colour, movement and sound. DepthCut suggests three that suit your clip and shows them on your own picture.

<p align="center"><img src="docs/media/looks.webp" width="100%" alt="Eighteen of the 21 looks"></p>

<details>
<summary>What is inside, in numbers</summary>

| | |
|---|---|
| Chapters | 14: talking head, interview, podcast, story, documentary, launch, app demo, explainer, property, product, food, music, type only, before and after |
| Looks | 21 |
| Starting templates | 22 |
| Layer types | 67: words, captions, cards, phones, maps, charts, 3D objects, callouts… |
| Transitions | 552 + 15 |
| Live effects | 52 |
| Sounds | 693 |
| Icons | 256 |
| Fonts | 24, three of them Arabic |
</details>

## Requirements

| | |
|---|---|
| Claude | Any plan that can install plugins and run code |
| Computer | Python 3.10 or newer, ffmpeg. No graphics card needed |
| Disk | About 1 GB for the models, about 2 GB more for Darija and Arabic |
| Memory | Darija and Arabic speech need about 4 GB free. There is a light mode for smaller computers |

Models download the first time they are needed, and Claude tells you before a big one. Your video is edited on the machine where Claude runs its code.

<details>
<summary>Manual setup</summary>

From the plugin's `skills/depthcut` folder:

```bash
pip install -r scripts/requirements.txt
python -m playwright install chromium
```
</details>

### Good to know

- Tested on Linux with Python 3.11 and 3.12. Windows and macOS should work, but have not been tested yet. If something breaks there, please [open an issue](https://github.com/Autokhidma/Depth-cut/issues).
- Darija speech was tested on computer voices, not yet on many real speakers. Claude shows you the words before they go on screen, so check names and prices.
- Rendering uses the processor, so a full-quality video takes a few minutes. Scenes you did not change are reused, so corrections are much faster.

## House rules

DepthCut comes with rules it follows on every edit. No invented testimonials, prices or numbers. No cut that changes what someone meant. No making a real person say something they did not. And it asks before anything that costs money.

## Credits

DepthCut stands on open work: three.js, gl-transitions, vysmo, PixiJS filters, Lucide, Robust Video Matting, Depth Anything, MediaPipe, sherpa-onnx and many type and sound authors. Every part and its licence is listed in [CREDITS.md](CREDITS.md).

The people on this page come from [Intel's sample videos](https://github.com/intel-iot-devkit/sample-videos) (CC BY 4.0, edited here). They have no connection with DepthCut. The house and all other pictures were made for this project.
