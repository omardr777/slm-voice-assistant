# Slides and videos

## Graduation presentation

| File | What it is |
|---|---|
| [presentation/Presentation.pptx](presentation/Presentation.pptx) | **The slides, in PowerPoint.** Editable, with click animations and each speaker's script in the notes |
| [presentation/slides.html](presentation/slides.html) | The same slides for a browser, offline. Download it first; right arrow for the next step, F for full screen |
| [presentation/Speaker Script.docx](<presentation/Speaker Script.docx>) | What each speaker says, with click cues, timing and expected questions |
| [presentation/slides-backup.pdf](presentation/slides-backup.pdf) | The same slides without animation |

The film is not finished. When it is, add it as the first slide of `Presentation.pptx`.

To change them, edit `presentation/src/deck.html` or `presentation/src/script.py`, then run in `presentation/src/`:
`node build.mjs` (browser slides and PDF, needs Chrome), `uv run --no-project --with python-docx python script.py`
(script; it reports any click that does not match the slides), then `node extract.mjs` and
`uv run --no-project --with python-docx --with python-pptx python pptx_build.py` (PowerPoint). This replaces edits made in PowerPoint.

## Explainer slides and videos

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

