# Handoff from the improvement sprint (VTF-10)

What the freeze and the presentation work from. One entry per lane, written when the lane merges or is dropped. Every number lives in the numbers file each entry names; nobody retypes one.

## Lane A: what a wrong answer costs a robot

- **Name and status:** merged.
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

- **Name and status:** in progress.
- **In one sentence:**
- **Chart:**
- **Section:**
- **Slide line:**
- **Video caption:**
- **Links:**

## For the freeze

The exact commands, in order. Each one that neither deploys nor uploads was run by the sprint.

1. Regenerate the v1 reports, so the hooks show: to come.
2. Export the v1 Explorer pack, then the hard pack: to come.
3. Deploy: to come.
4. Start the rerun workflow on the release commit: to come.
5. Can scripts/hf_release.py package out/v1_hard as it is: to come.
