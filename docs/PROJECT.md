# The project

**Title:** Organization-Specific Voice Assistant Platform Using Adapted Small Language Models
**Course:** ARTI 511 (this semester) and ARTI 521 (next), BSc in Artificial Intelligence, Imam Abdulrahman Bin Faisal University
**Supervisor:** Prof. Mustafa Youldash

Full detail is in the [final report](report/REPORT.md). This page is the short version. Status as of 22 December 2026.

## Problem

Banks, universities and hospitals want people to use their services by voice. Today there are two options:

- **A large model in the cloud** understands well, but every request costs money and personal data leaves the
  organization. In Saudi Arabia that data is protected by the Personal Data Protection Law (PDPL).
- **A small model on the organization's own computers** is cheap and private, but without training it often picks
  the wrong action, and organizations have no training examples.

**Our question:** can we adapt a small model to one organization automatically, using only the list of functions
its app already has?

## Our solution

1. **Register.** The organization describes its functions (name, description, parameters).
2. **Generate.** A large model writes practice requests from those descriptions. Every example is checked;
   mistakes and repeats are removed. No customer data is used.
3. **Train.** We train a small add-on (a LoRA adapter) for this organization. The base model stays the same and is shared.
4. **Test and serve.** We test on requests written by people, then use the model in a voice assistant.

In the assistant the model is a **router, not a writer**: it only picks the function and its values. Fixed rules ask
for missing values, call the organization's own system and give the answer.

### Research questions

- **RQ1:** does LoRA trained on generated data beat prompting alone, on human-written requests for a new organization?
- **RQ2:** how does accuracy change with more generated examples per function?
- **RQ3:** how much do speech recognition errors reduce accuracy?

## What works today

This repo is the prototype (MVP), built before the course for one simulated bank. It started from Distil Labs'
open-source VoiceTeller demo ([what came from it](../NOTICE)):

- the complete voice loop with a website, login and a bank API
- 16 trained functions, follow-up questions for missing values, fixed replies
- data generation with automatic checks, training, and scoring

### Measured results

SmolLM2-135M with LoRA on **generated** test data. This is an **upper bound**, because the test and training data come
from the same generator. We have no human-written test results yet.

| Measurement | Function correct | Function and values correct | Model time |
|---|---|---|---|
| Report, 16-bit, 200 samples | 99.5% (95% CI 97.2–99.9) | 97.0% (93.6–98.6) | 112 ms |
| Report, 4-bit, 200 samples | 89.5% (84.5–93.0) | 63.0% (56.1–69.4) | 86 ms |
| `eval_slm.py` in this repo, 16-bit, 200 other samples | 98.5% | 96.5% | 133 ms |

**Compared with other models** (22 December 2026, one set of 200 generated requests for all):

| Model | Function correct | Function and values correct | Median time | Fee per 1,000 requests |
|---|---|---|---|---|
| SmolLM2-135M, untrained, functions in the prompt | 21.0% | 3.0% | 264 ms | none |
| **SmolLM2-135M with our LoRA** | 98.5% | **96.5%** | **122 ms** | none |
| Gemini 3.5 Flash, default | 99.0% | 96.5% | 1,813 ms | $3.65 |
| Gemini 3.5 Flash, low thinking | 99.0% | 97.0% | 1,237 ms | $2.56 |

Say "about the same accuracy on this test", not "better than Gemini": Gemini wrote the training and test data, and its
time includes the internet. "None" means no fee per request; the computer still costs money.
Script and raw answers: [presentation/evidence/](presentation/evidence/).

A full voice turn takes about 0.44 s on a warm Apple Silicon laptop (report). Older notes mention 59% function
accuracy: that was a chat-format mismatch between training and serving, not the model.

## Not built yet

- a test set written by people, and the prompt-only and few-shot comparisons
- a second organization (a university)
- confirmation before sensitive actions such as transfers
- serving several organizations, separate sessions per user, and login for administrators
- several actions in one sentence; Arabic

## Plan for ARTI 521

| Milestone | Planned |
|---|---|
| Human-written test set: at least 20 requests per function, never used for training | Feb 2027 |
| RQ1 and RQ2 results: prompt-only, few-shot and LoRA on that test set | Apr 2027 |
| Paper draft | May 2027 |
| Final report, demo and presentation | May 2027 |

Accuracy targets on the human-written test set: function correct ≥ 90%, function and values correct ≥ 85%.
Requirements are in report Chapter 3, design in Chapter 4, evaluation plan in Section 4.6.

## Team

| Member | Pair | Responsibility |
|---|---|---|
| Ali Alhashim (leader) | T2 Voice and platform | Organization, Chapters 1–2, combining the report |
| Raed Almozel | T2 Voice and platform | Voice pipeline, requirements, interface design |
| Hadi Al-Shalabi | T1 Models | Small models, adaptation and training design |
| Omar Hejazi | T1 Models | Prototype, training runs, architecture |
| Hadi Al Abuallairat | T3 Data and evaluation | Data generation, test set |
| Hassan Leskafi | T3 Data and evaluation | Evaluation design, metrics |

## Related repository

`va-sdk` is where the prototype is being turned into the reusable platform: function registration, data studio,
training jobs and a dashboard for any organization. This repo stays the bank example. The newest va-sdk work is on
Omar's computer and **is not on GitHub yet**, so ask Omar before building on the public version.
