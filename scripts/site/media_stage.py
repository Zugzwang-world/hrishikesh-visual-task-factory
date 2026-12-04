"""The stage's pose files (VTF-12 lane A): what the browser replays, read from the runs' files.

    uv run python scripts/site/media_stage.py      # or through scripts/site_data.py

settle_<scene>.json  chapter 3: each object's sampled pose (the run's scene.json, before physics)
                     and its settled pose (render/scene.settled.json, after it), for the first
                     three scenes of the v1 pack's index that have a 3D file and are not gallery
                     scenes.
slide_<scene>.json   chapter 7: each object's planned and measured spot on the real table. The
                     measured pose is the as-placed twin's settled pose (the data_real pack's own
                     scene file); the planned spot is the planned twin's settled centre on the mat
                     (out/twins_hero_digital), kept at the measured height and turn, since the
                     as-placed objects carry their measured sizes.

Nothing is simulated or recomputed: poses are copied from the files. Poses are Blender's world
(metres, Z up), rotation as w, x, y, z.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT_RUNS = ROOT / "out"
PACK = ROOT / "web/public/data"
REAL_PACK = ROOT / "web/public/data_real"
PLANNED = OUT_RUNS / "twins_hero_digital/scenes"
N_SETTLE = 3


def _load(p: Path) -> Any:
    return json.loads(p.read_text())


def _pose(o: dict[str, Any]) -> dict[str, list[float]] | None:
    p = o.get("pose") or {}
    pos = p.get("position", o.get("position"))
    rot = p.get("rotation", o.get("rotation"))
    if pos is None or rot is None:
        return None
    return {
        "position": [round(float(v), 6) for v in pos],
        "rotation": [round(float(v), 6) for v in rot],
    }


def settle_scenes() -> list[str]:
    ix = _load(PACK / "index.json")
    picked = [s["scene_id"] for s in ix["scenes"] if s.get("gltf") and not s.get("gallery")]
    return picked[:N_SETTLE]


def settle(scene_id: str) -> dict[str, Any]:
    run = OUT_RUNS / "v1/scenes" / scene_id
    sampled = {o["id"]: _pose(o) for o in _load(run / "scene.json")["objects"]}
    settled = {o["id"]: _pose(o) for o in _load(run / "render/scene.settled.json")["objects"]}
    objects = {
        oid: {"sampled": sampled[oid], "settled": settled[oid]}
        for oid in sorted(settled)
        if sampled.get(oid) and settled.get(oid)
    }
    return {
        "scene_id": scene_id,
        "sources": {
            "sampled": f"out/v1/scenes/{scene_id}/scene.json",
            "settled": f"out/v1/scenes/{scene_id}/render/scene.settled.json",
        },
        "objects": objects,
    }


def slide(scene_id: str) -> dict[str, Any] | None:
    measured_file = REAL_PACK / scene_id / "scene.json"
    planned_id = scene_id.removesuffix("_asplaced")
    planned_file = PLANNED / planned_id / "render/scene.settled.json"
    if not measured_file.exists() or not planned_file.exists():
        return None
    measured = {o["id"]: o for o in _load(measured_file)["objects"]}
    planned = {o["id"]: _pose(o) for o in _load(planned_file)["objects"]}
    objects: dict[str, Any] = {}
    for oid, o in sorted(measured.items()):
        m = _pose(o)
        p = planned.get(oid)
        if not m or not p:
            continue
        objects[oid] = {
            "name": o.get("name"),
            "measured": m,
            "planned": {
                "position": [p["position"][0], p["position"][1], m["position"][2]],
                "rotation": m["rotation"],
            },
        }
    return {
        "scene_id": scene_id,
        "sources": {
            "measured": f"web/public/data_real/{scene_id}/scene.json",
            "planned": f"out/twins_hero_digital/scenes/{planned_id}/render/scene.settled.json",
        },
        "objects": objects,
    }


def build(out_dir: Path) -> None:
    dest = Path(out_dir) / "stage"
    dest.mkdir(parents=True, exist_ok=True)
    index: dict[str, list[str]] = {"settle": [], "slide": []}
    for sid in settle_scenes():
        (dest / f"settle_{sid}.json").write_text(json.dumps(settle(sid), indent=1) + "\n")
        index["settle"].append(sid)
    real_ix = _load(REAL_PACK / "index.json")
    for s in real_ix.get("scenes", []):
        doc = slide(s["scene_id"])
        if doc:
            (dest / f"slide_{s['scene_id']}.json").write_text(json.dumps(doc, indent=1) + "\n")
            index["slide"].append(s["scene_id"])
    # the stage reads this first, so it never asks for a file that isn't there
    (dest / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    build(ROOT / "web/public/site/media")
    print(sorted(p.name for p in (ROOT / "web/public/site/media/stage").iterdir()))
