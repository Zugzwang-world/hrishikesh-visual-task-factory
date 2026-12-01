# Rerun on GitHub's machines

The [rerun workflow](../../../.github/workflows/rerun.yml) runs `uv run vtf quickstart --device cpu` and then `uv run vtf verify out/quick --sample 2 --device cpu` on a GitHub-hosted Linux machine (ubuntu-latest, the official Blender 5.3.0 Linux build, no API key). It fails only if the quickstart fails, the fake oracle scores under 100%, or verify's truth check is not ALL MATCH. Its summary page shows the counts, verify's lines and the comparison with the Mac; it uploads the report, the contact sheet, manifest.jsonl and rejected.jsonl.

## First run, 1 Dec 2026, on main at 94d73b2

[Run 46633525367](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/actions/runs/46633525367): green on the first attempt. About 50 minutes, 44 of them the quickstart rendering on 4 CPU cores.

- Fake oracle: 100% of 103 tasks.
- Verify (two scenes re-sampled from their seeds and re-rendered on the same Linux machine): `truth ALL MATCH` (scene files, settled scenes, object index, depth, masks, answers, G7 hashes).

## Linux against the Mac (report only)

The same command on our Mac, on the same code (7101949, programs 0.4.0), gives the reference hashes in [rerun_reference.json](rerun_reference.json) (`scripts/rerun_compare.py`).

| Truth | Linux against the Mac |
| --- | --- |
| Scene files | match (7 of 7) |
| Settled scenes | match (7 of 7) |
| Masks and depth (decoded pixels) | **differ** (21 of 21 cameras) |
| Task IDs | match (103 of 103) |
| Answers | match (103 of 103) |

So the sampler, the physics settle, every question and every answer come out identical on Linux and on the Mac, but the object-index, depth and amodal-mask pixels do not: the exact match of masks and depth that `vtf verify` reports holds on one machine, not across Mac and Linux. The reference keeps one hash per camera, so this run cannot say which of the three passes moved or by how much. Answers are computed from the scene file, so they do not depend on these pixels; G2 recomputes them from the pixels, and the same 103 tasks passed every gate, G2 included, on both machines.

If code that changes the quickstart's output lands on main, the reference is stale until it is remade: `scripts/blender_lock.sh quick_ref -- uv run vtf quickstart --device cpu --out out/quick_ref`, then `uv run python scripts/rerun_compare.py out/quick_ref --write docs/reports/improvements/rerun_reference.json`.

## Run it yourself

GitHub lets only people with write access press Run workflow on this repository. Fork it, open Actions in the fork, enable workflows, choose "rerun" and press Run workflow.
