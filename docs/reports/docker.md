# Docker: the judge's check

From a fresh clone, on a machine with Docker and nothing else:

```
docker build -t vtf .
docker run --rm vtf
```

The second command makes one scene from seed 1 on the CPU, runs every gate the quickstart runs, the validation matrix, `vtf verify` and a comparison with our Mac's reference run, and ends with one summary and `PASS` or `FAIL` on its last line (exit code 0 or 1). It needs no API key and no network while it runs: the CC0 assets are fetched while the image builds, and the workflow proves it by running with networking off (`--network none`).

**Status: green, on the final code.** On GitHub's 4-core Linux machine, from nothing, with networking off: `check` PASS in 8.9 minutes and `full` PASS in 35.9 minutes, both in [run 47437096077](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077) on commit 55ced01, the code tagged `v1.1-submission` ([check job](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077/job/145404952918), [full job](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077/job/145404952478)). In the same run the image's `tests`, `mutation` (459 of 459 mutants caught) and `truth` modes passed too. Earlier green runs of the image: [47412629115](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47412629115) on 41f4601 took 12.0 and 49.2 minutes, and [47405401483](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47405401483) on b05587c 9.7 and 37.0: GitHub's machines vary by about a quarter. One run failed to build, when download.blender.org answered 403 ([47422734625](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47422734625)); setup now retries and falls back to official mirrors, checked against the same SHA-256. Every number on this page is in [docker.json](docker.json), written from the runs' artifacts by `scripts/docker/make_report.py`.

## The commands

| What | Command | Measured on GitHub's 4-core machine |
| --- | --- | --- |
| Build the image | `docker build -t vtf .` | 2.5 to 3.6 min; the image is 1.0 GB |
| The judge's check (the default) | `docker run --rm vtf` | 8.9 min (12.0 and 9.7 in earlier runs) |
| The same, keeping every file | `docker run --rm -v "$PWD/out:/vtf/out" vtf` (results in `./out/docker/`) | the same |
| The README quickstart, as the rerun workflow runs it | `docker run --rm vtf full` | 35.9 min (49.2 and 37.0 in earlier runs) |
| The test suite | `docker run --rm vtf tests` | 3.3 min: 385 passed, 3 strict xfail (the three faults mutation testing found), none skipped |
| Frozen v1's answers, recomputed (needs the network) | `docker run --rm vtf truth` | 11.8 min |
| The mutation suite, on a check run | `docker run --rm vtf mutation` | 18.5 min on the check's one scene: 459 of 459 mutants caught, PASS ([mutation.md](mutation.md)) |
| Every mode and option | `docker run --rm vtf help` | seconds |

On Apple Silicon the image is linux/amd64, so Docker runs it emulated and several times slower. A judge who starts from a plain Ubuntu 24.04 (x86-64) machine or container instead of the Dockerfile runs the same setup with one line from the repository's root, `bash scripts/docker/setup_linux.sh`, then `scripts/docker/entrypoint.sh check`.

With the `out/` mount, each mode writes `./out/docker/<mode>-<time>/`: `run/` is the quickstart's run folder (scene files, renders, `tasks/`, `manifest.jsonl`, `rejected.jsonl`, the dataset report and contact sheet in `report/`), and `judge/` holds each step's log, the matrix, the comparison and `summary.json`. On Linux the files belong to root, the container's user.

## What `check` runs, and why one scene

1. `vtf quickstart --n 1 --seed 1 --device cpu`: scene 0 of the quickstart from its seed, settled and rendered by Blender 5.3.0 from three cameras (beauty, object index, depth and amodal masks), every candidate question through gates G1, G2, G3, G4 and G7, the G6 counterfactual twins on a sample, the task folders, `manifest.jsonl` and `rejected.jsonl`, the fake oracle, the dataset report and the contact sheet.
2. The validation matrix, `scripts/proof/matrix.py` on that run: an agent that answers nothing must score 0 and the reference answer 1, on every family, through the real scorer.
3. The comparison with the Mac (below).
4. `vtf verify --sample 1 --device cpu`: one seeded scene of the run is rebuilt and re-rendered; its settled scene, object index, depth and masks must be identical and every answer recompute the same. In the green runs the seeded pick is a G6 twin of scene 0 (one camera), rebuilt from scene 0's settled file and the twin rule; `full` verifies scene 4 (three cameras) and its twin.

The summary ends `PASS` only if the quickstart finished, the fake oracle scored 100%, every packaged task carries a pass from every gate, the matrix passed, the scene files, settled scenes, task IDs and answers match the Mac's, and verify says truth ALL MATCH. G5 (a blind model's answers) and G8 (a real photo's registration) are not part of the quickstart: one needs model calls, the other the photos.

What the green check made: 1 scene, 3 images, 13 candidate questions; 10 tasks in 8 families passed G1, G2, G3, G4 and G7 (10 of 10 each), 3 were rejected with reasons; G6 sampled all 10, and 6 valid twins changed the answer (2 had no twin rule, 2 twins did not settle), so the manifest holds 16 tasks; the fake oracle scored 16 of 16; the matrix scored nop 0% and oracle 100% on all 8 families. Its last lines:

```
  scene files     match        1 of 1 scenes
  settled scenes  match        1 of 1 scenes
  task IDs        match        10 of 10 tasks that passed their scene's gates; 4 of 4 twin decisions both runs made (6 sampled for a twin only here, 0 only on the Mac: the sample is drawn per batch)
  answers         match        13 of 13 tasks both runs hold (3 twin tasks of twins sampled only here)
  masks and depth differ       3 of 3 cameras differ (report only: known to differ between the Mac and Linux)
Times     quickstart 10.9 min, matrix 1 s, compare 0 s, verify 58 s; total 11.9 min
  [ok] quickstart finished
  [ok] fake oracle scores 100%
  [ok] every packaged task passed every gate
  [ok] matrix: nop 0 and oracle 1 on every family
  [ok] Mac reference: scene files, settled scenes, task IDs, answers match
  [ok] verify: truth ALL MATCH
Summary   out/docker/check/judge/summary.json
PASS
```

**Why one scene.** K, the number of scenes, is 1, the smallest there is. CPU rendering sets the time: on GitHub's 4 cores one scene's three cameras take about four minutes, and the G6 twin check renders one more image per sampled task that has a twin rule. G6 samples at least one task per family and camera among the batch's tasks, so a one-scene run sends all 10 of its tasks to the twin check (8 twins rendered), where the seven-scene quickstart sends 28 of 92. In run 47412629115 the quickstart was 10.9 of the check's 12.0 minutes; a second scene would add roughly six more (its three cameras and three more twins, estimated from these timings).

## Against the Mac

The reference is the Mac's own `vtf quickstart --device cpu` (Apple M4, Blender 5.3.0, code 7101949): one hash per scene, camera and task in [improvements/rerun_reference.json](improvements/rerun_reference.json), and which task belongs to which scene, with its G6 decisions, in [scripts/docker/reference_by_scene.json](../../scripts/docker/reference_by_scene.json), read from the same Mac run (it is written only if that run still reproduces all five reference hashes). `scripts/docker/compare_reference.py` compares item by item.

What a one-scene run must share with the seven-scene reference, and does:

- scene 0's scene file: its seed comes from the run seed and the scene's index, whatever the scene count;
- scene 0's settled scene: Blender settles each scene on its own;
- the tasks that pass scene 0's own gates, with their IDs and answers: the questions are drawn from the scene's seed and checked on its own renders;
- for each task that both runs sent to the twin check, the same decision and the same twin task.

What it need not share, by design: which tasks G6 samples. The sample is drawn per family and camera over all the tasks of the batch, and the quickstart's batch is the whole run, so a smaller run samples other tasks. A twin sampled only in the smaller run has no Mac twin to compare with; the comparison counts it as not comparable, never as a match.

| Truth | `check` (1 scene) | `full` (7 scenes) |
| --- | --- | --- |
| Scene files | match, 1 of 1 | match, 7 of 7 |
| Settled scenes | match, 1 of 1 | match, 7 of 7 |
| Task IDs | match: 10 of 10 tasks that passed the scene's gates, 4 of 4 twin decisions both made (6 twins sampled only in Docker) | match: 92 of 92, and 28 of 28 twin decisions |
| Answers | match, 13 of 13 tasks both hold (3 twin tasks not comparable) | match, 103 of 103 |
| Masks and depth (report only) | differ on 3 of 3 cameras | differ on 21 of 21 cameras |

`full` also runs `scripts/rerun_compare.py`, the rerun workflow's five hashes: scene files, settled scenes, task IDs and answers match; masks and depth differ, exactly as on [the first rerun](improvements/rerun.md).

**Masks and depth: what differs, measured.** The workflow keeps every camera's data passes, and `scripts/docker/pixel_diff.py` compares them with the Mac's pixel by pixel. Over the 21 cameras of `full` (16.5 million pixels per pass):

- object index: 4 pixels differ, at most one per camera, on 4 cameras;
- amodal masks: 5 pixels differ over 168 masks (0.0002% of mask pixels), on 4 cameras;
- depth: 15% of pixels differ, by rounding: at each camera's 99th percentile by at most 0.003 mm. 8 pixels differ by more than 1 mm: 4 are the pixels where the object index differs too, so each machine sees a different object there (the largest gap, 749 mm), and the other 4 differ by at most 15 mm. No pixel sees the background on one machine and an object on the other.

On `check`'s 3 cameras the object index and every mask are identical, and depth differs by at most 0.014 mm. So the hashes of these passes differ on every camera, but by floating-point rounding and a handful of edge pixels. No answer is computed from these pixels (answers come from the scene file, and they all match); gates G2 and G3 read them, and every task passed them on both machines.

## `tests`, `truth` and `mutation`

- **tests**: the whole suite inside the image, with Blender and all the CC0 assets in place: 385 passed, 3 strict xfail and none skipped in 3.3 minutes on the final run (GitHub's CI, which has neither, skips the tests that need them).
- **truth** (the one mode that needs the network): it downloads frozen v1's 3,181 task files and 745 settled scenes from [Hugging Face](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory) at revision 340929d (no image; `manifest.jsonl`'s SHA-256 matches [FROZEN.json](v1/FROZEN.json)) and the code that made v1 (commit c3e8ae2, programs 0.2.2) from GitHub. With that code, 3,181 of 3,181 settled scenes hash to their tasks' scene hash, task IDs recompute from their contents, and answers recompute from the scene files. Today's programs (0.4.0) give the same answer on 3,112: the 69 others are free-space questions, where programs 0.4.0 fixed the rule the blind audit found wrong (55 now yes, 14 now near ties, as DECISIONS.md records); v1 stays frozen. Anonymous Hugging Face downloads are rate limited (a Mac hit the limit after about a thousand files), so the mode waits when asked; on GitHub it took 4 to 6 minutes to download.
- **mutation**: `scripts/proof/mutation.py --run <check run> --json` on the check's one scene: 459 of 459 mutants caught, PASS, in 18.5 minutes on the final run ([mutation.md](mutation.md)). An earlier run on one scene said FAIL: three program faults that only the second computation caught on v1 had no task to expose them; three small tests now catch them on any run.

## The image

- `FROM --platform=linux/amd64 ubuntu:24.04@sha256:168a88cc…`: the digest pins the base image, the platform Blender's x64 build.
- [scripts/docker/setup_linux.sh](../../scripts/docker/setup_linux.sh) is the rerun workflow's setup: its system libraries plus what a bare image lacks and GitHub's runner has (X11 and font libraries, curl, xz); the official Blender 5.3.0 Linux x64 build checked against the same SHA-256; uv 0.13.1 checked against its release SHA-256; `uv sync --locked` (Python 3.12.15, managed by uv); then the quick recipe's 13 Poly Haven models and HDRI (they must download) and the rest of the asset manifest for the test suite and `truth` (62 MB in all).
- At run time the entrypoint calls the installed `vtf` and Python directly, never `uv run`; `UV_OFFLINE=1`; `ANTHROPIC_API_KEY` is removed from the quickstart's environment, so no model is called even if a judge passes a key.
- 1.0 GB (`docker image inspect`), built in 2.5 to 3.6 minutes on GitHub.

## Files

- [Dockerfile](../../Dockerfile), [.dockerignore](../../.dockerignore)
- [scripts/docker/](../../scripts/docker/): `setup_linux.sh`, `entrypoint.sh`, `judge.py` (the modes and the summary), `compare_reference.py` and `reference_by_scene.json` (the comparison), `truth.py`, `pixel_diff.py`, `ci_summary.py` (the workflow's job summary), `make_report.py` (writes [docker.json](docker.json) from the runs' artifacts)
- [.github/workflows/docker.yml](../../.github/workflows/docker.yml): builds the image on a GitHub machine exactly as above, runs `check`, `tests`, `mutation` and `truth` in one job and `full` in another, each from a fresh build; the job summaries show the counts, the comparison and the times, and the logs, summaries and data passes are kept as artifacts.
- [docker.json](docker.json): every number on this page, for the documents, the deck and the site (`check.minutes`, `check.scenes`, `check.tasks`, `full.minutes`, `image_size_gb`, `runs.check_url`, `runs.full_url`, `comparison.*`, `check.tail`, `truth.*`, `tests.*`).
