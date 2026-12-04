# Validation evidence

Under the headings of the organizers' guide ([the guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit), "Validation evidence": test logs, execution metrics, failure cases, documented manual fixes; plus the mutation testing and the validation matrix it asks for). This page is the index; each line links to the file that holds the detail. Numbers are read from those files through the site's tokens (`scripts/fill_docs.py`). How the factory is designed: [TECHNICAL_EXPLANATION.md](TECHNICAL_EXPLANATION.md). The gates themselves: [VALIDATION.md](VALIDATION.md).

## Test logs

- **CI on every push to main** (ruff and the test suite on GitHub's Linux machine): [the ci workflow's runs](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/ci.yml). That machine has neither Blender nor the CC0 assets, so CI runs the <!--n:CI_TESTS_PASSED-->334<!--/n--> tests that need neither and skips <!--n:CI_TESTS_SKIPPED-->51<!--/n--> (each skip is printed with its reason); Docker's `tests` mode has both and runs all <!--n:TESTS_PASSED-->385<!--/n--> ([lock/gate.json](reports/lock/gate.json)).
- **The rerun on GitHub's machine** (the README quickstart and `vtf verify`, on the CPU, with no key): green on the `v1.0-submission` commit, [run 47169742699](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47169742699). Against our Mac, the scene files, settled scenes, task IDs and answers match; masks and depth differ, as documented ([rerun.md](reports/improvements/rerun.md)). Every workflow run: [the rerun workflow](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/workflows/rerun.yml).
- **The Docker runs** (the image built and run on GitHub's machine, the short check with networking off): <!--n:DOCKER_CHECK_URL|the green check-->[the green check](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077)<!--/n--> and <!--n:DOCKER_FULL_URL|the green full run-->[the green full run](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437096077)<!--/n-->; details in [docker.md](reports/docker.md).
- **Harbor** (Track 1's harness, for our tasks): <!--n:HARBOR_TASKS-->12<!--/n--> v1 tasks, nop 0.0 and oracle 1.0 on every one, <!--n:HARBOR_URL|on GitHub-->[on GitHub](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47437107607)<!--/n--> ([harbor.md](reports/harbor.md)).
- **A fresh clone, following the README literally:** [quickstart_check.md](reports/quickstart_check.md). **Frozen v1 re-rendered and re-hashed:** [verify_showcase.md](reports/v1/verify_showcase.md).

## Execution metrics

- **Counts, v1:** <!--n:CANDIDATES-->7,013<!--/n--> candidate questions, <!--n:REACHED_GATES-->3,653<!--/n--> reached the gates, <!--n:SHIPPED-->3,181<!--/n--> shipped; every gate's pass count and the funnel in [VALIDATION.md](VALIDATION.md#the-v1-funnel), the live [dataset report](https://vtf-task-explorer.vercel.app/report/) and [FROZEN.json](reports/v1/FROZEN.json).
- **Times:** the quickstart on a Mac (GPU) and from a fresh clone, [quickstart_check.md](reports/quickstart_check.md); on GitHub's 4-core machine, [rerun.md](reports/improvements/rerun.md); in Docker, the short check takes <!--n:DOCKER_CHECK_MIN-->9 to 12<!--/n--> minutes and the full run <!--n:DOCKER_FULL_MIN-->36 to 49<!--/n--> ([docker.md](reports/docker.md)).
- **Costs:** every model call's tokens and dollars, per model, in [EVAL_PROTOCOL.md](EVAL_PROTOCOL.md#costs); generating tasks needs no key and calls no model.

## Failure cases

- **Every rejected question, with its reason:** `rejected.jsonl` in the release ([on Hugging Face](https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory/blob/main/rejected.jsonl)), summarised in [VALIDATION.md](VALIDATION.md#the-v1-funnel) and the dataset report.
- **The audit's misses:** every miss, blank and Can't tell in the founder's blind audit was re-checked: <!--n:HOOD_AUDIT_OUR_BUG-->7<!--/n--> were our bug, <!--n:HOOD_AUDIT_AMBIGUOUS-->21<!--/n--> ambiguous and <!--n:HOOD_AUDIT_HUMAN_ERROR-->14<!--/n--> the person's error. Each label rests on the factory's own evidence, never the person's answer alone ([human_vs_models.md](reports/v1/human_vs_models.md), [audit/labels.json](reports/v1/audit/labels.json)). Two were bugs of ours, kept in frozen v1 and disclosed, fixed at the source for new runs ([VALIDATION.md](VALIDATION.md#founder-blind-audit)); the headline holds without them ([audit_robustness.md](reports/v1/audit_robustness.md)).
- **The hard cases:** <!--n:HARD_CASES-->12<!--/n--> tasks every Claude model we tested got wrong the 2D way ([hunt.md](reports/improvements/hunt.md), [in the Explorer](https://vtf-task-explorer.vercel.app/explore/?pack=hard&view=gallery)).
- **The refused question on the real table:** the tape question was a near tie on the real table (<!--n:REAL_SPARE-->1.6<!--/n--> cm to spare where the program asks <!--n:REAL_YES_NEEDS-->2<!--/n-->), so the factory did not ask it ([real_h1.md](twins/real_h1.md)).
- **The renderer fault our repeatability check found:** in v1 some objects render with simplified materials; masks, depth and every answer are unaffected ([verify_showcase.md](reports/v1/verify_showcase.md)).
- **What the models get wrong, and where they are strong:** [findings.md](reports/v1/findings.md) and the per-model [risk cards](reports/v1/risk_cards.md).

## Documented manual fixes

What we did by hand, all disclosed (the same list is on the [judges' page](https://vtf-task-explorer.vercel.app/judges/)):

- v1 was frozen at <!--n:V1_SCENES-->300<!--/n--> of the <!--n:V1_GENERATED-->500<!--/n--> scenes generated, by the founder's decision, after the run stopped itself at its disk-space floor ([FROZEN.json](reports/v1/FROZEN.json), [DECISIONS.md](thinking-partner/DECISIONS.md)).
- The blind audit is one person's: the founder answered <!--n:AUDIT_ANSWERED-->130<!--/n--> of <!--n:AUDIT_SAMPLED-->150<!--/n--> sampled tasks by hand ([human_vs_models.md](reports/v1/human_vs_models.md)).
- The real photo was set up and taken by hand with stand-in objects, and its twin rebuilt as placed from where each object was measured on the mat ([real_h1.md](twins/real_h1.md)).
- No answer was ever typed or corrected by hand: the two audit bugs were fixed in the programs and the gate, not in the data.

## Mutation testing

The guide asks for proof that the tests catch deliberately broken implementations. We broke three things on copies, with no render and no model call: answers (against the scorer), tasks (against the gates) and the question programs (against the tests and the second computation). <!--n:MUT_CAUGHT-->67,787<!--/n--> of <!--n:MUT_MADE-->67,822<!--/n--> mutants were caught: <!--n:MUT_ANSWERS_CAUGHT-->67,343<!--/n--> of <!--n:MUT_ANSWERS_MADE-->67,348<!--/n--> broken answers (most of the count: every v1 task gets many wrong and reworded replies), <!--n:MUT_TASKS_CAUGHT-->403<!--/n--> of <!--n:MUT_TASKS_MADE-->433<!--/n--> broken tasks, and <!--n:MUT_PROGRAMS_CAUGHT-->41<!--/n--> of <!--n:MUT_PROGRAMS_MADE-->41<!--/n--> broken question programs, all caught by tests; every survivor is named, with what it means, in [mutation.md](reports/mutation.md) ([mutation.json](reports/mutation.json)). The two faults the founder's audit found in v1 are listed there too, as real mutants the gates of the time let through, now covered by tests.

## The validation matrix

On the real scorer, by family and overall: an agent that answers nothing scores 0, the true answer scores 1, and the question without the image is far below a model with it (the G5 records). Run on <!--n:MATRIX_SETS-->five<!--/n--> sets, <!--n:MATRIX_TASKS-->4,370<!--/n--> tasks in all, and inside the Docker runs: [validation_matrix.md](reports/validation_matrix.md) ([validation_matrix.json](reports/validation_matrix.json)).
