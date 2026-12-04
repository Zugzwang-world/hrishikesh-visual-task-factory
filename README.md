# Visual Task Factory: spatial questions a robot must get right

**For judges, everything in one place: [vtf-task-explorer.vercel.app/judges](https://vtf-task-explorer.vercel.app/judges/)**: the organizers' guide, every row ticked, with its proof and a way to check it yourself. Start with [the guided tour](https://vtf-task-explorer.vercel.app) (two minutes) or [the film](https://vtf-task-explorer.vercel.app/film/).

With Docker and nothing else (no key, no network while it runs), from a fresh clone:

```bash
docker build -t vtf .
docker run --rm vtf
```

The short check takes <!--n:DOCKER_CHECK_MIN-->9 to 12<!--/n--> minutes on a 4-core machine with no GPU and ends with one `PASS` or `FAIL` (<!--n:DOCKER_CHECK_URL|proof on GitHub-->[proof on GitHub](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077)<!--/n-->, [docker.md](docs/reports/docker.md)).

| The guide asks for | Where it is |
| --- | --- |
| Runnable source code | This repository: the two Docker commands above, or the [Quickstart](#quickstart), one command with uv and Blender |
| Sample outputs | [Dataset v1 on Hugging Face](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory) (<!--n:SHIPPED-->3,181<!--/n--> tasks), the [dataset report](https://vtf-task-explorer.vercel.app/report/), the [Task Explorer](https://vtf-task-explorer.vercel.app/explore/), [findings](docs/reports/v1/findings.md) |
| Validation evidence | [docs/VALIDATION_EVIDENCE.md](docs/VALIDATION_EVIDENCE.md): test logs, execution metrics, failure cases, manual fixes, mutation testing, the validation matrix |
| Technical explanation | [docs/TECHNICAL_EXPLANATION.md](docs/TECHNICAL_EXPLANATION.md): design decisions, core assumptions, reused components, model choices, task variation |
| Walkthrough demo | [The film](https://vtf-task-explorer.vercel.app/film/), [the guided tour](https://vtf-task-explorer.vercel.app), [the ten-stop walkthrough](docs/WALKTHROUGH.md) |

Where things live: [the repository map](#repository).

A factory that keeps producing new visual tasks for robot perception, each with an answer that is proved, not guessed. It builds photoreal 3D tabletop scenes in Blender, looks at them through a robot's front, overhead and gripper cameras, asks the questions a robot needs answered exactly (what is nearest the gripper, what is in front of what, what is hidden, what sits on or inside what, what is inside the reach zone, how many), computes every answer with a program run on the 3D scene file, checks it with model-free gates (five on every task, counterfactual twins on a sample, answer balance over the set, and an eighth for real photos), and then measures where frontier vision models break.

Built for the Innodata AI Hackathon, Visual Task Factory track. No AI model writes or checks an answer, and no AI image generator is anywhere in the image path.

| Front camera | Overhead camera | Gripper camera |
| --- | --- | --- |
| ![front](docs/media/hero_v1_kitchen_front.jpg) | ![overhead](docs/media/hero_v1_kitchen_overhead.jpg) | ![gripper](docs/media/hero_v1_kitchen_gripper.jpg) |

## Headline finding

![Accuracy when the 2D shortcut agrees with or conflicts with the 3D truth](docs/media/shortcut_conflict_accuracy.png)

On frozen dataset v1, every Claude model we tested loses about 25 points when the answer a flat 2D reading of the image suggests (the object that looks nearest, or lowest in the frame) differs from the 3D truth:

- Shortcut agrees vs conflicts: Haiku 5.5 high 55% vs 30%, Sonnet 5.5 high 68% vs 44%, Opus 5.5 high 72% vs 46%, Opus 5.5 xhigh 74% vs 48% (the same 558 and 234 spatial tasks for every model; 95% intervals from a bootstrap over scenes).
- The gap survives controls: inside the same family and camera, conflict tasks score 25 to 28 points lower; a logistic regression holding visible fraction, near-tie margin, object count, camera quality and family fixed gives conflict odds ratios of 0.22 to 0.29.
- More thinking does not close it: Opus 5.5 at xhigh effort thinks about twice as long on conflict tasks as at high, and the gap moves by 0 points (-5 to +5). Larger models raise conflict accuracy (Haiku to Opus +16 points) but not the gap.
- When Sonnet and Opus get a conflict task wrong, 64 to 68% of their wrong answers are exactly the 2D-shortcut answer, 1.4 to 1.5 times chance; on "which object is closest to the gripper", 22 of Opus xhigh's 27 misses name the object nearest in the image.

Why it matters: a robot that trusts the 2D impression grasps the wrong object or reaches into the wrong place. Full analysis: [docs/reports/v1/findings.md](docs/reports/v1/findings.md).

Supporting findings: breaking-point curves and counterfactual twins (see [findings.md](docs/reports/v1/findings.md)).<!--ph:README_HUMAN-->
- **Human baseline:** The founder, answering blind, got 95 of 130 tasks right (73%, 95% CI 65% to 80%); the Claude models we tested scored 54 to 66% on the same tasks. Where the 2D shortcut misleads (44 tasks): founder 66%, models 30 to 48%. On the 106 tasks without a factory bug or an ambiguity: founder 88%. ([human_vs_models.md](docs/reports/v1/human_vs_models.md))<!--/ph--><!--ph:README_REAL-->
- **Real photo (physical twin):** an iPhone photo of layout H1 on the printed mat, its scene rebuilt as placed. The real table has no clean 2D-shortcut trap. On the photo's cleanest question, “Would the lime fit on the table in the gap between the tape and the onion?” (truth: yes), 4 of 4 Claude settings we tested answer right. 4 settings x 5 tasks: 20 of 20 right on the photo, 19 of 20 on its renders. The factory measures the sim-to-real gap. ([real_h1.md](docs/twins/real_h1.md))<!--/ph-->

## What a wrong answer costs a robot

![What a wrong answer costs a robot: wrong grasps and collisions per 100 decisions](docs/media/robot_cost.png)

The same answers, turned into what a robot acting on them would do, by rule. Sent to pick the object nearest its gripper, a robot following the Claude models we tested closes on the wrong object 25 to 27 times in 100, and 39 to 64 times in 100 on the trap tasks (of the other picks, it takes the right object <!--n:ROBOT_RIGHT_PICK-->26 to 50<!--/n--> times in 100, names no object on the table <!--n:ROBOT_NAMES_NO_OBJECT-->11 to 42<!--/n--> times and gives no usable answer <!--n:ROBOT_NO_USABLE-->6 to 14<!--/n--> times); 64 of those 77 wrong grasps go to the object nearest in the image. Placing an item in a gap, it would cause a collision 2 to 9 times in 100 and turn down a placement that fits 5 to 9 times in 100. These rates count only the tasks the founder's blind audit found sound. Definitions and every number, with 95% scene intervals: [robot_cost.md](docs/reports/improvements/robot_cost.md).

## Hunt mode: ask the factory for the tasks a model fails

```bash
uv run vtf hunt --recipe recipes/v1.yaml --seed 2 --candidates 2000 --keep 120 --out out/v1_hard
```

Hunt mode samples candidate scenes from the unchanged v1 recipe, checks every camera of every candidate on the exact mesh ray cast for questions where the 2D shortcut conflicts with the 3D truth, keeps the scenes richest in those traps, and renders and gates them like v1. It chooses scenes by geometry alone and never reads a model's answer. The hard split it made (120 scenes kept from 1,844 candidates, 1,076 tasks shipped) holds 3.4 times as many trap tasks per rendered scene as v1 (4.8 against 1.4). On the tasks the founder's audit found sound, the like-for-like comparison, the Claude models we tested score 8 to 10 points lower overall than on v1, and on its nearest-to-gripper traps they are right only 3 to 6% of the time. Their trap accuracy was predicted from v1 and committed before the first scene was rendered, and landed inside the prediction's interval for all three settings (Sonnet 5.5: 45% predicted, 45% observed).

![Hunt mode: trap tasks per rendered scene, and accuracy on v1 and the hard split](docs/media/hunt_mode.png)

![Hard cases: tasks every Claude model we tested got wrong the 2D way](docs/media/hunt_hard_cases.jpg)

Full report: [hunt.md](docs/reports/improvements/hunt.md). To try it in a few minutes with no Blender and no key: `uv run vtf hunt --recipe recipes/quick.yaml --candidates 200 --keep 5 --out out/quick_hunt`.

## See it

- **Task Explorer:** [vtf-task-explorer.vercel.app/explore](https://vtf-task-explorer.vercel.app/explore/). Rotate the 3D scene, switch cameras, read each question with its true answer and every model's answer. The [conflict gallery](https://vtf-task-explorer.vercel.app/explore/?view=gallery) shows 12 scenes where every model took the shortcut, with the true object in blue and the shortcut object in orange.
- **Dataset report:** [the live page](https://vtf-task-explorer.vercel.app/report/) (source: [docs/reports/v1/index.html](docs/reports/v1/index.html)): gate pass rates, rejection reasons, coverage by family, camera and difficulty, answer distributions, model accuracy.
- **Dataset on Hugging Face:** [Hrishi1802/hrishikesh-visual-task-factory](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory): 3,181 tasks with images, scene files, masks, depth, every gate's evidence and every model answer.
- **How it was validated:** [docs/VALIDATION.md](docs/VALIDATION.md). **How models were run and scored:** [docs/EVAL_PROTOCOL.md](docs/EVAL_PROTOCOL.md). **How it is built:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Dataset v1 in numbers

300 scenes rendered from `recipes/v1.yaml` with seed 1; 261 passed the physics settle check and validation; 7,013 candidate questions; **3,181 tasks shipped** in 12 families from 3 cameras (front 1,253, overhead 1,235, gripper 693), including 484 counterfactual twins. 424 are spatial tasks where the 2D shortcut conflicts with the 3D truth. Every rejection is logged with its reason. Scenes have 3 to 25 of 44 everyday objects (40 Poly Haven CC0 models and 4 procedural scale references), stacks, containers, reach zones, look-alikes, four lighting conditions and four camera-quality levels from clean to CCTV.

## How it works

```mermaid
flowchart LR
  R["Recipe + seed"] --> S["Sampler"] --> SF[("Scene file<br/>(the truth)")]
  SF --> B["Blender: settle,<br/>render image, index,<br/>depth, masks"]
  SF --> P["Typed programs:<br/>question + answer (G1)"]
  B --> G["Gates G2-G7<br/>(model-free)"]
  P --> G
  G -- pass --> T[("Task package")]
  G -- fail --> X[("Rejected log")]
  T --> E["Eval harness:<br/>cached, typed scoring"]
  E --> F["Report, findings,<br/>Task Explorer"]
```

| Gate | Proves |
| --- | --- |
| G1 Truth by execution | The answer is the program's output on the settled 3D scene |
| G2 Second computation | Recomputed from rendered pixels (object index and depth), it agrees |
| G3 Evidence visible | Every object the question needs is visible enough; a scale reference is in view for centimetre questions |
| G4 No near-ties | Exactly one right answer, by metric and pixel margins |
| G5 Vision necessity | Balanced answers; prior-only and question-only baselines stay far below models with the image |
| G6 Counterfactual twin | Move one object, re-render: the answer changes |
| G7 Determinism | Same seed, same scene file and answer, byte for byte; masks and depth too, on one machine |
| G8 Physical twin | Real objects placed by a generated layout and photographed; a photo passes only if every object sits where the layout says |

## Quickstart

**In Docker (nothing else needed).** From a fresh clone:

```bash
docker build -t vtf .
docker run --rm vtf                                # the short check, ends with PASS or FAIL
docker run --rm -v "$PWD/out:/vtf/out" vtf         # the same, keeping the results in ./out
docker run --rm vtf full                           # the full quickstart and verify
docker run --rm vtf help                           # the other modes: tests, truth (needs the network), mutation
```

The short check takes <!--n:DOCKER_CHECK_MIN-->9 to 12<!--/n--> minutes and the full run <!--n:DOCKER_FULL_MIN-->36 to 49<!--/n-->, measured on GitHub's 4-core Linux machine with no GPU and networking off (<!--n:DOCKER_CHECK_URL|the green run-->[the green run](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077)<!--/n-->; the time of each step, the image's size (<!--n:DOCKER_IMAGE_GB-->1<!--/n--> GB) and the comparison with our Mac are in [docker.md](docs/reports/docker.md)). The check renders one scene on the CPU, gates its tasks, runs the validation matrix and `vtf verify`, and compares the scene files, settled scenes, task IDs and answers with our Mac's. The image is pinned to linux/amd64: on Apple Silicon it runs emulated, and slower. On a plain Ubuntu machine without Docker, `bash scripts/docker/setup_linux.sh` installs the same pieces.

**With uv and Blender.**

[![rerun on GitHub's machines](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml/badge.svg)](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml)

Needs [uv](https://docs.astral.sh/uv/) and Blender 5.3 (`brew install --cask blender` on macOS; on Linux put `blender` on the PATH or set `VTF_BLENDER`). No API key needed.

```bash
git clone https://github.com/Zugzwang-world/hrishikesh-visual-task-factory.git
cd hrishikesh-visual-task-factory
uv sync
uv run vtf quickstart
```

One command runs the whole factory on [recipes/quick.yaml](recipes/quick.yaml): it fetches 13 CC0 models and one HDRI from Poly Haven (about 18 MB, first run only), samples 7 scenes from seed 1, renders 21 images in Blender with masks and depth, compiles and gates the questions, renders G6 twins, packages the tasks, evaluates them, and writes a report. Without a key it evaluates with `fake-oracle`, which must score 100% (a check of the scorer); with `ANTHROPIC_API_KEY` in `.env` it also runs Claude Sonnet 5.5 on a 20-task sample (about $0.09). About 5 minutes on an Apple M4 (GPU), 1.5 of them the one-time download; [docs/reports/quickstart_check.md](docs/reports/quickstart_check.md) records a timed run from a fresh clone.

Then look at `out/quick/report/index.html`, `out/quick/report/contact_sheet.png`, a task in `out/quick/tasks/<task_id>/task.json`, and the rejection log `out/quick/rejected.jsonl`.

Check repeatability: re-sample two scenes from the seed, re-render them, re-run every question, compare every hash.

```bash
uv run vtf verify out/quick --sample 2
```

Expect `truth ALL MATCH` (on the machine that made the run: scene files, settled scenes, object index, depth, masks, answers and G7 hashes exact) and a line with the beauty images' SSIM: GPU re-renders come back at about 0.998 to 0.9999, not byte for byte (Metal path tracing plus the denoiser).

**Rerun on GitHub's machines.** The [rerun workflow](.github/workflows/rerun.yml) runs this quickstart and `vtf verify out/quick --sample 2` on a GitHub-hosted Linux machine, on the CPU and with no API key: the fake oracle scores 100% and verify reports `truth ALL MATCH`. Against the same command on our Mac, the scene files, settled scenes, task IDs and answers match exactly, but the masks and depth do not, so those match byte for byte on one machine, not across Mac and Linux ([details](docs/reports/improvements/rerun.md)). To run it yourself: fork the repo, open Actions, enable workflows, choose rerun and press Run workflow.

Verify the published dataset itself, from the Hugging Face release (results: [docs/reports/v1/verify_showcase.md](docs/reports/v1/verify_showcase.md)):

```bash
hf download Hrishi1802/hrishikesh-visual-task-factory --repo-type dataset --local-dir out/v1
uv run python assets/fetch_manifest.py      # all 40 CC0 models used by v1 (about 60 MB)
uv run vtf verify-showcase out/v1           # 3 scenes on GPU and twice on CPU, plus the first batch replayed
```

The full pipeline step by step, a scale run and the evaluation commands are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#commands).

## Repository

| Path | What it holds |
| --- | --- |
| `packages/vtf/` | Core package and the `vtf` CLI: contracts, sampler, question programs, gates, packaging, eval harness. Never imports `bpy` |
| `packages/vtf-blender/` | Code that runs inside Blender (build, rigid-body settle, render passes); talks to the core only through files |
| `spec/` | Versioned JSON Schemas (scene, render manifest, task package, asset manifest) and the family rules in `families.md` |
| `recipes/` | YAML recipes: `v1.yaml` (the dataset), `quick.yaml` (the quickstart) |
| `assets/manifest.yaml` | 44 objects with real sizes, colours and container interiors |
| `configs/models.yaml` | Model settings for the eval harness |
| `docs/` | The judge-facing documents: [TECHNICAL_EXPLANATION.md](docs/TECHNICAL_EXPLANATION.md), [VALIDATION_EVIDENCE.md](docs/VALIDATION_EVIDENCE.md), [VALIDATION.md](docs/VALIDATION.md), [EVAL_PROTOCOL.md](docs/EVAL_PROTOCOL.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md), [WALKTHROUGH.md](docs/WALKTHROUGH.md), [QA.md](docs/QA.md) and [submission.md](docs/submission.md) |
| `docs/reports/` | Every report with its numbers: v1's findings and freeze, the rerun, hunt mode, the robot's cost, the Docker runs, the validation matrix, mutation testing, the Harbor export |
| `docs/slides/` | The deck on the organizers' template (PDF) |
| `docs/twins/`, `twins/` | The physical twins: the printed mat, layouts, the photo guide, and the real photo's results |
| `scripts/` | Reports, findings, the site's numbers, the deck, the form texts, the proof suites (`scripts/proof/`: the validation matrix and mutation testing) |
| `web/` | The guided site, the Task Explorer and the judges' page (Next.js and three.js) |
| `.github/workflows/` | CI on every push, the rerun on GitHub's machine, the Docker run, the Harbor run |
| `Dockerfile`, `scripts/docker/` | The pinned image and its modes (check, full, tests, truth, mutation) |
| `harbor/` | A dozen v1 tasks as Harbor task folders ([harbor.md](docs/reports/harbor.md)) |
| `tests/` | `uv run pytest` |

Limits, stated plainly: only Claude models have been evaluated so far. The founder's blind audit is one person's ([VALIDATION.md](docs/VALIDATION.md#founder-blind-audit)), and one real photo has been taken so far ([real_h1.md](docs/twins/real_h1.md)). The audit found two bugs, fixed for new runs (programs 0.4.0, validate 0.3.0) and kept in frozen v1: 69 free-space tasks answer no although the item fits beside the object in the way, and 206 tasks need an object that is mostly outside the picture. Leaving them out, and every other repeated cause the audit found, does not change the headline ([audit_robustness.md](docs/reports/v1/audit_robustness.md)). Re-rendered images are near-exact, not byte-identical: SSIM 0.998 or above on the GPU, and two CPU renders differ by a few colour levels in under 0.01% of pixels. `vtf verify` also caught a renderer bug: in v1, an object already drawn by an earlier scene in the same Blender process kept the simplified material of that scene's 3D-viewer export, which can affect 248 of 261 scenes (answers, masks and depth unaffected; see [verify_showcase.md](docs/reports/v1/verify_showcase.md)).
