# Improvement sprint VTF-10

Started 1 Dec 2026, 15:33 IST. Unattended. Three lanes, additive only: frozen v1 and every published number stay as they are. HANDOFF.md in this folder is what the freeze works from.

## Status per lane

| Lane | Improvement | Status |
| --- | --- | --- |
| A | What a wrong answer costs a robot | merged (74e0c97) |
| B | Hunt mode: the factory makes the tasks the models fail | command, report and pack code merged; hard split screening (restarted 19:22) |
| C | Rerun on GitHub's machines | merged; green on the first run |

## Decisions

One line each, with the reason.

- 15:33: work in worktree vtf-10-improvement-sprint-968013, with out/ and assets/cache linked to the main checkout's, as in DECISIONS.md (23 Nov). The main checkout is read only for this sprint.
- 15:33: signed commits work; the GitHub token carries the workflow scope; 28 GB free, above the 23 GB render threshold.
- 15:40: docs-only pushes skip the local test run; ruff and the test suite run locally (under the Blender lock) before every push that changes code, and CI runs both on every push.
- 15:40: Lane B's hunt screen ranks scenes by geometry only. scripts/hero_layouts.py weights conflicts by how often models fell for them (FOOL_WEIGHT); hunt reuses its sampling and screening code but not that weight, so no model answer reaches the choice of scenes.
- Lane A: a wrong grasp is an answer that names another object in the image. An answer that names no single object in the image (an object that is not there, or a name two objects share) is a fourth outcome, "names no object", so no wrong grasp is counted where the robot would have no target.
- Lane A leads with the tasks the founder's blind audit found sound. The other session's audit (not yet on main) found that v1's free-space program says no where the item fits beside the object in the way; 35 of the 46 free-space traps carry that bug or the frame-cut bug, so on every task "collisions" (15 to 24 in 100) are mostly the factory's own wrong truth, and on sound tasks they are 2 to 9 in 100. robot_cost.py reads the bug list from docs/reports/v1/audit_robustness.json; the committed numbers were computed from the other session's copy of that file (read only), and the freeze reruns robot_cost.py once the file is on main.
- Lane A hook: the improvement sections are added by a small wrapper on findings.md, called in both scripts that write it, not inside markdown(), whose lines the other session is changing. The risk-card row sits in robustness_findings.py, which the other session does not touch.
- Lane A check: regenerating into a scratch folder differs from docs/reports/v1 only by the new section, the new row, and one blank line that markdown() already emits today without the hook (the committed findings.md has it collapsed). findings.json and the three charts are byte-identical.
- 15:57 Lane A merged at 74e0c97 after ruff and the full suite under the lock (297 passed).
- 16:05 The other session pushed programs 0.4.0 and validate 0.3.0 (the audit's two fixes) before the hunt started, so the hard split is screened, rendered and validated on them. v1 stays frozen on its own code.
- Lane A: robot_cost.json was recomputed from docs/reports/v1/audit_robustness.json once it reached main; the numbers are unchanged. The SVG is now the same on every run (fixed hash salt, no date).
- Lane B hunt, the builder's choices: the caps (2 traps per family, 3 per camera) apply per camera and a scene's score is the sum over its cameras; ties go to more trap families, then more traps, then the lower candidate index. A trap is pinned only if G4's margins also hold on the ray cast of the sampled poses, so pins are likelier to survive the settle. Over the 35% family cap, pins are dropped or swapped from the lowest-ranked scenes, and a scene left with none is replaced by the next candidate. The screen uses 8 processes; 1 and 2 processes give byte-identical folders (test).
- Lane B hunt, contract edits: RunInfo gained an optional hunt block, left out when empty, so vtf generate writes run.json exactly as before; a pinned question takes the proposer's own wording when the proposer offers the same question (a pinned zone question says "yellow reach zone", not the zone's id). Pins without a camera behave as before.
- 16:06 The hard split runs from a frozen worktree, .claude/worktrees/run-v1-hard at 3cf1533, as v1 did (DECISIONS.md, 23 Nov, "Frozen code for long runs"): scripts/hunt_chain.sh, detached, with caffeinate tied to its process. Hunt started at 16:06 with 8 processes; the builder measured about 44 candidates a minute, so the 21:30 stop should not be needed.
- Lane B review runs on the hunt code while the hunt screens; if it finds a bug in the screen, the folder is rebuilt before any render (no model answers depend on it yet).
- Lane B answers: scripts/hunt_ask.py sends a seeded 100 tasks per setting, projects the whole split from their cost, and asks every shipped task unless that passes $20 with a $1 allowance for the G5 baseline; then every trap task plus a seeded sample of the rest.
- scripts/hf_release.py cannot package out/v1_hard as it is: it refuses without a FROZEN.json, expects sweep/task_set.json, writes a v1-only data card, and wipes its --out folder first (the default is v1's release folder). Not changed.
- 16:38 Lane B review (reviewer, opus at high): safe to merge; 301 tests passed; 3 and 4 processes gave byte-identical folders; hunt.py never imports the eval code, so no model answer reaches the choice; vtf generate, unpinned and existing pinned runs, the cache key and every version are unchanged. Kept as is, logged: (1) the 35% family cap is set from the families seen over all candidates, so a recipe whose kept scenes cannot spread over three families could keep nothing; v1's recipe has traps in all six families, so the hard split is not affected. (2) Kept scenes are numbered by the traps they still pin after the family cap, which is their final capped score, then by screen rank. (3) The screen table's per-scene score uses the per-camera cap of 3 whatever the recipe says; v1's recipe gives 3 anyway. (4) Reusing an --out folder of a different hunt is refused only after the screen. None changes out/v1_hard, so the running hunt goes on.
- 16:38 The screen runs at about 11 candidates a minute, not the 44 measured on 40 candidates, while other sessions' Blender renders share the machine; 2,000 candidates should end around 19:10, before the 21:30 stop.
- 16:40 Mistake, owned: the hunt command and the lane B scripts were pushed to main (b336bfa) without the local test run. The Blender lock refused to start the suite because free disk was at 19 GB, below the 20 GB floor, and a pipe hid the refusal. The builder's run (299 passed) and the reviewer's (301 passed) were on the same code; the suite was rerun under the lock as soon as disk allowed (301 passed, 16:50).
- 16:40 CI on main has failed on every push since well before this sprint (the last 12 runs, from November): the tests that need the Poly Haven asset cache fail on GitHub's machine, which never downloads it (17 failed, 18 errors, all "asset ... not found"). Not caused by the sprint and not in its brief, so not fixed; the local suite under the lock is the check.
- 16:45 Disk: free space had fallen from 28 to 19 GB in an hour, mostly swap (5 to 13 GB) while the hunt's 8 screen processes (about 1 GB each) shared the machine with other renders. Cleared app caches outside the project, as on 23 Nov (DECISIONS.md, "Free disk"): VS Code update files 1.6 GB, Chrome's HTTP and code caches 0.75 GB, the older Playwright browsers for Go 0.25 GB, unreferenced pnpm packages and Homebrew downloads 0.5 GB. 22 GB free after. Docker's data, the newest Playwright browsers and the Playwright MCP profile untouched.
- 16:50 Swap kept growing (16 GB) and free disk fell back to 19 GB whenever a Blender render ran beside the hunt's 8 screen processes (8.5 GB together, steady, no leak), so the lock's floor was refusing everyone's renders, the other session's included. Stopped the hunt at 550 of 2,000 candidates and restarted it on 4 processes (worker count does not change the folder; tested): swap fell to 9.4 GB and free disk rose to 25 GB at once. At about half the speed, the 21:30 stop may cut the screen short of 2,000; at least 1,000 are needed and expected.
- 16:10 Lane C: main moved to programs 0.4.0 while the Mac reference was being made, so the builder remade it on the new code (7101949) before pushing; the reference records that commit.
- 17:00 Lane C green on its first workflow run (1 of 3 allowed; about 50 minutes, 44 of them the CPU quickstart): fake oracle 100% of 103, verify truth ALL MATCH. Linux against the Mac: scene files, settled scenes, task IDs and answers match; masks and depth differ on all 21 cameras. Said plainly in rerun.md and the README; the sentences that claim more are listed in HANDOFF.md for the freeze. No change under packages/.
- 19:20 The hunt on 4 processes stalled: no progress after 700 of 2,000 candidates (about 17:40), each process at about 4.2 GB and half a CPU, swap at 16 GB, free disk at 18 GB. Cause: the ray caster keeps up to 128 asset meshes and their intersectors per process, keyed by asset and scale; every object in a v1 scene draws its own scale, so the cache never hits across candidates and simply fills (about 4 GB per process). Fix: vtf hunt empties those two caches after each candidate (eaefd3c; results unchanged, as caching never changes an answer; one process now peaks at 1.8 GB). Restarted the screen from candidate 0 at 19:22 on 5 processes, from the frozen worktree moved to eaefd3c; the 21:30 stop stands.
- 19:27 Lane B report and pack code merged after the second review's seven fixes (prediction shown both as pre-registered and recombined on the scored trap mix; timing worded from the times; weights from the scored tasks; chips without "no reply"; a missing setting stated) and the full suite under the lock (303 passed). The four Explorer stills from the stand-in run (fake answers) stay off main; they are retaken on the real pack.

## Costs

| When | What | USD |
| --- | --- | --- |
| | Model calls so far | 0.00 |

Cap for the sprint: $25. Lane B alone stops at $20 (then every trap task plus a seeded sample of the rest).

## Asks

None yet.
