# NOW

**Updated:** 1 Dec 2026, 15:10 IST (end of VTF-08 Phase 2, audit part, unattended)
**Stage:** **Stage 5, demo pack, on frozen v1.** The founder's blind audit is scored, every miss is traced to its cause, two bugs are fixed for new runs, and the audit placeholder is filled everywhere. **The photo part of Phase 2 comes next.**
**Deadline:** submissions close 6 Dec, 11:59 PM IST (organizers' page); our real deadline is the night of 5 Dec. The organizers' Ask Me Anything session is on 2 Dec.

## Improvement sprint (VTF-10)

- Merged: robot cost (wrong grasps 25 to 27 in 100, 39 to 64 on traps; README section, risk-card row and findings section after the freeze regenerates), the rerun workflow (green; Linux matches the Mac except masks and depth), and the `vtf hunt` command.
- Running: the hard split out/v1_hard (screen now, render from 23:30 IST, answers by 12:00 IST on 3 Dec); report, chart, sheet and Explorer pack follow.
- Sprint's own model spend so far: $0.00 (cap $25).
- What the freeze needs: [docs/reports/improvements/HANDOFF.md](../reports/improvements/HANDOFF.md); decisions and Asks in [SPRINT.md](../reports/improvements/SPRINT.md).

## Decisions in force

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

What can wait is in OPEN.md (19 to 23). Fixing 1, 2 and 6 needs a redeploy: the founder's call.

## Placeholders left for Phase 2

- {{SIM2REAL}}, {{SIM2REAL_SHORT}}, {{SIM2REAL_ENDING}}: real photos against their renders (out/twins_real/sim_to_real/summary.json).
- {{REAL_TRAP}}, {{REAL_TRAP_ANSWER}}: the H1 photo's result, and the photo itself on slide 9.
- Founder-only: team name and leader, the video and slides links (docs/submission_inputs.json).

## Running cost of model calls

- This session: the quickstart check found an API key and made 20 Sonnet 5.5 calls, about $0.10. Total about $46.26.

## Asks

- **Fixes from the live check:** say yes or no to dropping the three wrong free-space cards from the Explorer gallery, updating its first-screen text, and adding a known-issues line to the Hugging Face card (one redeploy).
- **Photo session:** print docs/twins/mat_A3.pdf at 100%, buy the pieces (docs/twins/shopping_list.md), shoot H1 first, then the 12 layouts (docs/twins/photo_session.pdf), and AirDrop the photos into twins/inbox/ in the main checkout. H1's trap is unchanged by the fix; H2 and H3 are no longer traps (OPEN 22).
- **Team details:** your team name and team leader name exactly as registered on hack2skill.
- **Video and slide rules:** check the dashboard, or ask at the 2 Dec AMA: the video's length limit and format, and whether video and slides go in as links. We assume 3 minutes and links.
- **After the photos:** film the four desk shots and read the voice-over (docs/video/shot_list.pdf); AirDrop everything into video/inbox/ in the main checkout.
- **At the end:** upload the video (unlisted YouTube) and the slides (Google Slides, anyone with the link) and say both links.
- **Keys:** revoke the old Anthropic key in the Anthropic Console, if not done yet. Turn on two-factor authentication for Vercel: https://vercel.com/account/settings/authentication?setup=authenticator

## Next (VTF-08 Phase 2, photo part, when the founder says the photos are in)

0. `git pull` in the main checkout.
1. **Photos:** `vtf twin register` (hero photos named H1_front_1.jpg or recognised). Registration runs programs 0.4.0, so photo tasks get the fixed free-space answers.
2. **Sim-to-real:** all four settings on the real tasks and their siblings; say which ending we have.
3. **Video, Phase 2 shots:** S1, the real call on the H1 photo (`uv run python scripts/ask_live.py <H1 photo's real task> --model claude-opus-5-5`); S2, H1's digital twin rotating beside the photo. If the photo does not fool Opus, take the next layout in trap_check.md, but not H2 or H3 without re-picking (OPEN 22). Re-record seg05 if the quickstart count on screen should read 103 (OPEN 23).
4. **Redeploy:** findings, risk cards, report, Hugging Face (with the known-issues line), Explorer (with the live-check fixes the founder approves), README. By hand: VALIDATION.md's G8 row and its sim-to-real placeholder.
5. **Fill the placeholders:** `uv run scripts/refresh_numbers.py`, then `--check`.
6. **Last check of the live Explorer** at laptop and phone sizes (`uv run --with playwright==1.64.0 python scripts/explorer_check.py out/explorer_check`), now with step 7's H1 item (the digital twin beside its photo). Report only.

Then the founder records, `scripts/make_video.sh` builds the video, and the founder uploads and submits (P28, P29).
