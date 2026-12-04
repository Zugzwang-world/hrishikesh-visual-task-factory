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


def scene(objects, cameras=(OVERHEAD,), grid: float | None = None) -> SceneSpec:
    return SceneSpec(
        meta=SceneMeta(scene_id="scene_9001", generator_version="test", seed=0,
                       recipe_hash="0" * 64, settled=True),
        table=Table(size_xy=(1.0, 0.7), height=TOP, grid_cell_m=grid), objects=list(objects),
        gripper=build_gripper(Pose(position=(0.3, 0.25, TOP + 0.35))), cameras=list(cameras),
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


def test_count_color_in_leaves_out_the_container(monkeypatch: pytest.MonkeyPatch) -> None:
    """'How many red objects are in the red tray?' counts what is in it, not the tray.
    Kills count_attribute.container_counted."""
    from vtf.core.assets import ContainerInfo

    _container(monkeypatch, ContainerInfo(shape="rect", inner_size_xy=(0.2, 0.2),
                                          floor_z_m=0.01, rim_z_m=0.05))  # fmt: skip
    tray = obj(0, "tray", (0.24, 0.24, 0.05), 0.0, 0.0, "red")
    apple = obj(1, "apple", 0.04, 0.0, 0.0, "red", z=TOP + 0.01 + 0.02)
    params = {"color": "red", "container": "obj_00"}
    assert run_program("count_color_in", params, scene([tray, apple]), "overhead").answer == 1


def test_support_never_says_table_for_an_object_in_the_air() -> None:
    """An object 4 cm above the table does not rest on it (the resting tolerance is 1 cm).
    The program must refuse: today the refusal itself raises TypeError (the support finding in
    test_proof_findings.py), so any refusal is accepted here. Kills support.tolerance_10cm."""
    floating = obj(0, "box", 0.06, 0.1, 0.0, "red", z=TOP + 0.04 + 0.03)
    try:
        answer = run_program("support", {"a": "obj_00"}, scene([floating]), "overhead").answer
    except (ProgramReject, TypeError):
        answer = None
    assert answer != "table"


def test_free_space_yes_needs_room_for_the_items_largest_width() -> None:
    """A 12 cm long, 3 cm wide item and a 10 cm gap: no clear yes (the rule asks for the item's
    largest width plus 2 cm), so a near tie. Kills free_space.min_width."""
    a = obj(0, "box", 0.06, -0.08, 0.0, "red")
    b = obj(1, "box", 0.06, 0.08, 0.0, "blue")
    item = obj(2, "stick", (0.12, 0.03, 0.03), 0.0, 0.25, "green")
    params = {"item": "obj_02", "a": "obj_00", "b": "obj_01"}
    with pytest.raises(ProgramReject):
        run_program("room_between", params, scene([a, b, item], grid=0.01), "overhead")


EYE_G = (0.0, 0.0, TOP + 0.25)
GRIPPER = CameraSpec(id="gripper", rig="gripper", focal_mm=28.0, resolution=(480, 360),
                     pose=Pose(position=EYE_G, rotation=look_at_camera_quat(
                         EYE_G, (0.0, 0.0, TOP), (0.0, 1.0, 0.0))))  # fmt: skip


def test_gripper_view_refuses_when_two_objects_share_the_centre() -> None:
    """The 15 px disc at the gripper camera's centre must show one object only.
    Kills gripper_view.disc_rule_ignored."""
    left = obj(0, "box", (0.06, 0.08, 0.04), -0.0295, 0.0, "red")  # its edge 0.5 mm past centre
    right = obj(1, "box", (0.06, 0.08, 0.04), 0.0335, 0.0, "blue")  # 3.5 mm away from it
    with pytest.raises(ProgramReject) as rej:
        run_program("gripper_center", {}, scene([left, right], cameras=[GRIPPER]), "gripper")
    assert rej.value.reason == "disc_not_uniform"


def test_gripper_view_looks_at_the_image_centre() -> None:
    """A small box right under the gripper camera, alone: it is what the centre shows (a centre
    taken with x and y swapped lands on the table). Kills gripper_view.axes_swapped."""
    box = obj(0, "box", 0.04, 0.0, 0.0, "red")
    result = run_program("gripper_center", {}, scene([box], cameras=[GRIPPER]), "gripper")
    assert result.answer == "box"


def test_distance_is_measured_along_the_table() -> None:
    """Centres 30 cm apart on the table, one object 16 cm taller: the answer is 30.0 cm, not the
    straight-line 31 cm. Kills distance.three_d."""
    short = obj(0, "box", 0.04, -0.15, 0.0, "red")
    tall = obj(1, "box", (0.04, 0.04, 0.20), 0.15, 0.0, "blue")
    result = run_program("distance_cm", {"a": "obj_00", "b": "obj_01"},
                         scene([short, tall], grid=0.01), "overhead")  # fmt: skip
    assert result.answer == pytest.approx(30.0)


def _look(cid: str, rig: str, eye, target, up) -> CameraSpec:
    return CameraSpec(id=cid, rig=rig, focal_mm=28.0, resolution=(480, 360),
                      pose=Pose(position=eye, rotation=look_at_camera_quat(eye, target, up)))


def test_relation_right_is_the_cameras_right() -> None:
    """'Right of the anchor' is the camera's right, not the world's x axis: with the camera
    turned a quarter turn, the object to the image's right is the answer, and the one along
    world x (straight up the image) is not even a candidate. Kills relation.world_frame."""
    from vtf.programs.view import camera_right_xy

    cam = _look("overhead", "overhead", (0.0, 0.0, TOP + 1.0), (0.0, 0.0, TOP), (1.0, 0.0, 0.0))
    right = camera_right_xy(cam)
    assert abs(right[0]) < 1e-6  # image right runs along world y in this camera
    anchor = obj(0, "plate", 0.05, 0.0, 0.0, "blue")
    on_right = obj(1, "cup", 0.05, 0.15 * right[0], 0.15 * right[1], "red")
    along_x = obj(2, "can", 0.05, 0.15, 0.0, "green")
    result = run_program("relation", {"anchor": "obj_00", "direction": "right"},
                         scene([anchor, on_right, along_x], cameras=[cam]), "overhead")  # fmt: skip
    assert result.answer == "cup"


def test_occlusion_counts_only_what_the_occluder_visibly_covers() -> None:
    """Seen from above, a board lies over a book and a tile, and a lid above the board hides the
    tile and the board's end over it. Only the board's visible pixels hide anything: the answer
    is the book. The board's full silhouette would also 'cover' the tile under the lid.
    Kills occlusion.occluder_amodal."""
    book = obj(0, "book", (0.10, 0.10, 0.02), -0.12, 0.0, "red")
    tile = obj(1, "tile", (0.10, 0.10, 0.02), 0.10, 0.0, "blue")
    board = obj(2, "board", (0.24, 0.06, 0.01), 0.02, 0.0, "green", z=TOP + 0.05)
    lid = obj(3, "lid", (0.12, 0.12, 0.02), 0.10, 0.0, "yellow", z=TOP + 0.10)
    result = run_program("occluded_by", {"occluder": "obj_02"},
                         scene([book, tile, board, lid]), "overhead")  # fmt: skip
    assert result.answer == "book"


def test_reachability_is_decided_on_the_table_not_in_the_picture() -> None:
    """A 20 cm pole stands 6 cm outside the reach zone, between the zone and a front camera: its
    centre, 10 cm up, appears inside the zone's outline in the picture (17 px from the edge), but
    on the table it is outside. The answer is no object. Kills reachability.image_inside."""
    from vtf.core.scene import Zone

    front = _look("front", "front", (0.0, -0.9 * math.cos(0.7), TOP + 0.9 * math.sin(0.7)),
                  (0.0, 0.0, TOP), (0.0, 0.0, 1.0))  # fmt: skip
    zone = Zone(id="zone_0", shape="circle", center_xy=(0.0, 0.12), radius=0.08,
                color_name="green")  # fmt: skip
    pole = obj(0, "pole", (0.04, 0.04, 0.20), 0.0, -0.02, "red")
    s = scene([pole], cameras=[front]).model_copy(update={"zones": [zone]})
    result = run_program("in_zone", {"zone": "zone_0"}, s, "front")
    shortcut = next(t for t in result.trace if t.get("step") == "shortcut")
    assert shortcut["object_ids"] == ["obj_00"]  # the picture puts it inside
    assert result.answer == []


def test_distance_refuses_objects_closer_than_8_cm() -> None:
    """Below 8 cm a distance question is refused (G4's floor too). The property test samples
    points that rarely fall that close, so a fault there could pass it.
    Kills distance.min_ignored."""
    a = obj(0, "box", 0.03, 0.0, 0.0, "red")
    b = obj(1, "box", 0.03, 0.05, 0.0, "blue")
    with pytest.raises(ProgramReject) as rej:
        run_program("distance_cm", {"a": "obj_00", "b": "obj_01"}, scene([a, b], grid=0.01),
                    "overhead")  # fmt: skip
    assert rej.value.reason == "too_close"
