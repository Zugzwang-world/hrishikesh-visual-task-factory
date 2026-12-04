"""Compare a quickstart run, item by item, with the Mac reference: the whole run or a subset.

    python scripts/docker/compare_reference.py out/docker/check-...        # print the table
    python scripts/docker/compare_reference.py RUN --json PATH             # and write it as JSON
    python scripts/docker/compare_reference.py out/quick_ref --write-by-scene   # remake the map

The reference is the Mac run behind docs/reports/improvements/rerun_reference.json (the
`vtf quickstart --device cpu` of recipes/quick.yaml, seed 1, 7 scenes). That file holds one hash
per scene, camera and task; scripts/docker/reference_by_scene.json adds which task belongs to
which scene and what the G6 twin check decided for each sampled task, read from the same Mac run
(`--write-by-scene` refuses unless the run reproduces all five hashes of the reference).

What a run of K scenes (`vtf quickstart --n K --seed 1`) must share with the reference:

- scene i's scene file: its seed is derive_seed(1, i), whatever K is;
- scene i's settled scene: Blender settles each scene on its own;
- the tasks that pass scene i's own gates (G1, G2, G3, G4 and G7), with their IDs and answers:
  the questions are drawn from scene i's seed and checked on scene i's own renders;
- for a task that both runs sent to the G6 twin check, the same decision and the same twin task.

What it need not share: which tasks G6 samples. The sample is drawn per (family, camera) over all
the tasks of the batch (vtf.validate.gates.g6_counterfactual_twin.stratified_sample, at least one
per stratum), and the quickstart's batch is the whole run, so a smaller run samples other tasks.
A task sampled only here has no reference decision; its twin task is counted as not comparable,
never as a match. With all 7 scenes nothing is left out, and the result equals
scripts/rerun_compare.py's five hashes.

Masks and depth (decoded object-index, depth and amodal-mask pixels) are compared and reported
but never decide the verdict: they are known to differ between the Mac and Linux (21 of 21
cameras on the first rerun, docs/reports/improvements/rerun.md), and no answer is computed from
them. The verdict: scene files, settled scenes, task IDs and answers all match.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REFERENCE = REPO_ROOT / "docs" / "reports" / "improvements" / "rerun_reference.json"
DEFAULT_BY_SCENE = Path(__file__).resolve().parent / "reference_by_scene.json"
MUST_MATCH = ("scene_files", "settled_scenes", "task_ids", "answers")
ROWS = ("scene_files", "settled_scenes", "task_ids", "answers", "masks_depth")
LABELS = {
    "scene_files": "scene files",
    "settled_scenes": "settled scenes",
    "task_ids": "task IDs",
    "answers": "answers",
    "masks_depth": "masks and depth",
}
G6_SKIP = ("not_sampled", "pending")


def rerun_compare():
    """scripts/rerun_compare.py as a module (scripts/ is not a package)."""
    path = REPO_ROOT / "scripts" / "rerun_compare.py"
    spec = importlib.util.spec_from_file_location("rerun_compare", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def scene_tasks(run: Path) -> dict[str, dict[str, Any]]:
    """Per scene: the tasks that passed the scene's own gates, and the G6 decisions.

    `gated` is accepted.jsonl plus the tasks G6 rejected (a valid twin kept the answer), so it
    is the same set whatever G6 sampled. `twins` maps each task G6 sampled to its status and,
    when the twin changed the answer, the twin task's ID.
    """
    from vtf.core import layout
    from vtf.validate import pipeline as pl

    lay = layout.RunLayout(Path(run))
    out: dict[str, dict[str, Any]] = {}
    for sid in lay.scene_ids():
        vdir = pl.scene_validate_dir(lay.scene_dir(sid))
        accepted = {r["task_id"] for r in pl.read_rows(vdir / pl.SCENE_ACCEPTED)}
        g6 = pl.load_g6(vdir)
        unchanged = {t for t, r in g6.items() if r.get("status") == "unchanged"}
        twins = {
            t: {"status": r.get("status"), "twin_task_id": r.get("twin_task_id")}
            for t, r in sorted(g6.items())
            if r.get("status") not in G6_SKIP
        }
        out[sid] = {"gated": sorted(accepted | unchanged), "twins": twins}
    return out


def _row(match: int, of: int, examples: list[str], **extra: Any) -> dict[str, Any]:
    return {"match": match, "of": of, "differing": of - match, "examples": examples[:5], **extra}


def compare_run(
    run: Path,
    reference: Path = DEFAULT_REFERENCE,
    by_scene: Path = DEFAULT_BY_SCENE,
) -> dict[str, Any]:
    """Item-by-item comparison of a run (all 7 reference scenes, or the first K) with the Mac."""
    rc = rerun_compare()
    run = Path(run)
    ref = json.loads(Path(reference).read_text())
    ref_scenes = json.loads(Path(by_scene).read_text())
    check_by_scene(ref, ref_scenes)
    cur = rc.compute(run)
    ci, ri = cur["items"], ref["items"]
    scenes = sorted(ci["scene_files"])
    rows: dict[str, dict[str, Any]] = {}

    for key in ("scene_files", "settled_scenes"):
        bad = [s for s in scenes if ci[key][s] != ri[key].get(s)]
        rows[key] = _row(len(scenes) - len(bad), len(scenes), bad)
    cams = sorted(ci["masks_depth"])
    bad = [c for c in cams if ci["masks_depth"][c] != ri["masks_depth"].get(c)]
    rows["masks_depth"] = _row(len(cams) - len(bad), len(cams), bad)

    here = scene_tasks(run)
    gated_of, gated_bad = 0, []
    shared, twin_bad, only_here, only_ref = 0, [], [], []
    for sid in scenes:
        mine = here.get(sid, {"gated": [], "twins": {}})
        theirs = ref_scenes["scenes"].get(sid, {"gated": [], "twins": {}})
        a, b = set(mine["gated"]), set(theirs["gated"])
        gated_of += len(a | b)
        gated_bad += sorted(a ^ b)
        for tid in sorted(set(mine["twins"]) | set(theirs["twins"])):
            if tid in mine["twins"] and tid in theirs["twins"]:
                shared += 1
                if mine["twins"][tid] != theirs["twins"][tid]:
                    twin_bad.append(tid)
            elif tid in mine["twins"]:
                only_here.append(tid)
            else:
                only_ref.append(tid)
    rows["task_ids"] = _row(
        gated_of + shared - len(gated_bad) - len(twin_bad),
        gated_of + shared,
        gated_bad + twin_bad,
        gated={"match": gated_of - len(gated_bad), "of": gated_of},
        twin_decisions={"match": shared - len(twin_bad), "of": shared},
        sampled_only_here=len(only_here),
        sampled_only_in_reference=len(only_ref),
    )

    # Answers: every task of this run's manifest that the reference also holds. A twin task of a
    # task sampled only here has no reference; anything else missing is already a task ID miss.
    twin_only_here = {
        here[s]["twins"][t]["twin_task_id"]
        for s in scenes
        for t in only_here
        if t in here.get(s, {}).get("twins", {})
    } - {None}
    common = sorted(set(ci["answers"]) & set(ri["answers"]))
    bad = [t for t in common if ci["answers"][t] != ri["answers"][t]]
    stray = sorted(set(ci["answers"]) - set(ri["answers"]) - twin_only_here)
    rows["answers"] = _row(
        len(common) - len(bad),
        len(common) + len(stray),
        bad + stray,
        not_comparable=len(set(ci["answers"]) & twin_only_here),
    )

    full = scenes == sorted(ri["scene_files"])
    result: dict[str, Any] = {
        "scope": "full" if full else "subset",
        "run": str(run),
        "scenes": scenes,
        "reference": {
            "file": _rel(reference),
            "by_scene": _rel(by_scene),
            **{k: ref.get("source", {}).get(k) for k in ("machine", "device", "code_commit")},
            "scenes": len(ri["scene_files"]),
        },
        "rows": rows,
        "hashes": cur["hashes"],
    }
    if full:
        agg = rc.compare(cur, ref)
        result["aggregate"] = {k: agg[k]["match"] for k in agg}
    result["match"] = {k: rows[k]["differing"] == 0 for k in ROWS}
    result["pass"] = all(result["match"][k] for k in MUST_MATCH) and (
        not full or all(result["aggregate"][k] for k in MUST_MATCH)
    )
    return result


def check_by_scene(ref: dict, ref_scenes: dict) -> None:
    """The by-scene map must describe exactly the reference's tasks (same run, same code)."""
    ids = set()
    for s in ref_scenes["scenes"].values():
        ids |= set(s["gated"])
        ids |= {r["twin_task_id"] for r in s["twins"].values() if r.get("twin_task_id")}
    if ref_scenes.get("reference_hashes") != ref["hashes"]:
        raise SystemExit("reference_by_scene.json was made for another rerun_reference.json")
    if not ids >= set(ref["items"]["task_ids"]):
        raise SystemExit("reference_by_scene.json misses tasks of rerun_reference.json")


def _rel(p: Path) -> str:
    p = Path(p).resolve()
    try:
        return str(p.relative_to(REPO_ROOT))
    except ValueError:
        return str(p)


def describe(row_key: str, r: dict[str, Any]) -> tuple[str, str]:
    """(verdict, detail) for one row of the comparison, in plain words."""
    if row_key == "task_ids":
        g, t = r["gated"], r["twin_decisions"]
        text = (
            f"{g['match']} of {g['of']} tasks that passed their scene's gates; "
            f"{t['match']} of {t['of']} twin decisions both runs made"
        )
        if r["sampled_only_here"] or r["sampled_only_in_reference"]:
            text += (
                f" ({r['sampled_only_here']} sampled for a twin only here, "
                f"{r['sampled_only_in_reference']} only on the Mac: the sample is drawn per batch)"
            )
    elif row_key == "answers":
        text = f"{r['match']} of {r['of']} tasks both runs hold"
        if r["not_comparable"]:
            text += f" ({r['not_comparable']} twin tasks of twins sampled only here)"
    elif row_key == "masks_depth":
        text = (
            f"{r['of']} of {r['of']} cameras the same"
            if r["differing"] == 0
            else f"{r['differing']} of {r['of']} cameras differ"
        )
        text += " (report only: known to differ between the Mac and Linux)"
    else:
        text = f"{r['match']} of {r['of']} scenes"
    verdict = "match" if r["differing"] == 0 else f"DIFFER ({r['differing']})"
    if row_key == "masks_depth" and r["differing"]:
        verdict = "differ"
    return verdict, text


def lines(result: dict[str, Any]) -> list[str]:
    ref = result["reference"]
    out = [
        f"Against the Mac reference ({ref['machine']}, {ref['device']}, code "
        f"{str(ref['code_commit'])[:7]}): {len(result['scenes'])} of its {ref['scenes']} scenes"
    ]
    for k in ROWS:
        verdict, text = describe(k, result["rows"][k])
        out.append(f"  {LABELS[k]:<16}{verdict:<13}{text}")
    if result["scope"] == "full":
        agg = ", ".join(
            f"{LABELS[k]} {'match' if v else 'DIFFER'}" for k, v in result["aggregate"].items()
        )
        out.append(f"  five hashes (scripts/rerun_compare.py): {agg}")
    return out


def markdown(result: dict[str, Any]) -> str:
    rows = ["| Truth | Result | Items |", "| --- | --- | --- |"]
    for k in ROWS:
        verdict, text = describe(k, result["rows"][k])
        rows.append(f"| {LABELS[k]} | {verdict} | {text} |")
    return "\n".join(rows) + "\n"


def write_by_scene(run: Path, reference: Path, out: Path) -> int:
    rc = rerun_compare()
    ref = json.loads(Path(reference).read_text())
    cur = rc.compute(run)
    if cur["hashes"] != ref["hashes"]:
        print(f"{run} does not reproduce {reference}: refusing to write {out}")
        return 1
    doc = {
        "what": "Which task of the Mac reference run belongs to which scene, and its G6 twin "
        "decisions (scripts/docker/compare_reference.py)",
        "made_from": str(run),
        "reference": _rel(reference),
        "reference_hashes": ref["hashes"],
        "scenes": scene_tasks(run),
    }
    out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    print(f"wrote {out}: {len(doc['scenes'])} scenes")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path)
    p.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    p.add_argument("--by-scene", type=Path, default=DEFAULT_BY_SCENE)
    p.add_argument("--json", type=Path, help="Write the comparison as JSON here.")
    p.add_argument("--markdown", action="store_true", help="Print a markdown table.")
    p.add_argument("--write-by-scene", action="store_true", help="Remake the by-scene map.")
    args = p.parse_args(argv)
    if args.write_by_scene:
        return write_by_scene(args.run, args.reference, args.by_scene)
    result = compare_run(args.run, args.reference, args.by_scene)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    print(markdown(result) if args.markdown else "\n".join(lines(result)))
    print("comparison:", "PASS" if result["pass"] else "FAIL")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
