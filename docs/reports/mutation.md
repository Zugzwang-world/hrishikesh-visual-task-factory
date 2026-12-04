# Mutation testing

Mutation testing proves that the checks notice deliberately broken work. We broke three things on purpose, one at a time, on copies (never the frozen data): the answers a model gives, the tasks themselves, and the programs that compute the answers. A broken copy that no check notices is a survivor; every survivor is named below with what it means. Regenerate with:

```
uv run python scripts/proof/mutation.py --run out/v1
```

**Result: 67,787 of 67,822 mutants caught (99.9%); 7 finding(s), stated below; no unexpected survivor.** Run on `out/v1`, seed 13, no Blender, no model, no network.

| Layer | What was broken | Made | Caught | Survived | Caught by |
| --- | --- | ---: | ---: | ---: | --- |
| 1. Answers | wrong, malformed and rephrased replies, every task | 67,348 | 67,343 | 5 | the scorer |
| 2. Tasks | one thing broken per copy, 30 sampled tasks | 433 | 403 | 30 | the gates (312); outside them (91) |
| 3. Programs | 41 hand-written faults, 12 families | 41 | 41 | 0 | tests (41); second computation (28) |

## Real faults found in shipped code

Mutation testing found three faults in shipped code. None changes a shipped answer. Nothing frozen was changed; each is pinned by a test in `tests/test_proof_findings.py` marked `xfail(strict=True)`: it states the right behaviour, fails today, and fails loudly the day the fault is fixed.

1. **The scorer accepts a colour it cannot check.** An object with no colour word in the scene file cannot be ruled out by a colour, and nouns the vocabulary does not know are dropped. So a reply like 'blue cup' resolves to the only visible object without a colour word. Layer 1 found it in this run on a flat-picture answer. In this run's stored model replies (6 result files, 2,900 right marks on object and set questions), 73 were marked right on a colour word with no noun the vocabulary knows. In 66 of them (31 tasks) the colour matched the object, such as 'white ring' for a white tape. The other 7, on 6 tasks, rested on a colour the scorer could not check (e.g. claude-haiku-5-5 said 'white cup' for the jug; claude-haiku-5-5 said 'white cup' for the plate). At most 7 marks across the stored runs.
2. **With no object in view, a set answer of 'none' cannot be read.** A task whose picture shows no object has an empty `scene_objects`, and the scorer then falls back to the v0.1 rule for sets. Under that rule 'none' and 'nothing' score wrong and an empty string scores right. Only the list [] is read as intended. In this run it touches 1 task(s) (`t34d892b55d8aa4a0`, reachability). Of the 6 stored replies on them, 5 were marked right; no stored mark is wrong because of it.
3. **The support program's refusal crashes.** When an object rests on nothing clear, `support` should refuse with `ProgramReject('unclear_support')`. It passes `reason=` twice and raises `TypeError: ProgramReject.__init__() got multiple values for argument 'reason'` instead. Layer 2 hit it 6 time(s): moving an object in a copy's scene file left another one floating. In a real run it would stop `vtf validate` with a crash instead of logging a rejection. It touches no shipped answer: a shipped support task is one whose support resolved, and the crash is on the refusal path only, so it can stop a validate run but never changes a shipped answer.

## Survivors and findings

- **answers: `scorer.no_visible_objects`** (4). A task whose picture shows no object (scene_objects empty) is scored by the old v0.1 rule for sets: 'none' and 'nothing' cannot be read and score wrong, while an empty string scores right. Only the empty list [] is read as intended.
- **answers: `scorer.colourless_object`**. An object with no colour word in the scene file cannot be ruled out by a colour, and words the vocabulary does not know are dropped, so a reply such as 'blue cup' (no blue object, no cup) resolves to the one visible object without a colour word, and scores right when that object is the answer.
- **gates: `image_swap_beauty`** (30 of 30). The gates read the scene file and the data passes (object index, depth, masks), never the colour picture, so a swapped picture with the right passes beside it passes every gate. `vtf verify` catches it by re-rendering and comparing the picture (SSIM at least 0.999); this suite cannot render, so it reports the SSIM the swapped picture scores against the stored one.
- **gates: `task_seed`** (30 of 30). The gates rebuild a task from the scene file; the seed copied into task.json is read by no gate and is not part of the task ID. Only a cross-check of task.json against the scene file catches it (this suite's identity check).
- **gates: `task_version`** (30 of 30). No gate reads task.json's versions; the task ID, a content hash over them, catches the edit when it is recomputed (this suite's identity check).
- **gates: `task_id`** (30 of 30). No gate reads the task ID; recomputing it as a content hash catches the edit (this suite's identity check), and on a frozen run FROZEN.json's manifest hash does.
- **gates: `moved_in_settled_file (moved_non_evidence)`** (1 of 30). An object moved in the settled scene file stopped being evidence (the runner-up moved away, so the answer and the evidence objects are unchanged). G2 compares render and scene file only for the objects the answer depends on, so the gates pass; the task is still right for its picture. The hashes G7 recorded (`vtf verify`) and the scene hash in the task catch the edited file.

## Layer 1: broken answers, against the scorer

For each of the 3,181 tasks, replies made by rule for its answer type are scored by the real scorer, exactly as `vtf eval` scores a model. Wrong and malformed replies must score wrong (55,300 of 55,302 did); the right answer said differently, within what the scorer documents, must score right (12,043 of 12,046 did).

| Mutant | Must score | Made | As it must |
| --- | --- | ---: | ---: |
| `malformed.bare_value` | wrong | 3,181 | 3,181 |
| `malformed.changes_its_mind` | wrong | 3,181 | 3,181 |
| `malformed.empty_object` | wrong | 3,181 | 3,181 |
| `malformed.empty_reply` | wrong | 3,181 | 3,181 |
| `malformed.empty_string` | wrong | 3,181 | 3,180 |
| `malformed.hedge` | wrong | 3,147 | 3,147 |
| `malformed.null` | wrong | 3,181 | 3,181 |
| `malformed.prose` | wrong | 3,181 | 3,181 |
| `malformed.truncated_json` | wrong | 3,181 | 3,181 |
| `malformed.wrong_key` | wrong | 3,181 | 3,181 |
| `right.article` | right | 1,368 | 1,368 |
| `right.articles` | right | 307 | 307 |
| `right.capitalised` | right | 308 | 308 |
| `right.digits_as_text` | right | 795 | 795 |
| `right.empty_list` | right | 106 | 106 |
| `right.float` | right | 795 | 795 |
| `right.full_name` | right | 979 | 979 |
| `right.in_m` | right | 297 | 297 |
| `right.in_mm` | right | 297 | 297 |
| `right.inside_below` | right | 297 | 297 |
| `right.inside_half_tolerance` | right | 297 | 297 |
| `right.just_inside` | right | 297 | 297 |
| `right.none_sentence` | right | 106 | 105 |
| `right.none_word` | right | 106 | 105 |
| `right.nothing` | right | 106 | 105 |
| `right.number_word` | right | 793 | 793 |
| `right.one_string` | right | 307 | 307 |
| `right.reversed` | right | 307 | 307 |
| `right.sentence` | right | 795 | 795 |
| `right.true_false` | right | 308 | 308 |
| `right.upper_case` | right | 1,675 | 1,675 |
| `right.with_cm` | right | 297 | 297 |
| `right.with_noun` | right | 795 | 795 |
| `right.word` | right | 308 | 308 |
| `wrong.count_minus_1` | wrong | 557 | 557 |
| `wrong.count_minus_2` | wrong | 279 | 279 |
| `wrong.count_plus_1` | wrong | 795 | 795 |
| `wrong.count_plus_2` | wrong | 795 | 795 |
| `wrong.far_outside` | wrong | 297 | 297 |
| `wrong.flat_picture` | wrong | 424 | 423 |
| `wrong.just_outside_above` | wrong | 297 | 297 |
| `wrong.just_outside_below` | wrong | 297 | 297 |
| `wrong.opposite` | wrong | 308 | 308 |
| `wrong.other_object` | wrong | 12,558 | 12,558 |
| `wrong.set_add_one` | wrong | 3,777 | 3,777 |
| `wrong.set_all_objects` | wrong | 384 | 384 |
| `wrong.set_drop_one` | wrong | 461 | 461 |
| `wrong.set_empty` | wrong | 307 | 307 |
| `wrong.set_swap_one` | wrong | 305 | 305 |
| `wrong.set_table` | wrong | 413 | 413 |
| `wrong.table` | wrong | 1,272 | 1,272 |

## Layer 2: broken tasks, against the gates

A seeded sample of 36 tasks (3 per family, stratified by camera) from 33 validated scenes. Each scene is copied under `out/mutation/gates/`; each mutant changes one file of the copy, and the checks of `vtf validate` are re-run on it with no new render: the settle and camera checks, the program, then G1, G2, G3, G4 and G7. Beside them, three checks outside the gates: the hashes G7 recorded (as `vtf verify` compares them, here against the files instead of a re-render), the task ID recomputed as a content hash with the scene hash and seed checked against the scene file, and FROZEN.json's manifest hash when the run has one.

Unmutated copies first: 30 of 36 pass every check on today's code and only those are mutated.
 The other 6 do not: `G3:evidence_not_visible` x6. These are not mutants: the tasks were made by older code, and today's G3 counts the part of an object outside the frame (the audit's G3 fault, fixed in validate 0.3.0).

| Mutant | Must fail | Made | Caught | By the gates | By the expected gate | Caught by |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `key_swap` | G1 | 30 | 30 | 30 | 30 | G1 30, G2 30, recorded_hashes 30, G4 5 |
| `moved_in_scene_file` | G2 or G7 | 30 | 30 | 30 | 30 | G7 30, recorded_hashes 30 |
| `moved_in_settled_file` | G2 or G7 | 30 | 30 | 29 | 20 | identity 30, recorded_hashes 30, G2 20, program 9, G1 8 |
| `identity_swap` | G2 | 30 | 30 | 30 | 18 | identity 30, recorded_hashes 30, G2 18, program 12, G1 9, G4 1 |
| `image_swap_render` | G2 | 30 | 30 | 30 | 30 | G2 30, recorded_hashes 30, G3 23, G4 3 |
| `image_swap_beauty` | G2 | 30 | 0 | 0 | 0 |  |
| `hidden_target_out_of_frame` | G3 | 8 | 8 | 8 | 3 | program 5, G2 3, G3 3, recorded_hashes 2 |
| `hidden_target_cut_by_frame` | G3 | 1 | 1 | 1 | 1 | G2 1, G3 1, recorded_hashes 1 |
| `near_tie_scene` | G4 | 8 | 8 | 8 | 0 | identity 8, recorded_hashes 8, program 7, G2 1 |
| `near_tie_metric_margin` | G4 | 14 | 14 | 14 | 14 | G4 14 |
| `near_tie_pixel_margin` | G4 | 12 | 12 | 12 | 12 | G4 12 |
| `seed_in_run_file` | G7 | 30 | 30 | 30 | 30 | G7 30 |
| `seed_in_scene_file` | G7 | 30 | 30 | 30 | 30 | G7 30, recorded_hashes 30 |
| `generator_version` | G7 | 30 | 30 | 30 | 30 | G7 30, recorded_hashes 30 |
| `recipe_version` | G7 | 30 | 30 | 30 | 30 | G7 30 |
| `task_seed` | G7 | 30 | 30 | 0 | 0 | identity 30 |
| `task_version` | G7 | 30 | 30 | 0 | 0 | identity 30 |
| `task_id` | G7 | 30 | 30 | 0 | 0 | identity 30, freeze 30 |

Reading the table:
- A near tie made in the scene file (8 mutants: the runner-up moved inside the margin, or two objects moved closer than 8 cm) is refused by the program itself in 7 cases, before G4 sees it: every program carries its own near-tie rule. G4 is the backstop, and the margin mutants test it on its own: a program that reports a margin inside the threshold is stopped by G4 in 14 of 14, 12 of 12 cases.
- A swapped colour picture passes every gate (30 of 30): the gates read the scene file and the data passes, never the picture. `vtf verify` is the check for the picture. It re-renders and needs an SSIM of at least 0.999; the swapped pictures score at most 0.79 against the stored ones. Swap the whole render (picture, object index and depth) and G2 catches every case.
- The seed, versions and task ID inside task.json are read by no gate: `vtf validate` builds tasks from the scene file, and editing the scene file's seed or version, the run's seed or the recipe is caught by G7 every time. The edits to task.json are caught by recomputing the task ID as a content hash and checking the scene hash and seed against the scene file (this suite's identity check, pinned by `tests/test_proof_identity.py`).
- 6 mutant(s) made a program crash rather than refuse (see 'Real faults found' above).

Identity on the whole run: 3,181 tasks; 3,181 task IDs recompute as content hashes, 3,181 scene hashes and 3,181 seeds match their settled scene files.

**G8 (physical twin)** needs photos, so it is not re-run here; its negative controls are on file:
- Digital twins: 3 of 3 views of a misplaced layout rejected (object off by 41.0, 40.0, 39.0 mm), 36 of 36 correct views passed. Source: out/twins_digital/g8_check.json (docs/twins/g8_digital_check.md).
- The real photo of H1 against its planned layout: 1 of 1 rejected: brown kiwi: 3.7 cm from its layout position (tolerance 2); green lime: 6.7 cm from its layout position (tolerance 2). Source: out/twins_real/planned/summary.json (docs/twins/real_h1.md, section 2).
- The same photo against its twin rebuilt as placed: 1 of 1 accepted, 5 tasks. Source: out/twins_real/summary.json.

## Layer 3: broken programs, against the tests and the second computation

41 faults a tired engineer could make, at least three per family (`scripts/proof/faults.py`). Each is written into a patched copy of one module under `out/mutation/programs/` and loaded in a subprocess in place of the real one; the repository is never changed. Then two questions. Do the program and gate tests fail (`tests/test_programs.py`, `tests/test_programs_v2.py`, `tests/test_gates.py`, `tests/test_proof_program_rules.py`)? And on a seeded sample of 426 shipped tasks (30 per family), do the recomputed answers disagree with the shipped ones, or with G2's answer from the pixels? Only tasks where today's unpatched code agrees with both count (357 answers and 412 G2 checks agree of 426).

| Fault | Family | Kind | What it does | Caught by | First failing test | Answers changed | G2 disagrees |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| `count.off_by_one` | count | off-by-one | count_all skips the first object | tests, recompute, G2 | `test_count_all_counts_every_object` | 4/30 | 4 |
| `count.flipped_category` | count | flipped comparison | count_category counts every object NOT of the category | tests, recompute, G2 | `test_colour_and_category_counts_sum_to_count_all` | 24/30 | 24 |
| `count.ignores_raised` | count | rule ignored | count_all leaves out stacked and contained objects ('every object' includes them) | tests, recompute, G2 | `test_count_all_counts_every_object` | 2/30 | 2 |
| `count.synonym_rule_ignored` | count | rule ignored | count_category no longer refuses a category whose synonym is also in the scene (a 'cube' question with a 'box' present) | tests | `test_count_category_refuses_when_a_synonym_is_present` | 0/30 | 0 |
| `count_attribute.flipped_colour` | count_attribute | flipped comparison | count_color counts objects NOT of the colour | tests, recompute, G2 | `test_colour_and_category_counts_sum_to_count_all` | 17/30 | 17 |
| `count_attribute.outside_counted` | count_attribute | flipped comparison | count_color_in counts the objects outside the container | tests, recompute, G2 | `test_count_color_in_leaves_out_the_container` | 9/30 | 9 |
| `count_attribute.container_counted` | count_attribute | off-by-one | count_color_in counts the container itself when it has the colour | tests | `test_count_color_in_leaves_out_the_container` | 0/30 | 0 |
| `nearest.camera_not_gripper` | nearest_to_gripper | wrong reference point | measures from the camera instead of the gripper tip | tests, recompute, G2 | `test_nearest_is_no_farther_than_any_other` | 21/30 | 7 |
| `nearest.farthest` | nearest_to_gripper | flipped comparison | sorts by distance descending: answers the farthest | tests, recompute | `test_nearest_is_no_farther_than_any_other` | 30/30 | 0 |
| `nearest.centre_not_surface` | nearest_to_gripper | wrong reference point | distance to the object's centre instead of its nearest surface | tests, recompute | `test_nearest_is_no_farther_than_any_other` | 3/30 | 0 |
| `nearest.near_tie_ignored` | nearest_to_gripper | rule ignored | no longer refuses a near tie for nearest | tests | `test_nearest_is_no_farther_than_any_other` | 0/30 | 0 |
| `distance.three_d` | distance | wrong frame | 3D centre distance instead of the distance along the table | tests, recompute, G2 | `test_distance_is_measured_along_the_table` | 25/30 | 3 |
| `distance.unit_slip` | distance | wrong unit | metres to centimetres by 10 instead of 100 | tests, recompute, G2 | `test_distance_cm_matches_brute_force` | 30/30 | 30 |
| `distance.tolerance_in_metres` | distance | wrong unit | the 10% tolerance taken of the distance in metres (so always the 2 cm floor) | tests, recompute, G2 | `test_distance_cm_matches_brute_force` | 19/30 | 3 |
| `distance.min_ignored` | distance | rule ignored | no longer refuses two objects closer than 8 cm | tests | `test_distance_refuses_objects_closer_than_8_cm` | 0/30 | 0 |
| `front_to_back.flipped` | front_to_back | flipped comparison | answers the farther object | tests, recompute | `test_front_to_back_threshold_is_exact_per_rig[0.0-True-overhead-0.04]` | 30/30 | 0 |
| `front_to_back.world_y` | front_to_back | wrong frame | depth read as world y (the table's long axis) instead of camera depth | tests, recompute | `test_front_to_back_is_symmetric_and_uses_depth` | 23/30 | 0 |
| `front_to_back.euclid_check_ignored` | front_to_back | rule ignored | no longer requires the straight-line distance to agree with the depth order | tests | `test_front_to_back_rejects_when_distance_disagrees_with_depth` | 0/30 | 0 |
| `relation.left_right_swapped` | relation | flipped comparison | left and right swapped | tests, recompute, G2 | `test_relation_matches_brute_force` | 30/30 | 15 |
| `relation.world_frame` | relation | wrong frame | 'right' is the world's x axis, not the camera's right | tests, recompute, G2 | `test_relation_right_is_the_cameras_right` | 6/30 | 2 |
| `relation.cone_ignored` | relation | rule ignored | any object on that side counts (cone 90 degrees, not 30) | tests, recompute, G2 | `test_relation_matches_brute_force` | 13/30 | 10 |
| `relation.farthest` | relation | flipped comparison | takes the farthest candidate instead of the nearest | tests, recompute | `test_every_twin_edit_changes_the_answer` | 14/30 | 0 |
| `support.lowest_surface` | support | flipped comparison | picks the lowest surface under the object instead of the highest | tests, recompute | `test_every_family_accepts_with_trace_and_margins` | 23/30 | 0 |
| `support.always_table` | support | rule ignored | answers 'table' even when another object carries it | tests, recompute, G2 | `test_support_and_containment_follow_the_placement` | 23/30 | 23 |
| `support.tolerance_10cm` | support | wrong unit | resting tolerance 10 cm instead of 1 cm | tests | `test_support_never_says_table_for_an_object_in_the_air` | 0/30 | 0 |
| `containment.height_ignored` | containment | rule ignored | inside means over the interior footprint, whatever the height | tests | `test_contents_needs_the_object_below_the_rim` | 0/30 | 0 |
| `containment.world_frame` | containment | wrong frame | the container's rotation ignored (world frame, not the container's) | tests | `test_contents_is_judged_in_the_containers_own_frame` | 0/30 | 0 |
| `containment.shrink_sign` | containment | off-by-one | the 5 mm wall allowance added instead of subtracted (circular containers) | tests | `test_contents_allows_for_the_wall` | 0/30 | 0 |
| `containment.xy_only_members` | containment | rule ignored | contents lists objects over the interior, ignoring height | tests | `test_contents_needs_the_object_below_the_rim` | 0/30 | 0 |
| `occlusion.least_hidden` | occlusion | flipped comparison | sorts by covered share ascending | tests, recompute | `test_every_family_accepts_with_trace_and_margins` | 30/30 | 0 |
| `occlusion.occluder_amodal` | occlusion | wrong layer | the occluder's full silhouette (amodal) instead of its visible pixels | tests, recompute | `test_occlusion_counts_only_what_the_occluder_visibly_covers` | 2/30 | 0 |
| `occlusion.holder_rule_ignored` | occlusion | rule ignored | no longer refuses 'hidden by' when the occluder rests on or in the answer | tests | `test_occlusion_refuses_the_object_the_occluder_rests_on` | 0/30 | 0 |
| `reachability.sign_flipped` | reachability | flipped comparison | circle zones: inside and outside swapped | tests, recompute, G2 | `test_in_zone_matches_brute_force` | 19/30 | 12 |
| `reachability.loose_boundary` | reachability | off-by-one | objects up to 5 cm outside the zone count as inside | tests, recompute, G2 | `test_in_zone_matches_brute_force` | 9/30 | 7 |
| `reachability.image_inside` | reachability | wrong frame | the flat-picture rule as truth: inside the zone's outline in the image instead of on the table | tests, recompute, G2 | `test_reachability_is_decided_on_the_table_not_in_the_picture` | 2/30 | 2 |
| `free_space.centre_gap` | free_space | wrong reference point | gap measured between centres, not footprints | tests, recompute, G2 | `test_room_between_program_fits_beside_a_blocker` | 4/25 | 1 |
| `free_space.min_width` | free_space | wrong reference point | 'yes' compares the gap with the item's smallest width, not its largest | tests | `test_free_space_yes_needs_room_for_the_items_largest_width` | 0/25 | 0 |
| `free_space.blockers_ignored` | free_space | rule ignored | never looks for a clear spot past an object in the way (the straight gap only) | tests, recompute, G2 | `test_room_between_program_fits_beside_a_blocker` | 1/25 | 1 |
| `gripper_view.axes_swapped` | gripper_view | wrong reference point | image centre with x and y swapped | tests, recompute, G2 | `test_gripper_view_looks_at_the_image_centre` | 20/30 | 3 |
| `gripper_view.off_by_one_index` | gripper_view | off-by-one | pass index to object off by one | tests, recompute, G2 | `test_gripper_view_refuses_when_two_objects_share_the_centre` | 30/30 | 26 |
| `gripper_view.disc_rule_ignored` | gripper_view | rule ignored | no longer requires one object to fill the 15 px centre disc | tests | `test_gripper_view_refuses_when_two_objects_share_the_centre` | 0/30 | 0 |

11 of these faults (`count.synonym_rule_ignored`, `count_attribute.container_counted`, `distance.min_ignored`, `support.tolerance_10cm`, `containment.height_ignored`, `containment.world_frame`, `containment.shrink_sign`, `containment.xy_only_members`, `occlusion.holder_rule_ignored`, `free_space.min_width`, `gripper_view.disc_rule_ignored`) pass every earlier test and change no sampled answer: without the cheap tests this suite added in `tests/test_proof_program_rules.py` (tests only, no change to shipped code) they would survive. Each of those tests names the fault it kills.

7 more (`count_attribute.outside_counted`, `distance.three_d`, `relation.world_frame`, `occlusion.occluder_amodal`, `reachability.image_inside`, `gripper_view.axes_swapped`, `gripper_view.off_by_one_index`) are caught here by the second computation, but on a run too small to hold a task that exposes them (Docker's one-scene check) only a test can catch them, so tests for them were added too.

## The two faults the founder's blind audit found

- **`audit.free_space_between`**: v1's free-space rule (programs 0.2.2): 'no' whenever another object enters the corridor between a and b, even when the item fits beside it; fixed in programs 0.4.0. Frozen v1 shipped it, and the gates of the time let it through. Put back into today's code, it is caught by tests, G2 (first failing test: `tests/test_gates.py::test_room_between_program_fits_beside_a_blocker`); today's G2 disagrees with its answer on 67 of 72 shipped 'no, blocked' free-space tasks, and the recomputed answers match v1's on 72. Named tests: `tests/test_gates.py::test_room_between_program_fits_beside_a_blocker`, `tests/test_gates.py::test_g2_free_space`. In v1 it touched 69 of the 3,181 tasks (`docs/reports/v1/audit_robustness.json patterns.blocker_leaves_room`).
- **`audit.g3_frame_cut`**: v1's G3 (validate 0.2.1): visibility measured inside the frame only, so an object mostly outside the picture counted as fully visible; fixed in validate 0.3.0. Frozen v1 shipped it, and the gates of the time let it through. Put back into today's code, it is caught by tests (first failing test: `tests/test_gates.py::test_g3_counts_the_part_outside_the_frame`). Named tests: `tests/test_gates.py::test_g3_counts_the_part_outside_the_frame`. In v1 it touched 206 of the 3,181 tasks (`docs/reports/v1/audit_robustness.json patterns.frame_cut`). Today's G3 rejects what it let through: in layer 2's sample, 6 unmutated tasks of this run fail today's G3, and 6 of them pass G3 when it is run the old way (visibility inside the frame only).

Run time: answers 4 s, gates 192 s, programs 833 s.
