# Hackathon checklist

Everything the organizers asked for, with evidence. Tick a row when the evidence exists.

## Official problem statement

| ID | Requirement | Evidence | Done |
| --- | --- | --- | --- |
| C01 | An image family and a visual-understanding problem with real practical impact | BRIEF.md; [slides](../slides/vtf_slides.pdf) 2 and 3 (robots act on VLM answers; the 2D-shortcut trap means a wrong grasp; why 3D) | [x] |
| C02 | Automated pipeline that generates synthetic images, questions and verifiable reference answers | vtf generate, render, validate: stage 2 run of 20 scenes, 83 tasks ([contact sheet](../media/stage2_contact_sheet.png)); stage 3 run of 300 scenes x 3 cameras, 3,181 tasks ([contact sheet v2](../media/contact_sheet_v2.jpg), [dataset report](../reports/v1/index.html)) | [x] |
| C03 | Explain the application, why errors matter, and how the synthetic examples represent its visual challenges | [README](../../README.md) (robot workcell, why a 2D-shortcut answer means a wrong grasp, three cameras, difficulty controls); [slides](../slides/vtf_slides.pdf) 2, 3, 6 and 9; physical-twin results still to come (Phase 2, slide 9) | [ ] |
| C04 | Each task requires visual understanding | G5: Sonnet with no image 15% vs 25% prior-only on the v1 run; rebalanced answer distributions ([dataset report](../reports/v1/index.html)) | [x] |
| C05 | Each image holds enough evidence to answer | G3 99.5% pass on 3,653 v1 candidates; rule A in [spec/families.md](../../spec/families.md); zones fully in frame; scorer names only visible objects ([dataset report](../reports/v1/index.html)) | [x] |
| C06 | A reliable method for checking answers | Typed scorer (exact object, set, count and yes/no; distances within a tolerance set by the visible grid; unparseable counts wrong), described in [EVAL_PROTOCOL.md](../EVAL_PROTOCOL.md); fake-oracle scores 112 of 112 in the quickstart (the scorer check) | [x] |
| C07 | Reference answers established and validated independently of the evaluated model | G1 100% (programs on the scene file) and G2 95.4% (independent recompute from rendered pixels) on the v1 run; G6 twins 484 of 484 changed answer; no model in any gate ([dataset report](../reports/v1/index.html)); [VALIDATION.md](../VALIDATION.md) | [x] |
| C08 | Frontier models evaluated, strengths and weaknesses reported | Claude models only (founder decision 25 Nov; other providers only if judges ask): [findings.md](../reports/v1/findings.md) (Haiku 5.5 high, Sonnet 5.5 high, Opus 5.5 high and xhigh on the same 1,567 tasks: 2D-shortcut gap, breaking points, counterfactual twins) and [risk_cards.md](../reports/v1/risk_cards.md) (one column per setting: risk, severity, triggers, rule-based error types, examples, mitigation); findings speak only about the Claude models we tested | [x] |

## Judging criteria

| ID | Criterion | Evidence | Done |
| --- | --- | --- | --- |
| J1 | Working, repeatable implementation (25%) | `uv run vtf quickstart`: a fresh clone runs end to end in 4 min 15 s and matches another checkout byte for byte in scene files, masks, depth, task IDs and answers ([quickstart_check.md](../reports/quickstart_check.md)); [verify showcase](../reports/v1/verify_showcase.md): three frozen v1 scenes re-sampled and re-rendered, truth exact (scene files, settled poses, masks, depth, 39 answers, G7 hashes), images near-exact; the three-scene fix re-validated 261 scenes identically ([v1_1_check_diff.json](../reports/v1/v1_1_check_diff.json)) | [x] |
| J2 | Validity and validation evidence (25%) | [VALIDATION.md](../VALIDATION.md): gates G1 to G7 on every task with the v1 funnel ([dataset report](../reports/v1/index.html)); G8 proven on the digital twins ([g8_digital_check.md](../twins/g8_digital_check.md): 36 of 36 pass, 3 of 3 misplaced rejected). The founder's blind audit is done (1 Dec): 73% blind against 54 to 66% for the Claude models, every miss traced to its cause, two bugs found and fixed for new runs, headline robust ([VALIDATION.md](../VALIDATION.md#founder-blind-audit), [human_vs_models.md](../reports/v1/human_vs_models.md), [audit_robustness.md](../reports/v1/audit_robustness.md)). Still to come: the real twin photos; distance and free-space questions state the scale from programs 0.3.0, and the re-ask of v1 with it is in [scale_stated.md](../reports/v1/scale_stated.md); hero layouts for the physical-twin trap in [trap_check.md](../twins/trap_check.md) | [ ] |
| J3 | Meaningful variation (20%) | 12 families x 3 cameras and the coverage matrix ([dataset report](../reports/v1/index.html)); the difficulty controls move model accuracy ([findings.md](../reports/v1/findings.md) section 5, [chart](../media/breaking_point.png)): evidence under 60% visible costs every Claude setting 10 to 13 points, odds x0.73 to x0.83 per 10 more objects, a harsh camera costs Sonnet and Opus 12 to 16 points; counterfactual twins change one object and the answer (G6, 484 pairs) | [x] |
| J4 | Originality and engineering judgment (15%) | [ARCHITECTURE.md](../ARCHITECTURE.md) (packs, contracts, pipeline, where each gate sits); two independent answer computations (G2); counterfactual twins with a model finding ([findings.md](../reports/v1/findings.md) section 6); the 2D-shortcut conflict flag and its finding; the verify check caught a renderer material bug and it is disclosed ([verify_showcase.md](../reports/v1/verify_showcase.md)) | [x] |
| J5 | Practical impact and communication (15%) | Task Explorer, slides, video. Explorer v1 live with every Claude model and a conflict gallery: https://vtf-task-explorer.vercel.app; [slides](../slides/vtf_slides.pdf) on the template (Phase 2 fills three results); video kit ready ([script](../video/script.md), [shot list](../video/shot_list.md), `scripts/make_video.sh`), waiting on the desk shots; [judge Q&A](../QA.md) | [ ] |

## Submission form

| ID | Item | Evidence | Done |
| --- | --- | --- | --- |
| S1 | Public GitHub repo link | Repo URL: [Zugzwang-world/hrishikesh-visual-task-factory](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory) | [x] |
| S2 | Documentation | [README](../../README.md), [ARCHITECTURE](../ARCHITECTURE.md), [VALIDATION](../VALIDATION.md), [EVAL_PROTOCOL](../EVAL_PROTOCOL.md) | [x] |
| S3 | Working prototype | Quickstart runs from a fresh clone ([quickstart_check.md](../reports/quickstart_check.md)); Task Explorer live (https://vtf-task-explorer.vercel.app, v1 with all Claude models); dataset on [Hugging Face](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory) | [x] |
| S4 | Demo video link | Video URL. Kit ready (VTF-09): [script](../video/script.md), [shot list](../video/shot_list.md), screen segments, `scripts/make_video.sh` (placeholder build proven); waits on the founder's desk shots and voice-over and Phase 2's S1 and S2 | [ ] |
| S5 | Slides on the mandatory template | [docs/slides/vtf_slides.pptx](../slides/vtf_slides.pptx) and [PDF](../slides/vtf_slides.pdf), built on the organizers' exported template; waits on Phase 2's three results, the team name and leader, and a share link | [ ] |
| S6 | Prototype brief and technologies used (form text) | [docs/submission.md](../submission.md): challenge, short brief (398 characters), long brief (about 1,530 plus two Phase 2 sentences), technologies, every link | [x] |

## Improvement sprint evidence

| ID | Criterion | Evidence | Done |
| --- | --- | --- | --- |
| I1 | Explain why errors matter in the real application (P31) | [robot_cost.md](../reports/improvements/robot_cost.md) and [chart](../media/robot_cost.png): a robot following the Claude models we tested makes 25 to 27 wrong grasps in 100 picks, 39 to 64 on trap tasks; README section "What a wrong answer costs a robot" | [x] |
| I2 | Repeatable: judges can rerun it (P32) | [rerun workflow](../../.github/workflows/rerun.yml), [first run](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46633525367) green: fake oracle 100% of 103, verify ALL MATCH; Linux matches the Mac in scene files, settled scenes, task IDs and answers, not in masks and depth ([rerun.md](../reports/improvements/rerun.md)); README badge | [x] |
| I3 | A repeatable system, not a dataset; test frontier models and report their weaknesses; variation in what is tested (P30) | `vtf hunt` ([hunt.md](../reports/improvements/hunt.md), [chart](../media/hunt_mode.png), [hard cases](../media/hunt_hard_cases.jpg)): the factory makes a hard split by geometry alone, 3.4 times as many trap tasks per scene; the Claude models we tested score 3 to 6% on its nearest-to-gripper traps; their trap accuracy was predicted before rendering and landed inside the interval for all three settings; Explorer pack ?pack=hard (live after the freeze deploys) | [x] |
