# Our tasks in Harbor

Track 2 does not ask for this. It shows that our tasks run unchanged in Harbor, the harness Track 1 uses, under the check Track 1's guide sets: an agent that does nothing must score 0, and the reference solution must score 1.

**Result: green, twice.** On a GitHub machine, Harbor 0.25.0 ran twelve frozen v1 tasks, one per question family. The nop agent scored 0.0 on all twelve and the oracle agent 1.0 on all twelve, with no errors, in two runs on the same task folders: [run 47418606591](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47418606591) (3 min 23 s in all) and [run 47419564140](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/47419564140) (3 min 11 s). Numbers and links are in [harbor.json](harbor.json).

## The two commands

```bash
pip install "harbor==0.25.*"                 # needs Docker
harbor run -p harbor/tasks -a nop -y         # does nothing: every task scores 0.0
harbor run -p harbor/tasks -a oracle -y      # the reference solution: every task scores 1.0
```

The workflow `.github/workflows/harbor.yml` runs exactly these (adding a job folder name and four trials at a time), then `harbor/check_rewards.py` reads every trial's `result.json` and fails unless each packaged task ran once, without an error, at the expected reward. It also checks, byte for byte, that the scorer inside each task is the repo's, and runs `harbor lint` with Harbor's default rules. It ran on pushes to the lane branch while it was built; it now starts only by hand: Actions, harbor, Run workflow.

## The format, and where it was checked

- **Pages read:** [tasks overview](https://docs.harborframework.com/tasks/overview) (where harborframework.com/docs/tasks now redirects), [configuration](https://docs.harborframework.com/tasks/configuration), [verifier](https://docs.harborframework.com/tasks/verifier), [solution](https://docs.harborframework.com/tasks/solution), [environment](https://docs.harborframework.com/tasks/environment), and [PyPI](https://pypi.org/project/harbor/): 0.25.0 was released on 25 Oct 2026; the newest stable release is now 0.28.0 (3 Dec).
- **The docs site is not versioned,** so the format was also checked against Harbor 0.25.0 itself: its `harbor task init` scaffold, its task model (task schema `1.4`), `harbor run --help` (which lists the `nop` and `oracle` agents and `-p` for a local folder of tasks), and `harbor lint`. The docs pages describe the same layout.
- **One folder per task:** `task.toml`, `instruction.md`, `environment/` (the agent's container), `solution/solve.sh` (the oracle), `tests/` (the verifier). The reward is a single number in `/logs/verifier/reward.txt`.

## What each task holds

- **instruction.md:** the question, where the picture is (`/app/image.png`), and the answer format, using our evaluation prompt's own wording for that answer type: write `{"answer": ...}` to `/app/answer.json`.
- **environment/:** a Python image pinned by digest, and the task's PNG copied as is. Twelve images, 8.9 MB in all.
- **solution/solve.sh:** writes the answer our question program computed from the scene file (`task.json`'s `answer`).
- **tests/:** the verifier, in its own container (Harbor's `separate` mode, which 0.25's `harbor task init` sets for new tasks). Harbor carries `/app/answer.json` across from the agent's container, so the answer key never enters the agent's container. `test.sh` writes 0 first, then runs `check.py`, which scores the file with our scorer and writes 1.0 or 0.0.

**The checker is our scorer.** `scorer.py` and `vocab.py` are byte copies of `packages/vtf/src/vtf/eval/scorer.py` and `packages/vtf/src/vtf/core/vocab.py`. Two of their imports would pull in pydantic, numpy and trimesh, so they get small stand-ins: the two type aliases the scorer imports, copied line for line, and vocab's noun table (each object category and its plural) as a JSON snapshot of the repo's own. Before it finishes, the packer runs every packaged checker on this Mac, outside Docker: the oracle's answer scores 1 and no answer 0, and 178 replies (the truth said differently, wrong objects, counts off by one, distances in and out of tolerance, malformed JSON) score exactly as the repo's scorer scores them.

## Which tasks

From `out/v1/manifest.jsonl`, every task the founder's blind audit questioned (`docs/reports/v1/audit/labels.json`) and every task an audit rule flags (`docs/reports/v1/audit_robustness.json`) is left out: 639 of the 3,181, leaving 2,542. Then, per family, the task with the smallest `sha256("vtf-harbor|seed=1|<task_id>")` is kept.

| Family | Task | Answer | Camera | Question | nop (runs 1, 2) | oracle (runs 1, 2) |
| --- | --- | --- | --- | --- | --- | --- |
| containment | `td1fb023ae1a33066` | set | front | Which objects are inside the plate? | 0.0, 0.0 | 1.0, 1.0 |
| count | `t46279db2cc75aade` | int | overhead | How many limes are in the scene? | 0.0, 0.0 | 1.0, 1.0 |
| count_attribute | `t717c524b44a84136` | int | overhead | Count the brown objects that are inside the plate. How many are there? | 0.0, 0.0 | 1.0, 1.0 |
| distance | `tae72fef43b1d42a7` | number | front | On the table, what is the horizontal distance between the centre of the spoon and the centre of the croissant, in centimetres? | 0.0, 0.0 | 1.0, 1.0 |
| free_space | `ta470100093d6c636` | bool | overhead | Is there room to place the pot on the table between the lychee and the purple ball? | 0.0, 0.0 | 1.0, 1.0 |
| front_to_back | `t837589732be033c2` | object | front | Of the cube and the can, which one is nearer to the camera? | 0.0, 0.0 | 1.0, 1.0 |
| gripper_view | `t7b1db4e73d715959` | object | gripper | In the gripper camera's view, which object is at the centre of the image? | 0.0, 0.0 | 1.0, 1.0 |
| nearest_to_gripper | `t7cc2dbd2bbaa1e56` | object | overhead | Which object is nearest to the gripper's tip? | 0.0, 0.0 | 1.0, 1.0 |
| occlusion | `td6753dc30efac1c9` | object | front | From the camera's view, which object does the white bottle block from view the most? | 0.0, 0.0 | 1.0, 1.0 |
| reachability | `taac26254dd62ea72` | set | front | Which objects have their centre inside the yellow reach zone marked on the table? | 0.0, 0.0 | 1.0, 1.0 |
| relation | `td5a949e90a3339a0` | object | front | From the camera's view, looking directly to the right of the red screwdriver, which object is closest to it? | 0.0, 0.0 | 1.0, 1.0 |
| support | `tabda500d327aed08` | object | front | What is directly supporting the purple ball: another object, or the table? | 0.0, 0.0 | 1.0, 1.0 |

## Rebuild

```bash
uv run python scripts/harbor_export.py           # reads out/v1, writes harbor/tasks/ and harbor/index.json; never writes into out/v1
uv run python scripts/harbor_export.py --check   # a fresh export must match the committed folders byte for byte
```

## Limits

- Only the nop and oracle agents were run. No model agent was run, so this says nothing about any model's score in Harbor.
- `harbor lint` with every rule selected reports one finding per task: the agent runs as the container's default user (root). The default rules are clean.
- The tasks are a sample of twelve, not the 3,181-task dataset.
