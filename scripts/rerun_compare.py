"""Five truth hashes of a quickstart run, and a comparison with the committed Mac reference.

    uv run python scripts/rerun_compare.py out/quick                  # compare with the reference
    uv run python scripts/rerun_compare.py out/quick_ref --write rerun_reference.json  # the Mac
    uv run python scripts/rerun_compare.py out/quick --markdown       # a table for a job summary

The five hashes, each over every scene (or task) of the run, in sorted order:

  scene_files     the scene.json bytes of every scene (the sampler's output)
  settled_scenes  the scene.settled.json bytes of every scene (the physics settle's output)
  masks_depth     decoded pixels, as G7 compares them: object index, depth and every amodal mask
                  of every camera
  task_ids        the content-hash ID of every accepted task
  answers         the program's answer of every task, canonical JSON

The comparison only reports; it always exits 0, so a difference never fails a run.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from vtf.core import layout
from vtf.core.hashing import sha256_array, sha256_file, sha256_json
from vtf.core.io import (
    read_depth,
    read_index_png,
    read_jsonl,
    read_manifest,
    read_mask_png,
    read_task,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCE = REPO_ROOT / "docs" / "reports" / "improvements" / "rerun_reference.json"
FORMAT = 1
KEYS = ("scene_files", "settled_scenes", "masks_depth", "task_ids", "answers")
LABELS = {
    "scene_files": "scene files",
    "settled_scenes": "settled scenes",
    "masks_depth": "masks and depth (decoded pixels)",
    "task_ids": "task IDs",
    "answers": "answers",
}


def compute_items(run: Path) -> dict[str, dict]:
    """The per-scene, per-camera and per-task hashes behind the five aggregate hashes."""
    lay = layout.RunLayout(run)
    scenes, settled, pixels = {}, {}, {}
    for sid in lay.scene_ids():
        scenes[sid] = sha256_file(lay.scene_file(sid))
        settled[sid] = sha256_file(lay.settled_scene(sid))
        rdir = lay.render_dir(sid)
        manifest = read_manifest(rdir / layout.RENDER_MANIFEST)
        for cam in manifest.cameras:
            parts = {
                "index": sha256_array(read_index_png(rdir / cam.index)),
                "depth": sha256_array(read_depth(rdir / cam.depth)),
                "amodal": {
                    str(k): sha256_array(read_mask_png(rdir / cam.amodal[k]))
                    for k in sorted(cam.amodal, key=str)
                },
            }
            pixels[f"{sid}/{cam.camera_id}"] = sha256_json(parts)
    ids, answers = [], {}
    for row in read_jsonl(lay.task_manifest):
        ids.append(row["task_id"])
        answers[row["task_id"]] = sha256_json(read_task(run / row["path"]).answer)
    return {
        "scene_files": scenes,
        "settled_scenes": settled,
        "masks_depth": pixels,
        "task_ids": {i: i for i in sorted(ids)},
        "answers": dict(sorted(answers.items())),
    }


def compute(run: Path) -> dict:
    items = compute_items(Path(run))
    return {
        "hashes": {k: sha256_json(items[k]) for k in KEYS},
        "counts": {k: len(items[k]) for k in KEYS},
        "items": items,
    }


def compare(current: dict, reference: dict) -> dict[str, dict]:
    """Per hash: match (bool) and, on a difference, which items differ (first 5 named)."""
    out = {}
    for k in KEYS:
        ok = current["hashes"][k] == reference["hashes"][k]
        cur, ref = current["items"][k], reference["items"][k]
        differ = sorted(i for i in set(cur) | set(ref) if cur.get(i) != ref.get(i))
        out[k] = {
            "match": ok,
            "differing": len(differ),
            "of": len(set(cur) | set(ref)),
            "examples": differ[:5],
        }
    return out


def lines(result: dict[str, dict], reference: dict) -> list[str]:
    out = []
    for k in KEYS:
        r = result[k]
        if r["match"]:
            out.append(f"{LABELS[k]}: MATCH ({r['of']} items)")
        else:
            out.append(
                f"{LABELS[k]}: DIFFERENT ({r['differing']} of {r['of']} items, e.g. "
                f"{', '.join(r['examples'])})"
            )
    return out


def markdown(result: dict[str, dict], reference: dict) -> str:
    src = reference.get("source", {})
    rows = ["| Hash | Linux against the Mac reference |", "| --- | --- |"]
    for k in KEYS:
        r = result[k]
        if r["match"]:
            rows.append(f"| {LABELS[k]} | match ({r['of']} items) |")
        else:
            rows.append(
                f"| {LABELS[k]} | DIFFERENT: {r['differing']} of {r['of']} items "
                f"(e.g. {', '.join(r['examples'])}) |"
            )
    head = (
        f"Reference: {src.get('machine', 'Mac')}, {src.get('device', 'cpu')}, "
        f"{src.get('recipe', 'recipes/quick.yaml')} seed {src.get('seed', 1)}, "
        f"code {str(src.get('code_commit', '?'))[:7]}. "
        "Report only: a difference here never fails the run.\n"
    )
    return head + "\n" + "\n".join(rows) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path, help="A quickstart run folder, e.g. out/quick.")
    p.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    p.add_argument("--write", type=Path, help="Write this run's hashes as the reference.")
    p.add_argument("--machine", default="Apple M4 Mac, macOS, Blender 5.3.0")
    p.add_argument("--commit", help="With --write: the commit of the code that made the run.")
    p.add_argument("--markdown", action="store_true", help="Print a markdown table.")
    args = p.parse_args()

    current = compute(args.run)
    if args.write:
        summary = {}
        qs = args.run / "quickstart.json"
        if qs.exists():
            summary = json.loads(qs.read_text())
        doc = {
            "format": FORMAT,
            "what": "Truth hashes of `vtf quickstart --device cpu` (see scripts/rerun_compare.py)",
            "source": {
                "machine": args.machine,
                "device": summary.get("device", "cpu"),
                "recipe": summary.get("recipe", "recipes/quick.yaml"),
                "seed": summary.get("seed", 1),
                "code_commit": args.commit
                or subprocess.run(
                    ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO_ROOT
                ).stdout.strip(),
                "scenes": summary.get("scenes"),
                "tasks_in_manifest": summary.get("tasks_in_manifest"),
            },
            **current,
        }
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
        print(f"wrote {args.write}")
        for k in KEYS:
            print(f"{LABELS[k]}: {current['hashes'][k][:16]} ({current['counts'][k]} items)")
        return 0

    if not args.reference.exists():
        print(f"rerun_compare: no reference at {args.reference}")
        return 0
    reference = json.loads(args.reference.read_text())
    result = compare(current, reference)
    if args.markdown:
        print(markdown(result, reference))
    else:
        print("Mac against this run (report only):")
        for line in lines(result, reference):
            print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
