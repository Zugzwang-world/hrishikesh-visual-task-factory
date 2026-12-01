"""G3 Evidence visible (rule A): every object the answer depends on is visible enough.

Visible pixels come from the object-index pass; the visible fraction is visible pixels over the
object's amodal pixels (its full silhouette rendered alone). For count questions the evidence is
every matching object, so one hidden match rejects the question: nothing counted is hidden.
Counted objects in count families use the lower thresholds of spec/families.md (0.15 and 120 px);
every other evidence object (a container included) uses 0.4 and 300 px.

Scale in frame (rule A): distance and free_space need a visible scale, the table's printed grid
(table.grid_cell_m) or a procedural reference object (proc_* asset) passing the thresholds.

Cut by the frame (validate 0.3.0, founder audit 1 Dec): the amodal masks are rendered in the
camera's own frame, so the part of an object outside the picture never counted, and an object
95% out of frame scored a visible fraction of 1.0. Now, for every object whose amodal mask
touches the image border, an exact mesh ray cast of the settled scene on a frame FRAME_WIDE
times wider and taller (same focal length in pixels, same principal point) gives the share of
its full silhouette that lies inside the image, and the visible fraction is multiplied by it.
Lens distortion is ignored in that ray cast; the share is a ratio, so it changes little.
"""

from dataclasses import dataclass

import numpy as np

from vtf.core.scene import SceneSpec
from vtf.core.task import GateResult

MIN_VISIBLE_PIXELS = 300
MIN_VISIBLE_FRACTION = 0.4
COUNT_MIN_VISIBLE_PIXELS = 120
COUNT_MIN_VISIBLE_FRACTION = 0.15
COUNT_FAMILIES = ("count", "count_attribute")
FRAME_WIDE = 3
SCALE_FAMILIES = ("distance", "free_space")
REFERENCE_PREFIX = "proc_"


@dataclass
class Visibility:
    visible_pixels: int
    amodal_pixels: int
    in_frame: float = 1.0  # share of the full silhouette inside the image (1.0 when not cut)

    @property
    def fraction(self) -> float:
        if not self.amodal_pixels:
            return 0.0
        return self.visible_pixels / self.amodal_pixels * self.in_frame


def visibility_table(
    index: np.ndarray,
    amodal: dict[int, np.ndarray],
    pass_indices: list[int],
    in_frame: dict[int, float] | None = None,
) -> dict[int, Visibility]:
    """Visible and amodal pixel counts per pass index, and the in-frame share of objects cut by
    the image border (frame_shares)."""
    ids, counts = np.unique(index, return_counts=True)
    visible = dict(zip(ids.tolist(), counts.tolist(), strict=True))
    in_frame = in_frame or {}
    return {
        p: Visibility(
            visible_pixels=int(visible.get(p, 0)),
            amodal_pixels=int(amodal[p].sum()) if p in amodal else 0,
            in_frame=float(in_frame.get(p, 1.0)),
        )
        for p in pass_indices
    }


def touches_border(mask: np.ndarray) -> bool:
    return bool(mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any())


def frame_shares(
    scene: SceneSpec, camera_id: str, amodal: dict[int, np.ndarray], k: int = FRAME_WIDE
) -> tuple[dict[int, float], str]:
    """{pass index: share of the full silhouette inside the image} for every object whose amodal
    mask touches the image border, and a status ("none cut", "ok", or why it was skipped)."""
    cut = [p for p, m in amodal.items() if m.size and touches_border(m)]
    if not cut:
        return {}, "none cut"
    try:
        from vtf.core.raycast import raycast

        cams = []
        for c in scene.cameras:
            if c.id == camera_id:
                w, h = c.resolution
                c = c.model_copy(update={"resolution": (w * k, h * k),
                                         "sensor_width_mm": c.sensor_width_mm * k})  # fmt: skip
            cams.append(c)
        rc = raycast(scene.model_copy(update={"cameras": cams}), camera_id)
    except (FileNotFoundError, KeyError, TypeError, ValueError) as exc:  # a missing cached asset
        return {}, f"skipped:{type(exc).__name__}: {str(exc)[:120]}"
    x0, y0 = w * (k - 1) // 2, h * (k - 1) // 2
    shares = {}
    for p in cut:
        full = rc.amodal.get(p)
        total = int(full.sum()) if full is not None else 0
        if total:
            shares[p] = min(1.0, int(full[y0 : y0 + h, x0 : x0 + w].sum()) / total)
    return shares, "ok"


def thresholds(family: str | None, params: dict | None, object_id: str) -> tuple[int, float]:
    """(min pixels, min fraction) for one evidence object of a question."""
    params = params or {}
    if family in COUNT_FAMILIES and object_id != params.get("container"):
        return COUNT_MIN_VISIBLE_PIXELS, COUNT_MIN_VISIBLE_FRACTION
    return MIN_VISIBLE_PIXELS, MIN_VISIBLE_FRACTION


def scale_reference(scene: SceneSpec, table: dict[int, Visibility]) -> dict:
    """Is a metric scale visible in this camera? Grid on the table, or a visible proc_* object."""
    if scene.table.grid_cell_m:
        return {"ok": True, "kind": "grid", "grid_cell_m": scene.table.grid_cell_m}
    refs = []
    for o in scene.objects:
        if o.source == "asset" and o.shape.startswith(REFERENCE_PREFIX):
            vis = table.get(o.pass_index)
            if (
                vis
                and vis.visible_pixels >= MIN_VISIBLE_PIXELS
                and vis.fraction >= MIN_VISIBLE_FRACTION
            ):
                refs.append(o.id)
    return {"ok": bool(refs), "kind": "reference_object" if refs else None, "objects": refs}


def check_g3(
    evidence_object_ids: list[str],
    pass_index_of: dict[str, int],
    table: dict[int, Visibility],
    family: str | None = None,
    params: dict | None = None,
    scene: SceneSpec | None = None,
) -> GateResult:
    per_object = {}
    failing = []
    for oid in evidence_object_ids:
        px, frac = thresholds(family, params, oid)
        vis = table[pass_index_of[oid]]
        ok = vis.visible_pixels >= px and vis.fraction >= frac
        per_object[oid] = {
            "visible_pixels": vis.visible_pixels,
            "amodal_pixels": vis.amodal_pixels,
            **({"in_frame_share": round(vis.in_frame, 4)} if vis.in_frame < 1.0 else {}),
            "visible_fraction": round(vis.fraction, 4),
            "min_pixels": px,
            "min_fraction": frac,
            "pass": ok,
        }
        if not ok:
            failing.append(oid)
    evidence: dict = {"objects": per_object}
    if family in SCALE_FAMILIES and scene is not None:
        ref = scale_reference(scene, table)
        evidence["scale_reference"] = ref
        if not ref["ok"]:
            evidence["reason"] = "no_scale_in_frame"
            return GateResult(passed=False, evidence=evidence)
    if failing:
        evidence["reason"] = "evidence_not_visible"
        evidence["failing"] = failing
    return GateResult(passed=not failing, evidence=evidence)
