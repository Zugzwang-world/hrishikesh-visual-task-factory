# ruff: noqa: E501  (source keys read better unwrapped)
"""Lane C's media for the site (VTF-12, chapters 5 to 7), written under web/public/site/media/c/.

Loaded by scripts/site_data.py, which calls `build(out_dir)` with web/public/site/media/.

  camera_<level>.jpg  scene_0103's front render through the four camera presets (vtf.camera,
                      seed 0), as scripts/make_media_pack.py makes its dial strip
  hunt.json           the hunt run's per-candidate records, compact: each candidate's screen score
                      and trap count, and which candidates were kept (out/v1_hard)
  real_twin.jpg       the as-placed twin rendered from the phone's estimated pose (out/twins_real)

Reads the frozen runs under out/ (the main checkout's). No Blender, no model calls.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_ROOT = ROOT / "out"
SCENE = "scene_0103"  # the trap scene, as make_media_pack.py's dial strip
WIDTH = 960


def _out_dir() -> Path:
    # a worktree has no out/; the frozen runs live in the main checkout's
    if (OUT_ROOT / "v1").is_dir():
        return OUT_ROOT
    for p in ROOT.parents:
        if (p / "out" / "v1").is_dir():
            return p / "out"
    raise SystemExit("media_c: no out/v1 found")


def save_jpg(rgb, path: Path) -> None:
    from PIL import Image

    im = Image.fromarray(rgb) if not hasattr(rgb, "save") else rgb
    im = im.convert("RGB")
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    im.save(path, quality=86, optimize=True)


def camera_levels(out: Path, runs: Path) -> None:
    import numpy as np

    from vtf.camera.dial import apply_to_beauty
    from vtf.camera.presets import PRESETS
    from vtf.core.io import read_manifest, read_rgb_png
    from vtf.core.layout import RENDER_MANIFEST

    rdir = runs / "v1" / "scenes" / SCENE / "render"
    cam = read_manifest(rdir / RENDER_MANIFEST).camera("front")
    rgb = read_rgb_png(rdir / (cam.beauty_raw or cam.beauty))
    k = np.asarray(cam.K)
    for level, make in PRESETS.items():
        save_jpg(apply_to_beauty(rgb, make(0), k), out / f"camera_{level}.jpg")


def hunt(out: Path, runs: Path) -> None:
    hd = runs / "v1_hard"
    rows = [
        json.loads(line)
        for line in (hd / "hunt_screen.jsonl").read_text().splitlines()
        if line.strip()
    ]
    rows.sort(key=lambda r: r["candidate"])
    summ = json.loads((hd / "hunt_summary.json").read_text())

    def traps(r: dict) -> int:
        return sum(
            f.get("traps", 0) for c in r["cameras"].values() for f in c.get("families", {}).values()
        )

    data = {
        "source": "out/v1_hard/hunt_screen.jsonl (score, cameras.*.families.*.traps); hunt_summary.json (scenes.*.candidate)",
        "rule": summ["rules"]["chosen_by"],
        "score_max": max(r["score"] for r in rows),
        "score": [r["score"] for r in rows],
        "traps": [traps(r) for r in rows],
        "kept": sorted(s["candidate"] for s in summ["scenes"]),
    }
    assert len(data["score"]) == summ["candidates"] and len(data["kept"]) == summ["kept"]
    (out / "hunt.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")


def real_twin(out: Path, runs: Path) -> None:
    from PIL import Image

    src = (
        runs
        / "twins_real"
        / "sim"
        / "scenes"
        / "hero_0297_asplaced"
        / "render"
        / "front"
        / "beauty.png"
    )
    save_jpg(Image.open(src), out / "real_twin.jpg")


def build(out_dir: Path) -> None:
    out = Path(out_dir) / "c"
    out.mkdir(parents=True, exist_ok=True)
    runs = _out_dir()
    camera_levels(out, runs)
    hunt(out, runs)
    real_twin(out, runs)


if __name__ == "__main__":
    build(ROOT / "web/public/site/media")
    print("media/c written")
