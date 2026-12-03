"""The as-placed twin of a photographed layout: the scene as the photo shows it.

For a real photo the scene counts as placed (founder, VTF-11): its truth is a twin rebuilt from
where the objects really are, not the planned layout. From the photo's pose (G8's markers):

- Coloured round objects (fruit, vegetables): G8's shift search on the table plane, scored on
  coloured pixels (the paper's chromaticity differs; grey shadows do not count), with every other
  object masked at its *measured* spot, not its planned one, so a neighbour that moved is never
  taken for this object; repeated until no shift changes. Objects in `scale_ids` also search
  their size (uniform scale about the base centre).
- White objects standing on the mat (a tape roll, a bottle): their base outline lies on the mat
  plane, so outline points map onto the mat exactly through the pose's homography, and a robust
  circle fit gives the footprint centre and diameter. Outline points are the lowest object pixel
  per image column: for a cream object (`cream`), the lowest pixel yellower than the paper
  (Lab b*); otherwise the lowest pixel of the shaded base band, darker than the paper.

`as_placed_scene` moves each object of the planned scene file to its measured centre, applies the
measured scales and the stand-ins' colour words, and gives the scene its own id.
"""

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from vtf.core.scene import CameraSpec, SceneSpec
from vtf.twin.register import (
    _hull_vertices,
    _silhouette,
    _texture,
    camera_matrices,
    map_points,
    mat_homography,
)

SEARCH_M = 0.06
COARSE_M = 0.005
FINE_M = 0.001
DROP_M = 0.005
CREAM_B = 5.0
DARK = 0.05  # sampler's drop above the table, so the settle starts as for any scene


@dataclass
class Measured:
    object_id: str
    x: float  # footprint centre on the table, metres (scene frame)
    y: float
    scale: float = 1.0
    method: str = ""
    detail: dict = field(default_factory=dict)


def _scaled_hull(obj, table_h: float, scale: float) -> np.ndarray:
    hull = _hull_vertices(obj)
    base = np.array([obj.pose.position[0], obj.pose.position[1], table_h])
    return base + scale * (hull - base)


def colour_mask(photo_bgr: np.ndarray, paper: np.ndarray, tol: float = 0.045) -> np.ndarray:
    """Pixels whose chromaticity differs from the paper's (median over `paper`) by more than
    `tol`, and that are not dark."""
    rgb = photo_bgr[..., ::-1].astype(np.float32) / 255.0
    chrom = rgb / np.maximum(rgb.sum(axis=2, keepdims=True), 1e-6)
    ref = np.median(chrom[paper], axis=0)
    dist = np.linalg.norm(chrom - ref, axis=2)
    mask = (dist > tol) & (rgb.mean(axis=2) > 0.08)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel).astype(bool)


def matrices(cam: CameraSpec, shape: tuple[int, ...]):
    """The camera's k, rotation, translation for an image of `shape` (the photo at any size)."""
    k, rot, t = camera_matrices(cam)
    k = k.copy()
    k[:2] *= shape[1] / cam.resolution[0]
    return k, rot, t


def paper_mask(photo_bgr: np.ndarray, cam: CameraSpec, settled: SceneSpec) -> np.ndarray:
    """Bare printed paper as the pose predicts it (white areas of the mat texture)."""
    from vtf.twin.digital import default_texture_path, texture_to_mat

    k, rot, t = matrices(cam, photo_bgr.shape)
    h, w = photo_bgr.shape[:2]
    albedo, inked = _texture(str(default_texture_path()))
    m2p = mat_homography(k, rot, t, settled.table.height) @ texture_to_mat()
    a = cv2.warpPerspective(albedo, m2p, (w, h), flags=cv2.INTER_AREA, borderValue=0)
    i = cv2.warpPerspective(inked, m2p, (w, h)) > 0.05
    return (a > 0.9) & ~i


def fit_round(
    work: np.ndarray,
    cam: CameraSpec,
    settled: SceneSpec,
    ids: list[str],
    fixed: dict[str, Measured],
    scale_ids: tuple[str, ...] = (),
    scales: tuple[float, float] = (0.7, 1.3),
    iterations: int = 4,
) -> dict[str, Measured]:
    """Shift (and for `scale_ids`, size) of each object in `ids`, the others masked where they
    were measured (`fixed`, then this search's own estimates)."""
    k, rot, t = camera_matrices(cam)
    size = cam.resolution
    th = settled.table.height
    objs = {o.id: o for o in settled.objects}
    paper = paper_mask(work, cam, settled)
    sils0 = np.zeros(work.shape[:2], bool)
    for o in settled.objects:
        sils0 |= _silhouette(k, rot, t, _hull_vertices(o), size)
    grow = cv2.dilate(sils0.astype(np.uint8), np.ones((61, 61), np.uint8)).astype(bool)
    coloured = colour_mask(work, paper & ~grow)

    def sil(oid: str, dx: float, dy: float, s: float) -> np.ndarray:
        return _silhouette(k, rot, t, _scaled_hull(objs[oid], th, s), size, (dx, dy))

    state = {oid: (m.x - objs[oid].pose.position[0], m.y - objs[oid].pose.position[1], m.scale)
             for oid, m in fixed.items()}  # fmt: skip
    for oid in ids:
        state.setdefault(oid, (0.0, 0.0, 1.0))
    covers: dict[str, float] = {}
    for _ in range(iterations):
        changed = False
        for oid in ids:
            exclude = np.zeros(work.shape[:2], bool)
            for other, (dx, dy, s) in state.items():
                if other != oid:
                    exclude |= sil(other, dx, dy, s)

            def score(dx, dy, s, oid=oid, exclude=exclude):
                m = sil(oid, dx, dy, s) & ~exclude
                n = int(m.sum())
                if n == 0:
                    return -1e9, 0.0
                hit = int(coloured[m].sum())
                return 2 * hit - n, hit / n

            s_coarse = np.arange(scales[0], scales[1] + 1e-9, 0.05) if oid in scale_ids else [1.0]
            best = (-1e18, 0.0, (0.0, 0.0, 1.0))
            steps = np.arange(-SEARCH_M, SEARCH_M + 1e-9, COARSE_M)
            for s in s_coarse:
                for dx in steps:
                    for dy in steps:
                        sc, cov = score(dx, dy, s)
                        if sc > best[0]:
                            best = (sc, cov, (float(dx), float(dy), float(s)))
            cx, cy, cs = best[2]
            fine = np.arange(-COARSE_M, COARSE_M + 1e-9, FINE_M)
            s_fine = np.arange(cs - 0.04, cs + 0.04 + 1e-9, 0.01) if oid in scale_ids else [1.0]
            for s in s_fine:
                for dx in fine:
                    for dy in fine:
                        sc, cov = score(cx + dx, cy + dy, s)
                        if sc > best[0]:
                            best = (sc, cov, (float(cx + dx), float(cy + dy), float(s)))
            new = tuple(round(v, 4) for v in best[2])
            if new != tuple(round(v, 4) for v in state[oid]):
                changed = True
            state[oid] = best[2]
            covers[oid] = best[1]
        if not changed:
            break
    out = {}
    for oid in ids:
        dx, dy, s = state[oid]
        o = objs[oid]
        out[oid] = Measured(
            oid, o.pose.position[0] + dx, o.pose.position[1] + dy, round(s, 3),
            "shift search on coloured pixels, others masked at their measured spots",
            {"shift_mm": [round(dx * 1000, 1), round(dy * 1000, 1)],
             "coverage": round(covers.get(oid, 0.0), 3)},
        )  # fmt: skip
    return out


def outline_points(
    photo_bgr: np.ndarray,
    window: tuple[int, int, int, int],
    paper: np.ndarray,
    cream: bool,
    min_run: int = 20,
) -> np.ndarray:
    """(u, v) photo pixels of an object's lower outline in `window` (x0, y0, x1, y1), one per
    column: the lowest pixel that ends a run of `min_run` object pixels. Object pixels: for a
    cream object, yellower than the paper (Lab b* above CREAM_B); otherwise darker than the paper
    by DARK, against the paper's brightness in the window's bottom rows, per column (the window
    must end on bare paper). A wide opening removes the thin printed grid lines."""
    x0, y0, x1, y1 = window
    crop = photo_bgr[y0:y1, x0:x1]
    if cream:  # cream on white paper: Lab b* 10 to 15 against about 1 for the paper
        b = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)[..., 2].astype(np.float32) - 128.0
        obj = cv2.GaussianBlur(b, (0, 0), 1.5) > CREAM_B
        size = 7
    else:  # a white object's shaded base band on white paper
        lum = cv2.GaussianBlur(crop[..., ::-1].astype(np.float32).mean(axis=2) / 255.0, (0, 0), 2)
        ref = np.median(lum[-40:], axis=0)
        obj = lum < (1.0 - DARK) * ref[None, :]
        size = 13
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    obj = cv2.morphologyEx(obj.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    obj = cv2.morphologyEx(obj, cv2.MORPH_CLOSE, kernel).astype(bool)
    pts = []
    for u in range(obj.shape[1]):
        col = obj[:, u]
        rows = np.nonzero(col)[0]
        if len(rows) < min_run:
            continue
        v = int(rows.max())
        if col[max(0, v - min_run + 1): v + 1].all():
            pts.append((x0 + u, y0 + v))
    return np.array(pts, dtype=np.float64)


def fit_circle(xy: np.ndarray, iterations: int = 200, tol_m: float = 0.0015, seed: int = 0):
    """Robust circle through 2D points (RANSAC on three, then least squares on the inliers):
    (cx, cy, r, rms, inliers)."""
    rng = np.random.default_rng(seed)

    def lsq(p):
        a = np.column_stack([2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))])
        b = (p**2).sum(axis=1)
        (cx, cy, c), *_ = np.linalg.lstsq(a, b, rcond=None)
        return cx, cy, math.sqrt(max(c + cx * cx + cy * cy, 0.0))

    best = None
    for _ in range(iterations):
        p = xy[rng.choice(len(xy), 3, replace=False)]
        try:
            cx, cy, r = lsq(p)
        except np.linalg.LinAlgError:
            continue
        res = np.abs(np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) - r)
        inl = res < tol_m
        if best is None or inl.sum() > best.sum():
            best = inl
    pts = xy[best]
    cx, cy, r = lsq(pts)
    rms = float(np.sqrt(np.mean((np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) ** 2)))
    return float(cx), float(cy), float(r), rms, int(best.sum())


def base_circle(
    photo_bgr: np.ndarray,
    cam: CameraSpec,
    settled: SceneSpec,
    object_id: str,
    window: tuple[int, int, int, int],
    cream: bool,
) -> Measured:
    """Footprint centre and diameter of an object standing on the mat, from its base outline
    (`photo_bgr` at full resolution for precision; `window` in its pixels)."""
    k, rot, t = matrices(cam, photo_bgr.shape)
    h = mat_homography(k, rot, t, settled.table.height)
    paper = paper_mask(photo_bgr, cam, settled)
    pts = outline_points(photo_bgr, window, paper, cream)
    xy = map_points(np.linalg.inv(h), pts)
    xy = xy[:, :2] if xy.ndim == 2 else xy
    cx, cy, r, rms, n = fit_circle(xy)
    obj = settled.object(object_id)
    return Measured(object_id, cx, cy, 1.0, "base outline on the mat plane, circle fit",
                    {"diameter_m": round(2 * r, 4), "rms_mm": round(rms * 1000, 2),
                     "points": int(len(pts)), "inliers": n,
                     "planned_m": [round(obj.pose.position[0], 4),
                                   round(obj.pose.position[1], 4)]})  # fmt: skip


def as_placed_scene(
    planned: SceneSpec,
    measured: dict[str, Measured],
    colours: dict[str, str],
    scene_id: str,
) -> SceneSpec:
    """The planned scene file with each measured object at its measured footprint centre, at
    its measured scale (dimensions scale with it; it rests DROP_M above the table as the sampler
    places objects), with the stand-ins' colour words; everything else unchanged."""
    data = planned.model_dump(mode="json")
    th = planned.table.height
    for o in data["objects"]:
        m = measured.get(o["id"])
        if m is not None:
            if m.scale != 1.0:
                o["scale"] = round(o["scale"] * m.scale, 4)
                o["dimensions"] = [round(v * m.scale, 4) for v in o["dimensions"]]
            o["pose"]["position"] = [round(m.x, 6), round(m.y, 6),
                                     round(th + o["dimensions"][2] / 2 + DROP_M, 6)]  # fmt: skip
        if o["id"] in colours:
            o["color_name"] = colours[o["id"]]
    data["meta"]["scene_id"] = scene_id
    return SceneSpec.model_validate(data)
