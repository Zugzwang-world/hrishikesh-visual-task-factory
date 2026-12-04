# VTF-13 run: lock for submission

The brief: [docs/briefs/VTF-13-submission-lock.md](../../briefs/VTF-13-submission-lock.md). No clock; at most three lanes at once. A "continue" in the morning starts from **Next** below.

## Preflight (5 Dec 2026, 00:3x IST)

- GitHub: logged in as Zugzwang-world (repo and workflow scopes). Vercel: zugzwang-world.
- Docker Desktop and Blender closed (only Docker's privileged helper is resident). Docker never runs on this Mac.
- Film: `out/film/vtf_tour.mp4`, 23,580,847 bytes, SHA-256 `b5964de7643401a9906fc7cf15443f10a61febf84ef1cfad9a1a911d0066b958`.
- Disk: 5.5 GB free at start. Removed 30 old worktrees whose commits are all on main and which held no uncommitted work (branches kept), and pruned uv's unused cache: 12 GB free. Docker Desktop's VM disk (43 GB) is not ours to delete. The Mac quickstart at the lock needs the 20 GB floor; decided there.
- `caffeinate -dimsu` running for the length of the run.
- Signing: ssh key loaded in the agent; commits signed.

## Lanes

| Lane | Branch / worktree | State |
| --- | --- | --- |
| A Docker | builder worktree (branch named in its hand-back) | running since 00:40: Dockerfile, modes, docker.yml, docs/reports/docker.* |
| B Proof (matrix, mutation) | builder worktree | running since 00:45: scripts/proof/matrix.py first (lane A calls it), then mutation.py and their reports |
| C Deck | builder worktree | running since 00:50: HTML on the template's frame, PDF to docs/slides/vtf_deck.pdf, notes.md |
| D Site | | waits for a free lane (at most three at once) |
| E Words | Coordinator, on main | form texts, both documents, README first screen, superseded labels, CHECKLIST guide rows: done; QA, WALKTHROUGH and the Docker/mutation lines wait for their results |
| F Harbor | | last; first cut |

## Log

- 00:3x preflight done; brief saved to docs/briefs/.
- 00:40 lane A out; 00:45 lane B; 00:50 lane C.
- Coordinator on main: `scripts/form_texts.py` (form fields into docs/submission.md, `--check` for limits), `docs/submission_inputs.json` (team), `scripts/site/numbers_lock.py` (the lock's tokens: DOCKER_* only when green, MATRIX_*, MUT_*, TESTS_PASSED, plus asset and recipe counts), `scripts/fill_docs.py` (`<!--n:KEY-->` spans in Markdown), docs/TECHNICAL_EXPLANATION.md, docs/VALIDATION_EVIDENCE.md, README first screen, superseded labels (docs/video, DEMO_STORY), repo homepage set, CHECKLIST guide rows.

## Token contract (fixed for every lane)

New numbers enter `web/public/site/numbers.json` through `scripts/site/numbers_lock.py` under: DOCKER_CHECK_MIN, DOCKER_FULL_MIN, DOCKER_IMAGE_GB, DOCKER_CHECK_URL, DOCKER_FULL_URL, DOCKER_CHECK_SCENES, DOCKER_CHECK_TASKS, MATRIX_SETS, MATRIX_TASKS, MUT_MADE, MUT_CAUGHT, MUT_SURVIVORS, TESTS_PASSED. Their files: docs/reports/docker.json, validation_matrix.json, mutation.json, lock/gate.json. Adjust numbers_lock.py to the real keys when each file lands.

## Next

- Merge lane B's matrix commit to main as soon as it exists (lane A needs it).
- When a lane finishes: review, merge, push; start lane D (site) in the freed slot.
- After Docker is green: README Docker lines, QA three answers, WALKTHROUGH rerun stop, form_texts (Docker clause appears by itself).
