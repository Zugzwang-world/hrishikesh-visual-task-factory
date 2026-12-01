"""scripts/hunt_report.py: the hard-case rule (no Blender, no run folder)."""

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hunt_report as hr  # noqa: E402


def _info(scene: str, family: str) -> dict:
    task = SimpleNamespace(question="q", answer_text="a", shortcut_answer="s")
    return {"scene_id": scene, "cluster": scene.split("_twin_")[0], "family": family,
            "camera": "front", "task": task}


def test_hard_cases_rule() -> None:
    tasks = {
        "t01": _info("scene_0000", "relation"),
        "t02": _info("scene_0000", "nearest_to_gripper"),  # same scene as t01: one per scene
        "t03": _info("scene_0001", "nearest_to_gripper"),
        "t04": _info("scene_0002", "relation"),
        "t05": _info("scene_0003", "relation"),
        "t06": _info("scene_0004", "relation"),  # a fourth relation task: at most three per family
        "t07": _info("scene_0005", "occlusion"),  # one setting did not take the shortcut
    }
    every = ["t01", "t02", "t03", "t04", "t05", "t06"]
    rows_by = {
        k: [{"task_id": t, "shortcut": t in every or k != hr.SETTINGS[0], "parsed": "s"}
            for t in tasks]
        for k in hr.SETTINGS
    }  # fmt: skip
    cases, n_every = hr.hard_cases(rows_by, tasks)
    assert n_every == 6
    ids = [c["task_id"] for c in cases]
    # nearest to the gripper first; t01 shares t02's scene; t04 to t06 are three relation tasks
    assert ids == ["t02", "t03", "t04", "t05", "t06"]
    assert len({tasks[t]["scene_id"] for t in ids}) == len(ids)
    assert sum(tasks[t]["family"] == "relation" for t in ids) == 3
    assert "t07" not in ids
    assert all(c["models_taking_shortcut"] == hr.SETTINGS for c in cases)


def test_hard_cases_need_every_setting() -> None:
    rows_by = {hr.SETTINGS[0]: [{"task_id": "t1", "shortcut": True, "parsed": "s"}]}
    assert hr.hard_cases(rows_by, {"t1": _info("scene_0000", "relation")}) == ([], 0)
