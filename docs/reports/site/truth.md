# Truth: figures on screen traced to their files

For each chapter, figures shown on screen, re-read here straight from their source file (independently of `scripts/site_data.py`) and compared with `web/public/site/numbers.json`.

| Chapter | Token | On screen | Re-read from the file | Source and key | Match |
| --- | --- | --- | --- | --- | --- |
| 1 | B_TRAP_TRUTH_CM | 10.0 | 10.0 | web/public/data/scene_0103/scene.json tasks[3].gates.G1.evidence.trace obj_15 (white jug) distance_m | yes |
| 1 | B_TRAP_SHORTCUT_CM | 25.0 | 25.0 | same trace, obj_18 (brown box) | yes |
| 1 | B_TRAP_TOOK_SHORTCUT | four | 4 | scene.json tasks[3].models[].took_shortcut | yes |
| 2 | CONFLICT_TASKS | 234 | 234 | findings.json models.claude-opus-5-5.acc.by_conflict.conflict.n | yes |
| 2 | TASKS_PER_MODEL | 1,567 | 1567 | findings.json tasks_common | yes |
| 2 | WRONG_GRASP_TRAPS_MAX | 64 | 64 | robot_cost.json settings.*.nearest_to_gripper.audit_sound.trap.wrong_grasp.per_100 (max) | yes |
| 3 | FAMILIES | 12 | 12 | report_data.json tiles.families | yes |
| 3 | CAMERAS | 3 | 3 | report_data.json tiles.rigs | yes |
| 4 | CANDIDATES | 7,013 | 7013 | report_data.json tiles.candidates | yes |
| 4 | SHIPPED | 3,181 | 3181 | FROZEN.json tasks.manifest | yes |
| 4 | AUDIT_ANSWERED | 130 | 130 | human_vs_models.json splits.all.human.n | yes |
| 5 | HIDDEN_COST | 10 to 13 | (span of four settings) | findings.json breaking_point.axes.visible (via demo_numbers) | n/a |
| 6 | HUNT_CANDIDATES | 1,844 | 1844 | hunt.json screen.candidates | yes |
| 6 | HUNT_KEPT | 120 | 120 | hunt.json screen.kept | yes |
| 6 | YIELD_HARD | 4.8 | 4.8 | hunt.json yield.v1_hard.traps_per_rendered_scene | yes |
| 7 | REAL_GAP | 7.3 | 7.3 | real_h1.json tape_question.spot_gap_cm | yes |
| 7 | REAL_TAPE | 5.7 | 5.7 | real_h1.json tape_question.tape_cm | yes |
| 7 | REAL_RENDER_RIGHT | 19 of 20 | 19 | real_h1.json right_of.*.render (sum) | yes |
| 8 | RERUN_SCENES | 7 | 7 | rerun_reference.json counts.scene_files | yes |
| 8 | RERUN_IMAGES | 21 | 21 | rerun_reference.json counts.masks_depth | yes |
| 8 | RERUN_TASKS | 103 | 103 | rerun_reference.json counts.task_ids | yes |

All match.
