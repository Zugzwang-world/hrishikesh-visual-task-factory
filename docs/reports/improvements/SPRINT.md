# Improvement sprint VTF-10

Started 1 Dec 2026, 15:33 IST. Unattended. Three lanes, additive only: frozen v1 and every published number stay as they are. HANDOFF.md in this folder is what the freeze works from.

## Status per lane

| Lane | Improvement | Status |
| --- | --- | --- |
| A | What a wrong answer costs a robot | merging |
| B | Hunt mode: the factory makes the tasks the models fail | building the command |
| C | Rerun on GitHub's machines | building |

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

## Costs

| When | What | USD |
| --- | --- | --- |
| | Model calls so far | 0.00 |

Cap for the sprint: $25. Lane B alone stops at $20 (then every trap task plus a seeded sample of the rest).

## Asks

None yet.
