"""Lane B's media for the story's chapters 3 and 4 (VTF-12), built by scripts/site_data.py.

Writes under web/public/site/media/b/ (gitignored):
- <scene>_front_outline.jpg and <scene>_front_distance.jpg for chapter 3's three scenes: every
  object's outline from the frozen run's object index pass, and every point's distance from its
  depth pass (out/v1/scenes/<scene>/render/front/{index.png,depth.npz}). Colours avoid the site's
  meaning colours (blue for the truth, orange for the shortcut, ochre for the film's subtitles).
- twin_before.jpg and twin_after.jpg: chapter 4's twin pair, from out/v1/tasks/<task>/image.png.
Nothing is drawn by hand: every pixel comes from the run's own files.
"""

from __future__ import annotations

import colorsys
import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
RUN = ROOT / "out/v1"
GROUND = np.array([11, 13, 18], dtype=np.uint8)
TABLE = np.array([30, 35, 45], dtype=np.uint8)
EDGE = np.array([242, 239, 232], dtype=np.uint8)
HUES = [170, 140, 290, 330, 95]  # teal, green, violet, magenta, lime: never blue, orange or ochre


def _numbers_b():
    p = Path(__file__).with_name("numbers_b.py")
    spec = importlib.util.spec_from_file_location("numbers_b", p)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def palette(i: int) -> np.ndarray:
    h = HUES[i % len(HUES)] / 360
    lv = 0.42 if (i // len(HUES)) % 2 == 0 else 0.30
    r, g, b = colorsys.hls_to_rgb(h, lv, 0.42)
    return np.array([round(255 * r), round(255 * g), round(255 * b)], dtype=np.uint8)


def outline(index: np.ndarray) -> np.ndarray:
    out = np.empty(index.shape + (3,), dtype=np.uint8)
    out[:] = GROUND
    out[index >= 1000] = TABLE
    ids = [int(v) for v in np.unique(index) if 0 < v < 1000]
    for i, v in enumerate(ids):
        out[index == v] = palette(i)
    edge = np.zeros(index.shape, dtype=bool)
    edge[:, 1:] |= index[:, 1:] != index[:, :-1]
    edge[1:, :] |= index[1:, :] != index[:-1, :]
    obj = (index > 0) & (index < 1000)
    edge &= obj | np.roll(obj, 1, 0) | np.roll(obj, 1, 1)
    # thicken the edge by one pixel so it reads at page size
    thick = edge.copy()
    thick[1:, :] |= edge[:-1, :]
    thick[:, 1:] |= edge[:, :-1]
    out[thick] = EDGE
    return out


def distance(depth: np.ndarray, index: np.ndarray) -> np.ndarray:
    seen = (index > 0) & np.isfinite(depth)
    lo, hi = np.percentile(depth[seen], [1, 99])
    k = np.clip((depth - lo) / max(1e-6, hi - lo), 0, 1)
    v = (1 - k) ** 1.2  # near is bright
    out = np.empty(depth.shape + (3,), dtype=np.uint8)
    out[:] = GROUND
    tint = np.array([0.92, 0.95, 1.0])  # a cool grey, close to the page's ink
    shade = (24 + 220 * v)[..., None] * tint
    out[seen] = shade[seen].astype(np.uint8)
    return out


def build(out_dir: Path) -> None:
    nb = _numbers_b()
    dst = out_dir / "b"
    dst.mkdir(parents=True, exist_ok=True)
    for s in nb.ch3()["B_MAKE"]["value"]:
        sid = s["scene"]
        r = RUN / "scenes" / sid / "render" / "front"
        index = np.array(Image.open(r / "index.png")).astype(np.int32)
        depth = np.load(r / "depth.npz")["depth"]
        Image.fromarray(outline(index)).save(dst / f"{sid}_front_outline.jpg", quality=88)
        Image.fromarray(distance(depth, index)).save(dst / f"{sid}_front_distance.jpg", quality=88)
    tw = nb.ch4()["B_TWIN"]["value"]
    for side in ("before", "after"):
        tid = tw[side]["task_id"]
        img = Image.open(RUN / "tasks" / tid / "image.png").convert("RGB")
        img.save(dst / f"twin_{side}.jpg", quality=88)
