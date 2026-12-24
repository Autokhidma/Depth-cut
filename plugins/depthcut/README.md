# DepthCut
A short-form video editor for Claude. Install it:

```
/plugin install depthcut --marketplace Autokhidma/Depth-cut
```

Then give it a video:

`/depthcut:edit my_clip.mp4 for a restaurant`

It studies the clip, shows three looks on your own picture, asks 10 questions, then cuts, designs, checks and renders the edit.

| Command | Does |
|---|---|
| `/depthcut:edit video` | the whole edit |
| `/depthcut:clips long_video` | finds and cuts the best short clips |
| `/depthcut:post edit.json` | 3 openings, 3 covers, caption, subtitles |
| `/depthcut:study video` | analysis only |
| `/depthcut:check edit.json` | reviews an edit before rendering |

**Needs:** Python 3.10+, ffmpeg, about 1 GB free for the models, about 2 GB more for Darija and Arabic. Claude does the first-time setup with you; the steps are in `skills/depthcut/SKILL.md`.

Full guide, pictures and credits: https://github.com/Autokhidma/Depth-cut
