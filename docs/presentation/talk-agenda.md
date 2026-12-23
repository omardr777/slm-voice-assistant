# Talk agenda

## Settled
- Audience: graduation project evaluators, ARTI 511. Six speakers, all present.
- Length: 20 minutes including a 1-minute film. Questions come after.
- Order: film → overview → gap, how we fill it and its impact → details, from data to the expected output → prototype. All content comes from the final report.
- Thread: Mohammed's sentence, "Cancel my card. Right now!"
- Speakers: Omar (overview, prototype), Hadi Al-Shalabi (gap), Hadi Al Abuallairat (data), Ali (training), Raed (output), Hassan (evaluation).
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

Price: $1.50 in / $9.00 out per million tokens, thinking billed as output. Google Cloud pricing page and ai.google.dev, checked 22 December 2026.

This comparison is not in the report, so it is only on backup slide B3.

## Agenda (rebuilt from the report, 23 December 2026)

| Slide | Speaker | Report |
|---|---|---|
| Film, title | | |
| 1. A request must become a function call | Omar | 1.1, Table 2 |
| 2. The problem | Omar | 1.1 |
| 3. Aim and objectives | Omar | 1.2, Table 3 |
| 4. System architecture | Omar | Figure 8 |
| 5. What an organization can use today | Hadi Al-Shalabi | Table 10 |
| 6. The closest studies | Hadi Al-Shalabi | Table 9 |
| 7. The gap, and how we fill it | Hadi Al-Shalabi | 1.9, Table 11 |
| 8. The impact | Hadi Al-Shalabi | 1.5 |
| 9. Register: all the organization gives | Hadi Al Abuallairat | FR-01 |
| 10. Generate and check the data | Hadi Al Abuallairat | 4.4.3, 4.6.3 |
| 11. Train with LoRA | Ali | 4.6.2 |
| 12. The expected output | Raed | UC-04 |
| 13. Fixed rules check every output | Raed | Figure 13 |
| 14. Evaluate: a fair comparison | Hassan | 4.6.4, 4.6.5 |
| 15. The prototype: first evidence | Hassan | 4.7, Table 46 |
| 16. Where we are, and what is next | Hassan | Conclusion, Tables 17 and 47 |
| 17. Prototype, live, then the three promises | Omar | |

Times: film 1:00, Omar 3:15, Hadi Al-Shalabi 2:45, Hadi Al Abuallairat 2:30, Ali 2:00, Raed 2:30, Hassan 3:15, Omar 1:45. Total: 19 minutes.
