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

- **Name and status:** merged (command f54dda9 and eaefd3c; prediction f80a080, committed at 21:31:28 on 1 Dec, before the first render batch at 21:31:47; report, chart, sheet, stills and pack status f34618c; --export-only 4391af5).
- **In one sentence:** Ask the factory for the tasks a model fails: hunt mode picks scenes by geometry alone, ships 3.4 times as many trap tasks per scene as v1, and predicted the Claude models' trap accuracy before a single scene was rendered.
- **Chart:** docs/media/hunt_mode.png (and .svg); hard-case sheet docs/media/hunt_hard_cases.jpg; Explorer stills docs/media/improvements/ (hard cases and a hard scene at 1440 x 900, hard cases and the v1 view at 390 x 844).
- **Section:** README "Hunt mode: ask the factory for the tasks a model fails"; full report docs/reports/improvements/hunt.md; numbers docs/reports/improvements/hunt.json, the prediction hunt_prediction.json, the pack's status hunt_pack.json. After the freeze regenerates the v1 reports, a numbered section in docs/reports/v1/findings.md (from hunt.json's findings_section).
- **Numbers a judge will hear (all in hunt.json):** 1,844 candidates screened, 120 scenes kept, 96 past the settle check, 1,076 tasks shipped, 570 of them traps. 4.8 trap tasks per rendered scene against 1.4 in v1 (3.4 times). Like for like (tasks no audit rule flags, on both splits): overall Haiku 42% (v1 52%), Sonnet 54% (64%), Opus 60% (68%); on traps 32% (28%), 44% (43%), 51% (50%). Nearest-to-the-gripper traps: right 3 to 6% of the time. Predicted against observed trap accuracy: Haiku 30% and 32%, Sonnet 45% and 45%, Opus 52% and 52%, all inside the pre-registered interval. Quote free space only on audit-sound tasks.
- **Slide lines:** slide 6: Hunt mode: ask the factory for the tasks a model fails; it chooses scenes by geometry alone and ships 3.4 times as many trap tasks per scene. Slide 7: On the hard split's nearest-to-gripper traps the Claude models we tested are right 3 to 6% of the time, and their trap accuracy was predicted before rendering (Sonnet 45% predicted, 45% observed).
- **Video caption:** Ask the factory for the tasks a model fails. It predicted the score before rendering a single scene.
- **Links:** hunt.md sections 5 (accuracy, B is like for like) and 6 (predicted against observed); rerun the split: `uv run vtf hunt --recipe recipes/v1.yaml --seed 2 --candidates 1844 --keep 120 --out out/v1_hard`, then scripts/hunt_chain.sh steps 4 to 6 (render, validate, balance, baseline, ask), then `uv run python scripts/hunt_report.py --run out/v1_hard`; quick try without Blender or a key: `uv run vtf hunt --recipe recipes/quick.yaml --candidates 200 --keep 5 --out out/quick_hunt`; Explorer https://vtf-task-explorer.vercel.app/?pack=hard (live after the freeze exports both packs and deploys).
- **Run record:** out/v1_hard, code on main (pipeline unchanged from eaefd3c), programs 0.4.0, validate 0.3.0; manifest.jsonl sha256 c05877dd2d70ef26f75369fd5770dd0b2a923d4caf52076b774215b19fb9323b, rejected.jsonl 8209f9d6ada984c8db9334e835c827356deca130d3539aae55a388c3a7dff5eb (unchanged by the 3D step). 12 of 12 hard-case scenes have a checked scene.glb.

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

## Real photo (H1)

- **Name and status:** merged and deployed (brief VTF-11, 3 Dec): the question pre-registered in 3eb3737 at 21:44:39 IST before any model call; asks, S1, S2 and the Explorer pack in fc2c6c7; docs in 10f10c8. Live: https://vtf-task-explorer.vercel.app/?pack=real.
- **In one sentence:** A phone photo of a real table gets exact answers without AI: the mat's markers give the camera pose, the twin is rebuilt where each object really stands, and on this table the planned trap turned into a near tie, so the factory said so instead of showing it.
- **Which ending:** 2, the factory measures the sim-to-real gap. H1's tape question is a near tie on the real table (the real tape is 5.7 cm, not 4.5; it fits a 7.3 cm spot with 1.6 cm to spare, inside the 2 cm the program asks for a yes), and no clean 2D-shortcut trap remains among the 44 questions screened on this camera. On the photo's 5 tasks the four Claude settings we tested answer 20 of 20 right on the photo and 19 of 20 on its renders (Haiku 5.5 called the rendered kiwi a potato). One photo: counts, no intervals.
- **S1 and S2:** docs/video/segments/seg08_real_call.mp4 replays the one live call as captured (out/video/live_call_cast.json, answer in out/video/live_call.json): Claude Opus 5.5 (high) on "Would the lime fit on the table in the gap between the tape and the onion?", answered yes in 2.6 s, right (request req_011Chf6MtXwC6fnLpN8a3mp3). docs/video/segments/seg09_h1_twin.mp4: the photo beside its as-placed twin turning in the Explorer; still docs/media/pack/real_h1_twin.png. The S1 question is not a conflict, so S2 marks the answer's objects and has no orange 2D-shortcut mark.
- **Slide 9 line (rebuilt):** A real table, rebuilt as placed: the factory measures it. Planned render: truth yes, Sonnet and Opus both say no; real table: a near tie, so it is not asked; 4 settings x 5 tasks: 20 of 20 right on the photo, 19 of 20 on its renders.
- **Video caption:** A real photo, its table rebuilt as placed: the answer still comes from the twin, never from a model.
- **Desk-shot line (D2, in docs/video/edit.yaml):** He lifts the lime and sets it back in the gap between the tape and the onion; it fits, as the scene file says (a 15.8 cm spot, a 4.2 cm lime). Then he holds the tape over the gap between the bottle and the lime without setting it down: "Our real tape is wider, so the gap it needed is too close to call, and the factory never asks a question it can't answer exactly." (Not a trap: none survived the real table.)
- **Links:** docs/twins/real_h1.md (planned against measured, the screen, the pre-registration, the retake); every number in docs/reports/improvements/real_h1.json; findings.md section 12; VALIDATION.md G8 row and "The real photo of H1"; rerun `uv run python scripts/real_h1.py measure|build|screen|nudge|pack|report` (scripts/real_h1.py's header gives the order, with the register and sim-to-real commands between).
- **Retake (optional, the founder's call):** from the same phone spot, the bottle 0.5 cm back and the lime 1 cm toward the camera would make the tape question a clean yes with about 0.6 cm to spare on this twin.
- **Spend:** about $0.30 (the four settings once on 10 tasks, $0.29; the one live call, about $0.01).

## CI

- **CI is green again (sprint, 1 Dec):** in the ci workflow, the 35 tests that need the Poly Haven asset cache skip with a printed reason when the cache is missing (tests/conftest.py; only with the CI variable set and the cache missing, only for a missing-asset error). The local suite under scripts/blender_lock.sh still runs all 303, and the rerun workflow covers the full path on GitHub.

## For the freeze

The exact commands, in order, from the repo root of the release checkout (with out/ and assets/cache linked to the main checkout's). Each one that neither deploys nor uploads was run by the sprint on 2 Dec.

1. Regenerate the v1 reports, so the hooks show (the robot-cost section and the hunt-mode section in findings.md, the Robot consequence row in risk_cards.md):
   - `uv run python scripts/robot_cost.py --run out/v1` (reads docs/reports/v1/audit_robustness.json; rerun it after anything that changes that file)
   - `uv run python scripts/shortcut_findings.py --run out/v1`
   - `uv run python scripts/robustness_findings.py --run out/v1`
   - Run into a scratch folder (`--out <dir> --media <dir>`, with findings.json copied there first), they differ from docs/reports/v1 only by the two new sections and the new row.
2. Export the v1 Explorer pack, then the hard pack (both folders are gitignored, so both must be on disk before the deploy; web/node_modules installed so the glTF files are compressed):
   - the v1 command in web/README.md, "Rebuild the sample" (`uv run vtf export out/v1 --format explorer --out web/public/data --scenes 6 --results ... --gallery docs/reports/v1/findings.json`)
   - `uv run python scripts/hunt_pack.py --run out/v1_hard --export-only` (no Blender; the checked scene.glb files are already in out/v1_hard; writes web/public/data_hard, 8.3 MB)
   - `uv run python scripts/real_h1.py pack` (the real-photo pack; reuses the checked scene.glb in out/twins_real/glb_scratch; writes web/public/data_real, 0.5 MB)
3. Deploy the web app as the freeze usually does (not run by the sprint). Check https://vtf-task-explorer.vercel.app/?pack=hard and its Hard cases tab.
4. Start the rerun workflow on the release commit: `gh workflow run rerun.yml --ref main` (or `--ref <tag>` for a tag), then the badge and the run's summary are current. If code that changes the quickstart's output landed after 7101949, remake docs/reports/improvements/rerun_reference.json first (rerun.md says how), or the Mac comparison reports differences that are only the code's.
5. scripts/hf_release.py cannot package out/v1_hard as it is: it refuses a run without FROZEN.json, expects sweep/task_set.json, writes the v1 data card, and clears its --out folder first (the default is v1's release folder). Publishing the hard split on Hugging Face would need a FROZEN.json for it and a card of its own; the sprint changed nothing there.
