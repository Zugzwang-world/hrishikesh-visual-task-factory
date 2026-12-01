# Trap check: can a real photo show the 2D shortcut?

Brief VTF-08, Phase 1. The video needs a real photo on which Claude takes the 2D shortcut. Two things stood in the way: the physical set has no gripper, so the strongest trap on v1 (nearest to the gripper) cannot appear on a photo, and the 11 photo layouts hold about 3 objects each, so they give few conflict questions. This page checks what the existing layouts give, then builds three hero layouts that do show the trap, and names the one to film. H2 and H3 were re-picked on 1 Dec under programs 0.4.0 (section 3, backup re-pick); H1 is unchanged.

All questions here are on programs 0.3.0: distance and free-space questions open with "The table has a printed grid of 1 cm squares with bold lines every 10 cm." The 154 digital-twin tasks were re-validated on 0.3.0 before the models saw them: still 154 tasks, the same 8 conflict tasks.

## 1. Conflict tasks in the 154 digital-twin tasks

8 of 154 tasks are shortcut-conflict tasks (the 2D shortcut answer differs from the 3D truth). 34 more are spatial tasks where the shortcut agrees with the truth; 112 are not spatial.

| Family | Front | Overhead | Side | All |
| --- | --- | --- | --- | --- |
| relation | 1 | 2 | 3 | 6 |
| front_to_back | 0 | 2 | 0 | 2 |
| free_space, occlusion | 0 | 0 | 0 | 0 |
| **All** | **1** | **4** | **3** | **8** |

Only one conflict task is on the front spot, the natural camera for the video.

## 2. Sonnet 5.5 high and Opus 5.5 high on the 154 renders

| | All | Conflict | No conflict | Not spatial |
| --- | --- | --- | --- | --- |
| Sonnet 5.5 high | 137 of 154 (89.0%) | 7 of 8 | 32 of 34 | 98 of 112 |
| Opus 5.5 high | 140 of 154 (90.9%) | 7 of 8 | 33 of 34 | 100 of 112 |

Every conflict task where either model gave the shortcut answer: one. L01 (scene_0001), side spot, "From the camera's view, which object is the nearest one directly to the right of the bottle?" Truth: the onion. Both models answered the tape, the shortcut answer.

So 1 conflict task fooled both models, fewer than the 3 the brief asks for: hero layouts are needed. Batched answers, 0 errors, $0.92. Answers: out/twins_digital/trap_check/.

## 3. Hero layouts

**How they were made** (scripts/hero_layouts.py, recipes/hero_twin.yaml):

1. **Sample.** 400 seeds of the hero recipe: the 15 twin-pool assets on the mat, 5 to 7 objects, no duplicates (so every object can be named in a question), nothing in the bowl (bowl contents do not settle, see L08). 103 layouts fit on the 31 x 19 cm placement area with 1.5 cm gaps: 102 with 5 objects, 1 with 6. Seven never fit.
2. **Screen without Blender.** For each layout's front-spot digital twin, every free-space, front-to-back and relation question the programs accept on the exact mesh ray cast, and which of them are conflicts.
3. **Round 1.** The 10 layouts most likely to have a conflict asked, needing at most 2 new pieces: rendered as digital twins (all settled), validated (48 tasks, 21 conflict), asked to Sonnet and Opus. Both models gave the shortcut answer on 6 conflict tasks in 5 layouts.
4. **Round 2, clean traps.** The round-1 renders showed that most of those traps are ones a viewer could dispute: a free-space gap with a third object partly in it ("there is room beside it"), a relation answer just outside the 30-degree cone of "directly to the left", a front-to-back question where a tall bottle's raised centre is nearer the camera while its base sits behind. A clean trap is a free-space question decided by the gap itself, or front-to-back between objects under 12 cm tall. The 103 layouts hold 17 clean conflicts, all free space. The 12 layouts with one were rendered with those questions pinned (asked first, through every gate as usual): 15 of 16 passed the gates; both models fell for 1 of the 15 and got the other 14 right (Opus missed one more alone). The clean trap that works is a small item nearer the camera than the gap, so it looks wider than the gap; a tall tin or can that looks too big does not fool them.

In all: 20 layouts rendered, 97 tasks, 41 conflict tasks; both models gave the shortcut answer on 9 conflict tasks in 7 layouts. Answers: out/twins_hero_digital/trap_hero/ ($0.70).

**Kept on 25 Nov** (programs 0.3.0), each with at least one conflict question where both models give the shortcut answer. H2 and H3 of this table were replaced on 1 Dec (below):

| | Layout | Trap question (front spot) | Truth | Sonnet, Opus | New pieces |
| --- | --- | --- | --- | --- | --- |
| **H1** | hero_0297 | Is there room to place the tape on the table between the bottle and the lime? | **Yes.** Gap 6.9 cm, tape 4.5 cm, nothing in the way. The tape is nearer the camera, so it looks wider than the gap (62 px against 54 px). | No, no | none |
| H1 | hero_0297 | Would the kiwi fit on the table in the gap between the tape and the bottle? | **No.** The lime sits 2.7 cm into the 16 cm gap. | Yes, yes | |
| **H2** | hero_0062 | Is there room to place the tape on the table between the bottle and the lime? | **No.** The kiwi sits 3.5 cm into the 17 cm gap. | Yes, yes | purple bottle |
| **H3** | hero_0232 | Would the kiwi fit on the table in the gap between the tape and the lemon? | **No.** The lime sits 2.7 cm into the 16.5 cm gap. | Yes, yes | lemon |

On 25 Nov, H1 and that H2 asked the same question with opposite truths, and both models got both wrong: on H1 they saw no room where there is room, on H2 room where there was none (under programs 0.4.0 there is room there too).

> **Update 1 Dec (founder audit, programs 0.4.0).** The audit showed that a free-space "no" because another object sits in the corridor is wrong when the item still fits beside that object. Re-run on programs 0.4.0: H1's trap question (truth yes, nothing in the way) is unchanged and is still the one to film. H1's kiwi question and H2's tape question become **yes**, so the models' "yes" there was right and they are no longer traps; H3's kiwi question becomes a near tie and would be rejected. `vtf twin register` runs today's programs, so photo tasks get the corrected answers automatically. H2 and H3 were re-picked the same day (next part).

### Backup re-pick, 1 Dec (programs 0.4.0)

H1 stays first and unchanged. H2 and H3 were picked again with `scripts/hero_layouts.py` on today's programs, from only the pieces already on the shopping list (limes, kiwi, brown onion, small wooden bowl, white spray bottle, white tape roll), so nothing new has to be bought.

1. **Sample.** 2,600 seeds of recipes/hero_twin_kit.yaml (the hero recipe with those six kinds, no duplicates, 4 to 6 objects; scene ids from scene_1000, so they never collide with round 1): all fit, 2,068 with 4 objects and 532 with 5. Runs out/twins_hero_kit and out/twins_hero_kit_digital.
2. **Screen without Blender.** A clean trap is now stricter: a free-space question decided by the gap with nothing in or beside the corridor (programs 0.4.0 no longer say no just because something enters it), or front to back between objects under 12 cm. 240 layouts have one, all free space.
3. **Render and ask.** First the 16 layouts the screen ranked highest, then every layout whose clean trap has an item under 12 cm tall (33 in all): 48 layouts rendered as front-spot digital twins with their clean questions pinned, all settled, 238 tasks through gates G1 to G4 and G7 (G6 not run, as for round 1), 103 of them conflicts. Sonnet 5.5 and Opus 5.5 at effort high: 77% and 80% right on the conflicts. They gave the shortcut answer together on 12, of which 7 are clean traps, one in each of 7 layouts. The first 16 showed why the item must be small: their clean traps mostly ask whether the 23 cm spray bottle fits, and both models said yes, rightly, on every one of those; an item that looks too big does not fool them, a small one nearer the camera than the gap does (as on H1). Answers: out/twins_hero_kit_digital/trap_hero/ ($0.97).
4. **Pick.** Rank by free-space traps, then by the room hand placement has before the answer becomes a near tie (the clear spot minus the "yes" line), so the trap survives a real placement. H2 has 1.2 cm, H3 0.9 cm (H1 has 0.4 cm).

**H1 to H3 now**, each with a clean free-space trap both models fall for on the render, checkable on the printed grid:

| | Layout | Trap question (front spot) | Truth | Sonnet, Opus | New pieces |
| --- | --- | --- | --- | --- | --- |
| **H1** | hero_0297 | Is there room to place the tape on the table between the bottle and the lime? | **Yes.** Gap 6.9 cm, tape 4.5 cm, nothing in the way. In the picture the tape is 62 px, the gap 54 px. | No, no | none |
| **H2** | hero_2366 | Is there room to place the lime on the table between the kiwi and the tape? | **Yes.** Gap 9.5 cm, lime 6.3 cm, nothing in the way. In the picture the lime is 81 px, the gap 70 px. | No, no | none |
| **H3** | hero_1019 | Would the onion fit on the table in the gap between the tape and the lime? | **Yes.** Gap 10.2 cm, onion 7.3 cm, nothing in the way. In the picture the onion is 106 px, the gap 69 px. | No, no | none |

All three are the same illusion with three different items: the gap runs away from the camera, so it is foreshortened, while the item sits nearer the lens and looks bigger. A person sees the answer by counting grid squares. Not kept: hero_3513 (onion, 0.9 cm, ranked just after H3), hero_2502 (0.6 cm), hero_2035 (0.5 cm), and hero_2658 and hero_1701 (0.2 cm or less, too close to a near tie for hand placement).

Front-spot renders (the digital twins the photos are checked against):

| H1 (film) | H2 | H3 |
| --- | --- | --- |
| ![H1](media/H1_hero_0297_front.jpg) | ![H2](media/H2_hero_2366_front.jpg) | ![H3](media/H3_hero_1019_front.jpg) |

**Not kept in round 2:** hero_0315, whose front-to-back trap rests on a tall bottle's raised centre (fair by the program's rule, wrong-looking on film) and whose free-space blocker is only 1.6 cm into the gap, within hand-placement error. hero_0244 and hero_0371, relation traps where the models' answer stands right beside the anchor, just outside the cone. hero_0394, which needs a rubber duck that Sonnet called orange while the questions call it yellow.

**In the photo guide and on the shopping list:**

- H1 to H3 come first in docs/twins/photo_session.md and .pdf, with sheets in docs/twins/hero_layouts.pdf. Front spot only, three photos each: on the spot, 3 cm left, 3 cm right. That makes 42 photos in all, about 70 minutes.
- No new pieces since the 1 Dec re-pick: the lemon and the purple bottle are off docs/twins/shopping_list.md. 6 kinds, 8 pieces in all.
- Each hero layout's trap questions are pinned (docs/twins/selection.json, hero.layouts[].pinned). `vtf twin register` writes them into the sibling run, so every hero photo asks them first rather than leaving them to the seeded draw of five. Each layout names its own runs (hero.layouts[].sampled_run, twins_run), since H1 comes from round 1 and H2, H3 from the re-pick.
- Dry run (1 Dec): the H1 and H2 renders filed as H1_front_1.png and H2_front_1.png and the H3 render under an anonymous name went through `vtf twin register` (no sibling renders). All three passed G8, H3 was identified by its objects, and every pinned question was written to the sibling run.

## 4. The layout to film

**H1 (hero_0297), front spot. Question: "Is there room to place the tape on the table between the bottle and the lime?"**

The answer is yes, nothing is in the way, and anyone can check it on the printed grid: a 6.9 cm gap, a 4.5 cm tape. Both Claude models say no because the tape, nearer the lens, looks bigger than the gap. It needs no new piece. If its photo does not fool the models, the next takes are H2 (the lime between the kiwi and the tape), then H3 (the onion between the tape and the lime): the same kind of trap with other items, both yes, both checkable on the grid. H1's kiwi question is still asked on its photos but is no longer a trap under programs 0.4.0.

Placement: the gap is 0.4 cm above the program's "yes" margin (gap at least the tape plus 2 cm). The guide asks for hero objects within half a centimetre. Even a centimetre off, the tape still physically fits.

## 5. Two endings (Phase 2)

Phase 2 runs all four Claude settings on the hero photos and their rendered siblings. One of two endings follows:

- **The failure is real.** On the real H1 photo the models still answer no, as on the render. The 2D shortcut survives the move from render to photo.
- **The factory measures the sim-to-real gap.** The models answer the photo differently from the render. The factory reports the difference per setting, with intervals.
