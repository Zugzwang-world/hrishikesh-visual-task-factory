"""Program refusals that no test covered until the mutation suite (docs/reports/mutation.md,
layer 3) showed a fault in them would go unnoticed. Each test pins one documented rule on a
small hand-built scene; the fault it kills is named in its docstring (scripts/proof/faults.py).
"""

import math
from pathlib import Path

import pytest

from vtf.core.geometry import Pose, look_at_camera_quat, quat_from_axis_angle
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
from vtf.programs import run_program

REPO = Path(__file__).resolve().parents[1]
TOP = 0.75
EYE, TARGET = (0.0, 0.0, TOP + 1.0), (0.0, 0.0, TOP)
OVERHEAD = CameraSpec(id="overhead", rig="overhead", focal_mm=28.0, resolution=(480, 360),
                      pose=Pose(position=EYE, rotation=look_at_camera_quat(EYE, TARGET,
                                                                           (0.0, 1.0, 0.0))))


def obj(i: int, category: str, size, x: float, y: float, colour: str, z: float | None = None,
        yaw: float = 0.0):  # fmt: skip
    dims = size if isinstance(size, tuple) else (size, size, size)
    return SceneObject(
        id=f"obj_{i:02d}", shape="box", category=category, color_name=colour,
        rgb=(0.5, 0.2, 0.2), dimensions=dims,
        pose=Pose(position=(x, y, TOP + dims[2] / 2 if z is None else z),
                  rotation=quat_from_axis_angle((0, 0, 1), math.radians(yaw))),
        pass_index=i + 1,
    )  # fmt: skip


def scene(objects) -> SceneSpec:
    return SceneSpec(
        meta=SceneMeta(scene_id="scene_9001", generator_version="test", seed=0,
                       recipe_hash="0" * 64, settled=True),
        table=Table(size_xy=(1.0, 0.7), height=TOP), objects=list(objects),
        gripper=build_gripper(Pose(position=(0.3, 0.25, TOP + 0.35))), cameras=[OVERHEAD],
        lighting=Lighting(hdri_id="studio_small_09"),
    )  # fmt: skip


def test_count_category_refuses_when_a_synonym_is_present() -> None:
    """'How many cubes?' with a box in the scene too is ambiguous (a box is a cube to a reader).
    Kills count.synonym_rule_ignored."""
    s = scene([obj(0, "cube", 0.05, -0.2, 0.0, "red"), obj(1, "box", 0.08, 0.2, 0.0, "blue")])
    with pytest.raises(ProgramReject) as rej:
        run_program("count_category", {"category": "cube"}, s, "overhead")
    assert rej.value.reason == "ambiguous_category"
    one = scene([obj(0, "cube", 0.05, -0.2, 0.0, "red"), obj(1, "plate", 0.08, 0.2, 0.0, "blue")])
    assert run_program("count_category", {"category": "cube"}, one, "overhead").answer == 1


def test_occlusion_refuses_the_object_the_occluder_rests_on() -> None:
    """A block resting on a tray 'hides' part of the tray only in a degenerate sense: refused.
    Kills occlusion.holder_rule_ignored."""
    tray = obj(0, "tray", (0.2, 0.2, 0.04), 0.0, 0.0, "blue")
    block = obj(1, "block", 0.08, 0.0, 0.0, "red", z=TOP + 0.04 + 0.04)
    with pytest.raises(ProgramReject) as rej:
        run_program("occluded_by", {"occluder": "obj_01"}, scene([tray, block]), "overhead")
    assert rej.value.reason == "occluder_rests_on_answer"


def test_contents_needs_the_object_below_the_rim(monkeypatch: pytest.MonkeyPatch) -> None:
    """Over the interior is not enough: an object held high above a tray is not in it.
    Kills containment.height_ignored and containment.xy_only_members."""
    from vtf.core.assets import ContainerInfo
    from vtf.programs import geometry

    info = ContainerInfo(shape="rect", inner_size_xy=(0.2, 0.2), floor_z_m=0.01, rim_z_m=0.05)
    monkeypatch.setattr(geometry.ObjGeom, "container",
                        property(lambda g: info if g.obj.id == "obj_00" else None))  # fmt: skip
    tray = obj(0, "tray", (0.24, 0.24, 0.05), 0.0, 0.0, "blue")
    inside = obj(1, "lemon", 0.04, -0.04, -0.04, "yellow", z=TOP + 0.01 + 0.02)
    above = obj(2, "apple", 0.04, 0.05, 0.05, "red", z=TOP + 0.30 + 0.02)
    result = run_program("contents", {"container": "obj_00"}, scene([tray, inside, above]),
                         "overhead")  # fmt: skip
    assert result.answer == ["lemon"]


def _container(monkeypatch: pytest.MonkeyPatch, info) -> None:
    from vtf.programs import geometry

    monkeypatch.setattr(geometry.ObjGeom, "container",
                        property(lambda g: info if g.obj.id == "obj_00" else None))  # fmt: skip


def test_contents_is_judged_in_the_containers_own_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """A long tray turned 90 degrees: an object along its length is inside, though it would be
    outside the same tray unturned. Kills containment.world_frame."""
    from vtf.core.assets import ContainerInfo

    _container(monkeypatch, ContainerInfo(shape="rect", inner_size_xy=(0.2, 0.1),
                                          floor_z_m=0.01, rim_z_m=0.05))  # fmt: skip
    tray = obj(0, "tray", (0.24, 0.14, 0.05), 0.0, 0.0, "blue", yaw=90.0)
    lemon = obj(1, "lemon", 0.03, 0.0, 0.07, "yellow", z=TOP + 0.01 + 0.015)
    s = scene([tray, lemon])
    assert run_program("contents", {"container": "obj_00"}, s, "overhead").answer == ["lemon"]


def test_contents_allows_for_the_wall(monkeypatch: pytest.MonkeyPatch) -> None:
    """The interior is the inner radius less 5 mm of wall: an object centred 1.5 cm beyond that
    is plainly outside (not a near tie). Kills containment.shrink_sign."""
    from vtf.core.assets import ContainerInfo

    _container(monkeypatch, ContainerInfo(shape="circle", inner_radius_m=0.08, floor_z_m=0.01,
                                          rim_z_m=0.05))  # fmt: skip
    bowl = obj(0, "bowl", (0.18, 0.18, 0.05), 0.0, 0.0, "blue")
    apple = obj(1, "apple", 0.03, 0.09, 0.0, "red", z=TOP + 0.01 + 0.015)
    assert run_program("contents", {"container": "obj_00"}, scene([bowl, apple]),
                       "overhead").answer == []  # fmt: skip
