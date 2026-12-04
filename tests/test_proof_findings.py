"""Faults the mutation suite found in shipped code (docs/reports/mutation.md, "Survivors and
findings").

The scorer and the programs are frozen for the submission (brief VTF-13: nothing that feeds a
task's identity changes), so each test states the right behaviour and is marked
xfail(strict=True): it fails today, as the report says, and the day the fault is fixed it passes,
strict turns that into a failure, and the marker comes off.
"""

import json
import math
import shutil
from pathlib import Path

import pytest

from vtf.core.geometry import Pose, look_at_camera_quat
from vtf.core.io import read_jsonl, read_task
from vtf.core.program import ProgramReject
from vtf.core.scene import (
    CameraSpec,
    Lighting,
    SceneMeta,
    SceneObject,
    SceneSpec,
    Table,
    build_gripper,
)
from vtf.core.task import ObjectRef
from vtf.eval.runner import score_task
from vtf.eval.scorer import score_response

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "spec" / "examples" / "run_example"
TOP = 0.75


def _reply(value) -> str:
    return json.dumps({"answer": value})


# --- scorer -----------------------------------------------------------------------------------

BASKET = ObjectRef(id="obj_00", name="basket", category="basket", color_name="brown")
CAN = ObjectRef(id="obj_01", name="can", category="can", color_name=None)


def test_colour_words_still_rule_out_coloured_objects() -> None:
    """What works: a colour contradicts an object that has one ('blue basket' is not brown)."""
    assert not score_response("object", "basket", _reply("blue basket"),
                              scene_objects=[BASKET, CAN]).correct  # fmt: skip
    assert score_response("object", "can", _reply("the can"), scene_objects=[BASKET, CAN]).correct


@pytest.mark.xfail(strict=True, reason="scorer finding: an object with no colour word cannot be "
                   "ruled out by a colour, and unknown nouns are dropped (mutation.md)")
def test_a_colour_and_an_unknown_noun_do_not_name_a_colourless_object() -> None:
    """Haiku's stored reply 'blue cup' on v1 task td1ea7fd94f3d32a3 (truth: the can, which has no
    colour word; no blue object and no cup in view) was marked right."""
    assert not score_response("object", "can", _reply("blue cup"),
                              scene_objects=[BASKET, CAN]).correct  # fmt: skip


def _fixture_task(tmp_path: Path):
    shutil.copytree(FIXTURE, tmp_path / "run")
    row = next(read_jsonl(tmp_path / "run" / "manifest.jsonl"))
    return read_task(tmp_path / "run" / row["path"])


def test_empty_list_scores_right_when_no_object_is_visible(tmp_path: Path) -> None:
    task = _fixture_task(tmp_path).model_copy(
        update={"answer_type": "set", "answer": [], "scene_objects": [], "tolerance": None})
    assert score_task(task, _reply([])).correct


@pytest.mark.xfail(strict=True, reason="scorer finding: with no visible object, sets fall back "
                   "to the v0.1 rule, where 'none' is unreadable (mutation.md)")
def test_none_scores_right_when_no_object_is_visible(tmp_path: Path) -> None:
    """v1 task t34d892b55d8aa4a0: a reach zone in the gripper view with no object in sight."""
    task = _fixture_task(tmp_path).model_copy(
        update={"answer_type": "set", "answer": [], "scene_objects": [], "tolerance": None})
    assert score_task(task, _reply("none")).correct
    assert not score_task(task, _reply("")).correct


# --- programs ---------------------------------------------------------------------------------


def _floating_scene() -> SceneSpec:
    eye, target = (0.0, 0.0, TOP + 1.0), (0.0, 0.0, TOP)
    cam = CameraSpec(id="overhead", rig="overhead", focal_mm=28.0, resolution=(480, 360),
                     pose=Pose(position=eye, rotation=look_at_camera_quat(eye, target,
                                                                          (0.0, 1.0, 0.0))))
    box = SceneObject(id="obj_00", shape="box", category="box", color_name="red",
                      rgb=(0.5, 0.2, 0.2), dimensions=(0.06, 0.06, 0.06),
                      pose=Pose(position=(0.1, 0.0, TOP + 0.03 + 0.05)), pass_index=1)
    return SceneSpec(
        meta=SceneMeta(scene_id="scene_9000", generator_version="test", seed=0,
                       recipe_hash="0" * 64, settled=True),
        table=Table(size_xy=(1.0, 0.7), height=TOP), objects=[box],
        gripper=build_gripper(Pose(position=(0.3, 0.25, TOP + 0.35))), cameras=[cam],
        lighting=Lighting(hdri_id="studio_small_09"),
    )  # fmt: skip


@pytest.mark.xfail(strict=True, raises=TypeError, reason="program finding: support's refusal "
                   "passes reason= twice and raises TypeError instead of ProgramReject "
                   "(mutation.md)")
def test_support_refuses_an_object_resting_on_nothing() -> None:
    from vtf.programs import run_program

    assert math.isclose(TOP, 0.75)
    with pytest.raises(ProgramReject) as rej:
        run_program("support", {"a": "obj_00"}, _floating_scene(), "overhead")
    assert rej.value.reason == "unclear_support"
