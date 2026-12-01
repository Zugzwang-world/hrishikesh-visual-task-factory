"""The hard-case Explorer pack (sprint VTF-10, lane B5): 3D for the hard-case scenes, then a second
data pack beside the v1 pack.

  1. 3D. The hard split is rendered with --no-gltf, so its scenes have no scene.glb. For each
     hard-case scene (hunt.json "gallery"), one Blender process renders the scene file alone into
     a scratch folder (out/hunt_glb_scratch/<run>/<scene_id>), under scripts/blender_lock.sh, one
     hold per scene. The scratch settled scene must be byte-identical to the run's; only then is
     scene.glb copied into the run's render folder (where the exporter finds it). Nothing else in
     the run is written: render_manifest.json, the passes and the tasks stay as they are, and the
     sha256 of manifest.jsonl is checked before and after. A scene whose 3D does not come out
     clean ships with images only (the Explorer draws it from the scene file) and the status
     says so. Rendering alone, in a fresh process, keeps the glTF clear of OPEN 16 (a batch
     process simplifying materials it keeps for later scenes).
  2. Pack. `export_explorer` (the `vtf export --format explorer` code) with the hard cases as the
     gallery, no coverage scenes, and the three settings' answers, into web/public/data_hard: a
     sibling of web/public/data, which the v1 export clears and rewrites, so neither export wipes
     the other. The web app reads it with ?pack=hard.

Writes docs/reports/improvements/hunt_pack.json: per scene, the 3D status; the manifest hash
before and after; the pack's scenes, cases and size.

Usage (after scripts/hunt_report.py):
  uv run python scripts/hunt_pack.py --run out/v1_hard
  uv run python scripts/hunt_pack.py --run out/v1_hard --no-3d        # images only
  uv run python scripts/hunt_pack.py --run out/v1_hard --export-only  # pack again, no Blender
"""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from vtf.core.layout import GLTF, SETTLED_SCENE
from vtf.package.explorer import _scene_layout, export_explorer
from vtf.render.bridge import RENDER_SCRIPT, find_blender

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
SWEEP = "sweep"  # <run>/sweep/<model>/, as scripts/hunt_report.py reads it
NO_REPLY = "no reply"
LOCK = ROOT / "scripts" / "blender_lock.sh"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scene_glb(run: Path, scene_id: str, scratch: Path, device: str, blender: str) -> dict:
    """Render one scene alone into scratch; copy scene.glb into the run only if the settled scene
    is byte-identical to the run's."""
    lay = _scene_layout(run, scene_id)  # a G6 twin lives under <run>/twins/
    rdir = lay.render_dir(scene_id)
    run_settled = rdir / SETTLED_SCENE
    out = scratch / scene_id
    shutil.rmtree(out, ignore_errors=True)
    cmd = [str(LOCK), f"hunt-glb-{scene_id}", "--", blender, "-b", "--factory-startup",
           "--python-exit-code", "1", "-P", str(RENDER_SCRIPT), "--", "--scene",
           str(lay.scene_file(scene_id).resolve()), "--out", str(out.resolve()),
           "--device", device.upper()]  # fmt: skip
    log = scratch / f"{scene_id}.log"
    with log.open("w") as fh:
        proc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=ROOT)
    st: dict[str, Any] = {"scene_id": scene_id, "blender_exit": proc.returncode,
                          "log": str(log.relative_to(ROOT) if log.is_relative_to(ROOT) else log)}
    new_settled = out / SETTLED_SCENE
    if proc.returncode == 3:
        return {**st, "ok": False, "why": "the Blender lock refused: below the disk floor"}
    if proc.returncode != 0 or not new_settled.is_file():
        return {**st, "ok": False, "why": "render failed (see log)"}
    same = new_settled.read_bytes() == run_settled.read_bytes()
    st.update(settled_sha256_run=sha256(run_settled), settled_sha256_alone=sha256(new_settled),
              settled_identical=same)  # fmt: skip
    if not same:
        return {**st, "ok": False, "why": "settled scene differs from the run's"}
    if not (out / GLTF).is_file():
        return {**st, "ok": False, "why": "no scene.glb exported"}
    shutil.copyfile(out / GLTF, rdir / GLTF)
    st.update(ok=True, glb_bytes=(rdir / GLTF).stat().st_size, glb_sha256=sha256(rdir / GLTF))
    shutil.rmtree(out, ignore_errors=True)  # the passes are the run's already; keep disk free
    return st


def scored_results(run: Path, scratch: Path) -> list[Path]:
    """Copies of <run>/sweep/<model>/ holding only the tasks every setting with results answered
    by the cut-off (no "no reply" rows), so the Explorer's model chips count what hunt.md
    scores. The folder name stays the model key, which the Explorer uses as the label."""
    dirs = [run / SWEEP / k for k in SETTINGS if (run / SWEEP / k / "results.jsonl").is_file()]
    if not dirs:
        return []
    rows = {d.name: [json.loads(x) for x in (d / "results.jsonl").read_text().splitlines()
                     if x.strip()] for d in dirs}  # fmt: skip
    common = set.intersection(*({r["task_id"] for r in rs if r.get("error") != NO_REPLY}
                                for rs in rows.values()))  # fmt: skip
    out = []
    for d in dirs:
        dst = scratch / "results" / d.name
        dst.mkdir(parents=True, exist_ok=True)
        keep = [r for r in rows[d.name] if r["task_id"] in common]
        (dst / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in keep))
        if (d / "summary.json").is_file():
            shutil.copyfile(d / "summary.json", dst / "summary.json")
        out.append(dst)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="out/v1_hard")
    ap.add_argument("--cases", default=str(ROOT / "docs/reports/improvements/hunt.json"),
                    help='JSON with the "gallery" list (scripts/hunt_report.py)')  # fmt: skip
    ap.add_argument("--out", default=str(ROOT / "web/public/data_hard"))
    ap.add_argument("--status", default=str(ROOT / "docs/reports/improvements/hunt_pack.json"))
    ap.add_argument("--scratch", default=None, help="default: out/hunt_glb_scratch/<run name>")
    ap.add_argument("--device", default="gpu")
    ap.add_argument("--blender", default=None)
    ap.add_argument("--no-3d", dest="three_d", action="store_false")
    ap.add_argument("--export-only", action="store_true",
                    help="re-export only (no Blender), keeping the 3D status of an earlier "
                    "full run; its checked scene.glb files are in the run")  # fmt: skip
    args = ap.parse_args()
    prev = json.loads(Path(args.status).read_text()) if Path(args.status).is_file() else {}
    if args.export_only:
        args.three_d = False
    run = Path(args.run).resolve()
    out = Path(args.out).resolve()
    v1_pack = (ROOT / "web/public/data").resolve()
    if out == v1_pack or v1_pack in out.parents or out in v1_pack.parents:
        raise SystemExit(f"{out} overlaps the v1 pack {v1_pack}; pick a sibling folder")
    cases = json.loads(Path(args.cases).read_text()).get("gallery") or []
    if not cases:
        raise SystemExit(f"no hard cases in {args.cases}; run scripts/hunt_report.py first")
    scenes = list(dict.fromkeys(c["scene_id"] for c in cases))
    manifest = run / "manifest.jsonl"
    before = sha256(manifest)
    status: dict[str, Any] = {"run": f"out/{run.name}", "cases": len(cases), "scenes": scenes,
                              "manifest_sha256_before": before, "three_d": []}  # fmt: skip

    scratch = Path(args.scratch or ROOT / "out" / "hunt_glb_scratch" / run.name)
    scratch.mkdir(parents=True, exist_ok=True)
    if args.three_d:
        blender = find_blender(args.blender)
        for sid in scenes:
            st = scene_glb(run, sid, scratch, args.device, blender)
            status["three_d"].append(st)
            word = "scene.glb ok" if st["ok"] else f"images only ({st['why']})"
            print(f"hunt pack: {sid}: {word}", flush=True)
    after = sha256(manifest)
    status["manifest_sha256_after"] = after
    status["manifest_unchanged"] = after == before
    if after != before:
        raise SystemExit("manifest.jsonl changed during the 3D step; stopping before the export")
    if args.export_only:
        status["three_d"] = prev.get("three_d", [])
    ok = sum(s["ok"] for s in status["three_d"])
    status["three_d_summary"] = (
        prev.get("three_d_summary", "no earlier 3D step") if args.export_only
        else "3D step not run (--no-3d); a scene keeps a scene.glb only if an earlier run of this "
        "step checked and copied it" if not args.three_d
        else f"{ok} of {len(scenes)} scenes with a clean scene.glb"
        + ("" if ok == len(scenes) else "; the others ship with images only")
    )

    results = scored_results(run, scratch)
    node = shutil.which("node") is not None and (ROOT / "web/node_modules").is_dir()
    index = export_explorer(run, out, n_scenes=0, results_dirs=results or None,
                            gallery=Path(args.cases), compress_glbs=node)  # fmt: skip
    status["pack"] = {
        "folder": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
        "url": "?pack=hard",
        "scenes": len(index["scenes"]),
        "gallery": len(index["gallery"]),
        "gallery_skipped": index["gallery_skipped"],
        "with_glb": sum(1 for s in index["scenes"] if s["gltf"]),
        "glb_compressed": sum(1 for s in index["scenes"] if s["gltf_compressed"]),
        "bytes": index["bytes"],
    }
    Path(args.status).parent.mkdir(parents=True, exist_ok=True)
    Path(args.status).write_text(json.dumps(status, indent=2) + "\n")
    print(f"hunt pack: {status['three_d_summary']}; manifest.jsonl unchanged; "
          f"{status['pack']['gallery']} hard cases in {status['pack']['folder']} "
          f"({index['bytes'] / 1e6:.1f} MB) -> {args.status}")  # fmt: skip


if __name__ == "__main__":
    main()
