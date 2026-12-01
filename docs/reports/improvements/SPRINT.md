# Improvement sprint VTF-10

Started 1 Dec 2026, 15:33 IST. Unattended. Three lanes, additive only: frozen v1 and every published number stay as they are. HANDOFF.md in this folder is what the freeze works from.

## Status per lane

| Lane | Improvement | Status |
| --- | --- | --- |
| A | What a wrong answer costs a robot | building |
| B | Hunt mode: the factory makes the tasks the models fail | building the command |
| C | Rerun on GitHub's machines | building |

## Decisions

One line each, with the reason.

- 15:33: work in worktree vtf-10-improvement-sprint-968013, with out/ and assets/cache linked to the main checkout's, as in DECISIONS.md (23 Nov). The main checkout is read only for this sprint.
- 15:33: signed commits work; the GitHub token carries the workflow scope; 28 GB free, above the 23 GB render threshold.
- 15:40: docs-only pushes skip the local test run; ruff and the test suite run locally (under the Blender lock) before every push that changes code, and CI runs both on every push.
- 15:40: Lane B's hunt screen ranks scenes by geometry only. scripts/hero_layouts.py weights conflicts by how often models fell for them (FOOL_WEIGHT); hunt reuses its sampling and screening code but not that weight, so no model answer reaches the choice of scenes.

## Costs

| When | What | USD |
| --- | --- | --- |
| | Model calls so far | 0.00 |

Cap for the sprint: $25. Lane B alone stops at $20 (then every trap task plus a seeded sample of the rest).

## Asks

None yet.
