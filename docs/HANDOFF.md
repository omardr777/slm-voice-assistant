# Handover: presentation and film

Written 23 December 2026 for **Hadi Al Abuallairat** and their AI agent, to continue without the earlier conversation.
Read this whole file first. Status words: **Agreed** = decided, don't reopen without a reason. **Open** = nobody has decided yet.

**To start, tell your agent:** "Read `AGENTS.md` and `docs/HANDOFF.md`, then continue from section 6."

## 1. Where we are

| Part | Status |
|---|---|
| Slides (PowerPoint, 15 slides + ending + 4 backups) | Done. Omar has not reviewed the last move of slides 3 and 4 in PowerPoint |
| Speaker script (Word, also in the PowerPoint notes) | Done. Not rehearsed yet |
| Comparison with Gemini | Done, don't pay to run it again |
| Film "Mohammed's Trip" | Script agreed by Hadi. Six key frames exist, from the **old** script. **Nothing is animated** |
| App changes that make the live demo match the film | Not done, waiting for Omar |

## 2. The presentation

### Agreed decisions

| Decision | Why |
|---|---|
| 20 minutes including a film of about 1 minute. Questions come after and don't count | Course limit |
| Order: film → overview → gap → technical part, from data to output → results → live demo | Hadi's structure: feel the problem first, then explain it |
| The goal is **"it matters for organizations"** | Every section says what an organization gains |
| Three promises return through the talk: **Private. No ML team. Low cost.** | Gives the talk one memory. They are introduced on slide 2 and close the talk |
| One sentence runs through everything: **"Cancel my card. Right now!"** | Connects the film, the slides and the demo |
| Each speaker ends with a question or line that the next speaker picks up | Cohesion between six speakers |
| The turning point is **3% → 96.5%** (slides 7 and 13) | The same small model, before and after our training |
| Every technical step is tied to a benefit | Evaluators see why it matters |
| Real PowerPoint slides, editable, built with clicks | Hadi asked for presentation slides, not slides that look like a video |
| No film slide in the file yet. The film becomes the first slide when it is ready | Hadi's request |
| Few words on a slide; the explanation is in the script | One idea per slide |
| Use the field's names: small language model, fine-tuning, LoRA | Evaluators look for them |
| The title slide keeps the official title, all names and the supervisor | It is a graded submission |
| Omar presents the flow of the system (slides 3 and 4) in the overview | Omar's request on 23 December |
| Hadi Al-Shalabi speaks early | They get stressed and asked to finish early. They now end at 7:00, not 6:00, so tell them |

### Slides, speakers and times

| Slides | Speaker | Time | Content |
|---|---|---|---|
| Film, title | | 0:00–1:00 | Mohammed's story |
| 1–4 | Omar Hejazi | 1:00–4:30 | What just happened · the idea and three promises · one voice turn · the rules |
| 5–7 | Hadi Al-Shalabi | 4:30–7:00 | What each option gives up · research gap · small model alone: 3% |
| 8–10 | Hadi Al Abuallairat | 7:00–10:00 | Pipeline · functions · generated training data |
| 11 | Ali Alhashim | 10:00–12:30 | Fine-tuning with LoRA |
| 12 | Raed Almozel | 12:30–15:00 | Mohammed's request, step by step |
| 13–14 | Hassan Leskafi | 15:00–18:00 | Results · what is not proven yet |
| 15, ending | Omar Hejazi | 18:00–19:00 | Live demo · the three promises again |

One minute is spare. If the talk is too long, shorten slide 6 first, then slide 9. Omar's part is the fastest (about 430 words in 3:30).
Backups for questions: B1 why 16-bit, B2 protections, B3 plan for ARTI 521, B4 how we compared with Gemini.

### What we may and may not say

These limits are part of the agreement. Evaluators can check them.

- **96.5% is an upper bound.** The test requests were generated the same way as the training data. Always add "on generated test data".
- **The report says 97%.** Both are real: two random samples of 200.
- **Never say we beat Gemini.** Say "about the same accuracy on this test". Gemini wrote our training and test data, and its time includes the internet.
- **Never say it is free.** There is no fee per request, but the organization still runs a computer.
- **The model never writes the reply.** It only picks the action. The replies are fixed sentences.
- **Say "no study we found"**, not "nobody has done this".
- **Not built yet:** confirmation before sensitive actions, a second organization, several actions in one sentence, Arabic, identity check by voice.
- It is LoRA on a 16-bit model, **not QLoRA**.

Numbers and sources: [PROJECT.md](PROJECT.md#measured-results), [talk-agenda.md](presentation/talk-agenda.md), raw answers in [presentation/evidence/](presentation/evidence/).

## 3. The film

**Open: Omar has not confirmed this story and style.** Hadi likes both and asked to wait for that confirmation before animating.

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
| 12 | **Open:** end on the joke, or on a logo card | |

7410 is invented, so it is safe to show. Shots 6 to 9 worked on our real model with typed text and a stand-in bank, not with a real voice.
Shots 1, 3, 4, 5 and 10 come from [Hadi's first draft](film/storyboard-original.md), adapted to the agreed style.

### Key frames (style reference)

The style is right, but the content is from the old script. **Redraw** `meet`, `ask`, `verify`, `blocked` and `joke` for one card and the new words; `theft` still matches, except that the wallet becomes one card.

| | |
|---|---|
| ![Meet Mohammed](film/keyframes/meet.jpg) | ![The theft](film/keyframes/theft.jpg) |
| ![The request](film/keyframes/ask.jpg) | ![The questions](film/keyframes/verify.jpg) |
| ![The card](film/keyframes/blocked.jpg) | ![The joke](film/keyframes/joke.jpg) |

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

1. Omar confirms the story, style and ending.
2. Draw every shot as a still picture. Omar and Hadi approve them.
3. Animate with the free Kokoro voice. Both approve the full film.
4. **Only then** record a paid voice. Omar was clear: **don't spend any voice credits until the film is approved.**
5. Put the film in as the first slide of the PowerPoint.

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
The old key frames use Helvetica Neue and New York, which exist only on Macs. Change them to Inter and Newsreader when redrawing.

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
- Slides 9, 10, 11 and 13 show the step map at the top right, with the current step in amber.
- Slides with numbers have a source line at the bottom left.
- No clip art, emoji or stock pictures.

## 5. How to change things

**Don't edit the PowerPoint or Word files by hand.** They are built from code, and the next build replaces them.
If you prefer to continue in PowerPoint only, agree on it first, then stop using the build.

| To change | Edit |
|---|---|
| Slide text, layout, colours | `docs/presentation/src/deck.html` (one `<section>` per slide; `class="s"` = appears on a click) |
| What speakers say, times, tips, questions | `docs/presentation/src/script.py` (`[click]` = one click) |
| Background pictures | `docs/presentation/src/backs.html`, then `node backs.mjs`, then save the PNG as JPG in `bg/` |
| Film key frames | `docs/film/frames.html`, then `node shot.mjs N=16 meet` in `docs/film/` |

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
- These scripts were made Windows-ready, but have only been run on a Mac.

For the animation, reuse the working example in `docs/video/v2/`: `voice.py` (free voice and word times), `scene.html` (the picture
for any second) and `render.mjs` (makes the MP4). Its Chrome path is for Mac, so change that line on Windows.

## 6. What to do next

**Omar must decide**
1. Confirm Mohammed's story and the style for the film.
2. End the film on the joke or on a logo card? *Suggestion: the joke, then straight to the title slide.*
3. Allow the three app changes below.

**Hadi must decide**
- Should the joke use the silhouette only, or one close-up of Mohammed's face? *Suggestion: silhouette only.*

**App changes, after Omar agrees** (all in `voice/orchestrator.py` unless noted)
1. The assistant now asks *"Could you provide credit or debit, and the last 4 digits?"* Slide 12 and the film say *"Is it credit or debit, and what are the last four digits?"* Make the app match (`INDIVIDUAL_SLOT_PROMPTS`, `generate_slot_elicitation`).
2. The demo account needs a debit card ending in **7410**. New accounts get random numbers (`backend/app/provisioning.py`).
3. **Bug:** if the model invents a function that doesn't exist, the app does nothing but answers "Done." It should ask the user to repeat (`execute_and_respond`).

After these changes run `python run.py --smoke-test`, and practise the live demo with a real voice.

**Before the presentation**
- Click through all slides in PowerPoint on the computer you will use.
- Rehearse once alone with a timer, then twice together.
- Record a backup video of the live demo.
- Put the film in as the first slide.

## 7. How we work

- **Story first, then pictures, then animation.** Show examples before asking someone to choose a style.
- Check claims against the code or the report before putting them on a slide.
- Use simple English that is easy to say aloud.
- Ask Omar before spending money or using a paid key. The Gemini approval was only for that one comparison ($1.26 used).
- Never put keys, `.env` files, real customer data or recordings of real people in the repo.
- Commit messages look like `docs: add the final film`, with no AI co-author line.
- Keep `LICENSE` and `NOTICE`. Parts of the code come from Distil Labs' VoiceTeller.
