# The real H1 photo

Brief VTF-11. One phone photo of hero layout H1 on the printed mat, the scene rebuilt as it was really placed, and the question chosen by geometry before any model saw the photo. Every number here comes from `scripts/real_h1.py` and `vtf twin register` (outputs in out/twins_real/ in the main checkout).

## 1. The photo

IMG_7051, imported as twins/inbox/H1_front_1.jpg (unchanged, EXIF kept): iPhone 15 Pro, front spot, 6333 x 4752 pixels. EXIF records the full 8064 x 6048 frame at a 24 mm equivalent focal length, so the file is a crop of it and its own focal length is 24 x 8064 / 6333 = 30.56 mm. The mat's markers confirm it: all four found, corner reprojection 0.87 px at 30.56 mm (8.1 px at 24 mm, which G8 rejects; the markers' own best is 30.0 mm at 0.57 px). Camera at (2.7, -48.2, 121.6) cm in the scene frame.

Stand-ins: a red onion (the asset is brown), a white bleach bottle with a pink cap and a blue label facing the camera (the asset is a white spray bottle), a clear tape roll on a white core, a lime smaller than the asset, the kiwi as planned.

## 2. G8 against the planned H1

Pose accepted; placement rejected: the kiwi 3.7 cm from its planned spot, the "lime" 6.7 cm (tolerance 2 cm). The second is G8's own search going wrong: with every other object masked at its planned spot, the kiwi, which had moved 1.8 cm, was left unmasked and taken for the lime. The tape and the bottle are white and not checked automatically. Overlay: out/twins_real/planned/overlays/H1_front.jpg.

The founder's rule: the photo is final and the scene counts as placed. So the truth for this photo is a twin rebuilt from where the objects are.

## 3. Planned against measured

| Object | Planned centre (cm) | Measured centre (cm) | Moved (cm) | Planned across (cm) | Measured across (cm) | How |
| --- | --- | --- | --- | --- | --- | --- |
| tape | (12.6, -4.4) | (12.9, -4.6) | 0.3 | 4.5 | **5.7** | base outline on the mat (cream against the paper), circle fit, 520 of 524 points, 0.3 mm rms |
| bottle | (-8.5, 3.9) | (-7.3, 3.1) | 1.5 | 8.9 | **6.9** | base outline on the mat (its shaded base band), circle fit, 458 of 463 points, 0.3 mm rms |
| red onion | (-11.1, -5.7) | (-9.5, -5.9) | 1.6 | 7.1 | 7.1 (unchanged) | shift search on coloured pixels |
| kiwi | (5.0, 4.2) | (3.8, 2.8) | 1.8 | 8.0 | 8.0 (unchanged) | shift search on coloured pixels |
| lime | (2.6, -5.5) | (2.0, -6.0) | 0.8 | 6.1 | **4.1** | shift and size search on coloured pixels (its width in the photo gives 4.2, and the same width method reads the tape 3% wide) |

Positions are footprint centres on the mat, x to the right and y toward the back edge, as printed. The shift search is G8's, with one change: every other object is masked where it was measured, not where it was planned, repeated until nothing moves, so a moved neighbour is never taken for the object searched. The tape and bottle outlines lie on the mat plane, so they map onto the mat exactly through the pose's homography. Overlay of planned (red) and as-placed (green) outlines: out/twins_real/asplaced/overlay.jpg. The founder gives no sizes (decided 3 Dec), so these measured sizes are final.

## 4. The as-placed twin

hero_0297_asplaced (out/twins_asplaced): hero_0297's scene file with each object at its measured centre, the tape at 1.26, the bottle at 0.78 and the lime at 0.67 of their asset sizes, the onion's colour word red; everything else unchanged. It settles within 0.2 mm of the measured spots. Its sibling, rendered from the photo's estimated pose, passes validation like any run (gates G1 to G4 and G7 on 5 questions). G8 of the photo against it passes: onion and lime 1 mm, kiwi 4 mm from the twin; tape and bottle not checked automatically (white). The planned twin hero_0297 is unchanged.

Every question names objects by their category, which is unique in this layout: the tape, the bottle, the onion, the lime, the kiwi. No question uses a colour word, so none names a stand-in wrongly.

## 5. The question, chosen by geometry (pre-registered before any model call)

**H1's tape question is a near tie on this table.** "Is there room to place the tape on the table between the bottle and the lime?" The clearest spot between the bottle and the lime is 7.3 cm and the real tape is 5.7 cm across, so it fits with 1.6 cm to spare, short of the 2 cm the program asks for a clear yes; the kiwi also sits at the corridor's edge. The program rejects it as a near tie (near_tie_blocker), and a near tie is never shown as a trap. On the planned table it was a 6.9 cm gap for a 4.5 cm tape; here the tape is 1.2 cm wider and the gap only 0.4 cm wider.

**No clean trap on this photo.** Every question the programs offer on this camera, 44 in all: 25 are rejected (near ties in depth, distance, gap or blocker; no candidate), and of the rest 3 are conflicts, all relation questions, which trap_check.md never counts as clean (the 30-degree cone of "directly to the left" is not what a viewer sees). No free-space or front-to-back conflict survives. So the brief's fallback applies: **ending 2, the factory measures the sim-to-real gap**, and S1 records one real call on the cleanest question with its true answer.

**The S1 question** (the clean question with the largest margin, by the same rules): "Would the lime fit on the table in the gap between the tape and the onion?" **Truth: yes.** The clearest spot is 15.8 cm wide and the lime 4.2 cm at most, 9.5 cm beyond the "yes" line, with nothing in or beside the corridor. It is not a conflict: the picture agrees (a 233 px gap, a 66 px lime). Real task ta760410314b92fd6, synthetic sibling t4eca78b195554555.

The photo's five tasks (each with its sibling): this one; "Would the kiwi fit on the table in the gap between the tape and the bottle?" (yes); "Would the lime fit on the table in the gap between the onion and the kiwi?" (yes); "From the camera's view, which object is the nearest one directly to the right of the bottle?" (the kiwi); "From the camera's view, which object is the nearest one directly to the left of the kiwi?" (the bottle; a relation conflict, the 2D shortcut says the lime).

## 6. A retake that would make the tape question a clean yes (not taken)

Decided 3 Dec: no retake and no founder sizes; the real photo stays ending 2, final. For the record: from the same phone spot, moving the bottle 0.5 cm back and the lime 1 cm toward the camera (or the bottle 1 cm left and the lime 0.5 cm right) would make the tape question a clean yes with about half a centimetre to spare beyond the yes line, on this twin (`scripts/real_h1.py nudge`).

## 7. Results (after the pre-registration)

Pre-registered in commit 3eb3737 at 21:44:39 IST on 3 Dec, pushed before any model call; sections 1 to 6 above are as committed then, apart from the two closing notes of 3 Dec (no sizes, no retake).

**Asked once** (`vtf twin sim-to-real`, the four Claude settings we tested, on the photo's 5 tasks and their 5 rendered siblings). One photo, so counts, not intervals:

| Setting | Right on the photo | Right on its renders |
| --- | --- | --- |
| Haiku 5.5 (high) | 5 of 5 | 4 of 5 (called the rendered kiwi a "potato") |
| Sonnet 5.5 (high) | 5 of 5 | 5 of 5 |
| Opus 5.5 (high) | 5 of 5 | 5 of 5 |
| Opus 5.5 (xhigh) | 5 of 5 | 5 of 5 |

The relation conflict on this photo ("which object is the nearest one directly to the left of the kiwi?", truth the bottle, the 2D shortcut the lime) did not fool any setting, on the photo or its render.

**S1, the one live call** (`scripts/ask_live.py`, terminal captured as it ran): Claude Opus 5.5 (effort high) on "Would the lime fit on the table in the gap between the tape and the onion?" answered yes in 2.6 s. The truth is yes. Request req_011Chf6MtXwC6fnLpN8a3mp3; out/video/live_call.json; docs/video/segments/seg08_real_call.mp4.

**Ending 2: the factory measures the sim-to-real gap.** The real table gave no clean trap, so none is shown; what the factory measured is above. Every number: [real_h1.json](../reports/improvements/real_h1.json). In the Explorer: https://vtf-task-explorer.vercel.app/?pack=real.
