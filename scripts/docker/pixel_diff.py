"""How far a run's object-index, depth and amodal-mask pixels are from the Mac reference's.

    uv run python scripts/docker/pixel_diff.py LINUX_RUN [MAC_RUN] [--json PATH]

LINUX_RUN is a run folder with each scene's render/ (render_manifest.json, and per camera
index.png, depth.npz and amodal/; the docker workflow uploads these from its check and full
runs); MAC_RUN defaults to out/quick_ref, the Mac run behind
docs/reports/improvements/rerun_reference.json. Reads only. For every camera of the first run
that the second also has, per pass: how many pixels differ, and for depth by how much (metres).
No answer is computed from these pixels (answers come from the scene file); G2 and G3 read them.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from vtf.core import layout
from vtf.core.io import read_depth, read_index_png, read_manifest, read_mask_png

REPO_ROOT = Path(__file__).resolve().parents[2]


def camera_diff(a_dir: Path, a_cam, b_dir: Path, b_cam) -> dict[str, Any]:
    ia, ib = read_index_png(a_dir / a_cam.index), read_index_png(b_dir / b_cam.index)
    da, db = read_depth(a_dir / a_cam.depth), read_depth(b_dir / b_cam.depth)
    fa, fb = np.isfinite(da), np.isfinite(db)
    both = fa & fb
    dd = np.abs(da[both].astype(np.float64) - db[both].astype(np.float64))
    same_index = (ia == ib)[both]
    keys = sorted(set(a_cam.amodal) | set(b_cam.amodal), key=str)
    amodal_px, amodal_px_total = 0, 0
    for k in keys:
        if k not in a_cam.amodal or k not in b_cam.amodal:
            amodal_px += -1
            continue
        ma = read_mask_png(a_dir / a_cam.amodal[k])
        mb = read_mask_png(b_dir / b_cam.amodal[k])
        amodal_px += int(np.count_nonzero(ma != mb))
        amodal_px_total += int(np.count_nonzero(ma | mb))
    return {
        "pixels": int(ia.size),
        "index_px_differ": int(np.count_nonzero(ia != ib)),
        "depth_px_differ": int(np.count_nonzero(dd > 0) + np.count_nonzero(fa != fb)),
        "depth_finite_mismatch_px": int(np.count_nonzero(fa != fb)),
        "depth_max_abs_m": float(dd.max()) if dd.size else 0.0,
        "depth_p99_abs_m": float(np.percentile(dd, 99)) if dd.size else 0.0,
        "depth_mean_abs_m": float(dd.mean()) if dd.size else 0.0,
        "depth_px_over_1mm": int(np.count_nonzero(dd > 1e-3)),
        "depth_px_over_1mm_index_differs": int(np.count_nonzero((dd > 1e-3) & ~same_index)),
        "depth_max_abs_m_index_same": float(dd[same_index].max()) if same_index.any() else 0.0,
        "amodal_masks": len(keys),
        "amodal_px_differ": amodal_px,
        "amodal_px_covered": amodal_px_total,
    }


def run_diff(a: Path, b: Path) -> dict[str, Any]:
    la, lb = layout.RunLayout(a), layout.RunLayout(b)
    cams: dict[str, dict] = {}
    for sid in la.scene_ids():
        ra, rb = la.render_dir(sid), lb.render_dir(sid)
        if not (ra / layout.RENDER_MANIFEST).exists() or not (rb / layout.RENDER_MANIFEST).exists():
            continue
        ma, mb = (
            read_manifest(ra / layout.RENDER_MANIFEST),
            read_manifest(rb / layout.RENDER_MANIFEST),
        )
        for cam in ma.cameras:
            cams[f"{sid}/{cam.camera_id}"] = camera_diff(ra, cam, rb, mb.camera(cam.camera_id))
    if not cams:
        return {"cameras": 0}
    v = list(cams.values())
    px = sum(c["pixels"] for c in v)
    return {
        "cameras": len(v),
        "cameras_any_difference": sum(
            1 for c in v if c["index_px_differ"] or c["depth_px_differ"] or c["amodal_px_differ"]
        ),
        "index": {
            "cameras_differ": sum(1 for c in v if c["index_px_differ"]),
            "px_differ": sum(c["index_px_differ"] for c in v),
            "share_of_pixels": sum(c["index_px_differ"] for c in v) / px,
            "max_px_one_camera": max(c["index_px_differ"] for c in v),
        },
        "depth": {
            "cameras_differ": sum(1 for c in v if c["depth_px_differ"]),
            "px_differ": sum(c["depth_px_differ"] for c in v),
            "share_of_pixels": sum(c["depth_px_differ"] for c in v) / px,
            "finite_mismatch_px": sum(c["depth_finite_mismatch_px"] for c in v),
            "max_abs_m": max(c["depth_max_abs_m"] for c in v),
            "max_p99_abs_m": max(c["depth_p99_abs_m"] for c in v),
            "px_over_1mm": sum(c["depth_px_over_1mm"] for c in v),
            "px_over_1mm_index_differs": sum(c["depth_px_over_1mm_index_differs"] for c in v),
            "max_abs_m_index_same": max(c["depth_max_abs_m_index_same"] for c in v),
        },
        "amodal": {
            "masks": sum(c["amodal_masks"] for c in v),
            "cameras_differ": sum(1 for c in v if c["amodal_px_differ"]),
            "px_differ": sum(c["amodal_px_differ"] for c in v),
            "share_of_mask_pixels": sum(c["amodal_px_differ"] for c in v)
            / max(1, sum(c["amodal_px_covered"] for c in v)),
        },
        "pixels_per_pass": px,
        "per_camera": cams,
    }


def describe(d: dict[str, Any]) -> list[str]:
    if not d.get("cameras"):
        return ["no camera in common"]
    i, dp, am = d["index"], d["depth"], d["amodal"]
    return [
        f"{d['cameras_any_difference']} of {d['cameras']} cameras differ in at least one pass",
        f"object index: {i['px_differ']} of {d['pixels_per_pass']} pixels differ "
        f"({i['share_of_pixels']:.4%}; at most {i['max_px_one_camera']} in one camera), "
        f"on {i['cameras_differ']} cameras",
        f"depth: {dp['px_differ']} pixels differ ({dp['share_of_pixels']:.2%}) on "
        f"{dp['cameras_differ']} cameras, by at most {dp['max_p99_abs_m'] * 1000:.4f} mm at "
        f"each camera's 99th percentile; {dp['px_over_1mm']} pixels by more than 1 mm "
        f"({dp['px_over_1mm_index_differs']} where the object index differs too; elsewhere at "
        f"most {dp['max_abs_m_index_same'] * 1000:.1f} mm; largest {dp['max_abs_m'] * 1000:.1f} "
        f"mm); {dp['finite_mismatch_px']} pixels see the background on one machine only",
        f"amodal masks: {am['px_differ']} pixels differ over {am['masks']} masks "
        f"({am['share_of_mask_pixels']:.4%} of mask pixels) on {am['cameras_differ']} cameras",
    ]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path)
    p.add_argument("reference", type=Path, nargs="?", default=REPO_ROOT / "out" / "quick_ref")
    p.add_argument("--json", type=Path)
    args = p.parse_args(argv)
    d = run_diff(args.run, args.reference)
    if args.json:
        args.json.write_text(json.dumps(d, indent=1) + "\n")
    print("\n".join(describe(d)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
