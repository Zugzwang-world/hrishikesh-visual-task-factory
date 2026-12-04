"""scripts/docker/compare_reference.py: a subset of the reference's scenes, compared item by item.

Built from the committed example run (spec/examples/run_example), so it needs no Blender, no
assets and no out/: a two-scene "reference" and runs that share it fully, in part, or not.
"""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
EXAMPLE = REPO / "spec" / "examples" / "run_example"


def _module():
    path = REPO / "scripts" / "docker" / "compare_reference.py"
    spec = importlib.util.spec_from_file_location("compare_reference", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = _module()


def _make_run(root: Path, scenes: list[str], g6: dict[str, str]) -> Path:
    """A run with these scene folders (copies of the example scene) and the example's 3 tasks
    on scene_0000, whose G6 statuses are `g6` (task id -> status)."""
    root.mkdir(parents=True)
    shutil.copytree(EXAMPLE / "tasks", root / "tasks")
    shutil.copy(EXAMPLE / "manifest.jsonl", root / "manifest.jsonl")
    shutil.copy(EXAMPLE / "run.json", root / "run.json")
    rows = [json.loads(x) for x in (EXAMPLE / "manifest.jsonl").read_text().splitlines() if x]
    for sid in scenes:
        shutil.copytree(EXAMPLE / "scenes" / "scene_0000", root / "scenes" / sid)
        vdir = root / "scenes" / sid / "validate"
        vdir.mkdir()
        mine = [r for r in rows if r["scene_id"] == sid]
        (vdir / "accepted.jsonl").write_text("".join(json.dumps(r) + "\n" for r in mine))
        (vdir / "g6.json").write_text(
            json.dumps(
                {r["task_id"]: {"status": g6.get(r["task_id"], "not_sampled")} for r in mine}
            )
        )
    return root


@pytest.fixture
def ref(tmp_path):
    ids = sorted(
        json.loads(x)["task_id"] for x in (EXAMPLE / "manifest.jsonl").read_text().splitlines() if x
    )
    g6 = {ids[0]: "no_twin_rule", ids[1]: "twin_invalid"}
    run = _make_run(tmp_path / "ref", ["scene_0000", "scene_0001"], g6)
    rc = cr.rerun_compare()
    reference = tmp_path / "rerun_reference.json"
    doc = {"source": {"machine": "test Mac", "device": "cpu", "code_commit": "abc1234"}}
    reference.write_text(json.dumps({**doc, **rc.compute(run)}))
    by_scene = tmp_path / "by_scene.json"
    assert cr.write_by_scene(run, reference, by_scene) == 0
    return {"run": run, "reference": reference, "by_scene": by_scene, "ids": ids}


def _compare(ref, run):
    return cr.compare_run(run, ref["reference"], ref["by_scene"])


def test_the_reference_matches_itself_in_full(ref):
    res = _compare(ref, ref["run"])
    assert res["scope"] == "full" and res["pass"]
    assert all(res["aggregate"].values())
    assert res["rows"]["task_ids"]["twin_decisions"] == {"match": 2, "of": 2}


def test_a_subset_with_another_twin_sample_still_matches(ref, tmp_path):
    ids = ref["ids"]
    # ids[0]: sampled in both, same decision; ids[1]: only on the reference; ids[2]: only here
    g6 = {ids[0]: "no_twin_rule", ids[2]: "twin_invalid"}
    run = _make_run(tmp_path / "sub", ["scene_0000"], g6)
    res = _compare(ref, run)
    assert res["scope"] == "subset" and res["pass"], res["rows"]
    t = res["rows"]["task_ids"]
    assert t["gated"] == {"match": 3, "of": 3}
    assert t["twin_decisions"] == {"match": 1, "of": 1}
    assert t["sampled_only_here"] == 1 and t["sampled_only_in_reference"] == 1
    assert res["rows"]["scene_files"]["of"] == 1 and res["rows"]["answers"]["match"] == 3
    assert "aggregate" not in res


def test_a_changed_scene_file_fails(ref, tmp_path):
    run = _make_run(tmp_path / "sub", ["scene_0000"], {ref["ids"][0]: "no_twin_rule"})
    scene = run / "scenes" / "scene_0000" / "scene.json"
    scene.write_text(scene.read_text() + "\n")
    res = _compare(ref, run)
    assert not res["pass"] and res["rows"]["scene_files"]["differing"] == 1


def test_a_different_twin_decision_fails(ref, tmp_path):
    run = _make_run(tmp_path / "sub", ["scene_0000"], {ref["ids"][0]: "twin_invalid"})
    res = _compare(ref, run)
    assert not res["pass"]
    assert res["rows"]["task_ids"]["twin_decisions"] == {"match": 0, "of": 1}


def test_masks_and_depth_never_decide(ref, tmp_path):
    run = _make_run(tmp_path / "sub", ["scene_0000"], {ref["ids"][0]: "no_twin_rule"})
    doc = json.loads(ref["reference"].read_text())
    for k in doc["items"]["masks_depth"]:
        doc["items"]["masks_depth"][k] = "0" * 64
    ref["reference"].write_text(json.dumps(doc))  # the aggregate hash is unchanged on purpose
    res = _compare(ref, run)
    assert res["rows"]["masks_depth"]["differing"] == res["rows"]["masks_depth"]["of"] > 0
    assert res["pass"]
