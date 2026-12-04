# NOW

**Updated:** 5 Dec 2026, about 05:45 IST (VTF-13 done: locked for submission)
**Stage:** Locked. Tag `v1.1-submission` (signed) with a GitHub release carrying the deck; `v1.0-submission` (94308fd) unmoved as the frozen data. **Read [docs/reports/lock/REPORT.md](../reports/lock/REPORT.md) first.** What is left is the founder's: paste the form fields from [docs/submission.md](../submission.md), upload [docs/slides/vtf_deck.pdf](../slides/vtf_deck.pdf), submit; optionally upload the film to YouTube.
**Deadline:** the form closes 6 Dec 2026, 23:55 IST.

## Lock for submission (VTF-13, 5 Dec)

- **Docker:** `docker build -t vtf .` and `docker run --rm vtf` from a fresh clone: a short check of 9 to 12 minutes on 4 cores, PASS or FAIL, no key and no network. Green on the final code (run 47437096077: check 8.9 min, full 35.9 min, tests, mutation and truth modes too). [docs/reports/docker.md](../reports/docker.md).
- **Validation matrix:** nop 0 and oracle 1 on every family of five sets (4,370 tasks), and inside Docker. [validation_matrix.md](../reports/validation_matrix.md).
- **Mutation testing:** 67,787 of 67,822 caught on frozen v1, every survivor named; three real faults in shipped code found (none changes a shipped answer), each pinned by a strict xfail test. [mutation.md](../reports/mutation.md).
- **Harbor:** 12 v1 tasks as Harbor 0.25 task folders, nop 0.0 and oracle 1.0 on GitHub. [harbor.md](../reports/harbor.md).
- **Documents:** [TECHNICAL_EXPLANATION.md](../TECHNICAL_EXPLANATION.md) and [VALIDATION_EVIDENCE.md](../VALIDATION_EVIDENCE.md) under the guide's headings; README's first screen is the judge's path; QA answers 18 to 20; the superseded video plan labelled.
- **Deck:** docs/slides/vtf_deck.pdf, 19 pages on the template, 0.94 MB, every section in order, reviewed by a stranger, a layout judge and a judge's review of the live site, every point fixed; live at /deck.pdf, byte for byte.
- **Site:** two production deploys, each gated locally and live (the second, https://vtf-task-explorer-q88oowsf1-hrizzup.vercel.app, only corrected wording a fresh judge flagged). The judges' page is the organizers' guide, ticked, with a way to check each row and the judge's own ticks; /film/ plays the film; a replay of a real Docker run.
- **Form:** every field's exact text in docs/submission.md, generated from the tokens; `scripts/form_texts.py --check` passes (brief 991 characters, stack 623).
- **Identity:** the Mac quickstart matches the reference on all five hashes; v1 matches FROZEN.json; the film's SHA-256 unchanged. 385 tests pass, 3 strict xfail; CI green.
- **Numbers:** every new number through numbers.json (scripts/site/numbers_lock.py), into the site, the deck, the form (`scripts/form_texts.py`) and the Markdown (`scripts/fill_docs.py`).

## The guided site and its film (VTF-12, 4 Dec)

- **Live:** https://vtf-task-explorer.vercel.app is the ten-chapter guided tour over a live 3D workcell (guide switch, right arrow alone, Under the hood at every stop); the Task Explorer moved to https://vtf-task-explorer.vercel.app/explore/ (every old link still opens what it did); https://vtf-task-explorer.vercel.app/judges/ maps every ask and criterion to its proof; /report/ unchanged. Deployed once from main 3c01095.
- **Checks:** the six-part gate passed on the local build and again live; the Explorer check is clean at both sizes; 305 tests, lint and CI green; a stranger with no context answered all seven questions right; 21 on-screen figures re-read from their files, all match. Evidence in docs/reports/site/.
- **Film, first cut:** out/film/vtf_tour.mp4, 2:57, Daniel's voice (Eleven v4, chosen by pace), ochre subtitles, voice only (the plan refused music), three cut lines dropped by the length rule; voice-only copy, captions.srt, auditions in out/film/auditions/; chapter stills in docs/media/site/. **Nobody has listened to it.** Remake: `uv run python scripts/film/make_film.py`.
- **Remake the site's data:** `uv run python scripts/site_data.py` (numbers.json from the report files, plus each lane's media); the gate: `uv run --with playwright==1.64.0 python scripts/site/check_site.py` against a served build.
- **Next:** the founder's walk and listen, then refinements; the deck on the organizers' template; the uploads and the form.

## Tech freeze (v1.0-submission, 3 Dec)

- **Tag:** v1.0-submission on 94308fd, signed and verified. Release: https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/releases/tag/v1.0-submission
- **Rerun on that commit: green** (https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47169742699): fake oracle 100% of 103, verify ALL MATCH; against the Mac, scene files, settled scenes, 103 task IDs and 103 answers match; masks and depth differ on 21 of 21 cameras, as documented. CI green on it too.
- **Explorer, redeployed once:** the dataset report is live at https://vtf-task-explorer.vercel.app/report/, linked from How it's verified and from the README. All three packs (v1, ?pack=hard, ?pack=real) checked live at 1440 x 900 and 390 x 844: no errors, no broken images, no text under 12 px, no overflow (out/explorer_check_final/).
- **Walkthrough:** [docs/WALKTHROUGH.md](../WALKTHROUGH.md), ten stops, linked at the top of the README. Links checked: 67 in README.md, WALKTHROUGH.md, submission.md and QA.md, none broken; 15 in the release notes, none broken; the Hugging Face card has none dead.
- **Retake and sizes:** decided 3 Dec, neither; the real photo stays ending 2, final.
- **Checks:** 305 tests pass, lint clean; `refresh_numbers.py --check` leaves only TEAM_NAME, TEAM_LEADER, VIDEO_URL and SLIDES_URL.

## The real H1 photo (brief VTF-11, 3 Dec)

- **Photo:** IMG_7051 (iPhone 15 Pro, a crop of the full frame, so a 30.55 mm focal length). G8 against the planned H1 rejects it (the kiwi 3.7 cm off); the scene counts as placed, so the twin was rebuilt as placed (hero_0297_asplaced): tape 5.7 cm across, bottle base 6.9, lime 4.1, objects 0.3 to 1.8 cm from their planned spots. G8 passes against it. Table: [docs/twins/real_h1.md](../twins/real_h1.md).
- **Ending 2: the factory measures the sim-to-real gap.** H1's tape question is a near tie on the real table (a 7.3 cm spot for a 5.7 cm tape: 1.6 cm spare, the program asks 2), and no clean trap remains among the 44 questions on this camera. So S1 asked the cleanest question, pre-registered before any model call (commit 3eb3737, 21:44:39 IST): "Would the lime fit on the table in the gap between the tape and the onion?" Truth yes.
- **Answers, asked once:** the four Claude settings we tested, 20 of 20 right on the photo's 5 tasks, 19 of 20 on their renders (Haiku 5.5 called the rendered kiwi a potato). S1, one live call: Opus 5.5 high said yes, right.
- **Shipped:** S1 and S2 segments (seg08, seg09), the Explorer's ?pack=real with a Real photo tab, findings section 12, VALIDATION's G8 row, the README line, slide 9 and the video's photo lines rewritten for ending 2, the Hugging Face card's known-issues section, every placeholder but the founder's four. Handoff entry: [HANDOFF.md](../reports/improvements/HANDOFF.md), "Real photo (H1)".

## Improvement sprint (VTF-10)

- Merged, all three lanes: robot cost (25 to 27 wrong grasps in 100, 39 to 64 on traps), the rerun on GitHub (green; Linux matches the Mac except masks and depth), and hunt mode (hard split of 1,076 tasks: 3.4 times as many traps per scene, nearest-to-gripper traps right 3 to 6%, trap accuracy predicted before rendering). CI is green again.
- Sprint's own model spend: $9.20 (cap $25), all in lane B.
- The freeze ran [HANDOFF.md](../reports/improvements/HANDOFF.md)'s list on 2 Dec (next section); the sprint's decisions and Asks are in [SPRINT.md](../reports/improvements/SPRINT.md).

## The freeze (2 Dec, release commit 93b21a3)

- **Reports:** findings.md has section 10 (what a wrong answer costs a robot) and section 11 (hunt mode); risk_cards.md has the Robot consequence row. Everything else regenerated byte for byte.
- **Explorer, live:** https://vtf-task-explorer.vercel.app with the refilled conflict gallery and the live-check fixes, and https://vtf-task-explorer.vercel.app/?pack=hard with its Hard cases tab (12 hard cases, 3D on all). Live check at 1440 x 900 and 390 x 844: no errors, no text under 12 px, no overflow; GitHub and Hugging Face links all answer (out/explorer_check_freeze/).
- **Qualified:** README, VALIDATION and ARCHITECTURE now say masks and depth match on one machine; across Mac and Linux the scene files, settled scenes, task IDs and answers do.
- **Rerun, green on the release commit** (https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46845054502, 26 minutes): fake oracle 100% of 103, verify `truth ALL MATCH`; against the Mac, scene files, settled scenes, 103 task IDs and 103 answers match, masks and depth differ on 21 of 21 cameras, as documented. CI green too. The reference was not remade (no quickstart-changing code since 7101949).
- **Hugging Face:** untouched. out/v1_hard stays off it; the v1 card's known-issues section waits for the photo part's upload.

## Decisions in force

- The tech is frozen at v1.0-submission; after it, only fixes the walkthrough or the presentation find.
- Claude models only: Haiku 5.5 high, Sonnet 5.5 high, Opus 5.5 high and xhigh. Never Fable or Mythos. Findings speak only about the Claude models we tested.
- v1 is canonical and frozen: 300 scenes, 3,181 tasks, its four hashes unchanged. Programs 0.4.0 and validate 0.3.0 change new runs only.
- The video follows [docs/DEMO_STORY.md](../DEMO_STORY.md). The audit supports "a person does better", not "a person gets them right".

## What the audit found (branch claude/vtf-08-phase-2-audit-94d657, fast-forwarded onto main)

- **Score** ([human_vs_models.md](../reports/v1/human_vs_models.md)): the founder answered 130 of 150. 95 right, 73% (65 to 80%), against 54 to 66% for the four Claude settings on exactly the same tasks; 80% against 55 to 70% with the 11 Can't tells (8.5%) left out. Conflict tasks: 66% against 30 to 48% (72% against 32 to 52% without Can't tells). Export kept in [docs/reports/v1/audit/](../reports/v1/audit/).
- **Every miss re-checked** ([labels.json](../reports/v1/audit/labels.json)), 42 tasks: 7 our bug, 21 ambiguous, 14 human error. Of the 24 wrong answers: 2 bug, 11 ambiguous, 11 human error. G1 and G2 re-run on today's code reproduce v1's answer on all 42.
- **Two bugs, fixed at the source** (tests 299 of 299 pass):
  - Free space, programs 0.4.0: v1 said no whenever anything entered the corridor, even when the item fitted beside it. Now "between" is the hull of both footprints. 55 of v1's 72 "blocked" answers become yes, 14 near ties.
  - G3, validate 0.3.0: visibility ignored the part of an object outside the frame (a pot 5% in frame counted as fully visible). 206 v1 tasks are affected.
  - Also reworded in_zone's "centred within the zone".
- **Naming:** of the five blanks, two are real naming problems, the lime asset (renders yellow) and the "tin" (reads as a bottle, next to a "can"). "Hammer" from the gripper camera (only the handle shows) is unfair too.
- **Headline holds** ([audit_robustness.md](../reports/v1/audit_robustness.md)): every repeated cause written as a rule, 619 v1 tasks; without them the gap is 30, 31, 26, 24 points (was 25, 24, 26, 26). On the 106 clear tasks the founder's own gap is 8 points; the models' are 28 to 36.
- **Filled:** VALIDATION.md audit section, findings.md section 9 (generated), README limits line, DEMO_STORY, slide 10, submission.md, QA.md. Quickstart now gives 103 tasks (was 110); QA and slides updated.

## Photo-phase prep (1 Dec evening, merged to main; the Explorer part deployed in the freeze)

- **Live-check fixes 1 to 4 and 6 merged** (founder approved; 5 and 7 skipped). Gallery: the three wrong free-space cards are out, refilled by the same rule from tasks outside the audit's 619 (scene_0214 relation, scene_0261 and scene_0090 occlusion). First screen: the audit result and the G3 frame-cut known issue. Phone: the verified panel starts closed and the chips scroll in one row, so the first scene image starts about 590 px down (was about 1,230). Smallest text 12 px (13 px on a phone). Hugging Face card: a known-issues section, written but not uploaded. Checked locally at 1440 x 900 and 390 x 844: no text under 12 px, no overflow, no page errors. Deployed in the freeze; the card ships with the photo part's upload.
- **Backup hero layouts re-picked** from pieces already on the list (OPEN 22 closed): H2 hero_2366, "Is there room to place the lime on the table between the kiwi and the tape?" (yes: 9.5 cm gap, 6.3 cm lime); H3 hero_1019, "Would the onion fit on the table in the gap between the tape and the lime?" (yes: 10.2 cm gap, 7.3 cm onion). Sonnet 5.5 and Opus 5.5 (high) both say no to both on the render. H1 unchanged and first. The lemon and the purple bottle are off the shopping list: 6 kinds, 8 pieces. docs/twins/trap_check.md, hero_layouts.pdf, photo_session.md and .pdf, shopping_list.md.

## Live check, as a judge sees it (1 Dec, report only; screenshots in out/explorer_check/ in the main checkout)

Works: the Explorer loads in about 2.6 s at 1440 x 900 and 390 x 844. The trap card opens its 3D view at once. The view turns by mouse, and on the phone by one-finger drag without scrolling the page. The three cameras switch, gate evidence opens, the model chips match findings.md, and there are no dead links or broken images on the Explorer, GitHub or Hugging Face. Problems:

1. The conflict gallery's three free-space cards (scene_0180, scene_0193, scene_0285) show a v1 truth of "no" that the audit proved wrong. The models' "yes" there was right. laptop/2_gallery_cards.png, phone/2_gallery_full.png.
2. The first screen still says the founder's audit is "still to come", and its G3 line says everything needed is visible (99.5%) without the frame-cut caveat. laptop/1_verify_panel.png, phone/1_first_screen_full.png.
3. Phone: the model chips and the verified panel fill the first screen; the first scene image is about one and a half screens down. phone/1_first_screen.png.
4. Small text, 10 to 11 px, on tags, the "took the 2D shortcut" labels and gate evidence; hardest to read on the phone. phone/3_trap_models.png.
5. Console: two three.js deprecation warnings on every load (THREE.Clock, PCFSoftShadowMap). No errors. report.json.
6. Hugging Face: the data card has no known-issues line for the two audit bugs. hf_top.png.
7. Hugging Face shows 4.96 GB total where our docs say 2.54 GB (probably its own conversion; unverified). hf_top.png.
8. GitHub: the README said the audit was "still being done"; fixed by this push.

What can wait is in OPEN.md (19 to 23). Fixes 1 to 4 and 6 are on main since the evening of 1 Dec (above); 5 and 7 are skipped.

## Placeholders left

- Founder-only: team name and leader, the video and slides links (docs/submission_inputs.json). Everything else is filled (refresh_numbers.py, 3 Dec).

## Running cost of model calls

- Photo-phase prep: Sonnet 5.5 and Opus 5.5 at high on 103 hero conflict tasks each, batched, $0.97. The freeze: no model calls.
- The real H1 photo (VTF-11): the four settings once on 10 tasks, $0.29; the one live S1 call, about $0.01. About $0.30 of the $5 cap. Total about $56.73, with the sprint's $9.20.

## Asks

- ~~Fixes from the live check~~: answered 1 Dec (yes to 1, 2, 3, 4 and 6; no to 5 and 7). Live since the freeze (2 Dec); the Hugging Face card section ships with the photo part's upload.
- ~~Sizes and one retake~~: decided 3 Dec, neither; ending 2 is final.
- **Team details:** your team name and team leader name exactly as registered on hack2skill.
- **Video and slide rules:** check the dashboard, or ask at the 2 Dec AMA: the video's length limit and format, and whether video and slides go in as links. We assume 3 minutes and links.
- **Desk shots:** film the four desk shots and read the voice-over (docs/video/shot_list.pdf; D2 is now the lime back into its gap, then the tape held over the near-tie gap); AirDrop them into video/inbox/ in the main checkout.
- **At the end:** upload the video (unlisted YouTube) and the slides (Google Slides, anyone with the link) and say both links.
- **Keys:** revoke the old Anthropic key in the Anthropic Console, if not done yet. Turn on two-factor authentication for Vercel: https://vercel.com/account/settings/authentication?setup=authenticator

## Next

0. `git pull` in the main checkout.
1. ~~Sizes or a retake~~: decided 3 Dec, neither; ending 2 is final.
2. **Recordings that show the old Explorer:** `uv run --with playwright==1.64.0 python scripts/record_screens/record.py --only seg01,seg02,pack` (gallery_overview.png still shows scene_0180); re-record seg05 if the quickstart count on screen should read 103 (OPEN 23).
3. **The presentation chat** builds slides and video from HANDOFF.md; `uv run scripts/refresh_numbers.py --check` lists what is left.

Then the founder records, `scripts/make_video.sh` builds the video, and the founder uploads and submits (P28, P29).
