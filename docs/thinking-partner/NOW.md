# NOW

**Updated:** 1 Dec 2026, 21:10 IST (photo-phase prep: live-check fixes and backup hero layouts, unattended, beside sprint VTF-10)
**Stage:** **Stage 5, demo pack, on frozen v1.** The founder's blind audit is scored, every miss is traced to its cause, two bugs are fixed for new runs, and the audit placeholder is filled everywhere. The approved live-check fixes are on main (not deployed), and the backup hero layouts H2 and H3 are re-picked. **The photo part of Phase 2 comes next.**
**Deadline:** submissions close 6 Dec, 11:59 PM IST (organizers' page); our real deadline is the night of 5 Dec. The organizers' Ask Me Anything session is on 2 Dec.

## Improvement sprint (VTF-10)

- Merged, all three lanes: robot cost (25 to 27 wrong grasps in 100, 39 to 64 on traps), the rerun on GitHub (green; Linux matches the Mac except masks and depth), and hunt mode (hard split of 1,076 tasks: 3.4 times as many traps per scene, nearest-to-gripper traps right 3 to 6%, trap accuracy predicted before rendering). CI is green again.
- Sprint's own model spend: $9.20 (cap $25), all in lane B.
- What the freeze needs, in order: [docs/reports/improvements/HANDOFF.md](../reports/improvements/HANDOFF.md) ("For the freeze": regenerate v1 reports, export both Explorer packs, deploy, start the rerun workflow); decisions and Asks in [SPRINT.md](../reports/improvements/SPRINT.md).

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

## Photo-phase prep (1 Dec evening, merged to main, nothing deployed or uploaded)

- **Live-check fixes 1 to 4 and 6 merged** (founder approved; 5 and 7 skipped). Gallery: the three wrong free-space cards are out, refilled by the same rule from tasks outside the audit's 619 (scene_0214 relation, scene_0261 and scene_0090 occlusion). First screen: the audit result and the G3 frame-cut known issue. Phone: the verified panel starts closed and the chips scroll in one row, so the first scene image starts about 590 px down (was about 1,230). Smallest text 12 px (13 px on a phone). Hugging Face card: a known-issues section, written but not uploaded. Checked locally at 1440 x 900 and 390 x 844: no text under 12 px, no overflow, no page errors. The photo part's redeploy ships them.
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

## Placeholders left for Phase 2

- {{SIM2REAL}}, {{SIM2REAL_SHORT}}, {{SIM2REAL_ENDING}}: real photos against their renders (out/twins_real/sim_to_real/summary.json).
- {{REAL_TRAP}}, {{REAL_TRAP_ANSWER}}: the H1 photo's result, and the photo itself on slide 9.
- Founder-only: team name and leader, the video and slides links (docs/submission_inputs.json).

## Running cost of model calls

- Photo-phase prep (this session): Sonnet 5.5 and Opus 5.5 at high on 103 hero conflict tasks each, batched, $0.97. Live-check fixes: no model calls. Total about $47.23 (the sprint's own spend is in its section).

## Asks

- ~~Fixes from the live check~~: answered 1 Dec (yes to 1, 2, 3, 4 and 6; no to 5 and 7). Merged; they ship with the photo part's redeploy.
- **Photo session:** print docs/twins/mat_A3.pdf at 100%, buy the pieces (docs/twins/shopping_list.md), shoot H1 first, then the 12 layouts (docs/twins/photo_session.pdf), and AirDrop the photos into twins/inbox/ in the main checkout. H1's trap is unchanged by the fix; H2 and H3 are new since 1 Dec (re-picked: no lemon, no purple bottle; 6 kinds, 8 pieces).
- **Team details:** your team name and team leader name exactly as registered on hack2skill.
- **Video and slide rules:** check the dashboard, or ask at the 2 Dec AMA: the video's length limit and format, and whether video and slides go in as links. We assume 3 minutes and links.
- **After the photos:** film the four desk shots and read the voice-over (docs/video/shot_list.pdf); AirDrop everything into video/inbox/ in the main checkout.
- **At the end:** upload the video (unlisted YouTube) and the slides (Google Slides, anyone with the link) and say both links.
- **Keys:** revoke the old Anthropic key in the Anthropic Console, if not done yet. Turn on two-factor authentication for Vercel: https://vercel.com/account/settings/authentication?setup=authenticator

## Next (VTF-08 Phase 2, photo part, when the founder says the photos are in)

0. `git pull` in the main checkout.
1. **Photos:** `vtf twin register` (hero photos named H1_front_1.jpg or recognised). Registration runs programs 0.4.0, so photo tasks get the fixed free-space answers.
2. **Sim-to-real:** all four settings on the real tasks and their siblings; say which ending we have.
3. **Video, Phase 2 shots:** S1, the real call on the H1 photo (`uv run python scripts/ask_live.py <H1 photo's real task> --model claude-opus-5-5`); S2, H1's digital twin rotating beside the photo. If the photo does not fool Opus, take H2, then H3 (trap_check.md section 4). Re-record seg05 if the quickstart count on screen should read 103 (OPEN 23).
4. **Redeploy:** findings, risk cards, report, Hugging Face (`uv run python scripts/hf_release.py --run out/v1 --card-only`, then upload README.md alone: the known-issues section), Explorer (export per web/README.md with `--gallery docs/reports/v1/findings.json`: the refilled gallery and the live-check fixes), README. Then re-record what shows the old Explorer: `uv run --with playwright==1.64.0 python scripts/record_screens/record.py --only seg01,seg02,pack --capture` (gallery_overview.png still shows scene_0180). By hand: VALIDATION.md's G8 row and its sim-to-real placeholder.
5. **Fill the placeholders:** `uv run scripts/refresh_numbers.py`, then `--check`.
6. **Last check of the live Explorer** at laptop and phone sizes (`uv run --with playwright==1.64.0 python scripts/explorer_check.py out/explorer_check`), now with step 7's H1 item (the digital twin beside its photo). Report only.

Then the founder records, `scripts/make_video.sh` builds the video, and the founder uploads and submits (P28, P29).
