# Handover: presentation and film

Written 23 December 2026 for **Hadi Al Abuallairat** and their AI agent, to continue without the earlier conversation.
Read this whole file first. Status words: **Agreed** = decided, don't reopen without a reason. **Open** = nobody has decided yet.

**To start, tell your agent:** "Read `AGENTS.md` and `docs/HANDOFF.md`, then continue from section 6."

## 1. Where we are

| Part | Status |
|---|---|
| Slides (PowerPoint: film, title, 17 slides, ending, 7 backups) | Rebuilt on 23 December from the final report. Omar and the speakers have not reviewed them |
| Speaker script (Word, also in the PowerPoint notes) | Rewritten for the new slides. Not rehearsed yet |
| Comparison with Gemini | Done, don't pay to run it again. It is not in the report, so it is only on backup slide B3 |
| Film "Mohammed's Trip" | Story, style and ending confirmed. **Finished** and on the first slide: [mohammeds-trip-full.mp4](film/mohammeds-trip-full.mp4), 1:53, music at 40% as Omar chose |
| App changes that make the live demo match the film | Done and tested with typed text. Not tested with a real voice |

## 2. The presentation

### Agreed decisions

| Decision | Why |
|---|---|
| 20 minutes including a film of about 1 minute. Questions come after and don't count | Course limit |
| Order: film → overview → gap, how we fill it and its impact → details, from data to the expected output → prototype | Hadi's structure: feel the problem first, then explain it |
| **Every slide comes from the final report**, and its source line says where | Hadi, 23 December: the first version did not follow the report. The midterm evaluators asked for these parts too (backup B7) |
| The goal is **"it matters for organizations"** | Every section says what an organization gains |
| Three promises return through the talk: **Private. No ML team. Low cost.** | Gives the talk one memory. They are introduced on slide 3 and close the talk |
| One sentence runs through everything: **"Cancel my card. Right now!"** | Connects the film, the slides and the demo |
| Each speaker ends with a question or line that the next speaker picks up | Cohesion between six speakers |
| The main result is the report's **97.0% on generated test data** (slide 15) | 3% → 96.5% and Gemini were measured after the report, so they moved to backup B3 |
| Every technical step is tied to a benefit | Evaluators see why it matters |
| Real PowerPoint slides, editable, built with clicks | Hadi asked for presentation slides, not slides that look like a video |
| The film is the first slide. The right arrow starts it | Hadi's request |
| Few words on a slide; the explanation is in the script | One idea per slide |
| Use the field's names: small language model, fine-tuning, LoRA | Evaluators look for them |
| The title slide keeps the official title, all names and the supervisor | It is a graded submission |
| Omar presents the system architecture (slide 4) in the overview | Omar's request on 23 December |
| Hadi Al-Shalabi speaks early | They get stressed and asked to finish early. They end at 7:00, so tell them |

### Slides, speakers and times

| Slides | Speaker | Time | Content |
|---|---|---|---|
| Film, title | | 0:00–1:00 | Mohammed's story |
| 1–4 | Omar Hejazi | 1:00–4:15 | **Overview:** the task · the problem P1–P4 · aim and objectives · architecture |
| 5–8 | Hadi Al-Shalabi | 4:15–7:00 | **The gap:** options today · closest studies · the gap and how we fill it (RQ1–RQ3) · impact |
| 9–10 | Hadi Al Abuallairat | 7:00–9:30 | **Data to output:** functions · generated and checked data |
| 11 | Ali Alhashim | 9:30–11:30 | Training with LoRA |
| 12–13 | Raed Almozel | 11:30–14:00 | The expected output · the rules that check it |
| 14–16 | Hassan Leskafi | 14:00–17:15 | Evaluation plan · prototype results · status and next steps |
| 17, ending | Omar Hejazi | 17:15–19:00 | **Prototype**, live · the three promises again |

The limit is 20 minutes for the film, the talk and the prototype together. The times above assume a one-minute film. The final film is 1:53, so everything moves about a minute later and **nothing is spare**: shorten slide 6 first, then slide 14, or cut the overview, because the film already explains the flow.
Backups for questions: B1 why 16-bit, B2 protections, B3 untrained model and Gemini, B4 requirements, B5 design choices, B6 project management, B7 changes after the midterm.

### What we may and may not say

These limits are part of the agreement. Evaluators can check them.

- **97.0% is an upper bound.** The test requests were generated the same way as the training data. Always add "on generated test data".
- **Backup B3 says 96.5%.** Both are real: two random samples of 200.
- **Never say we beat Gemini.** Say "about the same accuracy on this test". Gemini wrote our training and test data, and its time includes the internet.
- **Never say it is free.** There is no fee per request, but the organization still runs a computer.
- **The model never writes the reply.** It only picks the action. The replies are fixed sentences.
- **Say "no study we found"**, not "nobody has done this".
- **Not built yet:** confirmation before sensitive actions, a second organization, several actions in one sentence, Arabic, identity check by voice.
- It is LoRA on a 16-bit model, **not QLoRA**.
- **The adapter is 20 MB as saved and about 10 MB in 16-bit.** The report says about 10 MB.

Numbers and sources: [PROJECT.md](PROJECT.md#measured-results), [talk-agenda.md](presentation/talk-agenda.md), raw answers in [presentation/evidence/](presentation/evidence/).

## 3. The film

**Confirmed on 23 December:** the story, the style, the ending (the joke, then straight to the title slide) and a silhouette only for the joke.
The stills still need approval from Omar and Hadi before anyone animates.

### Agreed with Hadi

- It shows the **user's experience** as a short story. The slides explain the technology, not the film.
- **The joke stays.** It relaxes the evaluators and makes them friendly.
- Mohammed has **only one card**. This gives the assistant a real reason to ask, and keeps the joke.
- No identity check. He is already signed in to the bank. Our system never asks for a date of birth or ID.
- It shows only what the prototype can really do, so the same conversation can be repeated live.
- The film and the slides share one visual identity and feel like one piece.
- About 60 seconds, 1920 × 1080, English subtitles, three voices: warm narrator, stressed Mohammed, calm assistant.

### Current script

| Shot | Picture | Words |
|---|---|---|
| 1 | A busy city street, warm evening light | Music and city sounds |
| 2 | Mohammed walks in, relaxed. Phone, passport and one bank card appear beside him as glowing outlines | **Narrator:** This is Mohammed. He's traveling light: his phone, his passport, and his only bank card. |
| 3 | A dark blur runs past. The bag is gone, the objects fly away, the light turns red | A fast swoosh, then the music stops |
| 4 | Mohammed frozen in shock | **Narrator:** In a split second, everything he needed was gone. |
| 5 | A café. He opens a laptop, signs in to the bank and taps the microphone | A soft chime |
| 6 | His voice becomes a line of amber light that reaches the assistant | **Mohammed:** Cancel my card. Right now! |
| 7 | A "Cancel card" panel with two empty slots: Type, Last four digits | **Assistant:** Is it credit or debit, and what are the last four digits? |
| 8 | Each value flies into its slot, and the slot turns green | **Mohammed:** My debit card, ending in 7410. |
| 9 | One card gets one big red CANCELLED stamp | **Assistant:** Done. Your debit card ending in 7410 has been cancelled. |
| 10 | He leans back and breathes out. The warm light and music return | |
| 11 | He imagines a new phone with a price tag. Pause. The thought changes to the cancelled card. He freezes | **Narrator:** There was just one thing Mohammed forgot. He needs a new phone… *(pause)* and he just cancelled his only card. |
| 12 | No end card: the next slide is the title | |

7410 is invented, so it is safe to show. Shots 6 to 9 worked on our real model with typed text and a stand-in bank, not with a real voice.
Shots 1, 3, 4, 5 and 10 come from [Hadi's first draft](film/storyboard-original.md), adapted to the agreed style.

### Stills

Drawn on 23 December from the script above, in this order. **Omar and Hadi must approve them.**

| | | |
|---|---|---|
| ![City](film/keyframes/city.jpg) | ![Meet Mohammed](film/keyframes/meet.jpg) | ![The theft](film/keyframes/theft.jpg) |
| ![Shock](film/keyframes/shock.jpg) | ![Café](film/keyframes/cafe.jpg) | ![The request](film/keyframes/ask.jpg) |
| ![Empty slots](film/keyframes/slots.jpg) | ![Filled slots](film/keyframes/filled.jpg) | ![Cancelled](film/keyframes/cancelled.jpg) |
| ![Relief](film/keyframes/relief.jpg) | ![New phone](film/keyframes/phone.jpg) | ![The joke](film/keyframes/joke.jpg) |

**The animated film is [mohammeds-trip.mp4](film/mohammeds-trip.mp4)** (47 seconds, 60 frames per second, [credits](film/CREDITS.md)).
Omar asked for it to be made with [Cinetic](https://github.com/Leonxlnx/cinetic), a motion design guide for agents. What it changed:
- Things really move: a jointed walk, the theft, the laptop, the form. One shot leads into the next, for example the form flips and becomes the card.
- The sound waves follow the real loudness of each voice, and every event lands on its word.
- The music stops at the theft, plays quietly in the café, and stops dead before the joke.

**Two-minute version: [mohammeds-trip-full.mp4](film/mohammeds-trip-full.mp4)** (1:53). Omar asked for a film of about 2 minutes on 23 December:
- **Part 1** is the 47-second story above, unchanged. Omar: "keep it".
- **Part 2** explains the flow of the platform for **any** organization, with no Mohammed and no example sentences:
  Functions → Generate → Check → Train → Test, then Voice → Text → Small model → Rules → App → Reply, then the whole map.
- Omar rejected two other ideas for part 2: a poetic one (a light inside a building) and one that followed Mohammed's sentence.
- The film is now about a minute longer, so the talk needs about a minute less. The overview can be shorter, because part 2 explains the flow.

[mohammeds-trip-draft.mp4](film/mohammeds-trip-draft.mp4) is the older 54-second draft: these stills with a slow camera move, free Kokoro voices, simple sounds and subtitles.

### Rejected, don't propose again

| Tried | Why it was rejected |
|---|---|
| A film about numbers and abstract shapes | Omar: no statistics, make it a story |
| Cartoon "new employee" | Omar disliked the art |
| 3D wooden figures | Omar disliked the art |
| Flat stock-style vector people | Looks like stock animation, close to the rejected cartoon |
| Copying the reference video | It was inspiration only |
| "Her father's card" (a father and his daughter Layla) | Replaced by Mohammed's story, if Omar confirms |
| Swiss editorial, contemporary cinematic and premium motion styles | Hadi chose Cinematic Futuristic Editorial |

Omar's rules for the film: clear and simple, real storytelling, no numbers, no exaggeration, and earlier they asked for no end card.

### Working order

1. ~~Omar confirms the story, style and ending.~~ Done.
2. ~~Draw every shot as a still picture.~~ Done. **Now Omar and Hadi approve them.**
3. ~~Animate with the free Kokoro voice.~~ Done. Omar approved it on 24 December.
4. **Only then** record a paid voice. Omar was clear: **don't spend any voice credits until the film is approved.**
5. ~~Put the film on the first slide.~~ Done.

## 4. Visual identity: Cinematic Futuristic Editorial

Dark, quiet and cinematic: black glass objects, warm amber light against deep blue, large serif titles and a lot of empty space.

**Every colour has one meaning.** Don't use one for decoration.

| Meaning | Slides | Film |
|---|---|---|
| People, voice, our model, the main point | Amber `#FFAB63` | `#FF9D4D` |
| The bank, technology, calm | Deep blue light in the background | `#3F6FD8` |
| Danger, wrong, cancelled | Red `#FF5A6C` | `#FF3148` |
| Right, verified, complete | Green `#5FE6AA` | `#4FE0A0` |
| Background | `#05070C` | `#05070C` |
| Main text | `#F6F2EA` | `#F4F0E8` |
| Second text | `#A9B8D6` | `#8FA0C0` |
| Card fill and border | `#090E18` at 90%, `#3B4D75` | same family |

**Type**

| Use | Browser slides | PowerPoint |
|---|---|---|
| Titles, quotes, big numbers | Newsreader, 76–98 px (150 for the ending) | Georgia |
| Text and labels | Inter, 27–44 px | Arial |
| Functions and code | Red Hat Mono | Courier New |
| Sources | Inter, 22 px | Arial |

PowerPoint uses fonts that every computer has, so the slides look the same on any PC.
The film uses Inter and Newsreader, the same as the browser slides.

**Shared objects**
- **The sound wave:** thin amber lines. Mohammed's voice in the film is the same wave as on the title slide.
- **The assistant:** a sound wave inside thin amber rings. Not a robot, face or plain glowing ball.
- **The bank card:** black glass with a gold chip, and a red stamp when cancelled.
- **People:** black silhouettes with a thin warm edge of light. Feeling comes from posture, light and pauses.
- **Panels:** dark glass, thin blue border, rounded corners (22–28 px).
- **Light:** amber on one side, blue on the other, soft blur, a little film grain.

**Slide rules**
- The canvas is 1920 × 1080 with margins of 120 px at the sides and 96 px at the top.
- One idea per slide, a short title, no paragraphs.
- Each item fades up on a click, in the order the speaker says it. Nothing moves without a reason.
- Amber "pills" are only for the three promises.
- Slides 1 to 16 show their section at the top left. Slides 9 to 15 also show the step map at the top right, with the current step in amber.
- Slides with numbers have a source line at the bottom left.
- No clip art, emoji or stock pictures.

## 5. How to change things

**`Presentation.pptx` is now the team's own file** (24 December, with Hadi Al-Shalabi's notes and the final film). It still matches the code, but if you edit it by hand, copy the change into `src/` too.

**Don't edit the PowerPoint or Word files by hand.** They are built from code, and the next build replaces them.
If you prefer to continue in PowerPoint only, agree on it first, then stop using the build.

| To change | Edit |
|---|---|
| Slide text, layout, colours | `docs/presentation/src/deck.html` (one `<section>` per slide; `class="s"` = appears on a click) |
| What speakers say, times, tips, questions | `docs/presentation/src/script.py` (`[click]` = one click) |
| Background pictures | `docs/presentation/src/backs.html`, then `node backs.mjs`, then save the PNG as JPG in `bg/` |
| Film stills | `docs/film/frames.html`, then `node docs/film/shot.mjs N=64` (or add names, for example `meet joke`) |
| **Animated film** | `docs/film/`: words in `voice.py`, pictures in `film.html`, sounds in `sound.py`. Then run `voice.py`, `node render.mjs`, `sound.py` in this order. Part 2: words in `voice.py` (`PLATFORM`), pictures in `platform.html`, sounds in `platform_sound.py`; run `voice.py 2`, `node render.mjs part=2`, `platform_sound.py`, which also joins both parts. `node render.mjs 3.5 12` draws only those seconds to `build/look.jpg` |
| Older draft film: words, voices, timing | `docs/film/film.py`, then `.venv/Scripts/python docs/film/film.py`, then build the slides again |

**You need** Node 22 or newer, Google Chrome and [uv](https://docs.astral.sh/uv/). Then run these in `docs/presentation/src/`, in this order:

```
node build.mjs
node extract.mjs
uv run --no-project --with python-docx python script.py
uv run --no-project --with python-docx --with python-pptx python pptx_build.py
```

- `build.mjs` prints any text that leaves its slide. No list means it is fine.
- `script.py` prints words per minute and must end with `OK`. Otherwise a `[click]` doesn't match the slides.
- Close PowerPoint and Word first. On Windows an open file can't be replaced.
- Then open the PowerPoint and click through the slides you changed.
- If you add or move a slide, also update the slide numbers in `script.py`, `talk-agenda.md`, `PRESENTATION.md` and this file.
- If Chrome isn't found, set the `CHROME` environment variable to the full path of `chrome.exe`.
- These scripts have been run on Windows and on a Mac.

For the animation, reuse the working example in `docs/video/v2/`: `voice.py` (free voice and word times), `scene.html` (the picture
for any second) and `render.mjs` (makes the MP4). Its Chrome path is for Mac, so change that line on Windows.

## 6. What to do next

**Omar and Hadi must approve**
1. ~~The film.~~ Approved by Omar on 24 December.
2. The new slides and script. Each speaker should read their own part.

**App changes, done on 23 December**
1. The assistant asks *"Is it credit or debit, and what are the last four digits?"*, the same as slide 12 and the film. The other questions have the same style.
2. The demo account has a debit card ending in **7410**. Every start of the app makes it active again, so you can rehearse many times.
3. If the model invents a function that doesn't exist, the app asks the user to repeat. Before, it said "Done."

**Before the presentation**
- Practise the live demo with a real voice, in a room with noise. Only typed text was tested.
- Click through all slides in PowerPoint on the computer you will use, and check the sound of the film.
- Rehearse once alone with a timer, then twice together.
- Record a backup video of the live demo.
- Add the music credit to the last slide ([text](film/CREDITS.md)).

## 7. How we work

- **Story first, then pictures, then animation.** Show examples before asking someone to choose a style.
- Check claims against the code or the report before putting them on a slide.
- Use simple English that is easy to say aloud.
- Ask Omar before spending money or using a paid key. The Gemini approval was only for that one comparison ($1.26 used).
- Never put keys, `.env` files, real customer data or recordings of real people in the repo.
- Commit messages look like `docs: add the final film`, with no AI co-author line.
- Keep `LICENSE` and `NOTICE`. Parts of the code come from Distil Labs' VoiceTeller.
