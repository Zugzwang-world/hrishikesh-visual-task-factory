# Hackathon checklist

Everything the organizers asked for, with evidence. Tick a row when the evidence exists.

## Official problem statement

| ID | Requirement | Evidence | Done |
| --- | --- | --- | --- |
| C01 | An image family and a visual-understanding problem with real practical impact | BRIEF.md; [the deck](../slides/vtf_deck.pdf) 2 and 3 (robots act on VLM answers; the 2D-shortcut trap means a wrong grasp; why 3D) | [x] |
| C02 | Automated pipeline that generates synthetic images, questions and verifiable reference answers | vtf generate, render, validate: stage 2 run of 20 scenes, 83 tasks ([contact sheet](../media/stage2_contact_sheet.png)); stage 3 run of 300 scenes x 3 cameras, 3,181 tasks ([contact sheet v2](../media/contact_sheet_v2.jpg), [dataset report](../reports/v1/index.html)) | [x] |
| C03 | Explain the application, why errors matter, and how the synthetic examples represent its visual challenges | [README](../../README.md) (robot workcell, why a 2D-shortcut answer means a wrong grasp, three cameras, difficulty controls); [the deck](../slides/vtf_deck.pdf) 2, 3, 6 and 9; a real photo of layout H1 with its scene rebuilt as placed, exact answers and sim to real ([real_h1.md](../twins/real_h1.md), slide 9, Explorer ?pack=real) | [x] |
| C04 | Each task requires visual understanding | G5: Sonnet with no image 15% vs 25% prior-only on the v1 run; rebalanced answer distributions ([dataset report](../reports/v1/index.html)) | [x] |
| C05 | Each image holds enough evidence to answer | G3 99.5% pass on 3,653 v1 candidates; rule A in [spec/families.md](../../spec/families.md); zones fully in frame; scorer names only visible objects ([dataset report](../reports/v1/index.html)) | [x] |
| C06 | A reliable method for checking answers | Typed scorer (exact object, set, count and yes/no; distances within a tolerance set by the visible grid; unparseable counts wrong), described in [EVAL_PROTOCOL.md](../EVAL_PROTOCOL.md); fake-oracle scores 112 of 112 in the quickstart (the scorer check) | [x] |
| C07 | Reference answers established and validated independently of the evaluated model | G1 100% (programs on the scene file) and G2 95.4% (independent recompute from rendered pixels) on the v1 run; G6 twins 484 of 484 changed answer; no model in any gate ([dataset report](../reports/v1/index.html)); [VALIDATION.md](../VALIDATION.md) | [x] |
| C08 | Frontier models evaluated, strengths and weaknesses reported | Claude models only (founder decision 25 Nov; other providers only if judges ask): [findings.md](../reports/v1/findings.md) (Haiku 5.5 high, Sonnet 5.5 high, Opus 5.5 high and xhigh on the same 1,567 tasks: 2D-shortcut gap, breaking points, counterfactual twins) and [risk_cards.md](../reports/v1/risk_cards.md) (one column per setting: risk, severity, triggers, rule-based error types, examples, mitigation); findings speak only about the Claude models we tested | [x] |

## Judging criteria

| ID | Criterion | Evidence | Done |
| --- | --- | --- | --- |
| J1 | Working, repeatable implementation (25%) | `uv run vtf quickstart`: a fresh clone runs end to end in 4 min 15 s and matches another checkout byte for byte in scene files, masks, depth, task IDs and answers ([quickstart_check.md](../reports/quickstart_check.md)); [verify showcase](../reports/v1/verify_showcase.md): three frozen v1 scenes re-sampled and re-rendered, truth exact (scene files, settled poses, masks, depth, 39 answers, G7 hashes), images near-exact; the three-scene fix re-validated 261 scenes identically ([v1_1_check_diff.json](../reports/v1/v1_1_check_diff.json)) | [x] |
| J2 | Validity and validation evidence (25%) | [VALIDATION.md](../VALIDATION.md): gates G1 to G7 on every task with the v1 funnel ([dataset report](../reports/v1/index.html)); G8 proven on the digital twins ([g8_digital_check.md](../twins/g8_digital_check.md): 36 of 36 pass, 3 of 3 misplaced rejected). The founder's blind audit is done (1 Dec): 73% blind against 54 to 66% for the Claude models, every miss traced to its cause, two bugs found and fixed for new runs, headline robust ([VALIDATION.md](../VALIDATION.md#founder-blind-audit), [human_vs_models.md](../reports/v1/human_vs_models.md), [audit_robustness.md](../reports/v1/audit_robustness.md)). A real photo of H1 (3 Dec): G8 against its twin rebuilt as placed, 5 exact tasks, sim to real 20 of 20 on the photo and 19 of 20 on the renders, no clean trap on the real table and none shown ([real_h1.md](../twins/real_h1.md)); distance and free-space questions state the scale from programs 0.3.0, and the re-ask of v1 with it is in [scale_stated.md](../reports/v1/scale_stated.md); hero layouts for the physical-twin trap in [trap_check.md](../twins/trap_check.md) Tonight (VTF-13): the validation matrix on five sets ([validation_matrix.md](../reports/validation_matrix.md)) and mutation testing ([mutation.md](../reports/mutation.md)); [VALIDATION_EVIDENCE.md](../VALIDATION_EVIDENCE.md) | [x] |
| J3 | Meaningful variation (20%) | 12 families x 3 cameras and the coverage matrix ([dataset report](../reports/v1/index.html)); the difficulty controls move model accuracy ([findings.md](../reports/v1/findings.md) section 5, [chart](../media/breaking_point.png)): evidence under 60% visible costs every Claude setting 10 to 13 points, odds x0.73 to x0.83 per 10 more objects, a harsh camera costs Sonnet and Opus 12 to 16 points; counterfactual twins change one object and the answer (G6, 484 pairs) | [x] |
| J4 | Originality and engineering judgment (15%) | [ARCHITECTURE.md](../ARCHITECTURE.md) (packs, contracts, pipeline, where each gate sits); two independent answer computations (G2); counterfactual twins with a model finding ([findings.md](../reports/v1/findings.md) section 6); the 2D-shortcut conflict flag and its finding; the verify check caught a renderer material bug and it is disclosed ([verify_showcase.md](../reports/v1/verify_showcase.md)) | [x] |
| J5 | Practical impact and communication (15%) | The guided site (VTF-12): https://vtf-task-explorer.vercel.app tells the story in ten chapters a stranger can walk alone with the right arrow, every number from a file, a hood with the technical diagrams at every stop, and https://vtf-task-explorer.vercel.app/judges/ maps every ask and criterion to its proof; the Task Explorer at /explore/; robot cost per 100 picks ([robot_cost.md](../reports/improvements/robot_cost.md)); [the deck](../slides/vtf_deck.pdf); [judge Q&A](../QA.md); the site's gate in [docs/reports/site/](../reports/site/); the film at /film/ | [x] |

## Submission form

| ID | Item | Evidence | Done |
| --- | --- | --- | --- |
| S1 | Public GitHub repo link | Repo URL: [Zugzwang-world/hrishikesh-visual-task-factory](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory) | [x] |
| S2 | Documentation | [README](../../README.md), [ARCHITECTURE](../ARCHITECTURE.md), [VALIDATION](../VALIDATION.md), [EVAL_PROTOCOL](../EVAL_PROTOCOL.md) | [x] |
| S3 | Working prototype | Quickstart runs from a fresh clone ([quickstart_check.md](../reports/quickstart_check.md)); Task Explorer live (https://vtf-task-explorer.vercel.app, v1 with all Claude models); dataset on [Hugging Face](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory) | [x] |
| S4 | Demo video link | The film (VTF-12, 2:57, unchanged: SHA-256 in [lock/gate.json](../reports/lock/gate.json)) plays at https://vtf-task-explorer.vercel.app/film/ (a web-sized copy); that address is the form's Demo Video Link until the founder uploads the film to YouTube and adds its link to docs/submission_inputs.json | [x] |
| S5 | Slides on the mandatory template | [docs/slides/vtf_deck.pdf](../slides/vtf_deck.pdf): 19 pages on the organizers' template, every section in order, under 1 MB (the form takes 5 MB), selectable text, fonts embedded, every link answering; served at https://vtf-task-explorer.vercel.app/deck.pdf and attached to the v1.1-submission release; notes in [notes.md](../slides/notes.md) | [x] |
| S6 | Prototype brief and technology stack (form text) | [docs/submission.md](../submission.md): every field's exact text, generated from the tokens by `scripts/form_texts.py`, whose `--check` holds the brief and the stack under 1,000 characters (the form allows 1,024) | [x] |

## Improvement sprint evidence

| ID | Criterion | Evidence | Done |
| --- | --- | --- | --- |
| I1 | Explain why errors matter in the real application (P31) | [robot_cost.md](../reports/improvements/robot_cost.md) and [chart](../media/robot_cost.png): a robot following the Claude models we tested makes 25 to 27 wrong grasps in 100 picks, 39 to 64 on trap tasks; README section "What a wrong answer costs a robot" | [x] |
| I2 | Repeatable: judges can rerun it (P32) | [rerun workflow](../../.github/workflows/rerun.yml), [first run](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46633525367) green: fake oracle 100% of 103, verify ALL MATCH; Linux matches the Mac in scene files, settled scenes, task IDs and answers, not in masks and depth ([rerun.md](../reports/improvements/rerun.md)); README badge | [x] |
| I3 | A repeatable system, not a dataset; test frontier models and report their weaknesses; variation in what is tested (P30) | `vtf hunt` ([hunt.md](../reports/improvements/hunt.md), [chart](../media/hunt_mode.png), [hard cases](../media/hunt_hard_cases.jpg)): the factory makes a hard split by geometry alone, 3.4 times as many trap tasks per scene; the Claude models we tested score 3 to 6% on its nearest-to-gripper traps; their trap accuracy was predicted before rendering and landed inside the interval for all three settings; Explorer pack ?pack=hard (live after the freeze deploys) | [x] |

## The organizers' written guide (published 4 Dec; brief VTF-13)

From [the guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit). We are Track 2, "Visual Problem & Model Evaluation" (the form's "Visual Task Factory"). Every row is also on the judges' page with a way to check it.

| ID | The guide asks | Evidence | Done |
| --- | --- | --- | --- |
| G01 | Track 2: our own image family, and a visual problem with practical impact | [TECHNICAL_EXPLANATION.md](../TECHNICAL_EXPLANATION.md) (first paragraph); [robot_cost.md](../reports/improvements/robot_cost.md) | [x] |
| G02 | Track 2: the pipeline, the task outputs, and findings on model strengths and weaknesses | [ARCHITECTURE.md](../ARCHITECTURE.md); the dataset on Hugging Face; [findings.md](../reports/v1/findings.md) and [risk_cards.md](../reports/v1/risk_cards.md); strengths named on the deck (slide 16) and the judges' page | [x] |
| G03 | Runnable source code: a clean repository with complete setup and execution instructions | README first screen and [Quickstart](../../README.md#quickstart): two Docker commands, or uv and Blender; [docker.md](../reports/docker.md) | [x] |
| G04 | Sample outputs: generated tasks and model evaluation findings | README's deliverables table; Hugging Face; the dataset report; the Explorer | [x] |
| G05 | Validation evidence: test logs, execution metrics, failure cases, documented manual fixes | [VALIDATION_EVIDENCE.md](../VALIDATION_EVIDENCE.md) | [x] |
| G06 | Mutation testing (strongly recommended) | [mutation.md](../reports/mutation.md): 67,787 of 67,822 caught, every survivor named, three real faults found and pinned by tests | [x] |
| G07 | Technical explanation: design decisions, core assumptions, reused components, model choices, task variation strategies | [TECHNICAL_EXPLANATION.md](../TECHNICAL_EXPLANATION.md) | [x] |
| G08 | Walkthrough demo: a video showing the pipeline working end to end | The film at /film/; the replay of a real Docker run (its public log linked) on the judges' page; [WALKTHROUGH.md](../WALKTHROUGH.md) | [x] |
| G09 | Criterion 1, Implementation & Repeatability: a standardized Docker environment; a reliable automated pipeline over manual corrections | [docker.md](../reports/docker.md): check and full green on GitHub with networking off; the rerun on GitHub; [harbor.md](../reports/harbor.md) | [x] |
| G10 | Criterion 2, Validity & Validation Evidence: the validation matrix; test suite integrity | [validation_matrix.md](../reports/validation_matrix.md): nop 0 and oracle 1 on every family of five sets and inside Docker; [mutation.md](../reports/mutation.md) | [x] |
| G11 | Criterion 3, Task Quality & Novelty: realism, clear requirements, meaningful variation | [TECHNICAL_EXPLANATION.md](../TECHNICAL_EXPLANATION.md#task-variation-strategies); the audit; the real photo | [x] |
| G12 | Every tool and model declared in the technical documentation (Track 1's rule, kept anyway) | [TECHNICAL_EXPLANATION.md](../TECHNICAL_EXPLANATION.md), last line | [x] |
| G13 | The form: brief and stack within 1,024 characters; the deck a PDF of at most 5 MB | [submission.md](../submission.md); `uv run python scripts/form_texts.py --check` passes | [x] |
