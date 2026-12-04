# Validation matrix

Three agents answer every task of each set, and the factory's own scorer (`vtf.eval.scorer`, called exactly as `vtf eval` calls it) marks them. Regenerate with:

```
uv run python scripts/proof/matrix.py v1=out/v1 v1_hard=out/v1_hard real_photo=out/twins_real/real real_photo_render=out/twins_real/sim quick_ref=out/quick_ref
```

## What each row proves

- **Nop** must score 0 on every family. Proves that nothing scores without an answer.
- **Oracle** must score 1 on every family. Proves that the answer key and the checker agree.
- **Blind** is the question with no image, read from the run's own gate G5 files (no new model call). A blind score near or under the prior-only baseline shows that the picture is needed. The stored blind replies are re-scored with today's scorer to confirm the record.

**Result: PASS.** 4,370 tasks in 5 sets; nop scored 0 of them, oracle 4,370.

| Set | Run | Tasks | Nop | Oracle | Blind (question only) | Prior only | Verdict |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| v1 | `out/v1` | 3,181 | 0% (0) | 100% (3,181) | 15.0% (27/180) | 24.7% | PASS |
| v1_hard | `out/v1_hard` | 1,076 | 0% (0) | 100% (1,076) | 20.4% (36/176) | 20.7% | PASS |
| real_photo | `out/twins_real/real` | 5 | 0% (0) | 100% (5) | not recorded | n/a | PASS |
| real_photo_render | `out/twins_real/sim` | 5 | 0% (0) | 100% (5) | not recorded | n/a | PASS |
| quick_ref | `out/quick_ref` | 103 | 0% (0) | 100% (103) | not recorded | n/a | PASS |

Docker: The Docker check and full runs add their own rows (the same script, inside the image): see docs/reports/docker.md and docs/reports/docker.json.

## v1: `out/v1`

Blind source: `out/v1/baselines/blind.json` (claude-sonnet-5-5__blind, prompt 0.2.0+blind.1, 15 tasks per family, seeded). Re-scored from the stored replies with today's scorer: 27/180 right, 180 of 180 marks unchanged.

On the 111 of these tasks that claude-sonnet-5-5 also answered with the image: 54.0% right with the image, 13.5% without it.

| Family | Tasks | Nop | Oracle | Blind | Prior only |
| --- | ---: | ---: | ---: | --- | ---: |
| containment | 232 | 0% | 100% (232) | 0% (0/15) | 34.9% |
| count | 309 | 0% | 100% (309) | 26.7% (4/15) | 34.9% |
| count_attribute | 486 | 0% | 100% (486) | 26.7% (4/15) | 35.0% |
| distance | 297 | 0% | 100% (297) | 6.7% (1/15) | 13.1% |
| free_space | 308 | 0% | 100% (308) | 46.7% (7/15) | 54.5% |
| front_to_back | 334 | 0% | 100% (334) | 26.7% (4/15) | 9.3% |
| gripper_view | 87 | 0% | 100% (87) | 6.7% (1/15) | 10.3% |
| nearest_to_gripper | 274 | 0% | 100% (274) | 0% (0/15) | 10.9% |
| occlusion | 94 | 0% | 100% (94) | 0% (0/15) | 18.1% |
| reachability | 181 | 0% | 100% (181) | 0% (0/15) | 13.8% |
| relation | 304 | 0% | 100% (304) | 0% (0/15) | 4.3% |
| support | 275 | 0% | 100% (275) | 40.0% (6/15) | 34.9% |
| **overall** | **3,181** | **0%** | **100%** | 15.0% (27/180) | 24.7% |

## v1_hard: `out/v1_hard`

Blind source: `out/v1_hard/baselines/blind.json` (claude-sonnet-5-5__blind, prompt 0.2.0+blind.1, 15 tasks per family, seeded). Re-scored from the stored replies with today's scorer: 36/176 right, 176 of 176 marks unchanged.

| Family | Tasks | Nop | Oracle | Blind | Prior only |
| --- | ---: | ---: | ---: | --- | ---: |
| containment | 35 | 0% | 100% (35) | 0% (0/15) | 34.3% |
| count | 15 | 0% | 100% (15) | 26.7% (4/15) | 33.3% |
| count_attribute | 80 | 0% | 100% (80) | 53.3% (8/15) | 35.0% |
| distance | 73 | 0% | 100% (73) | 26.7% (4/15) | 15.1% |
| free_space | 122 | 0% | 100% (122) | 60.0% (9/15) | 54.9% |
| front_to_back | 215 | 0% | 100% (215) | 46.7% (7/15) | 12.6% |
| gripper_view | 11 | 0% | 100% (11) | 0% (0/11) | 18.2% |
| nearest_to_gripper | 119 | 0% | 100% (119) | 0% (0/15) | 20.2% |
| occlusion | 66 | 0% | 100% (66) | 0% (0/15) | 7.6% |
| reachability | 76 | 0% | 100% (76) | 0% (0/15) | 13.2% |
| relation | 212 | 0% | 100% (212) | 0% (0/15) | 6.6% |
| support | 52 | 0% | 100% (52) | 26.7% (4/15) | 34.6% |
| **overall** | **1,076** | **0%** | **100%** | 20.4% (36/176) | 20.7% |

## real_photo: `out/twins_real/real`

Blind: not recorded for this set (no G5 question-only files).

| Family | Tasks | Nop | Oracle | Blind | Prior only |
| --- | ---: | ---: | ---: | --- | ---: |
| free_space | 3 | 0% | 100% (3) | not recorded | n/a |
| relation | 2 | 0% | 100% (2) | not recorded | n/a |
| **overall** | **5** | **0%** | **100%** | not recorded | n/a |

## real_photo_render: `out/twins_real/sim`

Blind: not recorded for this set (no G5 question-only files).

| Family | Tasks | Nop | Oracle | Blind | Prior only |
| --- | ---: | ---: | ---: | --- | ---: |
| free_space | 3 | 0% | 100% (3) | not recorded | n/a |
| relation | 2 | 0% | 100% (2) | not recorded | n/a |
| **overall** | **5** | **0%** | **100%** | not recorded | n/a |

## quick_ref: `out/quick_ref`

Blind: not recorded for this set (no G5 question-only files).

| Family | Tasks | Nop | Oracle | Blind | Prior only |
| --- | ---: | ---: | ---: | --- | ---: |
| containment | 14 | 0% | 100% (14) | not recorded | n/a |
| count | 12 | 0% | 100% (12) | not recorded | n/a |
| count_attribute | 16 | 0% | 100% (16) | not recorded | n/a |
| distance | 12 | 0% | 100% (12) | not recorded | n/a |
| free_space | 8 | 0% | 100% (8) | not recorded | n/a |
| front_to_back | 7 | 0% | 100% (7) | not recorded | n/a |
| gripper_view | 2 | 0% | 100% (2) | not recorded | n/a |
| nearest_to_gripper | 6 | 0% | 100% (6) | not recorded | n/a |
| occlusion | 4 | 0% | 100% (4) | not recorded | n/a |
| reachability | 6 | 0% | 100% (6) | not recorded | n/a |
| relation | 6 | 0% | 100% (6) | not recorded | n/a |
| support | 10 | 0% | 100% (10) | not recorded | n/a |
| **overall** | **103** | **0%** | **100%** | not recorded | n/a |

