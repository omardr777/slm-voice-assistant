# Slides and videos

| File | What it is |
|---|---|
| [slides.html](slides.html) | Interactive slides for a newcomer: the training data, fine-tuning, and a live voice call. Download it and open it in a browser; it works offline |
| [video/v2/explainer-v2.mp4](video/v2/explainer-v2.mp4) | **Narrated explainer video, the one to share.** Same story as the slides |
| [video/explainer.mp4](video/explainer.mp4) | First version, without the part that explains how a conversation is stored |

**Slides:** move with the arrow keys or space. Some slides reveal in steps.

**Accuracy numbers:** if asked, say that 97% is on generated test data and is an upper bound ([why](PROJECT.md#measured-results)).

## Change a video

The videos are code, not edited footage. In `video/` and `video/v2/`:

- `voice.py` records the narration with Kokoro (free, local) and writes the time of every word
- `scene.html` draws the picture for any second
- `render.mjs` renders it with headless Chrome and ffmpeg

```
.venv/bin/python docs/video/v2/voice.py          # after changing the narration
node docs/video/v2/render.mjs 3.5 12 40          # still pictures of these seconds
node docs/video/v2/render.mjs                    # the full video
```

Run `voice.py` once first: its output folder `build/` is not in git. `render.mjs` contains the macOS path to Chrome, so on Windows edit that line.

A separate two-minute story film for the graduation presentation is in progress and not in the repo yet.
