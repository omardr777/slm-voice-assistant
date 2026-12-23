# Talk agenda

## Settled
- Audience: graduation project evaluators, ARTI 511. Six speakers, all present.
- Length: 20 minutes including a 1-minute film. Questions come after.
- Order: film (added later) → overview → gap and effect → technical part, from the data pipeline to the output → live demo.
- Thread: Mohammed's sentence, "Cancel my card. Right now!"
- Speakers: Omar (overview, system flow, demo), Hadi Al-Shalabi (gap), Hadi Al Abuallairat (pipeline, data), Ali (training), Raed (step by step), Hassan (results).
- Style: Cinematic Futuristic Editorial, same identity as the film. PowerPoint, builds on click, script in the notes.
- Title slide keeps the official title and names, because this is a graded submission.

- **Goal: it matters for organizations.** Every section must tie back to what an organization gains.
- **Three promises, repeated in every section:** (1) data stays inside, (2) no ML team or labelled data, (3) lower cost per request. Natural speech gets one line; the film shows it.

## Evidence (measured 22 December 2026, raw answers in evidence/)
Same 200 synthetic test requests for all. The labels were written by Gemini, so the test may favour both Gemini and our model, which learned from Gemini-written data.

| | Exactly right | Right function | Median time | API cost per 1,000 | Data leaves |
|---|---|---|---|---|---|
| Small model, untrained | 3.0% | 21.0% | 264 ms | none | no |
| **Small model + our training** | **96.5%** | 98.5% | **122 ms** | **none** | **no** |
| Gemini 3.5 Flash, default | 96.5% | 99.0% | 1,813 ms | $3.65 | yes |
| Gemini 3.5 Flash, low thinking | 97.0% | 99.0% | 1,237 ms | $2.56 | yes |

Our time is the model alone on an Apple laptop; Gemini's includes the internet. "None" means no per-request fee, not free: the organization still runs a computer.

## Text problems found in the first version (fixed)
- "What nobody has tested together" and "What changes if it works" are paragraphs in cards: too much to read.
- Titles avoid the field's names (small language models, fine-tuning, LoRA). Evaluators will look for them.
- Slides with numbers have no source line (34 sources, 97%, 0.44 s, 2,587).
- "Cost per request, and privacy" is claimed without evidence beside it.
- No comparison of our model with a large model or with the untrained small model.

Price: $1.50 in / $9.00 out per million tokens, thinking billed as output. Google Cloud pricing page and ai.google.dev, checked 22 December 2026.

## Agenda (approved 22 December 2026)
Technical depth: every step, each tied to a benefit.

0. Film, then title
1. What just happened? (Omar)
2. He says it, the bank does it + the three promises (Omar)
3. One voice turn: speech to text, small model, rules, bank, text to speech (Omar)
4. The rules decide what happens next (Omar)
5. Today, every option gives something up (Hadi Al-Shalabi)
6. The research gap (Hadi Al-Shalabi)
7. A small language model alone: 3% right (Hadi Al-Shalabi)
8. The pipeline map (Hadi Al Abuallairat)
9. Functions: all the organization gives (Hadi Al Abuallairat)
10. Generated training data (Hadi Al Abuallairat)
11. Fine-tuning with LoRA (Ali)
12. Mohammed's request, step by step (Raed)
13. Results: ours, untrained, Gemini (Hassan)
14. Not proven yet (Hassan)
15. Live demo, then the three promises again (Omar)

Dropped: "What changes if it works" (now the three promises).
Slides 3 and 4 were added later to show the flow of the running system.
Times: Omar 3:30, Hadi Al-Shalabi 2:30, Hadi Al Abuallairat 3:00, Ali 2:30, Raed 2:30, Hassan 3:00, Omar 1:00. With the film: 19 minutes.
