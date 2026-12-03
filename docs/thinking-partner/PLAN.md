# Plan

Work items in build order. Status is todo, doing or done. Add, split or drop items whenever it helps; no approval needed. Concept and architecture: BRIEF.md.

## Stage 1: Setup

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P01 | Repo, CLAUDE.md, roster, thinking-partner files, Blender smoke render | M | Smoke render and passes exist; repo public | done |
| P02 | Tracker: PLAN.md, CHECKLIST.md, update rule | S | Both files pushed | done |
| P02a | Finish setup: Node 26 LTS, Vercel CLI, Hugging Face CLI and empty dataset repo, plan libraries, Poly Haven proof render, determinism decision, parallel-work lanes | M | Tools proven; Poly Haven render exists; HF dataset repo exists | done |

## Stage 2: First scene (one task end to end)

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P03 | Scene spec v0: pydantic SceneSpec (table, objects with asset ID, pose, scale, material; gripper; zones; cameras; lights; seed) plus JSON Schema export | M | spec/scene.schema.json generated; a sample scene file validates | done |
| P04 | Sampler v0: 5 to 10 procedural objects (boxes, cylinders, spheres) in distinct colours on a table, no overlaps, seeded | S | Same seed gives a byte-identical scene file | done |
| P05 | vtf-blender renderer v0: build the scene from the file, rigid-body settle, write settled poses back, render beauty, object-index and depth from one camera | L | One command turns a scene file into PNG, mask, depth and a settled scene file | done |
| P06 | Question programs v0: count, nearest to gripper, front-to-back; templates with two phrasings each; typed answers | M | Programs return answer plus the object IDs used as evidence | done |
| P07 | Gates v0 (G1 truth, G3 visibility from masks, G7 determinism) and the task package writer | M | out/run/tasks/ID/ holds image, task.json and gate results | done |
| P08 | Eval v0: one Anthropic model answers in JSON; typed scorer; SQLite cache | S | Accuracy printed for a small run; reruns hit the cache | done |
| P09 | First end-to-end run on about 20 tasks, plus a contact sheet (image, question, truth, model answer) saved for DEMO.md | S | Contact sheet exists; NOW.md says stage 2 done | done |

## Stage 3: Core factory

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P10 | Assets: about 40 Poly Haven objects via their API, scale-normalised, real-world sizes in assets/manifest.yaml; procedural scale references; cm-grid table texture | M | Manifest lists every asset; each loads and renders | done |
| P11 | Sampler v1: clutter levels, stacks, containers, reach zones, look-alikes; difficulty controls in recipes | M | Recipe sliders change scenes as expected | done |
| P12 | Look: Poly Haven HDRI lighting, PBR materials, denoising, sample count tuned for speed | S | Hero renders saved for DEMO.md | done |
| P13 | Cameras: overhead, front and gripper rigs with jitter; post-render camera-quality dial (noise, blur, distortion, CCTV look) | M | Same scene renders from all three cameras at three quality levels | done |
| P14 | All 12 question families from BRIEF.md, each with a twin rule | L | Every family produces valid tasks and twins | done |
| P15 | Gates G2 (answer recomputed from mask and depth pixels), G4 (no near-ties), G5 (prior-only and question-only baselines), G6 (twins) | L | Gate report shows pass rates and rejection reasons | done |
| P16 | Audit page: a small local page that shows sampled tasks without answers and records the founder's answers | S | Founder can audit 150 tasks; accuracy computed | done (1 Dec: the founder answered 130 of 150; scored, every miss re-checked and labelled, two bugs fixed in programs 0.4.0 and validate 0.3.0; [human_vs_models.md](../reports/v1/human_vs_models.md), [audit_robustness.md](../reports/v1/audit_robustness.md)) |
| P17 | Dataset report: gate pass rates, rejection reasons, coverage matrix, answer distributions | M | Static HTML report | done |
| P18 | Scale run: 500 scenes x 3 cameras, about 3,000 tasks (Mac overnight, batches of 25, resumable) | M | Dataset v1 candidate on disk with its report | done: v1 frozen at 300 of 500 scenes (20 GB disk floor), 3,181 tasks, report and freeze record in docs/reports/v1; v1 is canonical and the last 200 scenes are not rendered (decided 25 Nov) |

## Physical twins (alongside stages 3 and 4)

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P19 | Placement mat PDF (cm grid, ArUco corner markers) and printable layout sheets for about 30 twin scenes built from real-object stand-ins | S | PDFs ready to print | done |
| P20 | Founder photo session: 3 hero layouts (front spot, 3 photos each, shot first) and 12 layouts (3 photos each), following docs/twins/photo_session.md | Founder | Photos in twins/inbox/ | done for H1 (3 Dec): one front photo, the founder's decision (no H2, H3 or L layouts); decided 3 Dec: no retake, no sizes; ending 2 is final |
| P21 | G8: register each photo to its layout; package twin tasks; digital twins at the photo poses; sim-to-real script | M | Twin tasks pass G8; G8 proven on digital twins (one misplaced object rejected) | prep done (25 Nov): `vtf twin register`, `vtf twin digital`, `vtf twin check`, `vtf twin sim-to-real`; [G8 digital check](../twins/g8_digital_check.md): 36 of 36 correct views pass, 3 of 3 misplaced rejected; 154 digital-twin tasks from 11 layouts; hero layouts H1 to H3 registered with pinned trap questions (dry run passes); waits for the photos (P20) |
| P21a | Trap check and hero layouts (VTF-08 Phase 1): conflict tasks in the 154, Sonnet and Opus on the renders, up to 3 hero layouts where both models take the shortcut | M | docs/twins/trap_check.md names the layout to film | done (25 Nov): 8 conflict tasks, 1 fooled both; 103 layouts screened, 20 rendered; H1 to H3 kept; film H1 (tape between the bottle and the lime: truth yes, both models no) |
| P21b | Scale stated (VTF-08 Phase 1): programs 0.3.0 state the grid or reference size in distance and free-space questions; v1's 272 such tasks re-asked to the four Claude settings | M | docs/reports/v1/scale_stated.md; findings.md section 8; OPEN 18 closed | done (25 Nov): Sonnet +10 points (+4 to +15), Haiku +5, Opus high and xhigh +1; audit comparison uses these answers |
| P21c | VTF-08 Phase 2, audit part: score the founder's export, re-check every disagreement (our bug, ambiguous, human error), naming, robustness of the headline, VALIDATION and findings, refresh, live Explorer check | M | docs/reports/v1/human_vs_models.md, audit/labels.json, audit_robustness.md; VALIDATION.md audit section; findings.md section 9; NOW.md Explorer list | done (1 Dec): founder 73% (88% on clear tasks) vs Claude 54 to 66%; 7 bugs in 2 causes, fixed for new runs; headline holds; photos next |
| P21d | Photo-phase prep (1 Dec): live-check fixes 1 to 4 and 6 (gallery without the three wrong free-space cards, first-screen audit and G3 text, phone layout, 12 px text, Hugging Face known issues); backup hero layouts H2 and H3 on programs 0.4.0 from pieces already on the list | M | Fixes merged (deploy with the photo part); docs/twins/trap_check.md, hero_layouts.pdf, photo_session.*, shopping_list.md | done (1 Dec): gallery refilled by rule (scene_0214, 0261, 0090 in); 2,600 kit layouts screened, 48 rendered, 7 clean traps fooled both Sonnet and Opus; H2 hero_2366 (lime), H3 hero_1019 (onion); no new pieces, 6 kinds, 8 pieces |
| P21e | The real H1 photo (brief VTF-11): import, G8, the as-placed twin, the question chosen by geometry and pre-registered, the four settings asked once, S1 live and S2, the Explorer's real-photo pack, findings section 12, VALIDATION, slide 9, placeholders, Hugging Face card, redeploy | M | docs/twins/real_h1.md; HANDOFF.md "Real photo (H1)"; ?pack=real live | done (3 Dec): ending 2 (H1's trap a near tie on the real table; no clean trap); photo 20 of 20, renders 19 of 20; S1 Opus 5.5 yes, right; spend about $0.30 |

## Stage 4: Evaluate

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P22 | Eval harness v1: Claude models only (decided 25 Nov, VTF-07): Haiku 5.5 high, Sonnet 5.5 high, Opus 5.5 high and xhigh; never Fable or Mythos; other providers only if judges ask | M | Pilot cost per task known | done: Message Batches at half price, thinking tokens and call details per result, cost per model after its first 100; provider interface kept for later |
| P22a | Claude sweep on frozen v1 (brief 06): Haiku 5.5 high, Sonnet 5.5 high, Opus 5.5 high and xhigh on the same 1,567 tasks | M | Every model's results.jsonl in out/v1/sweep/ | done: 4 x 1,567 answers, 0 errors, $19.10 tonight (batched at half price) |
| P22b | Shortcut analysis (brief 06): accuracy with scene intervals, shortcut capture vs chance, confound check, thinking effect, headline chart, findings section in the dataset report | M | docs/reports/v1/findings.md and the chart in docs/media/ | done; scripts/audit_vs_models.py waits for the founder's audit |
| P23 | Analyses on the Claude settings: skill by model with intervals, breaking-point curves, counterfactual-twin flips, error attribution, real-photo gap, cost. Cut 25 Nov: multi-view consistency, vision gain per model, paired tests | L | Analysis tables and charts generated | done (25 Nov, VTF-07 lane B): breaking-point curves on three axes and counterfactual-twin flips in [findings.md](../reports/v1/findings.md) sections 5 and 6, charts docs/media/breaking_point.png and twin_flip.png; shortcut analysis in P22b |
| P23a | v1.1: fold in the 36 tasks of scenes 0130, 0174 and 0229 | S | — | dropped 25 Nov (VTF-07): v1 stays canonical; the diff (docs/reports/v1/v1_1_check_diff.json) is shown as repeatability evidence |
| P24 | Findings (findings.md and the dataset report) and one risk-card page with a column per model setting (docs/reports/v1/risk_cards.md); no separate findings HTML (cut 25 Nov) | M | Report reads well on its own | done (25 Nov): [risk_cards.md](../reports/v1/risk_cards.md), findings.md and the dataset report's findings section |

## Stage 5: Demo pack

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P25 | Task Explorer on Vercel: glTF scene viewer, camera views, question, truth, every model's answer, gate evidence | L | Public URL works on a laptop and a phone | done: v1 with every Claude model and a conflict gallery, https://vtf-task-explorer.vercel.app (re-export when other providers land) |
| P26 | Hugging Face dataset release and data card | S | Public dataset page | done (25 Nov): https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory, public, 29,381 files, 2.54 GB, CC0 data card with the frozen hashes and the known material issue (scripts/hf_release.py) |
| P27 | README for judges, quick 20-image recipe (one command), `vtf verify` showcase, VALIDATION / EVAL_PROTOCOL / ARCHITECTURE docs; Dockerfile cut 25 Nov | M | A fresh clone runs the quickstart (docs/reports/quickstart_check.md) | done (25 Nov): `uv run vtf quickstart` (recipes/quick.yaml: 7 scenes, 21 images, 112 tasks in 12 families), fresh clone to verified run in 4 min 15 s; [verify showcase](../reports/v1/verify_showcase.md); docs/VALIDATION.md, EVAL_PROTOCOL.md, ARCHITECTURE.md |
| P28 | Technical slides on the organizers' template, and a demo video script; then record the video; the slide media pack moves to this demo run (25 Nov) | M | Slides and video ready | doing (25 Nov, VTF-09): deck on the template ([vtf_slides.pptx](../slides/vtf_slides.pptx), [PDF](../slides/vtf_slides.pdf)), video kit ([script](../video/script.md), [shot list](../video/shot_list.md), screen segments, `scripts/make_video.sh` proven with placeholder slates), [media pack](../media/pack/); left: Phase 2 numbers (`scripts/refresh_numbers.py`), the S1 real call and S2 H1 twin recordings, the founder's desk shots and voice-over, the final build |
| P29 | Submission: every CHECKLIST.md row green, form fields drafted for the founder | S | Founder submits | doing (25 Nov, VTF-09): [submission.md](../submission.md) (challenge, short and long brief, technologies, every link) and [QA.md](../QA.md) (17 judge questions); left: Phase 2 numbers, team name and leader, the video and slides links, the founder submits |

## Stage 6: Improvement sprint (VTF-10)

| ID | Item | Size | Done when | Status |
| --- | --- | --- | --- | --- |
| P30 | Hunt mode: `vtf hunt` screens candidate scenes for 2D-shortcut traps by geometry alone and keeps the richest as a run; the hard split out/v1_hard, rendered and gated like v1, asked once to Haiku, Sonnet and Opus 5.5 at high; report, chart, hard-case sheet, Explorer pack | L | docs/reports/improvements/hunt.md, docs/media/hunt_mode.png and hunt_hard_cases.jpg | done (2 Dec): 1,844 candidates screened, 120 kept, 1,076 tasks (570 traps); 4.8 trap tasks per rendered scene against v1's 1.4; like for like 8 to 10 points lower overall, nearest-to-gripper traps right 3 to 6%; trap accuracy predicted before rendering, inside the interval for 3 of 3 settings; [hunt.md](../reports/improvements/hunt.md) |
| P31 | The freeze (2 Dec): HANDOFF.md's list in order: v1 reports with the robot-cost and hunt-mode hooks, both Explorer packs, deploy, ?pack=hard checked, rerun on the release commit; cross-machine sentences qualified; out/v1_hard off Hugging Face | M | Live Explorer with ?pack=hard; findings.md sections 10 and 11; rerun run on the release commit | done (2 Dec): release commit 93b21a3, deployed and checked live at laptop and phone sizes; rerun green, https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46845054502 (Linux matches the Mac in scene files, settled scenes, task IDs and answers) |
| P31 | What a wrong answer costs a robot: v1's headline answers turned into wrong grasps, collisions and missed placements per 100 decisions | S | docs/reports/improvements/robot_cost.md and docs/media/robot_cost.png; README section | done (1 Dec, 74e0c97): wrong grasps 25 to 27 in 100, 39 to 64 on traps; collisions 2 to 9 in 100 on tasks the audit found sound |
| P32 | Rerun on GitHub's machines: a workflow_dispatch workflow runs the quickstart and verify on a hosted Linux machine and compares five truth hashes with the Mac | M | Green run, badge in the README | done (1 Dec, 94d73b2): green on the first run; Linux matches the Mac in scene files, settled scenes, task IDs and answers, not in masks and depth ([rerun.md](../reports/improvements/rerun.md)) |
