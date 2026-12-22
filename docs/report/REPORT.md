> Markdown copy of the ARTI 511 final report (v6, submitted 6 December 2026) so people and agents can search it. Converted from Word: student IDs, signatures and the page-numbered contents list are left out.
> For how the code works today, see [../ARCHITECTURE.md](../ARCHITECTURE.md).

![](media/image1.png)

Kingdom of Saudi Arabia

Ministry of Education

Imam Abdulrahman Bin Faisal University

College of Computer Science and Information Technology

Department of Artificial Intelligence

**ARTI 511 – Graduation Project Final Report**

**Organization-Specific Voice Assistant Platform Using Adapted Small Language Models**

A project submitted in partial fulfillment of the requirements for the degree of

**Bachelor of Science in Artificial Intelligence**

By

| **\#** | **Name**                   | | **Role** |
|--------|----------------------------|------------|----------|
| 1      | Ali Waleed Wasil Alhashim  | | Leader   |
| 2      | Raed Shafiq Almozel        | | Member   |
| 3      | Hadi Osama Al-Shalabi      | | Member   |
| 4      | Omar Mohammad Hejazi       | | Member   |
| 5      | Hadi Muneer Al Abuallairat | | Member   |
| 6      | Hassan Hussam Leskafi      | | Member   |

Supervised by

**Prof. Mustafa Youldash**

Submission date: 06/12/2026

Academic year 2026–2027, Term 1

# Declaration

We, the students listed on the title page, declare that this report is our own work. It was written for the course ARTI 511 (Graduation Project) at the College of Computer Science and Information Technology, Imam Abdulrahman Bin Faisal University. It has not been submitted for any other degree or course.

All the studies, tools and data that we used from other people are cited in the text and listed in the References. In particular, our preliminary prototype (MVP) started from the open-source banking voice demo "VoiceTeller" by Distil Labs (see Section 1.4). The MVP uses open-source models and libraries, mainly SmolLM2 (language model), Qwen3-ASR (speech recognition), Kokoro (speech synthesis), Hugging Face Transformers and PEFT, Apple MLX, FastAPI and React. Their licenses allow our use. The MVP training data were generated with Gemini. We used AI assistants (Claude by Anthropic, and coding assistants) to help with parts of the writing and the code. Appendix C explains how we used them and what we checked. The team reviewed all the content and is responsible for it.

# Acknowledgement

We would like to thank our supervisor, Prof. Mustafa Youldash, for his guidance, his time and his helpful feedback during this semester. We also thank Dr. Areej Buker and Dr. Aftab Khan for their comments on our midterm report. Their comments helped us to improve the objectives, the scope and the structure of this report.

We thank the Department of Artificial Intelligence and the College of Computer Science and Information Technology for their support. This project received no external funding, and it had no industry partner or university lab support. We thank Distil Labs for publishing the VoiceTeller demo as open source, because our MVP started from it. We also thank the authors of the open-source models and libraries that we used. Each team member worked on the parts given in Section 2.3. Finally, we thank our families and friends for their support.

We used AI tools in this project. Claude (Anthropic) helped us to plan, draft and edit this report and its diagrams. Coding assistants helped with parts of the MVP code. Gemini (Google) generated the synthetic training data of the MVP. We checked all the results, and we declare this use in Appendix C, as the university AI-usage policy asks.

# Abstract

Banks, universities and hospitals want customers to use their services by voice. For this, a voice assistant must change every spoken request into a call to the correct backend function with the correct arguments. Large language models can do this well, but they are expensive and they send personal data outside the organization. Small language models are cheap and can run inside the organization, but without adaptation they often choose the wrong function or the wrong arguments. Also, most organizations do not have labeled data to adapt a model.

**The main problem of this project is how to adapt a small language model automatically to the functions of one organization, using only the function definitions, so that it handles real spoken requests correctly at a low cost.**

We propose a platform with four steps. First, the organization registers its functions with our software development kit (SDK). Second, the platform generates and validates synthetic training data from these definitions. Third, it trains a small low-rank adapter (LoRA) for the organization on a shared base model. Fourth, it evaluates the adapter on independent, human-written requests and serves it in a voice assistant.

This report covers the first semester: a review of 34 sources and the research gap, the project plan, the requirements, and the system design, including an evaluation plan that compares prompt-only, few-shot and LoRA models. A preliminary prototype for a simulated bank reached 97% exact match and about 0.44 seconds per voice turn. These results are only an upper bound, because the test data came from the same generator as the training data. The expected contribution is a controlled study of automatic adaptation with independent evaluation, and a reproducible platform. We will build and test it in ARTI 521.

**Keywords:** small language models, function calling, LoRA, synthetic data, voice assistant, Saudi Arabia.

# List of Abbreviations

| **Abbreviation** | **Meaning**                                        |
|------------------|----------------------------------------------------|
| AI               | Artificial Intelligence                            |
| API              | Application Programming Interface                  |
| ASR              | Automatic Speech Recognition                       |
| BFCL             | Berkeley Function Calling Leaderboard              |
| CI               | Confidence Interval                                |
| FR               | Functional Requirement                             |
| GPU              | Graphics Processing Unit                           |
| HTTP             | Hypertext Transfer Protocol                        |
| IVR              | Interactive Voice Response                         |
| JSON             | JavaScript Object Notation                         |
| JWT              | JSON Web Token                                     |
| LLM              | Large Language Model                               |
| LoRA             | Low-Rank Adaptation                                |
| ML               | Machine Learning                                   |
| MLX              | Apple machine learning framework for Apple Silicon |
| MVP              | Minimum Viable Product                             |
| NFR              | Non-Functional Requirement                         |
| NLP              | Natural Language Processing                        |
| PDPL             | Personal Data Protection Law                       |
| PEFT             | Parameter-Efficient Fine-Tuning                    |
| QLoRA            | Quantized Low-Rank Adaptation                      |
| RACI             | Responsible, Accountable, Consulted, Informed      |
| REST             | Representational State Transfer                    |
| RQ               | Research Question                                  |
| RTL              | Right-to-Left (text direction)                     |
| SaaS             | Software as a Service                              |
| SDAIA            | Saudi Data and Artificial Intelligence Authority   |
| SDK              | Software Development Kit                           |
| SDS              | Software Design Specification                      |
| SLM              | Small Language Model                               |
| SR               | Security Requirement                               |
| SRS              | Software Requirements Specification                |
| TLS              | Transport Layer Security                           |
| TTS              | Text-to-Speech                                     |
| UC               | Use Case                                           |
| UI               | User Interface                                     |
| UML              | Unified Modeling Language                          |
| WBS              | Work Breakdown Structure                           |
| WER              | Word Error Rate                                    |

List of abbreviations

# Chapter 1 — Introduction

This chapter introduces the project. It explains the problem, the aim, the objectives and the scope. Then it describes the business context, the professional, ethical, social and legal issues, the expected impact and what is new. After that, it reviews the related literature, compares the existing solutions and identifies the research gaps. It ends with the proposed solution and the motivation for it. The design of the solution and the evaluation method are not part of this chapter. They are described in Chapter 4.

## 1.1 Problem Statement

Today, many organizations such as banks, universities and hospitals give their services through digital channels. Many users would like to use these services by voice. For example, a user may say "What is my checking balance?", "Register me in ARTI 521" or "Book an appointment with a dermatologist". To do this, a voice assistant must change each spoken request into a call to the correct backend function with the correct arguments. A function (also called a tool) is an operation that the organization already offers through its systems, for example checking a balance. This task is called function calling or tool learning \[1\]. Table 2 shows some examples of requests and the function calls that the assistant must produce.

| **Organization** | **User request** | **Function** | **Arguments** |
|----|----|----|----|
| Bank | "What is my checking balance?" | check_balance | account_type = checking |
| Bank | "Transfer 100 dollars to my savings account" | transfer_money | amount = 100, to_account = savings (from_account is asked) |
| Bank | "Block my credit card, I lost it" | cancel_card | card_type = credit |
| University (example) | "Register me in ARTI 521" | register_course | course_code = ARTI 521 |
| University (example) | "When is my next lecture?" | get_schedule | no arguments |
| Hospital (example) | "Book an appointment with a dermatologist next Sunday" | book_appointment | specialty = dermatology, date = next Sunday |
| Hospital (example) | "Cancel my appointment" | cancel_appointment | appointment_id (asked from the user) |

Examples of spoken requests and the expected function calls

The bank examples come from our simulated bank. The university and hospital examples only explain the idea. Their function names are examples that we chose.

Today, an organization that wants this kind of voice access has two main options, and both have problems. The first option is a large language model (LLM) in the cloud. An LLM is a very large AI model that understands and produces text. LLMs choose the correct function with high accuracy. However, every request costs money, the service depends on an outside company, and the personal data of the users leave the organization. The second option is a small language model (SLM). An SLM is much smaller, so it is cheap and can run on the organization's own servers \[2\], \[3\]. However, an SLM that is not adapted often chooses the wrong function, extracts wrong arguments or breaks the output format \[4\]. Adapting an SLM usually needs labeled training examples, and most organizations do not have such data. Also, the best published results come from one fixed application. They were tested on data made by the same generator as the training data \[5\]. So we do not know yet if this approach works for a new organization and for real user requests.

**Main problem: there is no simple and tested way to adapt a small language model to the functions of a new organization. The adaptation must use only the definitions of these functions. The adapted model must choose the correct function and arguments for real spoken requests, at a low cost and without sending user data outside the organization.**

To make the problem clearer, we divide it into four smaller problems:

- **P1 – Data.** Organizations do not have labeled examples of requests and function calls. The training data must be created from the function definitions.

- **P2 – Accuracy.** Small models often choose the wrong function when two functions are similar. They also extract wrong or incomplete arguments.

- **P3 – Speech.** The requests come from speech. Recognition errors, accents and filler words can change the meaning of the request.

- **P4 – Change.** Organizations add, rename and change their functions over time. The adapted model must be updated without starting from zero.

Our project focuses mainly on P1 and P2. It also measures P3. P4 is studied in a simple form, by testing the model after some functions are changed.

This problem matters for three reasons. First, the cost of a cloud LLM grows with every request, which is a problem for services with many users. Second, in Saudi Arabia, personal data are protected by the Personal Data Protection Law (PDPL) \[6\]. So keeping the data inside the organization is a real need. Third, organizations without a machine learning team cannot build such an assistant today. Before the course, one team member built a small preliminary prototype (MVP) for a simulated bank. It shows that the idea can work technically. However, it does not answer the research problem, because it was only tested on generated data.

## 1.2 Project Aim, Objectives and Scope

This section states the aim, the objectives and the scope of the project. It also shows which objectives belong to this semester (ARTI 511) and which belong to the next semester (ARTI 521).

### 1.2.1 Aim

The aim of the project is **to design, build and evaluate a platform that adapts a small language model automatically to the functions of an organization, using only the function definitions, and to use the adapted model inside a voice assistant.**

### 1.2.2 Objectives

We defined seven objectives. Each objective is specific and measurable, and it has a clear output and a deadline. Table 3 lists the objectives, the main output of each one, how we measure success and the current status.

| **ID** | **Objective** | **Main output** | **How we measure success** | **Semester and status** |
|----|----|----|----|----|
| O1 | Review recent studies on small language models for function calling, adaptation, synthetic data, speech input and evaluation, and identify a research gap | Literature review, comparison and gaps (Sections 1.7–1.9) | At least 30 studies reviewed and compared; gap and research questions approved by the supervisor | ARTI 511 – achieved (34 sources) |
| O2 | Specify the requirements and design the platform | Requirements (Chapter 3) and design (Chapter 4), following IEEE 830 and IEEE 1016 | Every requirement has an ID and is testable; every major requirement is covered by a design element; approved by the supervisor | ARTI 511 – achieved in this report |
| O3 | Build the adaptation pipeline (function registration → data generation → LoRA training → evaluation) for at least two simulated organizations | Working pipeline and one adapter per organization | A new organization gets an adapter from its function definitions only, with no hand-labeled training data; adaptation time is reported | ARTI 521 – partly shown by the MVP for one simulated bank |
| O4 | Build an independent test set written by people | Human-written test set (version 1) | At least 20 requests per function, with missing-argument and similar-function cases; written by Team 3; never used for training or data generation | ARTI 521 – planned |
| O5 | Compare prompt-only, few-shot and LoRA adaptation, with different amounts of generated data (RQ1, RQ2) | Experiment results | Function accuracy and exact match for each method and each data size, on the same test set | ARTI 521 – planned |
| O6 | Measure the effect of speech and the full-turn latency (RQ3) | Voice experiment results | Accuracy on text compared with accuracy on speech; word error rate; latency of a full turn | ARTI 521 – planned |
| O7 | Report the results and write a research paper | Final report and paper draft | Paper draft with accuracy, latency, model size and training cost, reviewed by the supervisor | ARTI 521 – planned |

Project objectives, outputs, measures of success and status

O1 and O2 are the objectives of this semester, and this report presents them. O3 to O7 are the objectives of ARTI 521. The evaluation plan for O4 to O6 is described in Section 4.6.

### 1.2.3 Scope

The project scope has clear limits. The lists below show what is inside and what is outside the scope.

In scope:

- Registering the functions of an organization through our software development kit (SDK). An SDK is a set of code libraries that developers use to connect their system to our platform. Each function has a name, a description, parameters, types, required fields and allowed values.

- Generating training data automatically from the function definitions and checking it against the definitions.

- Adapting small open models (up to about 4 billion parameters) with LoRA. Each organization gets one adapter on one shared base model.

- One function call for each user turn, with follow-up questions when a required argument is missing.

- At least two simulated organizations: a bank and a university.

- English requests. A small Arabic / Saudi-dialect speech test is an optional extension in ARTI 521, if time and data allow.

- A voice demonstration that uses existing speech recognition and speech synthesis models.

- Evaluation with function accuracy, argument accuracy, exact match, latency and word error rate.

Out of scope:

- Training new speech recognition or speech synthesis models.

- A full commercial platform with billing, many real customers and complete access control.

- Requests that need more than one function in the same turn.

- Real data or real backends of organizations. All organizations and backends are simulated.

- Open conversation, such as answering general questions. The model only selects functions.

### 1.2.4 Limitations

The project has some limitations. The compute budget is small, so the size of the models and the number of training runs are limited. The human-written test set needs manual work, so it will not be very large. The organizations are simulated, so the results in real organizations may be different. Finally, if we do the optional Saudi-dialect test, it will be small. So its results will show a direction, not a final answer.

## 1.3 Business and Organizational Context

Many organizations receive a large number of simple and repeated requests. Examples are checking a balance, blocking a card, registering a course or booking an appointment. Today, users do these tasks through menus and forms, or they call a call centre. A call centre is expensive, it has working hours, and users often wait. A voice assistant can do these simple tasks at any time of the day. This reduces the load on call-centre staff, so they can spend more time on difficult cases. It also helps users who find menus and forms difficult, such as elderly users or users with low vision.

The platform supports the organization in four ways:

- **Service delivery.** Users can do simple tasks by voice, 24 hours a day, using the organization's own systems.

- **Efficiency and cost.** A small model runs on the organization's own hardware. So there is no cost for each request to an outside company. The organization does not need its own machine learning team.

- **Control and privacy.** User data stay inside the organization. The model never stores the data of the organization. Live data always come from the organization's systems.

- **Continuity.** When the organization adds or changes functions, the platform updates the adapter, so the assistant stays up to date.

Table 4 lists the stakeholders of the platform, their interests and their responsibilities.

| **Stakeholder** | **Description** | **Main interests** | **Responsibilities** |
|----|----|----|----|
| Organization developer | A software developer of the organization, for example the bank | Register functions easily; connect the backend; update functions later | Write clear function definitions; connect the SDK to the backend; review generated data |
| End user | A customer, student or patient who talks to the assistant | Speak naturally; get correct and fast answers; privacy of personal data | Use the assistant in a correct way; confirm sensitive actions |
| Platform administrator | A member of our team who runs the platform | Start data generation and training; check results; deploy adapters | Keep the platform working; check quality before deployment |
| Organization management and compliance officer | Managers and the data protection officer of the organization | Lower cost; better service; compliance with PDPL | Approve the use of the assistant; decide which functions are allowed; check privacy rules |
| Supervisor and research community | Our supervisor and other researchers | Clear method; reproducible and honest results | Review the work; give feedback; use the published results |

Stakeholders of the platform

## 1.4 Professional, Ethical, Social and Legal Considerations

This section lists the main professional, ethical, social and legal issues of the project, and how we respond to them.

**Professional.** We follow IEEE 830 for the requirements \[7\] and IEEE 1016 for the design \[8\]. We also follow the ACM Code of Ethics \[9\]. It asks computing professionals to avoid harm, to be honest and to respect privacy. We document our methods so that other people can repeat our experiments. We report our results honestly. For example, we say clearly that the MVP results come from generated test data, and we do not present them as final results.

**Intellectual property and licenses.** We use only models, libraries and datasets whose licenses allow our use. Our MVP started from an open-source banking voice assistant demo called VoiceTeller by Distil Labs \[10\]. We acknowledge this work clearly, and we describe what we added to it. We also cite all the studies and tools that we use.

**Use of AI tools.** AI tools were used in this project, for example to help with code and writing. We declare this use in the acknowledgement and in an appendix, as the university policy asks. The team checked all the content and is responsible for it.

**Legal.** Voice recordings and account data are personal data under the PDPL \[6\]. So we use simulated backends only. We record voices only after the person agrees (consent) and after approval from the university research ethics committee. We keep only the data that we need (data minimization). The design keeps the model and the data inside the organization, which makes it easier to follow the law.

**Ethical.** Mistakes in sensitive actions, like money transfers, can harm users. So the assistant will confirm sensitive actions, and it will ask for missing details instead of guessing. Tool descriptions can be changed on purpose to control which tool the model chooses \[11\]. So the descriptions must be reviewed. Also, if the same LLM generates and judges the training data, the judgment becomes biased toward related models \[12\]. For this reason, our evaluation will use a test set written by people.

**Social.** A voice interface can help users who find menus difficult. However, the model may work worse for some accents. We will measure accuracy for each group of requests and report it, so that no group is treated unfairly without anyone knowing.

Table 5 summarizes the main issues and our actions.

| **Issue** | **Type** | **Our action** |
|----|----|----|
| Personal data in voice recordings | Legal | Simulated backends; recordings only with consent and ethics approval; keep the minimum data |
| User data leaving the organization | Legal / Social | Small models that run inside the organization |
| Wrong action on a sensitive function | Ethical | Confirm sensitive actions; ask for missing arguments instead of guessing |
| Lower accuracy for some accents or groups | Ethical / Social | Measure accuracy for each group of requests and report it |
| Manipulated tool descriptions \[11\] | Professional / Security | Review registered descriptions before training |
| Biased evaluation by a related LLM \[12\] | Professional | Independent human-written test set and automatic schema checks |
| Reuse of open-source code (VoiceTeller) | Intellectual property | Acknowledge the source; respect its license; describe our own changes |
| Use of AI tools in the project | Professional | Declare the use in the report and in the university form |
| Licenses of models and datasets | Legal | Use only models and datasets whose licenses allow our use |

Professional, ethical, social and legal issues and our actions

A professional engineer must also act correctly when a problem happens. Table 6 shows some realistic situations and how we respond to them.

| **Scenario** | **Our professional response** |
|----|----|
| A test shows that the model sends money to the wrong account in some cases | Stop the use of this function; report the problem to the organization; add confirmation and more training data; test again before use |
| An organization wants to use real customer recordings for training | Explain the PDPL rules; ask for written consent and a data protection review; use only the minimum data, or use synthetic data instead |
| Our results are much lower than the results in a published paper | Report our real results honestly, explain the differences in the test data, and do not change the test set to get better numbers |
| A registered tool description seems written to push the model toward one function | Do not train on it; ask the organization to correct it; record the case |

Realistic scenarios and our professional response

## 1.5 Technological Impact

The project can affect individuals, organizations and society in these ways:

- **Academic impact.** The project will give a controlled study of how much generated data a small model needs for the functions of a new organization. It will also show whether adaptation is better than prompting. The model will be tested on requests written by people and on spoken requests. We plan to publish these results in a research paper.

- **Technical impact.** The project will give a reusable pipeline: from function definitions to a trained adapter and a voice assistant. Other developers can use the same pipeline for new organizations.

- **Organizational impact.** Even small organizations can offer voice access to their services. They will not need a machine learning team, and they will not send data to an outside company. This can reduce cost and the load on call centres.

- **Societal impact.** Voice access can help elderly users and users with low vision.

The technology may also have negative effects. Some call-centre jobs may change, because simple requests move to the assistant. Users may trust the assistant too much, even when it makes a mistake. Wrong actions on sensitive functions can cause harm. To reduce these risks, the assistant will do only simple and clear tasks. It will confirm sensitive actions, and it will always be able to pass the user to a human employee.

## 1.6 Innovation

The project is new or different in four ways:

- **An adapter for each organization from function definitions only.** The organization only gives the definitions of its functions. The platform generates the training data and trains a small LoRA adapter for this organization on a shared base model. Most published studies adapt a model to one fixed set of tools, not to the tools of any new organization.

- **The small model as a router, not a writer.** The model only predicts a structured function call. It never writes the reply to the user. The replies come from fixed templates, and fixed program logic asks for missing details. So a very small model is enough, and the replies are safer.

- **Independent evaluation.** We will test the model on requests written by people, not by the same model that generated the training data. We will also test spoken requests.

- **Change of functions.** We will test what happens when an organization renames or adds functions after training.

Each of these ideas exists in some form in the literature, but we did not find a study that combines them. Sections 1.8 and 1.9 discuss this.

## 1.7 Related Research and Literature

This section reviews the studies that our project is based on. It first explains the key concepts in a short way. Then it reviews the studies in six themes. We focus on studies from 2025 and 2026, plus some important older papers. We also use standards: IEEE 830 for requirements \[7\], IEEE 1016 for design \[8\] and ISO/IEC 25010 for software quality \[13\]. The section ends with a summary table of all the themes.

### 1.7.1 Key Concepts

**Language models.** A language model predicts the next word (token) in a text. Modern language models use the Transformer architecture. They are first trained on a very large amount of text. Then they are instruction-tuned, so they can follow requests. The size of a model is measured by the number of its parameters (weights). More parameters usually mean better abilities, but also more memory and slower answers.

**Large and small language models.** There is no exact border between them. In this report, a small language model has from about one hundred million to a few billion parameters. This is close to the use in \[2\] and \[3\]. These models can run on one normal GPU or even on a laptop. Table 7 compares the two types in a general way.

| **Property** | **Large language models** | **Small language models** |
|----|----|----|
| Size | Tens to hundreds of billions of parameters | About 0.1 to a few billion parameters |
| Where they run | Usually cloud servers of a provider | Organization servers, laptops or small local devices |
| Cost per request | High | Low |
| Privacy | Data are usually sent to the provider | Data can stay inside the organization |
| Function calling without training | Good | Weak, with many format errors \[4\] |
| After fine-tuning on a fixed tool set | Not needed in most cases | Can be close to large models \[5\], \[14\] |

General comparison between large and small language models

**Function calling.** In function calling, the model receives a list of functions. Each function is described by a schema. A schema is a structured description, usually in JSON. It has the function name, a description and the parameters with their types. The model reads the request and outputs the name of one function and the values of its arguments. The application, not the model, runs the function. The task has two parts. The first part is function selection: choosing the correct function. The second part is argument extraction: finding the correct values in the request.

**Fine-tuning and LoRA.** Fine-tuning means that we continue training a pretrained model on a smaller dataset for our task. Full fine-tuning changes all the weights. This is expensive and gives one full copy of the model for each organization. Low-Rank Adaptation (LoRA) \[15\] keeps the original weights frozen. It trains only two small matrices for each adapted weight matrix. The result is a small file, called an adapter. Many adapters can share one base model. QLoRA uses the same idea on a model whose weights are stored with fewer bits (quantization), to save memory. Section 4.6 gives the details of LoRA in our design.

**Synthetic data and LLM-as-a-judge.** Synthetic data are training examples that a model writes, not people. For function calling, a large model, called the teacher, receives the function schemas. It writes requests that a user might say, together with the correct function calls. The data can be wrong or too similar, so they must be checked. Some checks are automatic. Other checks use another LLM as a judge. This judge can be biased when it is related to the generator \[12\].

**Speech recognition and speech synthesis.** Automatic speech recognition (ASR) changes speech to text. Text-to-speech (TTS) changes text to speech. In a cascaded voice assistant, these models are separate from the language model, as Figure 1 shows. This design is simple, but every ASR error goes directly to the language model. The quality of ASR is usually measured with the word error rate (WER). WER counts the wrong, missing and extra words and divides them by the number of words in the correct text. However, WER treats all words the same. In our task, some words, like "checking" or "savings", are much more important than others \[16\].

![Cascaded voice pipeline and how errors move between the parts](media/image2.png)

*Figure: Cascaded voice pipeline and how errors move between the parts*

### 1.7.2 Small Language Models and Tool Calling

Qu et al. divide tool learning into four stages: task planning, tool selection, tool calling and response generation \[1\]. Our project is about the selection and calling stages. Toolformer showed that a model can learn by itself when to call a tool and what to send to it \[17\]. SmolLM2, the model family of our MVP, shows that careful data can make a small model strong. Its 1.7 billion parameter version performs better than Qwen2.5-1.5B and Llama3.2-1B \[18\].

Some recent papers say that small models are a good fit for agent work. Belcak et al. say that small models are capable enough and cheaper for the repeated and specialized tasks of agent systems \[2\]. Sharma et al. review models with about 1 to 12 billion parameters. They find that two things help small models to match larger ones at lower cost: guided decoding and checking tool calls before running them \[3\]. Kavathekar et al. compare small models with no examples (zero-shot), with a few examples (few-shot) and after fine-tuning. The results get better in this order, but the models still make output format errors \[4\]. TinyAgent fine-tunes models with 1.1 and 7 billion parameters using LoRA on about 80,000 synthetic examples, for an assistant with 16 functions. The 1.1B model goes up from 12.71% to 78.89% success. The 7B model reaches 83.09%, which is higher than GPT-4-Turbo (79.08%) \[5\].

From these studies, we learn that small models can compete with large ones, but only after adaptation. We also learn that a prompt-only model is a necessary baseline, to show how much the adaptation really adds. A weak point is that most results come from fixed, general tool sets and not from the tools of a specific organization.

### 1.7.3 Adapting Small Models to a Fixed Set of Functions

Compared with full fine-tuning of GPT-3 175B, LoRA needs 10,000 times fewer trainable parameters and 3 times less GPU memory. It also does not make answers slower \[15\]. Lee et al. test nine LoRA variants against the original method. When the learning rate is tuned, all of them reach results within 1–2% of each other \[19\]. So standard LoRA is enough, but its settings must be tuned.

Jhandi et al. fine-tune a model with 350 million parameters. They test it on ToolBench, a tool-use benchmark, where it solves 77.55% of the tasks. ChatGPT solved only 26.00% when it was asked to reason step by step \[14\]. However, their baselines are older systems. Khiabani et al. make Phi-3 mini smaller and fine-tune it for functions inside a car. The model runs on the car hardware at 11 tokens per second \[20\]. Shemla et al. fine-tune 4 billion parameter models with QLoRA on about 1,700 tool-use examples. Their best model gets a score of 0.65 on their tool-call measure (AT-F1). A baseline that receives the full tool descriptions gets 0.47 \[21\]. Dang et al. show that structured reasoning templates reduce tool-use errors by 3% to 12% \[22\].

These studies show that a simple method and a moderate amount of data can be enough. However, none of them changes the number of training examples per function in a systematic way. None of them compares adaptation with prompting under the same budget for a new set of tools. None of them tests what happens when the tools change.

### 1.7.4 Arabic and Multilingual Function Calling

Kubrak et al. present the first benchmark for tool calling in Arabic. The accuracy goes down by 5–10% on average when users use Arabic \[23\]. Zhang et al. build a multilingual dataset with 3,571 real APIs and 17,540 tasks from 40 countries. Fine-tuning on it helps most for queries that are not in English \[24\]. Ersoy et al. translate open tool-calling datasets into Arabic and study data strategies and instruction tuning \[25\]. Nacar et al. fine-tune a 270 million parameter model for Arabic function calling in several dialects. After they fix the dataset and its schemas, parse failures go down from 87% to less than 1% \[26\].

This theme changed our view. Arabic function calling with small models is already studied, so Arabic alone cannot be our contribution. These studies use text only and general tools. For this reason, Arabic speech is only an optional extension in our project.

### 1.7.5 Speech Input and Serving Many Adapters

Pahwa et al. publish Audio2Tool, with about 30,000 spoken tool-calling queries. Models do well on simple commands but much worse on complex requests and difficult audio \[27\]. Laskar et al. change text benchmarks into audio versions. They find a gap of 1.8 to 4.8 points between text and voice for large models \[28\]. Chiba et al. show that WER does not predict task success well. They measure how much task information survives the voice interface \[16\]. For Saudi speech, the best ASR system on the SADA corpus still has a 40.9% WER \[29\]. For serving, EdgeLoRA serves the adapters of many organizations on small local devices. It answers up to four times more requests per second than llama.cpp, a common tool for running models locally \[30\].

So speech makes tool calling harder, even for large models. Nobody has measured yet how these errors affect a small model that is adapted to one organization.

### 1.7.6 Synthetic Training Data

APIGen \[31\] and ToolACE \[32\] generate examples from API definitions and filter them with automatic checks. TinyAgent generated its 80,000 examples with GPT-4-Turbo for about \$500 \[5\]. Greenstein et al. make both the requests and the argument values more diverse. Their model gets 7.4% more on BFCL, a function-calling benchmark \[33\]. Xu et al. use several cooperating agents and checks in many stages \[34\]. Khedar et al. keep the tool responses consistent with a shared state \[35\]. However, Li et al. show that a judge model prefers the outputs of related models. They call this preference leakage \[12\].

So synthetic data work, but their quality decides the quality of the model. These studies train general models on many public tools. They do not ask how much generated data a small model needs for the tools of one organization. They also do not test on independent requests written by people.

### 1.7.7 Evaluating Function Calling

BFCL checks function calls by comparing their structure. It finds that single-turn calls are mostly solved for large models \[36\]. ACEBench adds special cases with unclear or incomplete instructions \[37\]. Benchmarks from real user behavior are much harder. In WildToolBench, no model gets more than 15% accuracy \[38\]. ReliabilityBench also tests rephrased requests and changed tool schemas. Only rephrasing the requests reduces success from 96.9% to 88.1% \[39\]. ToolTweak shows that changing tool descriptions can raise the selection rate of a chosen tool from about 20% to 81% \[11\].

These studies show that scores on clean benchmark data are too optimistic. A fair evaluation needs requests written by people and separate scores for function selection and arguments. It also needs tests with rephrased requests and changed schemas, and an evaluator that is independent from the data generator.

### 1.7.8 Summary of the Literature

Table 8 summarizes the six themes, their main findings and their limitations for our problem.

| **Theme** | **Studies** | **Main findings** | **Limitations for our problem** |
|----|----|----|----|
| SLMs and tool calling | \[1\]–\[5\], \[17\], \[18\] | Adapted SLMs can match much larger models; prompt-only SLMs make format errors | Fixed, general tool sets; test data from the same generator |
| Adaptation methods | \[15\], \[20\], \[14\], \[19\], \[21\], \[22\] | Standard LoRA is enough when tuned; about 1,700 examples can teach a tool set | No systematic study of data size per function; no tool changes |
| Arabic and multilingual | \[23\], \[24\]–\[26\] | Arabic lowers accuracy by 5–10%; data quality fixes most format errors | Text only; general tools |
| Speech and adapter serving | \[28\], \[29\], \[30\], \[27\], \[16\] | Speech lowers accuracy; Saudi ASR WER is 40.9%; many adapters can be served | Large models; mostly English; no organization adapters |
| Synthetic data | \[5\], \[12\], \[31\]–\[35\] | Diverse, validated data improve models; related judges are biased | General models on public tools; no independent human test |
| Evaluation | \[11\], \[36\]–\[39\] | Real-user and rephrased tests are much harder than synthetic ones | Not about small adapted models or voice |

Summary of the reviewed literature by theme

## 1.8 Comparison of Existing Solutions

We compare the existing solutions in two ways. First, we compare the closest research studies with our project. Second, we compare the general approaches and systems that an organization can use today.

### 1.8.1 Comparison of the Closest Studies

Table 9 compares the studies that are closest to our project. The last column shows the main limitation of each study for our problem.

| **Study** | **Model and adaptation** | **Data and language** | **Voice / organization tools** | **Main limitation for our problem** |
|----|----|----|----|----|
| TinyAgent \[5\] | 1.1B and 7B; LoRA | ~80K synthetic (GPT-4-Turbo); English | Yes / one fixed app (16 functions) | Test data from the same generator; one application only |
| Jhandi et al. \[14\] | 350M; full fine-tuning | ToolBench; English | No / general APIs | Compared only with older baselines; no organization tools |
| Khiabani et al. \[20\] | Phi-3 mini pruned; fine-tuning | In-vehicle functions | No / one domain | Focus on compression, not on data creation; qualitative results |
| Shemla et al. \[21\] | 4B; 8-bit QLoRA | ~1,700 examples | No / one benchmark domain | Text only; one domain; no comparison of data sizes for new tools |
| Nacar et al. \[26\] | 270M; full fine-tuning | Audited Arabic data; dialects | No / general tools | Text only; not organization-specific |
| Greenstein et al. \[33\] | Not stated; fine-tuning | Diversity-optimized synthetic | No / general tools | General tools; no independent human test |
| Laskar et al. \[28\] | Large speech models; no adaptation | Audio from text benchmarks via TTS | Yes / general tools | Synthetic speech; large models only |
| This project | Small open models; LoRA per organization | Generated from function definitions; English (Saudi-dialect speech optional) | Yes / simulated organizations | Simulated organizations; small test set |

Comparison of the closest related studies with this project

Each study covers one or two properties of our project, but none of them covers all of them. TinyAgent \[5\] is the closest, because it uses LoRA, synthetic data and voice. However, it targets one fixed application and tests on data from the same generator. Shemla et al. \[21\] study how many examples are needed, but in text and for one domain. Nacar et al. \[26\] work with Arabic dialects, but with text and general tools. Laskar et al. \[28\] measure the effect of voice, but only for large models.

### 1.8.2 Comparison of Solution Approaches

An organization that wants voice access to its services can choose between several approaches. Table 10 compares them with six criteria. Intent-based platforms are common in industry, for example Google Dialogflow \[40\], Amazon Lex \[41\] and Rasa \[42\]. In these platforms, the developer defines intents and writes example sentences by hand for each intent.

| **Criterion** | **Cloud LLM with prompting** | **Rule-based voice menu (IVR)** | **Intent-based platform (Dialogflow, Lex, Rasa)** | **SLM with prompting only** | **Proposed: SLM with organization adapter** |
|----|----|----|----|----|----|
| Functionality | Understands free requests well | Fixed phrases or key presses only | Good for the intents that were defined | Weak; many wrong calls and format errors \[4\] | Good on the organization's functions (to be measured) |
| Usability | High | Low; users must follow menus | Medium to high | Low, because of errors | High if accuracy is high |
| Security and privacy | Data leave the organization | Data stay inside | Cloud services send data out; Rasa can run inside | Data stay inside | Data stay inside |
| Cost | High cost per request | Low | Cost per request (cloud) or own servers | Low | Low; small training cost per organization |
| Scalability to new organizations | Easy; only change the prompt | Menus must be built again | Examples must be written by hand for each intent | Easy, but low accuracy | Easy if data are generated automatically |
| Technology | Very large model, cloud API | Rules and recorded prompts | Intent classifier and slot filling | Small model, no training | Small model + LoRA adapter + generated data |

Comparison of approaches for voice access to organizational functions

The cloud LLM gives good accuracy, but it is expensive and the data leave the organization. The rule-based menu is private and cheap, but users must say fixed phrases. Intent-based platforms work well, but someone must write example sentences for every intent by hand. Their cloud versions also send the data out. A small model with prompting only is cheap and private, but it makes many errors. The proposed approach tries to keep the privacy and low cost of a small model, and to get an accuracy close to a large model, without writing data by hand. Its accuracy is not proved yet. This is why the evaluation is a central part of our project.

## 1.9 Identified Gaps

Table 11 shows the gaps that we found in the literature and in the existing solutions, the evidence for each gap and how our project addresses it.

| **Gap** | **Evidence** | **How our project addresses it** |
|----|----|----|
| Adaptation to the functions of a new organization from their definitions only | Studies use fixed or general tool sets \[5\], \[14\], \[21\] | Generate data from the registered definitions and train one adapter for each organization |
| How much generated data is needed for each function | No study changes it in a systematic way | Train with different numbers of examples and compare (RQ2) |
| Independent evaluation | Test data are often made by the same generator; judges can be biased \[5\], \[12\], \[38\] | A human-written test set that is never used for generation or training |
| Spoken input with a small adapted model | Speech studies use large models and mostly English \[28\], \[27\] | Measure accuracy on text and then on speech (RQ3); Saudi-dialect speech as an optional extension \[29\] |
| Functions that change after training | Studied for general agents, not for organization adapters \[39\] | Test the adapter after renaming or adding functions |
| Manual work in industry platforms | Intent-based platforms need hand-written examples for each intent | Generate the examples automatically from the function definitions |

Research gaps and how our project addresses them

**What makes this project different:** We found no study that adapts a small model to a new organization from its function definitions only. We found no study that measures how much generated data this needs. We also found no study that tests such a model on independent requests written and spoken by people. Our project will combine these points in one controlled study and one working platform.

Based on these gaps, we defined three research questions:

- **RQ1:** Does LoRA adaptation on data generated from function definitions make a small model better at choosing the function and its arguments than prompting only, on human-written requests for a new organization?

- **RQ2:** How does this accuracy change when the number of generated examples per function increases?

- **RQ3:** How much do speech recognition errors reduce the accuracy of the adapted model? (Optional: also for Saudi-dialect speech.)

## 1.10 Proposed Solution and Motivation

The gaps above motivate our proposed solution. Figure 2 shows its main idea. First, the organization registers its functions with our SDK. Second, the platform generates synthetic training examples from the definitions and checks them. Third, it trains a small LoRA adapter for this organization on a shared base model. Fourth, the adapter is evaluated on requests written by people. Finally, the adapted model works inside a voice assistant in the organization's website or application. When the functions change, the same steps update the adapter.

![Main idea of the proposed platform](media/image3.png)

*Figure: Main idea of the proposed platform*

We chose this approach for four reasons. First, it answers P1, because the training data come from the function definitions, so the organization does not need labeled data. Second, it answers P2, because adapted small models can be close to large models on a fixed set of functions \[5\], \[14\]. Third, it keeps the cost low and the data inside the organization. The small model runs locally, and each organization needs only a small adapter \[15\], \[30\]. Fourth, the model only selects functions, so a very small model is enough.

Chapter 3 gives the requirements of the platform. Chapter 4 describes the design of the platform, the model and the evaluation.

# Chapter 2 — Project Planning and Management

## 2.1 Introduction

This chapter explains how we plan, organize and control our project. A graduation project is like a small real project. It has a fixed time, a team, a limited budget and some risks. So we need a clear plan to finish the work on time and with good quality.

The plan in this chapter follows the main ideas of the ISO/IEC/IEEE 16326 standard for project management plans \[43\], which replaced IEEE Std 1058. We wrote the first version of this plan in the midterm report. Since then, some things changed. The most important change is the deadline of the final report. Our first plan assumed 24 December 2026, but the department deadline is 6 December 2026. This chapter shows the updated plan and compares what we planned with what really happened.

The chapter has seven sections. Section 2.2 explains our development methodology. Section 2.3 describes the team, the roles and how we communicate. Section 2.4 presents the work breakdown, the milestones and the schedule. Section 2.5 estimates the human, hardware, software, data and money resources. Section 2.6 describes the risks and how we manage them. Finally, Section 2.7 lists the constraints that affect the development and the deployment of the platform.

## 2.2 Project Methodology

A methodology is the way a team organizes the steps of building a system. We use an **iterative, research-driven process** with **two-week cycles**. "Iterative" means that we repeat a short cycle many times. Each cycle improves the results of the previous one. "Research-driven" means that the literature and the research questions guide the requirements and the design.

Figure 3 shows the cycle. We start from the literature review. The review gives us the research questions (RQ1 to RQ3). The research questions guide the requirements and the design. Then a small experiment tests the design, and we analyse the results to improve the next cycle. In ARTI 511, we completed only the first part of the cycle: literature, research questions, requirements and design. The pilot experiment moved to ARTI 521 (Section 2.4.3), so the first full cycle will close at the start of ARTI 521. Inside ARTI 511, the cycles worked at the document level. Each supervisor meeting gave feedback that we used in the next cycle, and the midterm feedback led to the changes in Appendix A. In ARTI 521, we repeat the cycle with the full build and the main experiments.

![Iterative research-driven process model used in the project](media/image4.png)

*Figure: Iterative research-driven process model used in the project*

Each two-week cycle has the same routine. On Sunday, the team plans the tasks of the week. On Thursday, the team reviews what was done. At the end of the cycle, the team leader sends a status report, and we meet the supervisor to get feedback. The feedback is the input for the next cycle.

We chose this methodology for three reasons:

- **Research uncertainty.** We do not know the final answers of our research questions yet. For example, we do not know how many training examples each function needs. An iterative process lets us change the plan when we learn something new.

- **Regular feedback.** We meet the supervisor every two weeks. The two-week cycle matches these meetings, so every cycle ends with real feedback.

- **Small team with limited time.** Each member works about 8 hours per week on the project. A light process with short meetings fits this time better than a heavy process.

We also looked at two other options. The **waterfall** model does each phase only one time and in a fixed order. It is simple, but it is not good when the requirements may change after the first experiments. Full **Scrum** has many roles and meetings, such as daily stand-up meetings and sprint reviews. It is good for full-time teams, but it is too heavy for six students who also have other courses. So we took the useful parts of Scrum, such as short cycles, task review and a task list, and kept the process light.

## 2.3 Project Team Structure

Our team has six members. We work in three pairs, and each pair owns one research theme and the related parts of the documents. The team leader organizes the work and combines the report. Table 12 shows the members, their teams and their main responsibilities. Two members are called Hadi, so in the tables we write "Hadi S." for Hadi Al-Shalabi and "Hadi M." for Hadi Muneer Al Abuallairat.

| **Member** | **Team and role** | **Main responsibilities** |
|----|----|----|
| Ali Alhashim | T2 – Team leader | Organizing the team, status reports, Chapter 1 and Chapter 2, combining the report, contact with the supervisor |
| Raed Almozel | T2 – Voice and platform | Speech input and voice pipeline, requirements (Chapter 3), user interface design |
| Hadi S. (Hadi Al-Shalabi) | T1 – Models | Small language models, adaptation methods, model and training design |
| Omar Hejazi | T1 – Models | Preliminary prototype (MVP), training runs and baselines, system architecture, compute budget |
| Hadi M. (Hadi Muneer Al Abuallairat) | T3 – Data | Synthetic data generation design, test-set construction, data design |
| Hassan Leskafi | T3 – Evaluation | Evaluation design, metrics, experimental methodology, tracking plan |

Team members, roles and main responsibilities

Figure 4 shows the organization chart. The supervisor gives guidance and approves the main decisions. The team leader connects the supervisor with the three teams.

![Organization chart of the team](media/image5.png)

*Figure: Organization chart of the team*

To make the responsibilities clear, we use a RACI matrix. RACI is a simple table that shows who does each task. **R** means Responsible (does the work), **A** means Accountable (the final owner), **C** means Consulted (gives input) and **I** means Informed (receives the result). Table 13 shows the RACI matrix for the main deliverables of the project.

| **Deliverable** | **Ali** | **Raed** | **Hadi S.** | **Omar** | **Hadi M.** | **Hassan** |
|----|----|----|----|----|----|----|
| Problem statement and objectives | A/R | C | C | C | C | C |
| Literature review | A/R | R | R | R | R | R |
| Project plan (Chapter 2) | A/R | C | R | R | R | R |
| Requirements (Chapter 3) | A | R | R | C | R | C |
| System design (Chapter 4) | A | R | R | R | R | C |
| Experimental design (Section 4.6) | I | C | R | R | R | A/R |
| Model and adaptation design (Sections 4.6.1–4.6.2) | I | I | A/R | R | C | C |
| Data and data-generation design (Sections 4.4 and 4.6.3) | I | I | C | C | A/R | C |
| Midterm and final report | A/R | R | R | R | R | R |
| Test set and evaluation (ARTI 521) | I | C | I | C | R | A/R |
| Training runs and baselines (ARTI 521) | I | I | R | A/R | C | C |
| Voice demonstration (ARTI 521) | C | A/R | I | R | I | I |

RACI matrix for the main deliverables

### 2.3.1 Communication Plan

Good communication is very important in a team of six members. We have fixed meetings. Every meeting has minutes with the decisions and the action items. The person who writes the minutes changes every meeting. Table 14 shows our communication plan.

| **Activity** | **Frequency** | **Participants** | **Channel** | **Output** |
|----|----|----|----|----|
| Task meeting | Every Sunday, 30 minutes | All members | Microsoft Teams or campus | Tasks of the week, minutes |
| Review meeting | Every Thursday, 30 minutes | All members | Microsoft Teams or campus | Progress check, minutes |
| Supervisor meeting | Every two weeks | Team and supervisor | Campus or Teams | Feedback and decisions |
| Status report | Every two weeks | Ali to the supervisor | Email | Status report document |
| Daily questions | When needed | All members | Team group chat | Quick answers |
| Contribution log | Every week | Each member | Shared Excel file | Record of individual work |
| Document review | Before each deliverable | Reviewer from another team | OneDrive (Track Changes) | Reviewed sections |

Communication plan

### 2.3.2 Decision Making and Individual Contribution

We make decisions in the following way:

- **Daily technical decisions** are made by the pair that owns the task. For example, Team 3 decides the format of the test requests.

- **Decisions that affect other teams** are discussed in the Thursday meeting. If the team cannot agree, the team leader decides.

- **Decisions about scope, research questions and deadlines** are taken to the supervisor. We write the decision in the minutes and in the next status report.

- **Change control.** When someone wants to change the scope, a requirement or a deadline, they raise it in the Thursday meeting. The team checks the effect on the schedule and on the other chapters before the change is accepted.

Because the assessment is individual, every member writes their work every week in the contribution log. Each section of this report has one owner and one reviewer from another team. Before we submit any deliverable, we check a short "definition of done" list:

- The deliverable follows the template.

- Every number is checked against its source.

- Every figure and table is referred to in the text.

- The team leader approves the final version.

## 2.4 Project Schedule

The schedule divides the project into smaller parts. It shows the outputs of each phase, the milestones and the timeline.

### 2.4.1 Work Breakdown Structure

A work breakdown structure (WBS) divides a big project into smaller work packages, and each package into activities. Table 15 shows the WBS of the whole project. Work packages 1 to 4 belong to ARTI 511, and work packages 5 and 6 belong mainly to ARTI 521. Work package 7 runs in both semesters.

| **ID** | **Work package** | **Main activities** | **Semester** |
|----|----|----|----|
| WP1 | Literature review | 1.1 Search and select papers; 1.2 Read and fill the extraction sheet; 1.3 Comparison of studies; 1.4 Research gap and research questions | ARTI 511 |
| WP2 | Project management | 2.1 Problem statement; 2.2 Project plan; 2.3 Status reports; 2.4 Meetings, minutes and contribution log | Both |
| WP3 | Requirements | 3.1 Users and use cases; 3.2 Functional requirements; 3.3 Non-functional and security requirements | ARTI 511 |
| WP4 | Design | 4.1 Architecture; 4.2 Detailed design (UML); 4.3 Data design; 4.4 Interface design; 4.5 Model and experimental design | ARTI 511 |
| WP5 | Platform build | 5.1 Function registration; 5.2 Data generation and validation; 5.3 LoRA training; 5.4 Evaluation; 5.5 Voice integration; 5.6 Second organization | ARTI 521 |
| WP6 | Experiments | 6.1 Human-written test set; 6.2 Prompt-only and few-shot baselines; 6.3 LoRA with different data sizes; 6.4 Cross-organization and schema change; 6.5 Voice test (optional Saudi-dialect test) | ARTI 521 |
| WP7 | Reporting and publication | 7.1 Midterm report; 7.2 Final reports; 7.3 Presentations; 7.4 Research paper | Both |

Work breakdown structure of the project

### 2.4.2 Phase Outputs

Each phase of the project produces clear outputs. Some outputs are documents, some are software components, and some are testing artifacts. Table 16 lists the expected outputs of each major phase.

| **Phase** | **Documents** | **Software components** | **Testing artifacts** |
|----|----|----|----|
| 1\. Literature and problem (511) | Problem statement, literature review, research questions | – | List of metrics from the literature |
| 2\. Planning (511) | Project plan (Chapter 2) | – | Definition of done, project metrics |
| 3\. Requirements and design (511) | Requirements (Chapter 3), design (Chapter 4), evaluation plan | – | Evaluation metrics (Section 4.6) |
| 4\. Build (521) | Implementation chapter | Data generator, training and evaluation pipeline, voice assistant for two organizations | Unit and integration tests |
| 5\. Experiments (521) | Testing and results chapter | Trained adapters for each organization | Human-written test set, evaluation reports |
| 6\. Closing (521) | Final report, user manual, research paper | Final working system and demo | User acceptance results |

Expected outputs of each project phase

### 2.4.3 Milestones

A milestone is an important point in the project that shows that a big part of the work is finished. Each milestone has a clear completion criterion, so we can check if it is really done. Table 17 compares the planned date of each milestone with its real status. Milestones M0 to M9 are from the midterm plan, and M10 to M13 are new milestones for ARTI 521.

| **ID** | **Milestone** | **Completion criterion** | **Planned** | **Status** |
|----|----|----|----|----|
| M0 | Kickoff and handover | All members can run the prototype; first supervisor meeting held | 15 Oct 2026 | Done |
| M1 | Problem statement | Final problem statement sent to the supervisor | 22 Oct 2026 | Done |
| M2 | Research-gap meeting | Comparison table ready; research directions shortlisted | 29 Oct 2026 | Done |
| M3 | Midterm report | Chapters 1–3 submitted with checked IEEE references | 5 Nov 2026 | Done |
| M4 | Research questions and plan update | RQ1–RQ3 written; plan updated | 12 Nov 2026 | Done |
| M5 | Requirements, test set v0, baseline | Requirements written; first test set; prompt-only baseline | 26 Nov 2026 | Partly done: requirements are Chapter 3; test set v0 and baseline moved to ARTI 521 |
| M6 | Design document | Architecture, UML diagrams, data and UI design complete | 10 Dec 2026 | Done earlier, as Chapter 4 |
| M7 | Preliminary results | Prompt-only vs LoRA scored on the test set | 17 Dec 2026 | Moved to ARTI 521 |
| M8 | Final report | Integrated report, checked against the rubric | 24 Dec 2026 | Done on 6 Dec 2026 (new deadline) |
| M9 | Presentation | Presentation given after at least two rehearsals | 31 Dec 2026 | Planned in the window 06/12/2026 – 05/01/2027 |
| M10 | Independent test set | Human-written requests for every function, never used in training | Feb 2027 | Planned (ARTI 521) |
| M11 | Main results for RQ1 and RQ2 | Prompt-only, few-shot and LoRA scored with the same test set | Apr 2027 | Planned (ARTI 521) |
| M12 | Paper draft | Draft with results, latency, model size and training cost | May 2027 | Planned (ARTI 521) |
| M13 | Final submission | Final report, demo and presentation | May 2027 | Planned (ARTI 521) |

Milestones, completion criteria and status

The table shows one big change. The final report deadline moved from 24 December to 6 December 2026, so we had about two and a half weeks less. To meet the new date, we did two things. First, we wrote the requirements and the design directly as Chapters 3 and 4 of this report, and not as separate SRS and SDS documents. Second, we moved the test set v0, the prompt-only baseline and the pilot experiment to the start of ARTI 521. These tasks are important for the research questions, so we did not remove them. We only moved them.

We track the progress of the project with three simple metrics. (1) Milestone completion: 7 of the 9 milestones of ARTI 511 (M0–M8) were completed on time or earlier; M5 was partly done and M7 moved to ARTI 521. (2) Effort against plan: the hours in the contribution log compared with the planned hours (Table 18). (3) Definition of done: the share of deliverables that passed the checklist in Section 2.3.2 before submission.

### 2.4.4 Timeline

Figure 5 shows the timeline as a Gantt chart. A Gantt chart shows each activity as a bar on a time axis. So we can see the order of the activities, their overlap and the milestones. The upper part shows the real progress in ARTI 511, with the final report deadline and the presentation window. The hatched bar shows the tasks that we moved to ARTI 521. The lower part shows the high-level plan for ARTI 521. The dates of ARTI 521 will be confirmed when the course calendar is published. The arrows show the main dependencies: the experiments need the independent test set, and the paper needs the main results.

![Gantt chart of the project (ARTI 511 actual progress and ARTI 521 plan)](media/image6.png)

*Figure: Gantt chart of the project (ARTI 511 actual progress and ARTI 521 plan)*

## 2.5 Resource Estimation

We estimate the resources that we need to finish the project: people, hardware, software, data and money. All the numbers are estimates for planning. We will check them against the real use in ARTI 521.

### 2.5.1 Human Resources

Our team has six members. Each member works about 8 hours per week. In ARTI 511, the project work ran for about 8 weeks, from 11 October to 6 December 2026. So the effort for ARTI 511 is:

*Effort for ARTI 511 = 6 members × 8 hours/week × 8 weeks = 384 person-hours*

For ARTI 521, we assume about 14 weeks of project work, so the effort is about 6 × 8 × 14 = 672 person-hours. The total for the two semesters is about 384 + 672 = 1,056 person-hours. Table 18 shows how we divided the 384 person-hours of ARTI 511 between the work packages. The midterm plan assumed 12 weeks (576 person-hours), so the table compares the shares, not the hours. Compared with the midterm plan, we gave more time to the requirements and the design. We gave less time to the experiments, because they moved to ARTI 521.

| **Work package** | **Midterm plan (share)** | **Final plan (share)** | **Person-hours (about)** |
|----|----|----|----|
| WP1 Literature review | 20% | 20% | 77 |
| WP2 Project management | 10% | 10% | 38 |
| WP3 Requirements | 15% | 20% | 77 |
| WP4 Design (including the evaluation plan) | 15% | 25% | 96 |
| WP6 Experiments (midterm) / experiment preparation (final) | 20% | 5% | 19 |
| WP7 Reporting (midterm, final report, presentation) | 20% | 20% | 77 |
| **Total** | **100%** | **100%** | **384** |

Effort estimate for ARTI 511 by work package

### 2.5.2 Hardware and Software Resources

The platform uses small models, so most of the work can run on normal computers. Only the training runs need a GPU. Table 19 lists the hardware and software that we need. All the software is open source or free for students, except the teacher model API, which is paid per use (Section 2.5.4).

| **Category** | **Resource** | **Use in the project** |
|----|----|----|
| Hardware | Laptops of the members (including Apple Silicon laptops) | Writing, running the system, local inference and small training runs with MLX |
| Hardware | Cloud GPU (for example NVIDIA L4 or L40S) or a university GPU | LoRA training runs and large evaluation runs |
| Programming | Python, TypeScript | Platform, data pipeline, web interface |
| AI and training | Hugging Face Transformers, PEFT (LoRA), MLX | Base models, adapters, local inference |
| Speech | Open-source ASR and TTS models | Speech to text and text to speech |
| Web and backend | FastAPI, React | Platform services, admin dashboard, voice widget |
| Data generation | A large model through an API (the teacher) | Generating synthetic training examples |
| Collaboration | GitHub (private), OneDrive, Microsoft Teams, Zotero | Code, documents, meetings, references |
| Documentation | Microsoft Word, diagram tools | Reports and diagrams |

Hardware and software resources

### 2.5.3 Data Resources

The platform does not use any real data from organizations. All the organizations and their backends are simulated. Table 20 shows the data that we need and the estimated size of each type.

| **Data** | **Source** | **Estimated size** |
|----|----|----|
| Function definitions | Written by the team for each simulated organization | About 16 functions for the bank; about 10 for the second organization (a university) |
| Synthetic training data | Generated by the teacher model from the function definitions | About 2,000–3,000 generated conversations per organization |
| Independent test set | Written by people in Team 3, never used in training | At least 20 requests per function, so at least 320 requests for the bank |
| Voice recordings | Team members and volunteers, only with consent and ethics approval | About 100 spoken requests in English; Saudi-dialect requests only in the optional extension |
| Model files | Open base models and our trained adapters | For the 135M baseline: base model about 270 MB, LoRA adapter about 10 MB; larger models need larger adapters (up to 100 MB) |

Data resources and estimated sizes

### 2.5.4 Financial Budget

The main cost of the project is computing. The software is free, and we use our own laptops. The budget pays for GPU time for training and evaluation, and for the API that generates the training data. Table 21 shows the estimated budget for ARTI 521, with the simple calculation for each item. The prices are our estimates, based on approximate public prices at the time of writing. We converted US dollars to Saudi riyals with 1 USD = 3.75 SAR.

| **Item** | **Calculation (estimate)** | **USD** | **SAR** |
|----|----|----|----|
| GPU time for training | About 40 short training runs × 0.5 hours × about USD 2 per hour | 40 | 150 |
| GPU time for evaluation | About 10 hours × about USD 2 per hour | 20 | 75 |
| Teacher API for data generation and checks | 3,000 conversations × about 1,500 tokens = 4.5 M tokens; × 2 for generation and checks = 9 M tokens × about USD 4.5 per 1 M tokens ≈ USD 40 per organization; × 2 organizations | 80 | 300 |
| Storage, software and laptops | Free tools, university storage, own laptops | 0 | 0 |
| Subtotal |  | 140 | 525 |
| Reserve for repeated runs (25%) | 25% × 140 | 35 | 131 |
| **Total** |  | **175** | **656** |

Estimated budget for ARTI 521 (all numbers are estimates)

The GPU price changes with the type of GPU. We estimate that a smaller GPU like the NVIDIA L4 costs about USD 0.8 per hour, and a bigger one like the L40S about USD 2 per hour. We used the higher price in the table, so the real cost should be the same or lower. If the department gives us a university GPU, the GPU cost becomes zero. The total budget is small because the models are small. One training run of a 135-million-parameter model takes from a few minutes to less than one hour.

## 2.6 Risk Management

A risk is something that may happen in the future and harm the project. For each risk, we estimate two things: the **likelihood** (how probable it is) and the **impact** (how much harm it causes). Then we plan a **mitigation** (an action that makes the risk smaller before it happens) and a **contingency** (what we do if the risk happens).

Table 22 lists the main risks of the project with their likelihood, impact and status. Risks R1 to R12 come from the midterm plan, and R13 and R14 are new risks that we found during this semester.

| **ID** | **Risk** | **Likelihood** | **Impact** | **Status** | **Owner** |
|----|----|----|----|----|----|
| R1 | Only one member knows the MVP code well | Medium | High | Open, reduced | Omar |
| R2 | New papers make our research gap smaller | Medium | High | Open | Ali |
| R3 | Compute limits or cost | Medium | Medium | Open | Omar |
| R4 | Deadlines earlier than assumed | Occurred | High | Closed: it became an issue and was handled (Section 2.4.3) | Ali |
| R5 | Bias in synthetic data and in judging | High | Medium | Open | Hadi M. |
| R6 | We need consent for voice recordings (also for the optional dialect test) | Medium | Medium | Open | Raed |
| R7 | A member is not available for some time | Medium | Medium | Open | Ali |
| R8 | The scope becomes bigger than the time | Medium | Medium | Controlled | Ali |
| R9 | The small model does not reach acceptable accuracy | Medium | High | Open | Hadi S. |
| R10 | Loss of code, data or documents | Low | High | Controlled | Ali |
| R11 | Late feedback from the supervisor | Medium | Low | Open | Ali |
| R12 | License problems with a model or dataset | Low | Medium | Controlled | Hadi S. |
| R13 | The first MVP results are only on generated test data, so they look better than the real accuracy | High | High | Open | Hassan |
| R14 | Not enough disk space or computing power on the development laptops | Medium | Low | Open | Omar |

Risk register: likelihood, impact and status

Table 23 gives the trigger, the mitigation and the contingency action for each risk. A trigger is an early warning sign that tells us that the risk is starting to happen.

| **ID** | **Trigger (warning sign)** | **Mitigation (before it happens)** | **Contingency (if it happens)** |
|----|----|----|----|
| R1 | The shared code in GitHub is not kept up to date | Code walkthrough for all members (done); code kept in the team GitHub repository; Hadi S. is the second maintainer; short design notes | Pair work on the code until a second member can run all parts |
| R2 | A new paper studies the same gap (new organization, data amount, independent test) | Follow new papers every month; keep the gap specific (new organization, data amount, independent test) | Adjust the research questions with the supervisor |
| R3 | Spending passes 50% of the budget before M11 | Use small models; plan a limited number of runs; measure the cost of the first run | Use a university GPU or reduce the number of data sizes |
| R4 | A deadline is announced earlier than in our plan | Confirm all dates early; keep a buffer week | Happened: we wrote the SRS and SDS as Chapters 3–4 and moved the pilot to ARTI 521 |
| R5 | Generated examples are very similar to each other, or a judge prefers its own model family | Independent human-written test set; automatic schema checks; generator and judge from different families | Report the bias as a limitation; compare with a second teacher |
| R6 | No ethics approval or consent two weeks before the voice test | Ask the supervisor early; apply for approval from the university research ethics committee (IRB) before collecting any recordings; prepare a consent form | Use synthetic speech for a first test; skip the optional dialect test |
| R7 | A member misses two meetings in a row, or a task is one week late | Paired work; every section has a reviewer who can take over | Move the tasks to the pair partner |
| R8 | A new feature is proposed that is not in Section 1.2 | Clear scope in Section 1.2; no new features before the experiments are defined | Move extra features to future work |
| R9 | Accuracy below the NFR-03 target in the first LoRA run | Compare a few small models, including a multilingual one | Report negative results honestly; use a slightly bigger model |
| R10 | A file is lost, or a backup check fails | GitHub and OneDrive version history; weekly backup of data and adapters | Restore from the last backup |
| R11 | No reply from the supervisor after one week | Send drafts early | Continue with the next task while we wait |
| R12 | A model or dataset license does not allow our use | Check licenses before use; keep a license list | Replace the model or dataset with one that has an open license |
| R13 | The gap between synthetic and human-written results is larger than 10 points | Always report these numbers with a warning; build the independent test set first in ARTI 521 | Report the difference between synthetic and human-written results as a finding |
| R14 | A run fails because of disk space or memory | Keep test runs small; delete temporary files; store large files outside the laptop | Run the work on the cloud GPU or a university machine |

Mitigation and contingency actions for each risk

Figure 6 places all the risks in a likelihood–impact matrix. The risk in the upper right part is the most serious: R13. We check it, and R1, in every Thursday meeting. The other risks are checked every two weeks, before the status report. R4 is shown in red because it already happened. Because we had listed it in the midterm, we could apply the contingency quickly. However, the buffer week was too small for a loss of two and a half weeks, so we had to move tasks to ARTI 521. In ARTI 521, we will keep a two-week buffer before the final deadline.

![Risk matrix of the project (likelihood and impact)](media/image7.png)

*Figure: Risk matrix of the project (likelihood and impact)*

## 2.7 Development and Deployment Constraints

A constraint is a limit that we cannot change and that affects how we build or deploy the system. Table 24 lists the main constraints of our project and their effect on our decisions.

| **Type** | **Constraint** | **Effect on the project** |
|----|----|----|
| Time | Two semesters; the final report of ARTI 511 is due on 6 December 2026 | Experiments moved to ARTI 521; a focused scope |
| Financial | No real funding; small student budget | Small open models; few training runs; free tools |
| Technical | Small models are weaker than large models in function calling | We need adaptation (LoRA) and a careful evaluation |
| Infrastructure | No dedicated GPU server; laptops with limited disk space | Training on a cloud GPU; small local runs only |
| Platform | MLX runs only on Apple Silicon computers | Local inference with MLX on Mac; a PyTorch option for other computers |
| Data | No real data from organizations; personal data are protected by the PDPL \[6\] | Simulated organizations and backends; voice recordings only with consent and ethics approval |
| Organizational | Six members with other courses; about 8 hours per week each | Paired work, short meetings, clear owners for every task |
| Deployment | Organizations want their data to stay inside their network | The design must allow running the model on the organization's own servers |
| Language | Arabic and Saudi-dialect support depends on the base model and the speech recognition | English first; a small Saudi-dialect speech test is an optional extension in ARTI 521 |

Development and deployment constraints

These constraints explain many of our choices in the next chapters. For example, the limited budget and the privacy law are the main reasons why we use small models that can run inside the organization. The time constraint is the reason why we focus this semester on the requirements and the design. A preliminary prototype (MVP) was built before the course, and we use it only as evidence that the design is possible (Section 4.7). The full build is planned for ARTI 521.

# Chapter 3 — Requirements Specification

This chapter gives the requirements of the platform. We follow the main ideas of the IEEE 830 standard for software requirements \[7\]. Each requirement has a unique ID and is written to be testable. Functional requirements also have a MoSCoW priority, and non-functional requirements have a measurable target. Section 3.1 gives a high-level picture of the system, its users and its operating environment. Section 3.2 lists the functional requirements, the use cases, the non-functional requirements and the security requirements.

The requirements describe the platform that we will deliver at the end of ARTI 521, not only the preliminary prototype (MVP). At the end of the chapter, we say which requirements the MVP already meets in part.

## 3.1 System Overview

The proposed system is a platform that helps an organization, such as a bank, a university or a hospital, to give voice access to its own services. The organization does not need its own machine learning team. It only describes its backend functions, and the platform does the rest. The platform has six major functions:

- **Register functions.** A developer of the organization describes each backend function with a name, a description and its parameters. The platform turns these definitions into tool schemas.

- **Generate and validate training data.** The platform uses a large "teacher" model to write synthetic example requests and the correct function calls. It checks every example against the schemas.

- **Train an adapter.** The platform trains a small LoRA adapter for the organization on top of one shared small language model (SLM).

- **Evaluate the adapter.** The platform tests the adapter on requests that were not used in training and reports accuracy and latency.

- **Deploy and serve the voice assistant.** The platform loads the adapter into the voice runtime. The runtime changes speech to text, predicts a function call, runs the function on the organization's backend and speaks the answer.

- **Monitor.** The platform records what happened in each turn, so the administrator can find errors and improve the data.

The system has three types of human users and three external systems. Table 25 describes each of them and how they use the platform.

| **User or system** | **Type** | **Description** | **Main interaction with the platform** |
|----|----|----|----|
| Organization developer | Primary user | A software developer who works for the organization | Registers functions, writes templates, adds seed examples, starts data generation |
| End user | Primary user | A customer, student or patient of the organization | Speaks to the assistant, answers follow-up questions, confirms sensitive actions |
| Platform administrator | Primary user | A member of the platform team | Trains and evaluates adapters, deploys or rolls back adapters, monitors results |
| Organization backend | External system | The existing APIs of the organization | Receives the function calls and returns the real data, such as a balance |
| Teacher LLM | External system | A large language model used only offline | Writes synthetic training requests from the schemas |
| GPU training service | External system | A cloud GPU service or a university GPU | Runs training jobs when a local machine is not enough |

Users and external systems of the platform

**Operating environment.** The platform must run in two environments. The first one is a laptop with an Apple Silicon processor, which our team uses for development and the demonstration. The second one is a Linux server with an NVIDIA GPU, which an organization would use in production. The server side is written in Python with the FastAPI framework. The dashboard and the voice widget run in a modern web browser and are built with React. The ASR and TTS models are components that run inside the platform. The organization backend can be any web API. In our project, all backends are simulated.

## 3.2 Stakeholder Requirements

We collected the requirements from four sources:

- the problem statement and the objectives in Chapter 1;

- the needs of the three user types in Table 25;

- the lessons from the literature, for example the need for independent evaluation and the risk of judge bias \[12\];

- the lessons from the MVP.

We use the MoSCoW method to give each functional requirement a priority. "Must" means the requirement is needed for the project to succeed. "Should" means it is important but the project can still succeed without it. "Could" means it is useful only if time allows.

### 3.2.1 Functional Requirements

Functional requirements say what the system must do. We group them into six areas: function registration, data generation, model adaptation, evaluation, the voice assistant runtime and administration. Table 26 lists the requirements for function registration and data generation.

| **ID** | **Requirement** | **Priority** | **How to verify** |
|----|----|----|----|
| FR-01 | The system shall let a developer register a function with a name, a description, parameters (type, required or optional, allowed values) and success and error response templates. | Must | Register a sample function and inspect the stored definition |
| FR-02 | The system shall convert the registered functions into tool schemas in the OpenAI-compatible JSON format automatically. | Must | Compare the generated schema with the expected schema |
| FR-03 | The system shall validate the registered functions (unique names, valid types, valid allowed values, templates that use known fields) and report every error. | Must | Register functions with known mistakes and check the error report |
| FR-04 | The system shall let a developer mark a function as sensitive, so that it needs a confirmation before it runs. | Must | Mark a function as sensitive and check the flag in the schema |
| FR-05 | The system shall import function definitions from an OpenAPI description. | Could | Import a small OpenAPI file and compare the result |
| FR-06 | The system shall generate single-turn training examples that cover every function and every allowed value of its parameters. | Must | Count examples per function and per value in the generated dataset |
| FR-07 | The system shall generate multi-turn examples in which the user gives the required arguments over two to four turns. | Must | Check that the dataset contains multi-turn examples for every function with required arguments |
| FR-08 | The system shall generate examples for conversation intents (greeting, goodbye, thank you, speak to a human, unclear request) and for hard cases such as similar functions and speech-like noise. | Should | Inspect a random sample of the dataset |
| FR-09 | The system shall let a developer add, edit and delete hand-written seed conversations, and shall validate them against the schemas. | Should | Add a seed with a wrong argument and check that it is rejected |
| FR-10 | The system shall validate every generated example (function exists, argument names, types and allowed values) and shall remove invalid and duplicate examples. | Must | Insert invalid and duplicate examples and check the report |
| FR-11 | The system shall split the data into training, validation and test sets by whole conversations, so that no conversation appears in two sets. | Must | Check that the sets have no shared conversation |
| FR-12 | The system shall let the developer choose the teacher model and the number of examples per function. | Should | Run generation with two different settings and compare the sizes |

Functional requirements for function registration and data generation

Table 27 lists the requirements for model adaptation and evaluation. They support the evaluation plan in Section 4.6. For example, FR-20 and FR-21 are needed for RQ1, which compares prompting only with LoRA on human-written requests.

| **ID** | **Requirement** | **Priority** | **How to verify** |
|----|----|----|----|
| FR-13 | The system shall train a LoRA adapter for one organization on top of a shared base model, using a selected dataset. | Must | Train an adapter and check that the adapter file is created |
| FR-14 | The system shall let the administrator choose the base model and the main training settings (LoRA rank, learning rate, epochs), with safe default values. | Should | Start two runs with different settings and check the stored settings |
| FR-15 | The system shall store each adapter with its version, base model, dataset, schema version and system prompt. | Must | Inspect the stored record of a trained adapter |
| FR-16 | The system shall use the same prompt format (system prompt, message window, function call format) for training, evaluation and serving. | Must | Compare the prompts produced in the three stages for the same conversation |
| FR-17 | The system shall show the progress of a training job (stage, loss) and shall let the administrator cancel it. | Should | Start a job, watch the progress and cancel it |
| FR-18 | The system shall evaluate an adapter on a test set and report function accuracy, argument accuracy, exact match, schema validity and latency. | Must | Run an evaluation on a small test set with known answers |
| FR-19 | The system shall report the accuracy for each function, the most frequent confusions between functions and the failed examples. | Should | Check the report for a model with known mistakes |
| FR-20 | The system shall evaluate the base model without an adapter (prompt-only) and with few-shot examples on the same test set and settings. | Must | Run the three methods on one test set and compare the reports |
| FR-21 | The system shall support an independent human-written test set that is stored apart from the generated data and is never used for generation or training. | Must | Check that the test set is not in any training file |
| FR-22 | The system shall evaluate the same test requests as text and as speech (ASR transcripts). | Should | Run both evaluations and compare the reports |

Functional requirements for model adaptation and evaluation

Table 28 lists the requirements for the voice assistant runtime and for administration. The runtime requirements describe one turn, from the user's speech to the spoken answer.

| **ID** | **Requirement** | **Priority** | **How to verify** |
|----|----|----|----|
| FR-23 | The system shall receive a spoken request from the browser or the mobile application and convert it to text with an ASR model; the user can also type the request. | Must | Send a recorded request and a typed request and check the text |
| FR-24 | The system shall predict one function call (name and arguments in JSON) from the text and the recent conversation history. | Must | Send test requests and compare the predicted calls |
| FR-25 | The system shall check the predicted call against the schema before it runs; if the call is invalid or the function is unknown, it shall ask the user to repeat or rephrase (a missing required argument is handled by FR-26). | Must | Force an invalid output and check that nothing runs |
| FR-26 | When a required argument is missing, the system shall ask a follow-up question and shall merge the answer with the earlier arguments. | Must | Say "Transfer 100 to savings" and check the question about the source account |
| FR-27 | The system shall ask the user to confirm a sensitive action before it runs it, and shall cancel the action if the user does not confirm. | Must | Request a money transfer and answer "no" |
| FR-28 | The system shall run the function on the organization backend with the logged-in user's credentials and shall build the answer from the response template. | Must | Check the balance answer against the backend data |
| FR-29 | The system shall convert the answer to speech and return both the audio and the text to the user. | Must | Check that the reply has audio and text |
| FR-30 | The system shall answer conversation intents (greeting, goodbye, thank you) with fixed replies and shall offer a transfer to a human agent when the user asks for it. | Should | Say "Hello" and "I want to talk to a person" |
| FR-31 | The system shall let the administrator deploy an adapter that passed the evaluation gate (minimum scores) and roll back to the previous adapter together with its schema version. | Must | Try to deploy an adapter below the minimum scores; deploy version 2, roll back and check that version 1 and its schema version are served |
| FR-32 | The system shall refuse to load an adapter that was trained on a different version of the function schemas. | Should | Change a function and try to load the old adapter |
| FR-33 | The system shall record a trace for each turn (function call, outcome and timings) and shall show the traces and evaluation results in an administrator dashboard. The request text shall be kept only in session memory, not in log files. | Should | Make three requests and check the traces in the dashboard |

Functional requirements for the voice assistant runtime and administration

**Use case diagram.** Figure 7 shows the use case diagram of the platform. The rectangle is the system boundary. The ellipses inside it are the use cases. The blue ellipses are the main use cases. The orange ellipses are included in, or extend, a main use case. «include» means the step always happens; «extend» means it happens only in some cases.

![Use case diagram of the voice assistant adaptation platform](media/image8.png)

*Figure: Use case diagram of the voice assistant adaptation platform*

The diagram has six actors. The **organization developer** registers the functions, adds seed examples and starts the data generation. Registering functions always includes a review of the tool descriptions. This is because a manipulated description can change which tool the model chooses \[11\]. The **teacher LLM** is a secondary actor: it writes the synthetic requests during data generation, and every generated example is then validated. The **end user** makes voice requests. A voice request can be extended in four cases:

- the call is complete and allowed, so the system executes the backend function on the **organization backend**, which is the second secondary actor (a greeting, an unclear request or a cancelled action runs no function);

- an argument is missing, so the system asks for it;

- the request is unclear, so the system asks the user to say it again;

- the function is sensitive, so the system asks for a confirmation.

Finally, the **platform administrator** trains adapters (training always includes an evaluation), deploys or updates adapters and monitors the results. Training can use the **GPU training service**, the third secondary actor.

**Use case descriptions.** We describe the five most important use cases in detail in Table 29 to Table 33. Each description gives the actors, the preconditions, the trigger, the main flow, the alternative flows, the exceptions and the postconditions.

| **Field** | **Description** |
|----|----|
| ID and name | UC-01 Register organization functions |
| Actors | Organization developer (primary); platform administrator (secondary, reviews the tool descriptions) |
| Description | The developer describes the backend functions of the organization so the platform can build tool schemas. |
| Preconditions | The developer has access to the SDK and knows the backend APIs of the organization. |
| Trigger | The organization wants to give voice access to a new or changed set of functions. |
| Main flow | 1\. The developer writes each function with its name, description, parameters and templates. 2. The developer marks the sensitive functions. 3. The system validates the definitions. 4. The system creates the tool schemas. 5. The platform administrator reviews the tool descriptions. 6. The system saves a new schema version. |
| Alternative flows | A1. The developer imports the functions from an OpenAPI file at step 1 (FR-05). |
| Exceptions | E1. Validation finds an error (for example, a duplicate name): the system shows the error and the developer fixes it. E2. The review finds a misleading description: the description is changed before training. |
| Postconditions | A valid, reviewed and versioned set of tool schemas is stored. |
| Related requirements | FR-01, FR-02, FR-03, FR-04, FR-05, SR-11 |

Use case UC-01: Register organization functions

| **Field** | **Description** |
|----|----|
| ID and name | UC-02 Generate training data |
| Actors | Organization developer (primary); teacher LLM (secondary) |
| Description | The platform creates synthetic training and test examples from the tool schemas. |
| Preconditions | UC-01 is complete. A teacher model is available. |
| Trigger | The developer starts a generation job and chooses the teacher model and the number of examples per function. |
| Main flow | 1\. The system lists all functions and their allowed values. 2. The teacher writes single-turn requests for each combination. 3. The teacher writes multi-turn slot-filling conversations. 4. The system adds conversation intents and hard cases. 5. The system adds the seed examples. 6. The system validates every example and removes invalid and duplicate ones. 7. The system splits the data by conversation and saves the dataset. |
| Alternative flows | A1. The developer uses only hand-written seeds and skips steps 2 to 4. |
| Exceptions | E1. The teacher service is not available: the job stops and keeps the examples made so far. E2. Too many examples are rejected: the system reports which function failed. |
| Postconditions | A validated dataset with training, validation and test sets is stored with a version. |
| Related requirements | FR-06 to FR-12 |

Use case UC-02: Generate training data

| **Field** | **Description** |
|----|----|
| ID and name | UC-03 Train and evaluate an adapter |
| Actors | Platform administrator (primary); GPU training service (secondary, when used) |
| Description | The platform trains a LoRA adapter for one organization, on a local machine or a GPU training service, and tests it. |
| Preconditions | A validated dataset exists (UC-02). A base model is available. |
| Trigger | The administrator starts a training run. |
| Main flow | 1\. The administrator chooses the dataset, the base model and the settings. 2. The system prepares the samples in the shared prompt format. 3. The system trains the LoRA adapter and shows the progress. 4. The system evaluates the adapter on the test set. 5. The system shows the report: function accuracy, exact match, schema validity, latency, per-function accuracy and confusions. 6. The system stores the adapter with its version and metadata. |
| Alternative flows | A1. The administrator evaluates the base model only (prompt-only or few-shot) to get a baseline. A2. The administrator evaluates on the human-written test set. |
| Exceptions | E1. Training fails (for example, out of memory): the job is marked as failed and the log is shown. E2. The administrator cancels the job. |
| Postconditions | A trained adapter and its evaluation report are stored. |
| Related requirements | FR-13 to FR-22 |

Use case UC-03: Train and evaluate an adapter

Table 32 describes the main use case of the end user. It also shows the slot-filling behavior: the assistant does not guess a missing value, it asks for it.

| **Field** | **Description** |
|----|----|
| ID and name | UC-04 Make a voice request |
| Actors | End user (primary); organization backend (secondary) |
| Description | The end user asks for a service by voice, and the assistant does it through the organization's backend. |
| Preconditions | The user is logged in to the organization's website or app. An adapter is deployed for the organization. |
| Trigger | The user presses the microphone button and speaks, for example "Transfer 100 dollars to my savings account". |
| Main flow | 1\. The system records the request and converts it to text. 2. The model predicts the function call: transfer_money with amount = 100 and to_account = savings. 3. The system checks the call against the schema. 4. The required argument from_account is missing, so the system asks "Which account should I transfer the money from?". 5. The user answers "From checking". 6. The model predicts the full call. 7. Because the function is sensitive, the system asks for a confirmation and the user says "Yes" (or presses the confirm button). 8. The system runs the function on the backend with the user's credentials. 9. The system builds the answer from the template, speaks it and shows the text. |
| Alternative flows | A1. All arguments are given in the first request: steps 4 to 6 are skipped. A2. The function is not sensitive: step 7 is skipped. A3. The user says "Hello" or "Thank you": the system gives a fixed reply. |
| Exceptions | E1. The request is unclear or the output is invalid: the system asks the user to say it again. E2. The user does not confirm: the action is cancelled. E3. The backend returns an error (for example, not enough money): the system speaks the error template. E4. The login has expired: the system asks the user to log in again. |
| Postconditions | The function is executed or cancelled, and the user hears and sees the result. A trace of the turn is stored. |
| Related requirements | FR-23 to FR-30, FR-33, SR-01, SR-05, SR-06 |

Use case UC-04: Make a voice request

| **Field** | **Description** |
|----|----|
| ID and name | UC-05 Deploy or update an adapter after functions change |
| Actors | Platform administrator (primary) |
| Description | The administrator puts a new adapter into service, for example after the organization adds or renames a function. |
| Preconditions | A new schema version exists (UC-01), and an adapter was trained and evaluated on it (UC-03). |
| Trigger | The evaluation report of the new adapter is accepted. |
| Main flow | 1\. The administrator compares the new report with the report of the adapter in service. 2. The administrator selects the new adapter. 3. The system checks that the adapter matches the current schema version. 4. The system loads the adapter and keeps the old one as the previous version. 5. The administrator makes a few test requests in the dashboard. |
| Alternative flows | A1. The new adapter is worse: the administrator does not deploy it and improves the data. |
| Exceptions | E1. The schema versions do not match: the system refuses to load the adapter. E2. Problems appear after deployment: the administrator rolls back to the previous adapter together with its schema version. |
| Postconditions | The organization is served by the new adapter, and the previous adapter can be restored. |
| Related requirements | FR-15, FR-31, FR-32, FR-33 |

Use case UC-05: Deploy or update an adapter after functions change

### 3.2.2 Non-Functional Requirements

Non-functional requirements describe how well the system must work. We follow the quality characteristics of ISO/IEC 25010 \[13\], such as performance, reliability, usability, maintainability and portability. Table 34 lists the quality requirements with a measurable target for each one. Some targets come from the literature and from the MVP measurements. Users of a voice assistant expect a fast reply, so we set 1.5 seconds as a design target for a full turn. The accuracy targets are design targets. We will check them on the independent human-written test set in ARTI 521.

| **ID** | **Category** | **Requirement** | **Measurable target** |
|----|----|----|----|
| NFR-01 | Performance | The model shall predict a function call quickly. | Mean ≤ 300 ms and 95th percentile ≤ 500 ms per request on an Apple Silicon laptop, for the smallest (baseline) model |
| NFR-02 | Performance | A full voice turn (ASR, model, backend and TTS) shall feel natural. | ≤ 1.5 s for a short request, with warm models, on a laptop |
| NFR-03 | Accuracy | The adapted model shall choose the correct call on new, human-written text requests. | Function accuracy ≥ 90% and exact match ≥ 85% (target, measured in ARTI 521) |
| NFR-04 | Accuracy | The model output shall follow the schema. | Schema validity ≥ 99%; 0 invalid calls reach the backend |
| NFR-05 | Safety | The assistant shall not run a sensitive function by mistake. | 0 sensitive functions run without a confirmation in the test set |
| NFR-06 | Usability | A developer shall be able to add a new function easily. | A new function is registered in ≤ 15 minutes by a developer who reads the guide |
| NFR-07 | Usability | End users shall speak naturally and also see the answer as text. | No fixed phrases needed; every reply is shown as text and audio; at most one question per missing argument |
| NFR-08 | Reliability | Wrong model output or backend errors shall not stop the service. | 100% of invalid outputs and backend errors end with a clear message, not a crash |
| NFR-09 | Availability | The runtime shall be available during testing and demonstration. | ≥ 99% availability during the test period; adapters survive a restart |
| NFR-10 | Scalability | Many organizations shall share one base model. | ≥ 2 organization adapters served by one base model on one machine |
| NFR-11 | Efficiency and cost | Adapting a new organization shall be cheap and small. | Adapter file ≤ 100 MB for base models up to 4B parameters (about 10 MB for the 135M model); data generation, training and evaluation in ≤ 2 hours of compute |
| NFR-12 | Maintainability | Parts shall be replaceable and tested. | ASR, TTS, model and training back-ends behind interfaces; automated unit tests for the core modules |
| NFR-13 | Portability | The platform shall run on two platforms. | macOS on Apple Silicon (MLX) and Linux with an NVIDIA GPU (PyTorch) |
| NFR-14 | Reproducibility | Experiments shall be repeatable. | Each run stores the dataset version, settings and random seed |

Non-functional (quality) requirements

**Security requirements.** The platform works with personal data, such as account balances and voice recordings, and it can run actions such as money transfers. In Saudi Arabia, these data are protected by the Personal Data Protection Law (PDPL), which SDAIA supervises \[6\]. For these reasons, security and privacy are part of the requirements from the start. Table 35 lists the security requirements. They cover authentication, authorization, confidentiality, integrity, availability, privacy and audit.

| **ID** | **Area** | **Requirement** |
|----|----|----|
| SR-01 | Authentication | End users shall be logged in to the organization's system. The runtime shall forward the user's token (for example, a JWT) to the backend and shall never ask for or store passwords. |
| SR-02 | Authentication | The administrator dashboard and the management API shall require a login (account or API key). |
| SR-03 | Authorization | A function shall run only with the permissions of the logged-in user, so a user cannot reach another user's data. Developer and administrator roles shall be separate. |
| SR-04 | Confidentiality | All communication shall use HTTPS (TLS) in deployment. Tokens and API keys shall be kept in a secret store, not in the code. |
| SR-05 | Integrity and input validation | Every model output shall be checked against the schema (function exists, argument types and allowed values) before it runs. The model shall never send free text to the backend. |
| SR-06 | Integrity | Sensitive actions, such as money transfers and card cancellation, shall run only after an explicit confirmation by the user. |
| SR-07 | Privacy | Training data shall be generated or hand-written with invented values. Real customer records shall not be used for training. Value lists shall contain categories (such as account types), not personal data. |
| SR-08 | Privacy (PDPL) | Voice recordings shall not be stored by default. Recordings for testing shall be collected only with consent and ethics approval, kept for a short, defined period and then deleted. |
| SR-09 | Privacy | At runtime, user requests shall be processed only by the platform's own models, inside the organization's network by default or in a hosted deployment that the organization approves. User requests shall never be sent to the teacher LLM. |
| SR-10 | Audit | The system shall log each executed function (time, user ID, function and outcome) without the audio, and keep the logs for a defined period. |
| SR-11 | Integrity | Registered tool descriptions shall be reviewed before training, to stop descriptions that try to manipulate tool selection \[11\]. |
| SR-12 | Availability | Each user session shall have its own conversation state, and the number of requests per user shall be limited. |

Security and privacy requirements

**Status of the requirements.** The MVP (Section 4.7) already meets some requirements in part, for one simulated bank. These are function registration, data generation and validation, LoRA training, evaluation, slot filling, template answers and the voice pipeline. Its mean model latency and its full-turn latency are already inside the NFR-01 and NFR-02 targets. The other requirements are planned for ARTI 521. The main ones are:

- the prompt-only and few-shot baselines (FR-20);

- the confirmation of sensitive actions (FR-27, SR-06) and the evaluation gate (FR-31);

- the independent human-written test set (FR-21) and the speech evaluation (FR-22);

- more than one organization (FR-31, FR-32, NFR-10);

- the login for the management side (SR-02) and per-user sessions (SR-12).

# Chapter 4 — System Design

## 4.1 Introduction

This chapter turns the requirements of Chapter 3 into a design. We follow the ideas of IEEE 1016 \[8\], which describes a design from several views. Each view answers one question. The context view shows what is inside and outside the system. The composition view shows the main parts. The logical view shows the classes. The interaction view shows how the parts talk to each other. The algorithm view shows the main steps of the important functions. Sections 4.1 to 4.3 cover these views. Section 4.4 covers the data, Section 4.5 the user interface, Section 4.6 the AI model and its evaluation, and Section 4.7 the preliminary prototype (MVP).

### 4.1.1 Design Objectives

Before we chose the parts of the system, we agreed on six design objectives. They come from the problem in Chapter 1 and from the requirements in Chapter 3. Table 36 lists them and shows how the design meets each one.

| **Objective** | **What it means** | **How the design meets it** |
|----|----|----|
| Privacy | User data must stay inside the organization | The voice runtime runs inside the organization; the teacher model sees only tool schemas and synthetic text |
| Low cost | Each request must be cheap to answer | A small model with a small adapter answers every request; no cloud model is called at run time |
| Accuracy | The right function and the right arguments | One LoRA adapter for each organization, trained on data made from its own functions |
| Easy onboarding | A new organization needs little effort | The organization only registers its functions; data, training and evaluation are automatic |
| Safe actions | No wrong money transfer or card block | The model only proposes a call; the orchestrator asks for missing values and for confirmation; the backend checks the user's rights |
| Maintainability | Parts can be changed one by one | Layered design with plug-in parts (ASR, TTS, model, connector) behind clear interfaces |

Design objectives and how the design meets them

### 4.1.2 Design Approach and Principles

We use a **layered architecture with plug-in components**. A layered architecture puts parts with the same job in the same layer. Each layer talks only to the layers next to it. A plug-in component is a part that can be replaced by another part with the same interface. The rest of the code does not change. For example, one speech recognition engine can be replaced by another one.

The design follows five principles:

- **The SLM is a router, not a writer.** The small language model (SLM) only reads the request and outputs one function call in JSON. It never writes the reply that the user hears. The reply comes from a fixed template, such as "Your checking balance is \$2,500.00." So the replies are correct and always the same. The model output is also very short, so it is fast.

- **Deterministic orchestration.** "Deterministic" means that the same input always gives the same result. The orchestrator is normal code, not AI. It checks the call, asks for missing values, calls the backend and fills the template. The AI part is only the step from text to function call.

- **One chat format for training, evaluation and serving.** The model sees the same system prompt, the same window of recent messages and the same JSON layout in all three stages. A small difference here can lower the accuracy a lot (see Section 4.7).

- **One shared base model and one adapter for each organization.** All organizations use the same small base model. Each organization gets its own LoRA adapter, which is a small file of extra weights \[15\]. So we store one big model and many small adapters, not many big models.

- **The schema version links the registry and the adapter.** In the design, the platform computes a short code (a hash) from all the function definitions of an organization. The adapter is saved with this code. At run time, the system loads an adapter only if its code matches the current functions. So when the functions change, the system knows that the adapter is old and must be trained again. This is our simple answer to problem P4 (change).

### 4.1.3 From Requirements to Design

Table 37 shows how the main groups of requirements in Chapter 3 map to the parts of the design. Every requirement group has at least one part that is responsible for it.

| **Requirement group** | **Main design elements** | **Section** |
|----|----|----|
| Function registration | Tool registry (SDK), function intake and review | 4.2, 4.3 |
| Training data generation | Data pipeline, Dataset Generator, Validator, teacher LLM | 4.3, 4.4 |
| Model adaptation | LoRA trainer, GPU service, adapter registry | 4.2, 4.6 |
| Evaluation | Evaluator, evaluation gate, evaluation report | 4.3, 4.6 |
| Voice assistant runtime | Voice gateway, ASR, orchestrator, model server, TTS | 4.2, 4.3 |
| Administration | Admin dashboard, job status, adapter versions | 4.5 |
| Performance and quality | Small model, short JSON output, fast speech engines | 4.2 |
| Security and privacy | Connector with the user's login, policy plug-in, schema version check, teacher sees no user data | 4.2, 4.4 |

Mapping of requirement groups (Chapter 3) to design elements

## 4.2 System Architecture

First, we describe the layers and the main components. Then we explain how they communicate. At the end, we compare other possible architectures and explain our choices.

### 4.2.1 Layers and Main Components

Figure 8 shows the architecture of the platform. It has four parts: the channels layer, the voice runtime, the adaptation studio and the organization side. Two external services, the teacher LLM and the GPU service, are used only by the adaptation studio.

![Overall architecture of the platform](media/image9.png)

*Figure: Overall architecture of the platform*

- **Channels layer.** This is where the end user talks to the assistant. It can be a voice widget inside the organization's website or a mobile app. It records the user's speech and plays the reply.

- **Voice runtime (online).** This part answers the user in real time. It runs inside the organization's network. The ASR (automatic speech recognition) changes speech to text. The orchestrator controls the turn. The SLM with the organization's adapter changes the text into a function call. The connector calls the organization's backend with the user's own token. The session state keeps the recent messages of the conversation. The TTS (text-to-speech) changes the reply text to speech.

- **Adaptation studio (offline).** This part builds one adapter for each organization. "Offline" means that it does not answer users; it works before the assistant is used. It reads the function definitions and generates and checks training data. Then it trains a LoRA adapter, tests it at the evaluation gate and stores it in the adapter registry. An adapter that fails the gate is not used. The studio generates more data for the weak functions and trains again.

- **Organization side.** This is the organization's existing backend (its API) and its tool registry. The tool registry is written with our SDK, using the classes Param, Tool and Toolkit. Each tool describes one function and says which API call it makes.

- **External services.** The teacher LLM is a large model that writes example user requests from the tool schemas (see Section 4.6.3). The GPU service runs the training jobs. It can be a cloud GPU or a university GPU.

Table 38 summarizes the job of each main component.

| **Component** | **Responsibility** |
|----|----|
| Voice gateway | Receives the user's audio, runs one turn and returns the reply as text and audio |
| ASR engine | Changes speech to text |
| Orchestrator core | Controls the turn: checks the call, asks for missing values, calls the backend and fills the reply template |
| Model server | Runs the base model with the adapter and returns one function call |
| Tool registry (SDK) | Holds the function definitions of the organization |
| Backend connector | Calls the organization's API for the user |
| Policy and auth plug-in | Decides which actions need confirmation and passes the user's login to the backend |
| TTS engine | Changes the reply text to speech |
| Data pipeline | Generates, checks and splits the training data |
| LoRA trainer | Trains one adapter for the organization |
| Evaluator | Tests an adapter on a test set |
| Adapter registry | Stores the trained adapters and their versions |

Main components and their responsibilities

### 4.2.2 Interfaces and Communication

The parts communicate in simple and standard ways:

- **Standard web requests.** The channel sends the user's audio to the voice runtime as a normal web request (HTTP) and receives the reply. The runtime calls the organization's existing API in the same way.

- **One shared function description.** Each function is described once, in one standard format: its name, what it does and its parameters. The data pipeline, the data checks and the orchestrator all use this same description, so they always agree.

- **The user's own login.** The voice runtime does not create a new login. It passes the user's existing login to the backend with every call. So the backend checks the user's rights for every action, as it does for its website. The model never decides what a user is allowed to do.

- **Adapter delivery.** The studio sends the trained adapter to the runtime together with the version of the functions that it was trained for.

- **What leaves the organization.** Only the function descriptions go to the adaptation studio and to the teacher LLM. User speech, transcripts and account data never leave the organization. This supports the Saudi Personal Data Protection Law (PDPL) \[6\].

### 4.2.3 Architecture Alternatives and Trade-offs

A design always has trade-offs. A trade-off means that we gain something but we also lose something. Before we chose the architecture, we compared options in three groups: where the system runs (topology), how the runtime is built (runtime structure) and how the model is adapted to each organization (model customization). The scores in the next three tables are our design judgements, based on the literature and on the MVP. They are not measured results.

**Option set A: deployment topology.** Table 39 compares four ways to place training and serving.

| **Option** | **Privacy** | **Cost per request** | **Onboarding effort** | **Complexity** | **Decision** |
|----|----|----|----|----|----|
| A1 Per-organization appliance (everything, also training, runs inside the organization) | High | Low | High: the organization needs a GPU and ML skills | Medium | Not chosen |
| A2 Hosted SaaS (software as a service: we run the platform for the organizations) | Depends on where it runs: in our cloud, user audio leaves the organization; it can also be installed locally | Lowest | Low | Medium | Supported |
| A3 Hub + edge (the "hub" is our central studio that trains; the "edge" is the runtime inside each organization) | High | Low | Low | Medium–High | **Chosen (default)** |
| A4 Edge SLM + cloud LLM fallback (hard requests go to a large cloud model) | Medium: some data leaves | Medium | Low | High | Not chosen |

Option set A: where training and serving run

Our default design is A3, hub and edge. Only the function descriptions travel to our studio, and only the trained adapter travels back. User data stays inside the organization, and the organization does not need machine learning skills. A2 is also supported. The platform is offered as a service: an organization that accepts cloud hosting can use our hosted service, and an organization with strict privacy rules can install the same service inside its own network. A3 is the default because it keeps user data inside the organization and still trains the adapters centrally. A4 would give high accuracy, but it brings back the cost and the privacy problem of cloud models. It would also make our results unclear, because we would measure the large model and not the adapter. The price of A3 is that we must build and version two parts (studio and runtime).

**Option set B: runtime structure.** Table 40 compares two ways to build the voice runtime itself.

| **Option** | **Strengths** | **Weaknesses** | **Decision** |
|----|----|----|----|
| B1 Microkernel with plug-ins (a small core program; other parts plug into it) | Each organization's differences become plug-in choices and settings; still one service; plug-ins are easy to test | Interfaces must be designed carefully and kept stable | **Chosen** |
| B2 Microservices (each part is a separate small service) | Each part can scale alone; close to production | Too much infrastructure for a team of six; more network delay in every turn | Not chosen |

Option set B: how the voice runtime is built

We chose B1. The core is small: it runs the turn, keeps the state and checks the calls. The ASR, TTS, model, connector, policy and channel are plug-ins. This fits a platform where every organization is a little different. B2 would be better for a large company, but it is outside the scope of a graduation project.

**Option set C: model customization.** Table 41 compares four ways to adapt the model to each organization. This is the most important choice for our research, because it decides what research questions RQ1 and RQ2 measure.

| **Option** | **Accuracy** | **Cost and storage** | **Onboarding effort** | **Decision** |
|----|----|----|----|----|
| C1 Prompt-only (base SLM, functions only in the prompt, no training) | Low for small models; many format errors \[4\] | Lowest; no training | Lowest | Kept as the baseline for RQ1 |
| C2 One LoRA adapter per organization on a shared base model | High on a fixed set of functions \[5\], \[14\] | Small: one small adapter file per organization | Low; training is automatic | **Chosen** |
| C3 Full fine-tuning per organization | High | High: one full model copy per organization | Medium | Not chosen |
| C4 One multi-organization model for all organizations | Medium; loses each organization's words | Lowest storage | Lowest | Possible future baseline |

Option set C: how the model is adapted to each organization

We chose C2. With LoRA, the base model stays frozen and only small extra matrices are trained \[15\]. Lee et al. show that standard LoRA works as well as its newer variants when the learning rate is tuned \[19\]. So we do not need a complex method. Many adapters can also be served from one base model \[30\]. C1 stays in the design as the baseline, because RQ1 asks whether the adapter is really better than prompting. Section 4.6 explains the comparison.

### 4.2.4 Component-Level Trade-offs

Inside the components, we also made smaller choices. Table 42 shows them.

| **Choice** | **Option 1** | **Option 2** | **Decision and reason** |
|----|----|----|----|
| Model precision | Full precision (16-bit) | Compressed (4-bit) | Full precision for small models. Compression makes the model a little faster and smaller, but it can lower the accuracy. Compression is kept only for larger models on weak hardware |
| Speech synthesis (TTS) | A small, fast local TTS model | A large, high-quality TTS model | The fast local model. It keeps the full turn within the 1.5 s target (NFR-02) |
| Speech pipeline | Cascaded: ASR, then SLM, then TTS | End-to-end speech model | Cascaded. Each part can be changed alone, and we do not train speech models (out of scope). The cost is that ASR errors pass to the SLM, which we measure in RQ3 |
| Reply text | SLM writes the reply | Fixed templates fill in the result | Templates. No invented facts in the reply, short and fast model output, same style every time. The cost is less natural replies |

Component-level trade-offs

## 4.3 System Design

The system is shown from several views: the context, the classes, the interactions, the activity of one turn and the components. At the end, we give the main algorithms in simple pseudocode.

### 4.3.1 Context Diagram

Figure 9 shows the system boundary. The boundary separates what we build from what is outside. Inside the boundary are the adaptation studio and the voice runtime, including the ASR and TTS models. Outside are three types of people and three external systems: the organization backend, the teacher LLM and the GPU training service.

![Context diagram showing the system boundary and the data flows](media/image10.png)

*Figure: Context diagram showing the system boundary and the data flows*

The end user sends a spoken request and gets a spoken reply. The organization developer sends function definitions and receives an evaluation report. The platform administrator starts training and deployment and sees status and metrics. The organization backend receives function calls with the user's token and returns results or errors. The teacher LLM receives tool schemas and returns synthetic examples. The GPU service receives a training job and returns adapter weights. No user data flows to the teacher LLM or to the GPU service.

### 4.3.2 Class Diagram

Figure 10 shows the main classes of the platform in three groups: the function registry (the SDK), the voice runtime and the adaptation studio. A class is a template for objects. It has attributes (data) and methods (actions). The diagram uses UML notation:

- a filled diamond means composition (the part cannot live without the whole);

- an empty diamond means aggregation (the part can live alone);

- a dashed line with an empty triangle means that a class implements an interface;

- a dashed arrow means that one class uses another (a dependency).

![Class diagram of the main platform classes](media/image11.png)

*Figure: Class diagram of the main platform classes*

- **Function registry.** A Toolkit holds many Tool objects. A Tool is made of many Param objects. A Tool has a name, a description, its parameters, the API call to make, a success template, an error template and a flag that says if the action is sensitive. A Tool can list the parameters that the user must give, and the question to ask for each missing one. It can report an error, for example when the user's session has expired.

- **Voice runtime.** A VoicePipeline contains one VoiceOrchestrator and uses an ASR engine, a TTS engine and a session store. These three are interfaces, so any engine that offers the same methods can be used. The VoiceOrchestrator keeps the recent messages and asks a ModelBackend for a ToolCall. ModelBackend is an interface with three kinds of implementation: a cloud model backend (used as a strong reference), a local model server backend, and a trained-adapter backend (our base model with its adapter).

- **Adaptation studio.** A DatasetGenerator uses the Toolkit and a teacher model to make conversations (Tier 1 and Tier 2, see Algorithm 2). It uses a Validator to check them. A TrainingJob uses the data and produces exactly one Adapter. An Adapter stores its base model, its schema hash, its weights and its metrics. The Evaluator scores an Adapter on a test set and returns an EvaluationReport.

### 4.3.3 Sequence Diagram: a Voice Request with a Missing Argument

Figure 11 shows the order of the messages for one important scenario. The user asks to transfer money but does not say from which account. This scenario tests the slot filling. Slot filling means that the assistant asks for a missing value instead of guessing it.

![Sequence diagram of a voice request with a missing argument](media/image12.png)

*Figure: Sequence diagram of a voice request with a missing argument*

In steps 1 to 4, the user's audio is changed to text, and the SLM predicts transfer_money with the amount and the target account. In step 5, the orchestrator sees that from_account is required but missing. Inside the "alt" frame, it does not call the backend. It takes the question from the parameter's prompt, and the TTS speaks it (steps 6 to 8). The user answers "From checking". The SLM now returns the full call, because the history contains both turns (steps 9 to 12). Only then does the orchestrator call the backend with the user's token (step 14). It fills the success template and resets the history. Then the TTS speaks the answer (steps 15 to 18).

### 4.3.4 Sequence Diagram: Building and Deploying an Adapter

Figure 12 shows the second important scenario: how a new organization gets its own adapter.

![Sequence diagram of building, evaluating and deploying an adapter](media/image13.png)

*Figure: Sequence diagram of building, evaluating and deploying an adapter*

The developer registers the functions with the SDK (step 1). The registry sends the tool schemas and the schema hash to the data pipeline (step 2). The pipeline makes a coverage plan, so that every function and every allowed value gets examples (step 3). In the "loop" frame, it asks the teacher LLM to write user requests. Then it validates the data, removes duplicates and splits it (steps 4 and 5). Next, a LoRA job runs on the GPU and returns the adapter weights (step 6). The evaluator tests the adapter (step 7). In the "alt" frame, an adapter that passes the gate is registered with its schema hash and deployed to the voice runtime (steps 8 and 9). If it fails, the pipeline generates more data for the weak functions and trains again (step 10). In both cases, the developer gets the evaluation report.

### 4.3.5 Activity Diagram: One Orchestrator Turn

Figure 13 shows the decisions that the orchestrator makes in one turn. An activity diagram shows a workflow with actions (rounded boxes) and decisions (diamonds).

![Activity diagram of one orchestrator turn](media/image14.png)

*Figure: Activity diagram of one orchestrator turn*

The turn checks the model output in a fixed order:

- First, a small-talk intent, such as a greeting or "thank you", gets a fixed reply with no backend call.

- Second, if the output is not valid JSON, names an unknown function, or has an argument with a wrong type or a value that is not allowed, the assistant asks the user to say it again.

- Third, if a required argument is missing, the assistant asks the slot question and keeps the history. The next answer can then complete the call.

- Fourth, a sensitive function, such as a money transfer, is read back to the user and needs a confirmation. If the user says no, the action is cancelled.

Only after these checks does the orchestrator call the backend. If the backend returns an error, the error template explains it to the user. Otherwise, the success template gives the result. After a finished call or an error, the history is reset. All branches end by sending the reply text to the TTS.

### 4.3.6 Component Diagram

Figure 14 shows the software components and how they depend on each other. A small circle is a service that a component offers. A dashed arrow means that another component uses this service. This diagram is the plug-in design of option B1: any component that offers the same service can replace another one.

![Component diagram of the platform](media/image15.png)

*Figure: Component diagram of the platform*

The orchestrator core is in the center. It uses the model server to get the function call, the tool registry to check it, the backend connector to run it, the policy plug-in to decide about confirmation, and the session store to keep the recent messages. The voice gateway uses the speech recognition and speech synthesis engines and the orchestrator. The model server loads its adapter from the adapter registry. Inside the studio, the data pipeline reads the function descriptions from the tool registry and uses the teacher LLM. The trainer uses the GPU service, and the evaluator sends good adapters to the registry.

### 4.3.7 Key Algorithms

We give the three main algorithms in short pseudocode. For each one, we also explain how its running time grows. We use simple "big O" notation: O(n) means that the work grows in direct proportion to n.

**Algorithm 1: one orchestrator turn with slot filling.** This algorithm is the logic of Figure 13.

> Algorithm 1 ProcessTurn(text, state, toolkit, model)
>
> 1 if state.pending is not none: \# waiting for a confirmation
>
> 2 call ← state.pending; state.pending ← none
>
> 3 if text means "no": state.history.clear(); return "OK, I cancelled it."
>
> 4 if text means "yes": go to line 19 \# run the confirmed call
>
> 5 state.history.append(user: text); keep only the recent messages
>
> 6 call ← parse_json(model.predict(SYSTEM_PROMPT, state.history))
>
> 7 if call is valid and call.name is a small-talk intent:
>
> 8 return the fixed reply for call.name \# greeting, thanks, ...
>
> 9 if call is invalid or toolkit.get(call.name) is none:
>
> 10 return "Sorry, could you say that again?"
>
> 11 tool ← toolkit.get(call.name)
>
> 12 if any argument has a wrong type or a value that is not allowed:
>
> 13 return "Sorry, could you say that again?" \# schema check
>
> 14 missing ← required params of tool that are not in call.arguments
>
> 15 if missing is not empty:
>
> 16 state.history.append(assistant: call) \# keep the partial call
>
> 17 return the question (prompt) of missing\[0\] \# ask one question
>
> 18 if tool is sensitive: state.pending ← call; return read-back + "Shall I go on?"
>
> 19 result ← tool.call(api_with_user_login, call.arguments)
>
> 20 if result is an error:
>
> 21 reply ← fill(tool.error_template, result)
>
> 22 else:
>
> 23 reply ← fill(tool.success_template, result + call.arguments)
>
> 24 state.history.clear()
>
> 25 return reply

The running time is one model call plus a check of each parameter of the chosen tool. If a tool has p parameters, the checks cost O(p), which is tiny. So almost all the time of a turn is the model call, the backend call and the speech steps.

**Algorithm 2: training data generation from the schemas.** This algorithm makes the training data for one organization from its tool registry only (problem P1). Tier 1 makes single-turn requests. Tier 2 makes multi-turn conversations, where the user gives the arguments over two to four turns, so the model learns slot filling.

> Algorithm 2 GenerateData(toolkit, teacher, n)
>
> 1 data ← empty list \# n = requests per value combination
>
> 2 for each tool t in toolkit:
>
> 3 combos ← all combinations of the allowed values of t's params
>
> 4 if size(combos) \> CAP: combos ← random sample of CAP combos \# limit
>
> 5 for each combo c in combos: \# Tier 1
>
> 6 call ← (t.name, c + example values for free params)
>
> 7 texts ← teacher.write_requests(t.description, call, n)
>
> 8 add one conversation (text, call) to data for each text
>
> 9 if t has required params: \# Tier 2
>
> 10 conv ← teacher.write_multi_turn(t.description, 2..4 user turns)
>
> 11 add conv, with the partial call after each user turn, to data
>
> 12 add conversations for small talk (greeting, thanks, ...)
>
> 13 data ← \[d in data if Validate(d, toolkit) has no errors\]
>
> 14 data ← remove duplicates(data) \# hash of normalized text
>
> 15 return split(data, train, validation, test) \# by whole conversation

The validation in line 13 checks that the function exists, that every argument name is a real parameter, and that each value has the right type and is allowed. Line 15 puts each whole conversation in only one set, so no conversation is in both training and test. Without the limit (CAP) in line 4, the number of combinations is the product of the numbers of allowed values of all the parameters, and it grows very fast. For example, three parameters with 3, 3 and 4 values already give 36 combinations. With the limit, one tool gives at most CAP × n Tier 1 requests. So for T tools, the number of teacher requests is at most CAP × n × T, plus one Tier 2 conversation for each tool. The work grows linearly with the number of tools, O(T). Validation and duplicate removal (with a hash set) are O(N) for N conversations.

**Algorithm 3: evaluation scoring.** This algorithm scores a model on a test set. It gives the metrics that Section 4.6 defines with formulas.

> Algorithm 3 Evaluate(model, test_set)
>
> 1 fn_ok ← 0; exact ← 0; valid ← 0; arg_ok ← 0; arg_total ← 0; times ← \[\]
>
> 2 for each (history, expected) in test_set:
>
> 3 start ← clock(); output ← model.predict(history)
>
> 4 times.append(clock() − start)
>
> 5 arg_total ← arg_total + size(expected.arguments)
>
> 6 predicted ← parse_json(output)
>
> 7 if predicted is invalid or does not follow the schema: continue
>
> 8 valid ← valid + 1
>
> 9 for each (name, value) in expected.arguments:
>
> 10 if Normalize(predicted.arguments\[name\]) = Normalize(value):
>
> 11 arg_ok ← arg_ok + 1
>
> 12 if predicted.name = expected.name:
>
> 13 fn_ok ← fn_ok + 1
>
> 14 if Normalize(predicted.arguments) = Normalize(expected.arguments):
>
> 15 exact ← exact + 1
>
> 16 N ← size(test_set)
>
> 17 return fn_ok / N, arg_ok / arg_total, exact / N, valid / N,
>
> 18 mean(times), percentile_95(times)
>
> \# Normalize: strings in lower case without extra spaces;
>
> \# numbers compared by value (100 = 100.0)

The function returns the function selection accuracy, the argument accuracy, the exact match, the schema validity rate, and the mean and 95th-percentile latency. The normalization in lines 10 and 14 is important. Without it, "Savings" and "savings", or 100 and 100.0, would count as errors, and the score would be unfair. The running time is O(N × a), where N is the number of test samples and a is the number of arguments in a call. In practice, the N model calls take much more time than the comparisons.

## 4.4 Data Management Design

The platform works with a lot of data: function definitions, training examples, trained adapters, test requests and evaluation results. This section explains what data the platform keeps, where it keeps it, how it checks it, and how it protects it. One rule guides the whole design: the real data of the organization, such as account balances, stay in the backend of the organization. The platform keeps only the data that it needs to train and test the model.

### 4.4.1 Data Items

Table 43 lists the main data items, their format, and whether they can contain personal data. Most items are created by the platform itself, so they do not contain personal data. The only exceptions are voice recordings and conversation state, so they get the strictest rules.

| **Data item** | **Content** | **Storage format** | **Personal data?** |
|----|----|----|----|
| Tool registry | Function names, descriptions, parameters, types, allowed values | JSON schema, one version per change | No |
| Seed conversations | Short example conversations written by the developer | JSONL file | No (fake names only) |
| Generated dataset | Synthetic conversations split into train, validation and test sets | JSONL files in a versioned folder | No (synthetic) |
| Human-written test set | Requests written by people with the expected call | JSONL file, kept apart from training data | No |
| Voice recordings | Spoken test requests from volunteers | WAV files | Yes (voice) |
| Adapter | Trained LoRA weights for one organization | Small weight file + settings file | No |
| Evaluation report | Metrics, mistakes and raw model outputs | JSON file per run | No |
| Conversation state | Last messages of one user session, including the request text | Memory only, deleted after the session | Yes (short time) |
| Turn trace and logs | User ID, chosen function, outcome, stage times, errors | Trace for the administrator; log file without request text or audio | Yes (user ID) |

Main data items of the platform

### 4.4.2 Storage Design

We chose simple files instead of a large database server for the platform data. Most items are written once and then only read. A dataset does not change after it is created, and an adapter does not change after training. Files are easy to copy, to version and to share with the team.

- **Datasets** are stored as JSONL files. JSONL means one JSON object per line, so each line is one conversation. Common fine-tuning tools use this format, so we do not need to convert the data.

- **Runs** are stored in versioned folders. Each generation run and each training run gets its own folder with its settings, its input data, its log, its output and its evaluation report. A run never overwrites another run.

- **Adapters** are stored as small weight files next to a settings file. The settings file records the base model, the registry version and the system prompt that was used in training.

The organization keeps its own data in its own systems, and the platform only calls its API for the user. In a later production version, the platform data of Figure 16 can move to a database without changing the design, because the entities and keys are already defined.

### 4.4.3 Data Processing and Validation

Data moves through a fixed life cycle, as shown in Figure 15. First the data are created (schemas, seeds, generated examples and human test requests). Then every item is validated. Valid items are split and stored. After that, the platform trains an adapter, evaluates it on the independent test set, and deploys it. Old versions are archived, and recordings are deleted early.

![Life cycle of the data of one organization](media/image16.png)

*Figure: Life cycle of the data of one organization*

Validation is the most important step, because a wrong training example teaches the model a wrong behavior. Each generated example must pass these checks before it is used:

- **Function check.** The function name exists in the registry, or it is a small-talk intent such as a greeting.

- **Argument check.** Every argument name exists for this function, and there are no extra arguments.

- **Type and value check.** Each value has the right type and is in the list of allowed values.

- **Duplicate check.** Exact duplicates and near-duplicates (the same text after lower-casing and removing punctuation) are removed.

- **Separation check.** The data are split into training, validation and test sets by whole conversation, so no conversation appears in two sets. Human-written test requests are never given to the generator, and paraphrases of training examples are not allowed in the test set.

Examples that fail a check are fixed or removed. The number of removed examples is written in the run log, which gives a simple quality measure for each generation run.

### 4.4.4 Data Integrity and Versioning

An adapter is trained for one exact set of functions. If the organization renames or adds a function later, the old adapter does not know about the change. To catch this problem, the design computes a **schema hash** for each registry version. A hash is a short fingerprint of the text of all function definitions. If one character changes, the hash changes. The hash is saved inside the adapter settings. When the runtime loads an adapter, it compares the saved hash with the hash of the current registry. If they are different, the runtime refuses to load the adapter and asks for retraining. In this way, a schema change (problem P4) is detected instead of failing silently.

### 4.4.5 Privacy, Backup and Recovery

The data design follows the Saudi Personal Data Protection Law (PDPL) \[6\] and the principle of keeping the minimum data:

- **No real customer data in training.** Training data are generated from the function definitions. Names and numbers in examples are invented.

- **Consent for recordings.** Voice recordings for the speech test are collected only after ethics approval, and only from volunteers who agree in writing. The files are stored in the private team folder and deleted after the experiments.

- **Short conversation memory.** The conversation state, including the request text, is kept in memory for one session only and is not written to disk.

- **Logs without content.** The turn trace and the logs keep the user ID (for audit, SR-10), the chosen function, the outcome, the timings and the errors, but not the request text or the audio. They are kept for a defined period and then deleted.

- **Backup.** Datasets, test sets, settings and code are kept in the team's private code repository and in a shared cloud folder, so each has at least two copies. Adapters can be rebuilt from their dataset and settings, so we back up only the deployed adapter and the last good one.

- **Recovery.** If a new adapter is worse than the old one, the administrator deploys the previous adapter version again. Each run has its own folder, so recovery is a simple switch.

### 4.4.6 Entity-Relationship Design

Figure 16 shows the entity-relationship (ER) diagram of the platform data. An **Organization** has many **RegistryVersions**, and each version has many **Tools**, each with many **Parameters**. A **Dataset** belongs to one registry version and may come from one **GenerationRun**; it contains many **Examples**. A **TrainingRun** uses one dataset and one **BaseModel** and produces exactly one **Adapter**. Each adapter is tied to the registry version it was trained for, and it can have many **EvaluationReports**. The independent **TestSet** belongs to the organization and contains many **TestRequests**. Each evaluation report links one adapter with one test set.

![Entity-relationship diagram of the platform data (PK = primary key, FK = foreign key)](media/image17.png)

*Figure: Entity-relationship diagram of the platform data (PK = primary key, FK = foreign key)*

Each entity has a primary key (PK), and relations use foreign keys (FK). The main constraints are: the schema hash is unique; each adapter comes from exactly one training run; and an example belongs to only one split (train, valid or test). Each piece of data is stored only once, which avoids repeated data and update mistakes.

## 4.5 User Interface Design

The platform has two user interfaces for two kinds of users. The **voice widget** is for the end user, such as a bank customer. The **dashboard** is for the developer and the administrator of the platform. This section presents the wireframes of both. A wireframe is a simple drawing of a screen that shows its parts and layout, without final colors or graphics.

### 4.5.1 Voice Widget for End Users

The organization adds the voice widget to its own website or mobile application. Figure 17 shows the wireframe. The user holds the microphone button and speaks. The widget shows what the speech recognizer heard, so the user can see a mistake early. Then it shows and speaks the reply. If a required value is missing, the reply is a short follow-up question. Before a sensitive action, such as a money transfer, the widget shows a confirmation box, and nothing happens until the user says "yes" or presses "Yes, confirm".

![Wireframe of the voice widget inside the website of an organization](media/image18.png)

*Figure: Wireframe of the voice widget inside the website of an organization*

### 4.5.2 Dashboard for Developers and Administrators

The dashboard is a web page with four main pages. They follow the natural order of the work: try the assistant, prepare the data, train, and deploy. Table 44 describes the navigation structure, and Figure 18 shows the wireframe of the training page after a run has finished.

| **Page** | **Main user** | **What the user can do** |
|----|----|----|
| Try the assistant | Developer | Type or speak a request; see the chosen function, the arguments, the outcome and the time of each stage |
| Manage data | Developer | View the registered functions, write example conversations, start data generation, view datasets |
| Train and evaluate | Administrator | Choose a base model and a dataset, start a training run, follow the progress, read the evaluation report |
| Manage adapters | Administrator | Compare adapters, deploy an adapter, or go back to an older one |

Navigation structure of the dashboard

![Wireframe of the dashboard (training page with an evaluation report)](media/image19.png)

*Figure: Wireframe of the dashboard (training page with an evaluation report)*

The evaluation report shows the main metrics as large numbers at the top. Below them are the loss curve, the accuracy of each function, and the most common mistakes with the raw output of the model. This helps the developer to understand why the model fails, for example when two functions are confused. The developer can then improve the function descriptions or the data.

### 4.5.3 Usability Considerations

We follow these usability rules in both interfaces:

- **Clear feedback.** The widget always shows its state: listening, thinking, speaking or error. Users of voice systems get confused when nothing happens on the screen.

- **Short and simple flow.** One button to talk, one question at a time for missing values, and a confirmation only for sensitive actions.

- **Text fallback.** The user can type when the microphone is not available, the place is noisy, or the user cannot speak.

- **Accessibility.** The microphone button is large, it works with the keyboard, and it has a label for screen readers. Replies are both spoken and shown as text, which helps users who cannot hear well.

- **Plain error messages.** Errors are written in simple words, for example "I could not reach the bank right now. Please try again.", and never as technical codes.

- **Arabic later.** The layout uses flexible containers, so a right-to-left (RTL) Arabic version can be added if the optional Arabic direction is added.

## 4.6 AI Model and Evaluation Design

This section describes the intelligent part of the platform and how we will evaluate it. It answers the midterm comment that asked for more detail about the methodology, the comparison between prompt-only and LoRA, and the metrics.

### 4.6.1 Base Model Selection

A base model must be small enough to run on normal hardware, and it must have an open license and an instruction-tuned (chat) version. We plan to use small open models from about 135 million to a few billion parameters, such as the SmolLM2 \[18\] and Qwen3 \[44\] families. The smallest model is the main baseline because it is the cheapest choice. If a model of this size works well for one organization, the cost argument of the project is strong. The larger models show how much accuracy we gain for the extra cost.

### 4.6.2 Adaptation Design with LoRA

We adapt each base model with LoRA \[15\]. LoRA keeps the original weight matrix W0 frozen and learns a small update made from two thin matrices, as shown in Figure 19:

*W = W0 + (α / r) · B · A, where B has size d × r, A has size r × k, and r is much smaller than d and k*

![Low-rank adaptation (LoRA): only the small matrices A and B are trained](media/image20.png)

*Figure: Low-rank adaptation (LoRA): only the small matrices A and B are trained*

Here r is the rank and α is a scaling factor. Only A and B are trained, so the number of trained values is very small compared with the full model. For a platform with many organizations, this means one shared base model plus one small adapter file for each organization. This is the main reason we chose LoRA. For the larger models, we will use QLoRA \[45\], which stores the frozen base model in a compressed form, so the model can be trained on one small GPU. The learning rate is the most important setting of LoRA \[19\], so we will tune it on the validation set.

### 4.6.3 Training Data Generation Design

Organizations do not have labeled examples, so the platform generates them from the function definitions (problem P1). Figure 20 shows the steps. The platform can use any large language model as the teacher.

![Steps of the training data generation](media/image21.png)

*Figure: Steps of the training data generation*

The generation has tiers, so an organization can start cheap and add effort later:

- **Tier 1:** for each function, the platform lists the combinations of its allowed values (with a limit for functions with many values), and the teacher writes user requests for each one.

- **Tier 2:** the teacher spreads the arguments over 2–4 user turns, to teach follow-up questions for missing values.

- **Tiers 3 and 4:** hand-written example conversations from the developer, or a ready template for a common domain such as banking.

The data also include difficult cases: similar functions, recognition errors, and greetings that must not call a backend function. Every example then passes the checks of Section 4.4.3.

Using a large model to make the data has a risk. If the same model, or a related one, also judges the results, the judgment is biased toward it. This is called preference leakage \[12\]. So the final test set is written by people, automatic schema checks do most of the validation, and any LLM judge comes from a different model family than the teacher.

### 4.6.4 Evaluation Plan

The most important question is whether LoRA adaptation is better than prompting only (RQ1). Table 45 shows the three methods that we will compare.

| **Method** | **What the model receives** | **Training** |
|----|----|----|
| Prompt-only | System prompt + JSON schemas of all functions + conversation | None |
| Few-shot | Same as prompt-only + 3 fixed example requests with their correct calls | None |
| LoRA | System prompt + conversation (the functions are learned in the adapter) | LoRA on generated data |

Methods compared in the evaluation

To make the comparison fair, all three methods use the same base model, the same function definitions, the same test requests and the same greedy decoding. The only difference is the method. We report the training cost of LoRA next to its accuracy, because prompt-only has no training cost. For RQ2, we will train LoRA with several amounts of generated data per function. For RQ3, we will compare text input with spoken input. A Saudi-dialect speech test is optional.

The test set is written by people and is never used for training or data generation. It will have at least 20 requests for each function, including similar functions, missing values and requests that must not call a function.

### 4.6.5 Evaluation Metrics

The output of the model is a structured function call, so we can score it automatically. Let N be the number of test requests, f_i the correct function of request i, a_i its correct arguments, and f̂\_i and â_i the predicted ones. The term 1\[·\] equals 1 when the condition is true and 0 otherwise.

*Function accuracy = (1/N) · Σ 1\[f̂\_i = f_i\] × 100%*

*Exact match = (1/N) · Σ 1\[f̂\_i = f_i and â_i = a_i\] × 100%*

*Schema validity rate = (outputs that are valid JSON and follow the schema) / N × 100%*

*WER = (S + D + I) / N_words*

*Latency: mean = (1/N) · Σ t_i, and p95 = the time under which 95% of the requests finish*

In WER (word error rate), S, D and I are the substituted, deleted and inserted words, and N_words is the number of words in the correct text. We also report argument accuracy, which is the share of expected argument values that the model predicts correctly. Missing-slot handling is the share of requests with a missing value where the system asks the user instead of guessing. Exact match is our main metric, because a call is only useful when the function and all arguments are correct.

The test sets are small, so we will report a 95% Wilson confidence interval \[46\] for each accuracy. To compare two methods on the same requests, such as prompt-only and LoRA, we will use McNemar's test \[47\].

## 4.7 Preliminary Prototype (MVP) and Design Validation

Before the course, we built a preliminary prototype (MVP) of the platform. It started from the open-source "VoiceTeller" banking demo of Distil Labs, and it works with a simulated bank. It runs the voice loop and the train-and-evaluate steps for one organization. We use it only as evidence that the design is possible, not as a result of this semester. Table 46 shows its first measurements.

| **Version** | **Function accuracy (95% CI)** | **Exact match (95% CI)** | **Model latency (mean)** |
|----|----|----|----|
| 16-bit model | 99.5% (97.2–99.9) | 97.0% (93.6–98.6) | 112 ms |
| 4-bit model | 89.5% (84.5–93.0) | 63.0% (56.1–69.4) | 86 ms |
| Full voice turn (16-bit, warm) | ASR 106 ms + model 103 ms + TTS 200 ms ≈ 0.41 s | With audio decoding and the backend call: about 0.44 s |  |

First measurements of the MVP (SmolLM2-135M + LoRA, 200 synthetic test samples)

These numbers must be read carefully. The test samples were made by the same generator as the training data, so they are an upper bound and not the real accuracy. The human-written test set of Section 4.6.4 will give the real numbers in ARTI 521. Still, the MVP confirms two design choices. First, 4-bit compression saves only 26 ms but loses 34 points of exact match, so for a 135M model we keep 16-bit weights. Second, the midterm reported about 59% function accuracy. The model was served with a different system prompt than in training. With the same chat format, the same model reaches 99.5% function accuracy (97.0% exact match). This is why the design uses one chat format for training, evaluation and serving.

Not built yet: the schema-hash check, the evaluation gate, the confirmation of sensitive actions, serving many organizations, login on the management side, and Arabic support. These parts of the design are planned for ARTI 521.

# Conclusion and Next Steps

## Project Summary

In this report, we presented the first semester of our graduation project. The problem is how to adapt a small language model automatically to the functions of one organization, using only the function definitions, so that a voice assistant can call the correct function with the correct arguments at a low cost. Large models can do this task, but they are expensive and they send personal data outside the organization. Small models are cheap and private, but they need adaptation, and most organizations do not have labeled data for it.

Our proposed solution is a platform with four steps. First, the organization registers its functions with the SDK. Second, the platform generates and checks training data from the definitions. Third, it trains one LoRA adapter for the organization on a shared base model. Fourth, it tests the adapter on independent requests written by people and then serves it in a voice assistant. In the assistant, the model only chooses the function and its arguments. Fixed templates write the answers, and sensitive actions need a confirmation.

This semester, we reviewed the literature and compared the closest studies (Chapter 1), planned the project (Chapter 2), wrote the requirements (Chapter 3) and designed the platform and its evaluation plan (Chapter 4). Table 47 shows the status of each objective at the end of ARTI 511.

| **ID** | **Objective** | **Status** | **Evidence** |
|----|----|----|----|
| O1 | Literature review and research gap | Achieved | 34 sources reviewed, compared and summarized; gap and RQ1–RQ3 stated (Sections 1.7–1.9) |
| O2 | Requirements and design | Achieved | Functional, non-functional and security requirements (Chapter 3); architecture, UML models, data, UI and evaluation plan (Chapter 4) |
| O3 | Adaptation pipeline for two simulated organizations | Partly achieved | The preliminary prototype (MVP) covers the pipeline for one simulated bank (Section 4.7); the second organization is planned for ARTI 521 |
| O4 | Independent human-written test set | ARTI 521 – planned | Moved to ARTI 521 because the deadline of this report was earlier than planned (Sections 2.4.3 and 2.6) |
| O5 | Prompt-only vs few-shot vs LoRA comparison | ARTI 521 – planned | The evaluation plan is ready (Section 4.6) |
| O6 | Effect of speech and full-turn latency | ARTI 521 – planned | Note: the MVP already gives early evidence for latency (about 0.44 s per turn) |
| O7 | Final report and research paper | ARTI 521 – planned | The publication plan is in Appendix B |

Status of the project objectives at the end of ARTI 511

## Main Findings

The most important findings of this semester are:

- **Technical.** The literature shows that small models can reach the accuracy of much larger models after they are adapted to a fixed set of functions \[5\], \[14\]. Standard LoRA is enough when the learning rate is tuned \[19\], so we do not need a complex new method. Our MVP shows that the idea can work. The model was trained on a cloud GPU, and the model and the voice loop run on a normal laptop. A 135-million-parameter model reached 97% exact match on generated test data, and a full voice turn took about 0.44 s.

- **Evaluation.** Results on clean or generated test data look better than results on real user requests \[5\], \[38\], \[39\]. Also, a judge model related to the generator is biased \[12\]. This is why our design uses an independent, human-written test set and treats the MVP numbers only as an upper bound.

- **Design.** Small details can change the results a lot. The midterm reported about 59% function accuracy for the MVP model. The model was served with a different system prompt than in training. With the same chat format, the same model reaches 99.5% function accuracy (97.0% exact match). This is why the design uses one shared chat format for training, evaluation and serving.

- **Trade-offs.** The 4-bit model was only 26 ms faster than the 16-bit model, but its exact match dropped from 97% to 63%. For our task, the full-precision small model is the better choice.

- **Business and privacy.** A small model with one adapter for each organization can run inside the organization. This helps organizations follow the Saudi PDPL \[6\], and the cost per request is low.

- **Management.** The final deadline came earlier than we planned. Our risk plan already listed this risk, so we moved the pilot experiments to ARTI 521 and kept the quality of the documents.

## Contributions

The expected contributions of the completed project are:

- **Empirical:** a controlled comparison of prompt-only, few-shot and LoRA adaptation of small models on the functions of new organizations, with different amounts of generated data and an independent human-written test set.

- **Method:** automatic generation and validation of training data from function definitions, covering all functions, parameter values, missing arguments and similar functions.

- **System:** a reproducible platform from function registration to a voice assistant, with a clear design that keeps the model as a router and the answers deterministic.

- **Voice:** a measurement of how speech recognition errors affect a small adapted model (optionally also for Saudi-dialect speech).

## Limitations

The current work has these limitations:

- All results so far come from the MVP and from test data made by the same generator as the training data. We have no independent results yet.

- The MVP covers one simulated organization (a bank). The platform has not been tested with a real organization or real user data.

- Multi-organization adapter serving, login on the management side and the confirmation of sensitive actions are designed but not built yet.

- The compute budget limits the size of the models and the number of training runs.

- The human-written test set will be small, so the confidence intervals will be wide.

## Next Steps (ARTI 521)

In ARTI 521, we will follow the plan in Section 2.4 and the evaluation plan in Section 4.6:

- Write the independent test set, with at least 20 requests per function and with missing-argument and similar-function cases (O4).

- Compare prompt-only, few-shot and LoRA models on this test set, with different amounts of generated data (O5).

- Add a second simulated organization (a university) and test the pipeline after the functions change (O3).

- Measure the effect of speech on accuracy and the full-turn latency (O6). A small Saudi-dialect speech test is optional, if time and data allow.

- Build the missing security and multi-organization features from Chapter 3.

- Write the implementation, testing and user manual chapters, and a paper draft (O7).

## Future Enhancements

After the graduation project, the platform can be improved in these ways:

- Full Arabic and Saudi-dialect support, with a multilingual base model.

- Large-scale serving: many organizations and many users at the same time, beyond the two organizations of this project.

- Support requests that need more than one function in the same turn.

# References

\[1\] C. Qu et al., “Tool learning with large language models: A survey,” arXiv preprint arXiv:2405.17935, 2024. \[Online\]. Available: https://arxiv.org/abs/2405.17935

\[2\] P. Belcak et al., “Small language models are the future of agentic AI,” arXiv preprint arXiv:2506.02153, 2025. \[Online\]. Available: https://arxiv.org/abs/2506.02153

\[3\] R. Sharma et al., “Small language models for agentic systems: A survey of architectures, capabilities, and deployment trade offs,” arXiv preprint arXiv:2510.03847, 2025. \[Online\]. Available: https://arxiv.org/abs/2510.03847

\[4\] I. Kavathekar et al., “Small models, big tasks: An exploratory empirical study on small language models for function calling,” arXiv preprint arXiv:2504.19277, 2025. \[Online\]. Available: https://arxiv.org/abs/2504.19277

\[5\] L. E. Erdogan et al., “TinyAgent: Function calling at the edge,” arXiv preprint arXiv:2409.00608, 2024. \[Online\]. Available: https://arxiv.org/abs/2409.00608

\[6\] Herbert Smith Freehills Kramer, “Saudi Arabia’s Personal Data Protection Law: What you need to know,” Nov. 2023. \[Online\]. Available: https://www.hsfkramer.com/insights/2023-11/saudi-arabias-personal-data-protection-law-%E2%80%93-what-you-need-to-know

\[7\] IEEE Recommended Practice for Software Requirements Specifications, IEEE Std 830-1998, 1998.

\[8\] IEEE Standard for Information Technology—Systems Design—Software Design Descriptions, IEEE Std 1016-2009, 2009.

\[9\] Association for Computing Machinery, "ACM Code of Ethics and Professional Conduct," 2018. \[Online\]. Available: https://www.acm.org/code-of-ethics

\[10\] Distil Labs (J. Golebiowski), "VoiceTeller: A low-latency banking voice assistant with a fine-tuned small language model," open-source GitHub repository, Feb. 2026.

\[11\] J. Sneh et al., “ToolTweak: An attack on tool selection in LLM-based agents,” arXiv preprint arXiv:2510.02554, 2025. \[Online\]. Available: https://arxiv.org/abs/2510.02554

\[12\] D. Li et al., “Preference leakage: A contamination problem in LLM-as-a-judge,” arXiv preprint arXiv:2502.01534, 2025. \[Online\]. Available: https://arxiv.org/abs/2502.01534

\[13\] Systems and Software Engineering — Systems and Software Quality Requirements and Evaluation (SQuaRE) — System and Software Quality Models, ISO/IEC 25010:2011, ISO/IEC, 2011.

\[14\] P. Jhandi et al., “Small language models for efficient agentic tool calling: Outperforming large models with targeted fine-tuning,” arXiv preprint arXiv:2512.15943, 2025. \[Online\]. Available: https://arxiv.org/abs/2512.15943

\[15\] E. J. Hu et al., “LoRA: Low-rank adaptation of large language models,” arXiv preprint arXiv:2106.09685, 2021. \[Online\]. Available: https://arxiv.org/abs/2106.09685

\[16\] T. Chiba et al., “Talk2Agent: Benchmarking voice interfaces for text agents,” arXiv preprint arXiv:2609.38867, 2026. \[Online\]. Available: https://arxiv.org/abs/2609.38867

\[17\] T. Schick et al., “Toolformer: Language models can teach themselves to use tools,” arXiv preprint arXiv:2302.04761, 2023. \[Online\]. Available: https://arxiv.org/abs/2302.04761

\[18\] L. Ben Allal et al., “SmolLM2: When smol goes big — Data-centric training of a small language model,” arXiv preprint arXiv:2502.02737, 2025. \[Online\]. Available: https://arxiv.org/abs/2502.02737

\[19\] Y.-A. Lee et al., “Learning rate matters: Vanilla LoRA may suffice for LLM fine-tuning,” arXiv preprint arXiv:2602.04998, 2026. \[Online\]. Available: https://arxiv.org/abs/2602.04998

\[20\] Y. S. Khiabani et al., “Optimizing small language models for in-vehicle function-calling,” arXiv preprint arXiv:2501.02342, 2025. \[Online\]. Available: https://arxiv.org/abs/2501.02342

\[21\] Y. Shemla et al., “Internalizing tool knowledge in small language models via QLoRA fine-tuning,” arXiv preprint arXiv:2605.17774, 2026. \[Online\]. Available: https://arxiv.org/abs/2605.17774

\[22\] H. Dang et al., “Improving large language models function calling and interpretability via guided-structured templates,” arXiv preprint arXiv:2509.18076, 2025. \[Online\]. Available: https://arxiv.org/abs/2509.18076

\[23\] K. Kubrak et al., “Arabic prompts with English tools: A benchmark,” arXiv preprint arXiv:2601.05101, 2026. \[Online\]. Available: https://arxiv.org/abs/2601.05101

\[24\] Z. Zhang et al., “Enhancing tool calling in LLMs with the international tool calling dataset,” arXiv preprint arXiv:2603.05515, 2026. \[Online\]. Available: https://arxiv.org/abs/2603.05515

\[25\] A. Ersoy, E. Altinisik, K. M. Darwish, and H. T. Sencar, “Tool calling for Arabic LLMs: Data strategies and instruction tuning,” in Proc. 3rd Arabic Natural Language Processing Conf. (ArabicNLP), Suzhou, China, 2025, pp. 347–358.

\[26\] O. Nacar et al., “From language to action in Arabic: Reliable structured tool calling via data-centric fine-tuning,” arXiv preprint arXiv:2603.16901, 2026. \[Online\]. Available: https://arxiv.org/abs/2603.16901

\[27\] R. Pahwa et al., “Audio2Tool: Speak, call, act — A dataset for benchmarking speech tool use,” arXiv preprint arXiv:2604.22821, 2026. \[Online\]. Available: https://arxiv.org/abs/2604.22821

\[28\] M. T. R. Laskar et al., “From text to voice: A reproducible and verifiable framework for evaluating tool calling LLM agents,” arXiv preprint arXiv:2605.15104, 2026. \[Online\]. Available: https://arxiv.org/abs/2605.15104

\[29\] B. Gerazov et al., “Arabic ASR on the SADA large-scale Arabic speech corpus with transformer-based models,” arXiv preprint arXiv:2508.12968, 2025. \[Online\]. Available: https://arxiv.org/abs/2508.12968

\[30\] Z. Shen et al., “EdgeLoRA: An efficient multi-tenant LLM serving system on edge devices,” arXiv preprint arXiv:2507.01438, 2025. \[Online\]. Available: https://arxiv.org/abs/2507.01438

\[31\] Z. Liu et al., “APIGen: Automated pipeline for generating verifiable and diverse function-calling datasets,” arXiv preprint arXiv:2406.18518, 2024. \[Online\]. Available: https://arxiv.org/abs/2406.18518

\[32\] W. Liu et al., “ToolACE: Winning the points of LLM function calling,” arXiv preprint arXiv:2409.00920, 2024. \[Online\]. Available: https://arxiv.org/abs/2409.00920

\[33\] D. Greenstein et al., “Linguistic and argument diversity in synthetic data for function-calling agents,” arXiv preprint arXiv:2601.17829, 2026. \[Online\]. Available: https://arxiv.org/abs/2601.17829

\[34\] H.-X. Xu et al., “GenesisFunc: Multi-agent data generation for accurate and generalizable function-calling,” arXiv preprint arXiv:2605.28835, 2026. \[Online\]. Available: https://arxiv.org/abs/2605.28835

\[35\] R. Khedar et al., “State-grounded multi-agent synthetic data generation for tool-augmented LLMs,” arXiv preprint arXiv:2606.16307, 2026. \[Online\]. Available: https://arxiv.org/abs/2606.16307

\[36\] S. G. Patil et al., “The Berkeley Function Calling Leaderboard (BFCL): From tool use to agentic evaluation of large language models,” in Proc. 42nd Int. Conf. Mach. Learn. (ICML), PMLR, vol. 267, 2025.

\[37\] C. Chen et al., “ACEBench: Who wins the match point in tool usage?,” arXiv preprint arXiv:2501.12851, 2025. \[Online\]. Available: https://arxiv.org/abs/2501.12851

\[38\] P. Yu et al., “Benchmarking LLM tool-use in the wild,” arXiv preprint arXiv:2604.06185, 2026. \[Online\]. Available: https://arxiv.org/abs/2604.06185

\[39\] A. Gupta et al., “ReliabilityBench: Evaluating LLM agent reliability under production-like stress conditions,” arXiv preprint arXiv:2601.06112, 2026. \[Online\]. Available: https://arxiv.org/abs/2601.06112

\[40\] Google Cloud, "Dialogflow ES documentation," \[Online\]. Available: https://cloud.google.com/dialogflow/es/docs

\[41\] Amazon Web Services, "Amazon Lex V2 developer guide," \[Online\]. Available: https://docs.aws.amazon.com/lexv2/latest/dg/what-is.html

\[42\] T. Bocklisch, J. Faulkner, N. Pawlowski, and A. Nichol, "Rasa: Open source language understanding and dialogue management," arXiv preprint arXiv:1712.05181, 2017. \[Online\]. Available: https://arxiv.org/abs/1712.05181

\[43\] Systems and Software Engineering — Life Cycle Processes — Project Management, ISO/IEC/IEEE 16326:2019, ISO/IEC/IEEE, 2019.

\[44\] A. Yang et al., "Qwen3 technical report," arXiv preprint arXiv:2505.09388, 2025. \[Online\]. Available: https://arxiv.org/abs/2505.09388

\[45\] T. Dettmers, A. Pagnoni, A. Holtzman, and L. Zettlemoyer, "QLoRA: Efficient finetuning of quantized LLMs," in Advances in Neural Information Processing Systems (NeurIPS), vol. 36, 2023.

\[46\] E. B. Wilson, "Probable inference, the law of succession, and statistical inference," Journal of the American Statistical Association, vol. 22, no. 158, pp. 209–212, 1927.

\[47\] Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," Psychometrika, vol. 12, no. 2, pp. 153–157, 1947.

# Appendix A: Response to the Midterm Feedback

The two evaluators gave us comments on the midterm report. Table 48 lists each comment, what we changed and where the change is in this report.

| **Evaluator** | **Comment** | **What we changed** | **Where** |
|----|----|----|----|
| Dr. Areej Buker | Some information is in the wrong chapter; methodology appears in the introduction and the literature review | Chapter 1 now covers only the problem, objectives, context and literature. The design and the evaluation plan are in Chapter 4. The MVP is described in detail only in Section 4.7 | Chapter 1; Sections 4.6 and 4.7 |
| Dr. Areej Buker | Revise the project objectives and scope first | Seven measurable objectives with outputs, success measures and status; clear in-scope and out-of-scope lists and limitations | Section 1.2 |
| Dr. Aftab Khan | Make the abstract and the problem statement clearer | The abstract and Section 1.1 now state the main problem in one sentence, then the proposed solution and the expected contribution | Abstract; Section 1.1 |
| Dr. Aftab Khan | Compare related studies and discuss their limitations | One comparison table of the closest studies with a limitations column, and a comparison of solution approaches | Section 1.8 |
| Dr. Aftab Khan | Explain the research gap and what makes the project different | Gap table with evidence and our response, and a short statement of what is different | Section 1.9 |
| Dr. Aftab Khan | More detail on the methodology, especially prompt-only vs LoRA | A table of the compared methods (prompt-only, few-shot, LoRA), what stays the same in the comparison, and the test set | Section 4.6.4 |
| Dr. Aftab Khan | Clarify the metrics and the scope; check consistency and formatting | Metrics with formulas, confidence intervals and a significance test; scope in Section 1.2.3; the report follows the department template | Sections 1.2.3, 4.6.4, 4.6.5 |

Midterm comments and our changes

# Appendix B: Publication Plan

Our university asks graduation projects to work toward a publication. We plan to write one research paper from the results of ARTI 521. Table 49 shows the plan. The final venue will be chosen with the supervisor.

| **Item** | **Plan** |
|----|----|
| Working title | Adapting Small Language Models to Organization-Specific Function Calling from Tool Definitions Only |
| Main contribution | Controlled study of prompt-only, few-shot and LoRA adaptation of small models on new organizations, with an independent human-written test set |
| Research questions | RQ1, RQ2 and RQ3 (Section 1.9) |
| Data | Function definitions of two simulated organizations, generated training data, human-written test requests, voice recordings collected with consent |
| Main results to report | Function accuracy, exact match, schema validity, latency, model size and training cost, with 95% confidence intervals and McNemar's test |
| Target venues (candidates) | An Arabic NLP workshop (for example, ArabicNLP), an IEEE conference on AI or speech, or an IEEE journal such as IEEE Access |
| Timeline | Experiments in February–April 2027; first draft in April 2027; review by the supervisor in May 2027 |
| Paper sections | Introduction; related work; platform and data generation; experimental setup; results; discussion and limitations; conclusion |

Plan for the research paper

# Appendix C: AI-Usage Declaration

Following Section 5 of the graduation project guidelines and the IAU AI policy, Table 50 lists the AI tools that we used, what we used them for and what we checked. The team is responsible for all the content of this report. We will also submit the Academic Integrity and AI Usage form, as the guidelines ask.

| **Tool** | **What we used it for** | **Date** | **What we verified** | **Sources used** |
|----|----|----|----|----|
| Claude (Anthropic), in Claude Code | Planning the report against the rubrics and the template; drafting and editing the text in simple English; drawing the diagrams; building the Word file | 06/12/2026 | Every number against our measurements and the midterm; every claim against what the MVP really does; the structure against the template and the rubrics | Our midterm report, the MVP code and its documents, the course template, guidance and rubrics |

AI-usage declaration

# Appendix D: Example of the Training Data

The training data is a list of conversations. In each assistant turn, the model writes only a function call in JSON. The first example is a simple request:

> {"messages": \[
>
> {"role": "system", "content": "You are a voice assistant for BankCo. ..."},
>
> {"role": "user", "content": "how much money do i have in my savings"},
>
> {"role": "assistant",
>
> "content": "{\\name\\: \\check_balance\\,
>
> \\arguments\\: {\\account_type\\: \\savings\\}}"}
>
> \]}

The second example shows a request with a missing argument. The model calls the function with the values that the user said. The orchestrator sees that a required value is missing and asks the user. Then the model completes the call:

> User: transfer 100 dollars to savings
>
> Model: {"name": "transfer_money",
>
> "arguments": {"amount": 100, "to_account": "savings"}}
>
> System: Which account should I transfer the money from?
>
> User: from checking
>
> Model: {"name": "transfer_money",
>
> "arguments": {"amount": 100, "from_account": "checking",
>
> "to_account": "savings"}}

The training data should also include examples with speech recognition errors. For example, for "what is my chicken balance", the correct output is still check_balance with account_type = checking.
