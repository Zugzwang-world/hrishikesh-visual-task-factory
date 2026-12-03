"""The as-placed twin (vtf.twin.asplaced): the circle fit and the scene it builds."""

import math
from pathlib import Path

import numpy as np

from vtf.core.io import read_scene
from vtf.twin.asplaced import DROP_M, Measured, as_placed_scene, fit_circle

EXAMPLE = Path(__file__).resolve().parents[1] / "spec/examples/run_example/scenes"


def test_fit_circle_on_a_visible_arc_with_outliers():
    # the front half of a 5.7 cm base circle (what a camera sees of a tape roll), plus clutter
    th = np.linspace(math.pi, 2 * math.pi, 120)
    arc = np.column_stack([0.12 + 0.0285 * np.cos(th), -0.04 + 0.0285 * np.sin(th)])
    noise = np.random.default_rng(1).normal(0, 0.0002, arc.shape)
    junk = np.array([[0.2, 0.2], [0.0, 0.0], [0.15, -0.09]])
    cx, cy, r, rms, inliers = fit_circle(np.vstack([arc + noise, junk]))
    assert abs(cx - 0.12) < 0.001 and abs(cy + 0.04) < 0.001 and abs(2 * r - 0.057) < 0.001
    assert inliers == len(arc) and rms < 0.0005


def test_as_placed_scene_moves_scales_and_renames_only_what_was_measured():
    scene = read_scene(next(EXAMPLE.glob("*/scene.json")))
    a, b = scene.objects[0], scene.objects[1]
    out = as_placed_scene(scene, {a.id: Measured(a.id, 0.05, -0.02, 1.25)}, {b.id: "red"}, "x_1")
    oa, ob = out.object(a.id), out.object(b.id)
    assert out.meta.scene_id == "x_1"
    assert oa.pose.position[:2] == [0.05, -0.02] or tuple(oa.pose.position[:2]) == (0.05, -0.02)
    assert math.isclose(oa.dimensions[2], round(a.dimensions[2] * 1.25, 4))
    assert math.isclose(oa.pose.position[2], scene.table.height + oa.dimensions[2] / 2 + DROP_M,
                        abs_tol=1e-6)
    assert ob.color_name == "red" and ob.pose == b.pose and ob.dimensions == b.dimensions
