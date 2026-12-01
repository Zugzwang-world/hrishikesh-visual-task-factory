# Handoff from the improvement sprint (VTF-10)

What the freeze and the presentation work from. One entry per lane, written when the lane merges or is dropped. Every number lives in the numbers file each entry names; nobody retypes one.

## Lane A: what a wrong answer costs a robot

- **Name and status:** merged (74e0c97; audit-sound view and deterministic SVG in d389346).
- **In one sentence:** Sent to pick the object nearest its gripper, a robot following the Claude models we tested grabs the wrong object about one time in four, and 39 to 64 times in 100 on trap tasks, mostly the object that only looks nearest in the image.
- **Chart:** docs/media/robot_cost.png (and .svg).
- **Section:** README "What a wrong answer costs a robot" (right after the headline finding); full report docs/reports/improvements/robot_cost.md; every number in docs/reports/improvements/robot_cost.json (view audit_sound). After the freeze regenerates the v1 reports: a numbered section "What a wrong answer costs a robot" in docs/reports/v1/findings.md and a "Robot consequence" row in docs/reports/v1/risk_cards.md.
- **Slide line (slide 2):** A wrong answer is a wrong grasp: 25 to 27 in 100 picks go to the wrong object, 39 to 64 in 100 on trap tasks.
- **Video caption, opening:** On our trap scenes, a robot following the Claude models we tested reaches for the wrong object up to 64 times in 100.
- **Video caption, closing:** A wrong answer is a wrong grasp. The factory finds those answers before a robot acts on them.
- **Links:** report docs/reports/improvements/robot_cost.md; rerun `uv run python scripts/robot_cost.py --run out/v1`; Explorer: the existing conflict gallery (?view=gallery) shows the same trap tasks; no new view.
- **Note:** the free-space rates count only tasks the founder's blind audit found sound (2 to 9 collisions in 100). Counted on every v1 task they look like 15 to 24, because of the free-space bug the audit found. Quote only the sound-task numbers.

## Lane B: hunt mode

- **Name and status:** in progress.
- **In one sentence:**
- **Chart:**
- **Section:**
- **Slide line:**
- **Video caption:**
- **Links:**

## Lane C: rerun on GitHub's machines

- **Name and status:** merged (3b268b1, 229feb4, 94d73b2); green on its first workflow run.
- **In one sentence:** Anyone can rerun the factory on GitHub's own Linux machines with no API key, and it rebuilds the same scenes, questions and answers as our Mac.
- **Chart:** none; the README badge and the run's summary page.
- **Section:** README, Quickstart: the badge and "Rerun on GitHub's machines"; full report docs/reports/improvements/rerun.md; numbers in docs/reports/improvements/rerun_reference.json and the run's summary.
- **Slide line (slide 11):** Rerun on GitHub's machines with no key: same scenes, task IDs and answers on Linux as on the Mac; fake oracle 100%, verify ALL MATCH.
- **Video caption:** Fork it, press Run workflow: GitHub's machine rebuilds the same scenes and answers.
- **Links:** first run https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46633525367; workflow https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml; rerun: Actions, rerun, Run workflow (or `gh workflow run rerun.yml --ref main`); no Explorer view.
- **Mac against Linux:** scene files, settled scenes, task IDs and answers match; masks and depth (object index, depth, amodal masks as decoded pixels) differ on all 21 cameras. Existing sentences that claim more than one machine shows, to qualify in the freeze ("on one machine"; not changed by the sprint):
  - README.md, the G7 row of the gate table: "Same seed, same scene file, masks, depth and answer, byte for byte".
  - README.md, Quickstart: "Expect `truth ALL MATCH` (scene files, settled scenes, object index, depth, masks, answers and G7 hashes exact)" (true for verify on one machine; the new paragraph below it says so).
  - docs/VALIDATION.md, rule C: "Exact on every re-render, GPU or CPU: ... object index, depth and amodal masks (equal arrays)".
  - docs/VALIDATION.md, the G7 row: "scene re-sampled from the seed and compared byte for byte" (holds for the scene file everywhere; the index and depth hashes only per machine).
  - docs/ARCHITECTURE.md, commands: "--device cpu for byte-identical images" (per machine).
  - docs/thinking-partner/CHECKLIST.md J1 and docs/reports/quickstart_check.md: "matches another checkout byte for byte in scene files, masks, depth" (two checkouts on the same Mac; true as written).
- **Note:** the reference was made on 7101949 (programs 0.4.0). If code that changes the quickstart's output lands before the release, remake it (rerun.md says how), or the comparison will report differences that are only the code's.

## CI

- **CI is green again (sprint, 1 Dec):** in the ci workflow, the 35 tests that need the Poly Haven asset cache skip with a printed reason when the cache is missing (tests/conftest.py; only with the CI variable set and the cache missing, only for a missing-asset error). The local suite under scripts/blender_lock.sh still runs all 303, and the rerun workflow covers the full path on GitHub.

## For the freeze

The exact commands, in order. Each one that neither deploys nor uploads was run by the sprint.

1. Regenerate the v1 reports, so the hooks show: to come.
2. Export the v1 Explorer pack, then the hard pack: to come.
3. Deploy: to come.
4. Start the rerun workflow on the release commit: to come.
5. Can scripts/hf_release.py package out/v1_hard as it is: to come.
