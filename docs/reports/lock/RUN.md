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
| A Docker | merged | done: check 12.0 min and full 49.2 min green with networking off (run 47412629115, on the branch); image 1.0 GB. On main, run 47422734625's check failed at build: download.blender.org answered 403; setup now retries and falls back to official mirrors under the same SHA-256 (0f15a4a); run 47423387001 on main tests it |
| B Proof (matrix, mutation) | merged (3f5ebee) | done: matrix PASS on five sets (4,370 tasks); mutation 67,787 of 67,822 caught; three real faults found and pinned by strict xfail tests; 376 tests pass, 3 xfailed |
| C Deck | merged (bd5ee18) | done: docs/slides/vtf_deck.pdf, 19 pages, 0.93 MB; rebuild `uv run scripts/build_slides.py`; final rebuild after the last tokens, and refresh slide 11's screens after the deploy (`uv run --with playwright==1.64.0 python scripts/deck/assets.py --screens`) |
| D Site | phase 1 merged (15bc96c), not deployed | resume the same agent for phase 2 after lane A: DOCKER_CHECK_TAIL token (lines joined with newlines), the Docker reel, final numbers, prebuilt deploy, live gate; rollback target https://vtf-task-explorer-lf5iwbnsf-hrizzup.vercel.app |
| E Words | Coordinator, on main | form texts, both documents, README first screen, superseded labels, CHECKLIST guide rows: done; QA, WALKTHROUGH and the Docker/mutation lines wait for their results |
| F Harbor | merged (c90b646) | green first attempt: 12 v1 tasks, nop 0.0 and oracle 1.0, runs 47418606591 and 47419564140 |

## Log

- 00:3x preflight done; brief saved to docs/briefs/.
- 00:40 lane A out; 00:45 lane B; 00:50 lane C.
- Coordinator on main: `scripts/form_texts.py` (form fields into docs/submission.md, `--check` for limits), `docs/submission_inputs.json` (team), `scripts/site/numbers_lock.py` (the lock's tokens: DOCKER_* only when green, MATRIX_*, MUT_*, TESTS_PASSED, plus asset and recipe counts), `scripts/fill_docs.py` (`<!--n:KEY-->` spans in Markdown), docs/TECHNICAL_EXPLANATION.md, docs/VALIDATION_EVIDENCE.md, README first screen, superseded labels (docs/video, DEMO_STORY), repo homepage set, CHECKLIST guide rows.

- ~01:40 lane C merged; deck rebuilt with the matrix numbers (07a1f33); 308 tests pass.

- ~02:10 lane F merged; ~02:30 lane A merged; Docker, mutation, Harbor and test tokens in; README, QA (18 to 20), WALKTHROUGH, both documents, CHECKLIST updated; lane D resumed for phase 2 (no deploy).

- 02:29 Mac quickstart (out/quick_lock, 3.7 min GPU) matches the reference on all five hashes; v1 matches FROZEN.json; film hash unchanged (gate.json).
- 02:40 lane D phase 2 merged (fae6458); final runs dispatched on fae6458: CI green, harbor green (47425597804), rerun 47425592102 and docker 47425586372 running.
- 02:45 to 02:55 two fresh reviewers on the deck; lane C fixed all 24 points (459d0d1).
- 03:00 docker run 47423387001 (0f15a4a) green, but its report-only mutation step printed FAIL on the one-scene check run: three program faults only the second computation catches, and one scene exposes none. Lane B resumed: tests that catch them (tests only). After that merge, the final runs are dispatched again on the new head.

- 03:30 to 04:35 the proof lane's three tests (33c42e2): all 41 program faults caught by tests; final runs on 55ced01 all green (CI 47437081136, docker 47437096077, rerun 47437101193, harbor 47437107607); docker.json points at them; times quoted as spans.
- 04:40 to 05:05 lane D's first deploy (https://vtf-task-explorer-6w4mpjrbr-hrizzup.vercel.app): six of six locally and live; /deck.pdf byte-identical; form links set to /film/ and /deck.pdf; form, placeholder and link checks pass.
- 05:10 a fresh judge reviewed the live page: every row found, no broken link, overstatements flagged; documents fixed (917d451), deck fixed (f6231c0, bb74f5a), lane D resumed for the site fixes and a second gated deploy.

- 05:35 lane D's second deploy (https://vtf-task-explorer-q88oowsf1-hrizzup.vercel.app): six of six locally and live; /deck.pdf byte-identical to the repo's deck.
- 05:40 the lock gate: 385 tests, ruff, no placeholder, form within limits, 44 document links and 81 site links answering, film and v1.0-submission unchanged. Then the signed tag v1.1-submission and its release; the workflows dispatched on the tag itself.

## The lock, in order (as run)

1. Lane D phase 2 merged (reel from the Docker log, Harbor row, notes).
2. On that main: dispatch docker.yml, rerun.yml and harbor.yml; CI runs on push. Wait in the shell.
3. `uv run python scripts/docker/make_report.py --check-run ID --full-run ID` to point docker.json at the main runs; site_data --numbers; fill_docs; form_texts.
4. Resume lane D: deck screens from its local build (VTF_SITE=http://localhost:3100 uv run --with playwright==1.64.0 python scripts/deck/assets.py --screens), deck rebuild (uv run scripts/build_slides.py), site build, gate, one production deploy, live gate.
5. submission_inputs.json: video_url and slides_url to the live /film/ and /deck.pdf; form_texts --check.
6. Mac quickstart against the reference (needs 20 GB free; Blender lock), v1 against FROZEN.json, film hash.
7. Link check of README, documents, judges' page, deck. Reviews: a judge's eyes, a stranger on the deck, the contact sheet.
8. NOW.md, REPORT.md, signed tag v1.1-submission, release with the deck PDF and the run links.

## Token contract (fixed for every lane)

New numbers enter `web/public/site/numbers.json` through `scripts/site/numbers_lock.py` under: DOCKER_CHECK_MIN, DOCKER_FULL_MIN, DOCKER_IMAGE_GB, DOCKER_CHECK_URL, DOCKER_FULL_URL, DOCKER_CHECK_SCENES, DOCKER_CHECK_TASKS, MATRIX_SETS, MATRIX_TASKS, MUT_MADE, MUT_CAUGHT, MUT_SURVIVORS, TESTS_PASSED. Their files: docs/reports/docker.json, validation_matrix.json, mutation.json, lock/gate.json. Adjust numbers_lock.py to the real keys when each file lands.

## Next (after the lock)

- The founder's: paste the form fields from docs/submission.md, upload docs/slides/vtf_deck.pdf, submit by 6 Dec, 23:55 IST. Optional: the film's YouTube link into docs/submission_inputs.json (`film_youtube_url`), then the film page picks it up on the next deploy.

## Earlier next steps

- Lane B's matrix is on main (1706701, 22d3d47); lane A was told.
- When a lane finishes: review, merge, push; start lane D (site) in the freed slot.
- After Docker is green: README Docker lines, QA three answers, WALKTHROUGH rerun stop, form_texts (Docker clause appears by itself).
