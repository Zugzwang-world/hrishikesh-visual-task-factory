# ruff: noqa: E501 (the report's sentences read better unwrapped)
"""The real H1 photo (brief VTF-11): the as-placed twin, the question chosen by geometry, the table.

The photo is final and the scene counts as placed, so its truth is a twin rebuilt from where the
objects really are (vtf.twin.asplaced), not the planned H1 (hero_0297, which stays as it is).

  measure   pose from the mat's markers (focal length from EXIF, corrected for the crop), each
            object's footprint centre and the tape, lime and bottle sizes
            -> out/twins_real/asplaced/measured.json and overlay.jpg
  build     hero_0297_asplaced: the planned scene file with each object at its measured centre,
            the three measured sizes, the red onion; at the front spot like the hero twins
            -> out/twins_asplaced/scenes/hero_0297_asplaced/scene.json
            (then render it under scripts/blender_lock.sh, so it settles)
  screen    on the settled as-placed twin at the photo's camera: H1's tape question, and every
            clean conflict (trap_check.md's rules) with its margin -> out/twins_real/asplaced/
            screen.json; writes the selection the register step uses (H1 -> the as-placed twin,
            the tape question and the clean candidates pinned) -> out/twins_asplaced/selection.json
  nudge     the smallest move of the bottle and the lime that makes the tape question a clean yes
  pack      after `vtf twin register` and `vtf twin sim-to-real`: the Explorer's real-photo pack
            (?pack=real): the sibling scene with the photo as its front image, its 3D (scene.glb
            rendered alone in a scratch run under the Blender lock, used only if that settle is
            byte-identical), the real tasks and every setting's answers -> web/public/data_real
  report    every number of the real photo in one file, with findings.md's section (written
            through scripts/shortcut_findings.py) -> docs/reports/improvements/real_h1.json

  uv run python scripts/real_h1.py measure|build|screen|nudge [--photo ...] [--sizes tape=5.8 ...]

Founder's sizes (cm across), when given, replace the measured ones: --sizes tape=5.8 lime=4.3
bottle=7.0.
"""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np

from vtf.core.io import read_scene, write_model
from vtf.core.layout import RunLayout
from vtf.core.program import PROGRAM_FAMILY, ProgramReject
from vtf.core.rng import make_rng
from vtf.programs.compile import _Proposer
from vtf.programs.library import run_program
from vtf.programs.view import hidden_evidence
from vtf.twin.asplaced import Measured, _scaled_hull, as_placed_scene, base_circle, fit_round
from vtf.twin.digital import spot, spot_camera, twin_scene
from vtf.twin.register import (
    _silhouette,
    camera_matrices,
    photo_pose,
    working_photo,
)

PHOTO = Path("/Users/hrishikesh/code/hrishikesh-visual-task-factory/twins/inbox/H1_front_1.jpg")
PLANNED_RUN = Path("out/twins_hero_digital")
PLANNED = "hero_0297"
ASPLACED_RUN = Path("out/twins_asplaced")
ASPLACED = "hero_0297_asplaced"
OUT = Path("out/twins_real/asplaced")
SELECTION = Path("docs/twins/selection.json")
# EXIF: FocalLengthIn35mmFilm 24 for the full 8064 x 6048 frame; the file is a 6333 x 4752 crop
# of it, so the photo's 35 mm-equivalent focal length is 24 * 8064 / 6333 = 30.56 mm. The mat's
# markers agree: reprojection 0.86 px at this value (0.57 px at its best, 30.0 mm; 8.1 px at 24).
FOCAL_35MM = round(24 * 8064 / 6333, 2)
TAPE, BOTTLE, ONION, KIWI, LIME = "obj_00", "obj_01", "obj_02", "obj_03", "obj_04"
# full-resolution windows around the two white objects' base outlines (each ends on bare paper;
# the bottle's starts right of the onion, whose top would otherwise be taken for its base)
WINDOWS = {TAPE: (3820, 2850, 4460, 3420), BOTTLE: (2185, 2650, 2700, 2960)}
COLOURS = {ONION: "red"}  # stand-ins: a red onion, not brown
TAPE_Q = {"program": "room_between", "params": {"a": BOTTLE, "b": LIME, "item": TAPE}}
FAMILIES = ("free_space", "front_to_back", "relation")
TALL_M = 0.12


def planned() -> tuple:
    run = RunLayout(PLANNED_RUN)
    return read_scene(run.scene_file(PLANNED)), read_scene(run.settled_scene(PLANNED))


def across(obj) -> float:
    return float(np.mean(obj.dimensions[:2]))


def cmd_measure(args) -> None:
    scene, settled = planned()
    img, pose = photo_pose(args.photo, settled.table.height, FOCAL_35MM)
    if not pose.ok:
        raise SystemExit(f"pose: {pose.reason}")
    work, cam = working_photo(img, pose, "front", "front")
    fixed = {}
    for oid, cream in ((TAPE, True), (BOTTLE, False)):
        m = base_circle(img, cam, settled, oid, WINDOWS[oid], cream)
        m.scale = round(m.detail["diameter_m"] / across(settled.object(oid)), 3)
        fixed[oid] = m
    found = fit_round(work, cam, settled, [KIWI, ONION, LIME], fixed, scale_ids=(LIME,))
    measured = {**fixed, **found}
    sizes = dict(s.split("=") for s in args.sizes or [])
    for name, oid in (("tape", TAPE), ("lime", LIME), ("bottle", BOTTLE)):
        m = measured[oid]
        m.detail["across_measured_cm"] = round(across(settled.object(oid)) * m.scale * 100, 2)
        if name in sizes:  # the founder's own measurement wins
            m.scale = round(float(sizes[name]) / 100 / across(settled.object(oid)), 3)
            m.detail["across_founder_cm"] = float(sizes[name])
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    k, rot, t = camera_matrices(cam)
    vis = work.copy()
    for o in settled.objects:
        m = measured[o.id]
        dx, dy = m.x - o.pose.position[0], m.y - o.pose.position[1]
        rows[o.id] = {
            "name": o.name, "planned_cm": [round(o.pose.position[0] * 100, 2),
                                           round(o.pose.position[1] * 100, 2)],
            "measured_cm": [round(m.x * 100, 2), round(m.y * 100, 2)],
            "offset_cm": round(math.hypot(dx, dy) * 100, 2),
            "planned_across_cm": round(across(o) * 100, 2),
            "across_cm": round(across(o) * m.scale * 100, 2), "scale": m.scale,
            "method": m.method, "detail": m.detail,
        }  # fmt: skip
        for s, d, colour, w in ((1.0, (0, 0), (0, 0, 255), 1), (m.scale, (dx, dy), (0, 220, 0), 2)):
            hull = _scaled_hull(o, settled.table.height, s)
            sil = _silhouette(k, rot, t, hull, cam.resolution, d)
            cnts, _ = cv2.findContours(sil.astype(np.uint8), cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)  # fmt: skip
            cv2.drawContours(vis, cnts, -1, colour, w)
    cv2.putText(vis, "red: planned H1   green: as placed (measured)", (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2, cv2.LINE_AA)  # fmt: skip
    cv2.imwrite(str(OUT / "overlay.jpg"), vis, [cv2.IMWRITE_JPEG_QUALITY, 88])
    out = {"photo": args.photo.name, "focal_35mm": FOCAL_35MM,
           "pose": {"reprojection_rms_px": pose.reprojection_rms_px,
                    "markers": pose.marker_ids, "camera_position": pose.camera_position},
           "objects": rows}  # fmt: skip
    (OUT / "measured.json").write_text(json.dumps(out, indent=1) + "\n")
    for oid, r in rows.items():
        print(oid, r["name"], "planned", r["planned_cm"], "measured", r["measured_cm"],
              "offset", r["offset_cm"], "across", r["planned_across_cm"], "->", r["across_cm"])


def cmd_build(args) -> None:
    scene, settled = planned()
    data = json.loads((OUT / "measured.json").read_text())["objects"]
    measured = {oid: Measured(oid, r["measured_cm"][0] / 100, r["measured_cm"][1] / 100,
                              r["scale"]) for oid, r in data.items()}  # fmt: skip
    asp = as_placed_scene(scene, measured, COLOURS, ASPLACED)
    twin = twin_scene(asp, [spot_camera(spot("front"), asp)], scene_id=ASPLACED)
    write_model(RunLayout(ASPLACED_RUN).scene_file(ASPLACED), twin)
    print(f"wrote {RunLayout(ASPLACED_RUN).scene_file(ASPLACED)}; render it next")


def photo_camera(table_h: float):
    img, pose = photo_pose(PHOTO, table_h, FOCAL_35MM)
    return working_photo(img, pose, "front", "front")[1]


def clean(family: str, res, scene) -> bool:
    """trap_check.md's rules: free space decided by the gap with nothing in or beside the
    corridor; front to back between objects under 12 cm tall; never relation."""
    trace = {s.get("step"): s for s in res.trace}
    if family == "free_space":
        cor = trace.get("corridor", {})
        return (trace["decision"]["reason"] == "gap" and not cor.get("blockers")
                and not cor.get("borderline"))  # fmt: skip
    if family == "front_to_back":
        ids = [s["object_id"] for s in res.trace if "planar_depth_m" in s]
        return all(scene.object(i).dimensions[2] < TALL_M for i in ids)
    return False


def margin_m(family: str, res) -> float | None:
    trace = {s.get("step"): s for s in res.trace}
    if family == "free_space":
        f = trace["fit"]
        return (f["spot_gap_m"] - f["yes_if_spot_gap_at_least_m"] if res.answer
                else f["no_if_spot_gap_at_most_m"] - f["spot_gap_m"])  # fmt: skip
    return res.margin


def evaluate(scene, cam, program: str, params: dict, visibility: bool = True) -> dict:
    sc = scene.model_copy(update={"cameras": [cam]})
    fam = PROGRAM_FAMILY[program]
    try:
        res = run_program(program, params, sc, cam.id)
    except ProgramReject as rej:
        return {"program": program, "params": params, "family": fam, "rejected": rej.reason,
                "detail": rej.detail}  # fmt: skip
    hidden = []
    if visibility:  # G3's thresholds in this view (a ray cast: slow, so optional)
        prop = _Proposer(sc, cam.id, make_rng(0))
        hidden = hidden_evidence(prop.view, res.evidence_object_ids, fam, params)
    return {"program": program, "params": params, "family": fam, "answer": res.answer,
            "shortcut": res.shortcut_answer, "conflict": bool(res.shortcut_conflict),
            "clean": clean(fam, res, sc), "margin_m": margin_m(fam, res),
            "margin_px": res.margin_px, "hidden": hidden,
            "trace": [s for s in res.trace if s.get("step") in
                      ("footprints", "corridor", "fit", "decision", "shortcut")]}  # fmt: skip


def cmd_screen(args) -> None:
    settled = read_scene(RunLayout(ASPLACED_RUN).settled_scene(ASPLACED))
    cam = photo_camera(settled.table.height)
    sc = settled.model_copy(update={"cameras": [cam]})
    prop = _Proposer(sc, cam.id, make_rng(0))
    tape = evaluate(settled, cam, TAPE_Q["program"], TAPE_Q["params"])
    # every question the proposer offers on this camera, in one pass (its rng advances per call)
    every = [evaluate(settled, cam, prog, params)
             for fam in FAMILIES for prog, params, _slots in getattr(prop, fam)()]  # fmt: skip
    ok = [r for r in every if "rejected" not in r and r.get("clean") and not r.get("hidden")]
    cands = sorted((r for r in ok if r["conflict"]), key=lambda r: -(r["margin_m"] or 0.0))
    # no clean trap: the brief's fallback films the cleanest question (largest margin, clean by
    # the same rules, a conflict or not), with its true answer
    cleanest = sorted((r for r in ok if r["margin_m"] is not None), key=lambda r: -r["margin_m"])
    out = {"camera": cam.model_dump(mode="json"), "tape_question": tape, "clean_conflicts": cands,
           "cleanest": cleanest[:5], "every": every}  # fmt: skip
    (OUT / "screen.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print("tape question:", {k: v for k, v in tape.items() if k != "trace"})
    for r in cands:
        print("clean conflict:", r["program"], r["params"], "answer", r["answer"], "margin_cm",
              round((r["margin_m"] or 0) * 100, 2))
    # the register step's selection: H1 is the as-placed twin; the tape question and the clean
    # candidates are pinned (asked first on the photo, through every gate as usual)
    sel = json.loads(SELECTION.read_text())
    h1 = dict(sel["hero"]["layouts"][0])
    chosen = cands[:3] if cands else cleanest[:1]
    pins = [TAPE_Q] + [{"program": r["program"], "params": r["params"]} for r in chosen]
    h1.update(scene_id=ASPLACED, twins_run=str(ASPLACED_RUN), pinned=pins)
    sel["hero"] = {**sel["hero"], "layouts": [h1]}
    sel["scene_ids"], sel["skip"] = [], {}
    (ASPLACED_RUN / "selection.json").write_text(json.dumps(sel, indent=1) + "\n")
    print(f"wrote {ASPLACED_RUN / 'selection.json'} with {len(pins)} pinned questions")


def cmd_nudge(args) -> None:
    """Smallest move of the bottle (left or back) and the lime (right or forward), in 0.5 cm
    steps, that makes the tape question a clean yes with 0.5 cm to spare over the yes line."""
    settled = read_scene(RunLayout(ASPLACED_RUN).settled_scene(ASPLACED))
    cam = photo_camera(settled.table.height)
    dirs = {"bottle left": (BOTTLE, -1, 0), "bottle back": (BOTTLE, 0, 1),
            "lime right": (LIME, 1, 0), "lime forward": (LIME, 0, -1)}  # fmt: skip
    best = []
    steps = [i * 0.005 for i in range(0, 7)]
    for (na, (oa, ax, ay)) in dirs.items():
        for (nb, (ob, bx, by)) in dirs.items():
            if oa == ob:
                continue
            for da in steps:
                for db in steps:
                    data = settled.model_dump(mode="json")
                    for o in data["objects"]:
                        if o["id"] == oa:
                            o["pose"]["position"][0] += ax * da
                            o["pose"]["position"][1] += ay * da
                        if o["id"] == ob:
                            o["pose"]["position"][0] += bx * db
                            o["pose"]["position"][1] += by * db
                    sc = type(settled).model_validate(data)
                    r = evaluate(sc, cam, TAPE_Q["program"], TAPE_Q["params"], False)
                    if r.get("answer") is True and r.get("clean") and (r["margin_m"] or 0) >= 0.005:
                        best.append((da + db, na, round(da * 100, 1), nb, round(db * 100, 1),
                                     round(r["margin_m"] * 100, 2)))  # fmt: skip
                        break
    best.sort()
    (OUT / "nudge.json").write_text(json.dumps(best[:10], indent=1) + "\n")
    for b in best[:5]:
        print(b)


REAL = Path("out/twins_real")
PACK_RUN = REAL / "real_h1"  # a run folder for the exporter: the photo as the camera image
GLB_SCRATCH = REAL / "glb_scratch"
SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5-5-xhigh"]


def cmd_pack(args) -> None:
    import shutil
    import subprocess

    from vtf.core.io import link_or_copy
    from vtf.package.explorer import export_explorer

    root = Path(__file__).resolve().parents[1]
    sim = RunLayout(REAL / "sim")
    sid = ASPLACED
    # 1. scene.glb: the sibling scene rendered alone, kept only if its settle is the sibling's
    scratch = RunLayout(GLB_SCRATCH)
    scratch.scene_file(sid).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sim.scene_file(sid), scratch.scene_file(sid))
    glb = scratch.scene_file(sid).parent / "render" / "scene.glb"
    if not glb.exists():
        subprocess.run([str(root / "scripts/blender_lock.sh"), "real_h1_glb", "--", "uv", "run",
                        "vtf", "render", str(GLB_SCRATCH), "--gltf"], check=True)  # fmt: skip
    same = scratch.settled_scene(sid).read_bytes() == sim.settled_scene(sid).read_bytes()
    print(f"scene.glb: {'kept' if same else 'NOT kept (settle differs)'}")
    # 2. the pack run: the sibling's scene folder, its front image replaced by the photo
    if PACK_RUN.exists():
        shutil.rmtree(PACK_RUN)
    shutil.copytree(sim.scene_file(sid).parent, PACK_RUN / "scenes" / sid)
    shutil.copyfile(REAL / "images" / "H1_front.png", PACK_RUN / "scenes" / sid / "render" /
                    "front" / "beauty.png")  # fmt: skip
    if same:
        link_or_copy(glb, PACK_RUN / "scenes" / sid / "render" / "scene.glb")
        man_path = PACK_RUN / "scenes" / sid / "render" / "render_manifest.json"
        man = json.loads(man_path.read_text())
        man["gltf"] = "scene.glb"
        man_path.write_text(json.dumps(man, indent=2) + "\n")
    shutil.copytree(REAL / "real" / "tasks", PACK_RUN / "tasks")
    shutil.copyfile(REAL / "real" / "manifest.jsonl", PACK_RUN / "manifest.jsonl")
    # 3. the export
    node = shutil.which("node") is not None and (root / "web/node_modules").is_dir()
    evals = REAL / "real" / "eval"
    results = [evals / k for k in SETTINGS if (evals / k).is_dir()]
    index = export_explorer(PACK_RUN, root / "web/public/data_real", n_scenes=1,
                            results_dirs=results, compress_glbs=node)  # fmt: skip
    print(f"real pack: {len(index['scenes'])} scene, {sum(s['n_tasks'] for s in index['scenes'])} "
          f"tasks, {len(results)} settings, {index['bytes'] / 1e6:.1f} MB -> web/public/data_real")


LABELS = {"claude-haiku-5-5": "Haiku 5.5 (high)", "claude-sonnet-5-5": "Sonnet 5.5 (high)",
          "claude-opus-5-5": "Opus 5.5 (high)", "claude-opus-5-5-xhigh": "Opus 5.5 (xhigh)"}
REPORT = Path("docs/reports/improvements/real_h1.json")


def cmd_report(args) -> None:
    from vtf.core.io import read_jsonl

    measured = json.loads((OUT / "measured.json").read_text())
    screen = json.loads((OUT / "screen.json").read_text())
    s2r = json.loads((REAL / "sim_to_real" / "summary.json").read_text())["models"]
    live = json.loads(Path("out/video/live_call.json").read_text())
    reg = next(iter(read_jsonl(REAL / "registration.jsonl")))
    planned_reg = next(iter(read_jsonl(REAL / "planned" / "registration.jsonl")))
    tape = screen["tape_question"]
    chosen = screen["cleanest"][0]

    def res(side: str, key: str) -> dict:
        path = REAL / side / "eval" / key / "results.jsonl"
        return {r["task_id"]: r for r in read_jsonl(path)} if path.exists() else {}

    tasks = []
    for p in read_jsonl(REAL / "pairs.jsonl"):
        t = json.loads((REAL / "real" / "tasks" / p["real_task_id"] / "task.json").read_text())
        row = {"real_task_id": p["real_task_id"], "sim_task_id": p["sim_task_id"],
               "family": p["family"], "question": t["question"], "truth": t["answer"],
               "shortcut": t.get("shortcut_answer"), "conflict": t.get("shortcut_conflict"),
               "photo": {}, "render": {}}  # fmt: skip
        for k in SETTINGS:
            for side, tid in (("photo", p["real_task_id"]), ("render", p["sim_task_id"])):
                r = res("real" if side == "photo" else "sim", k).get(tid)
                if r:
                    said = r["parsed"]
                    if said is None:  # unparsed: what the reply said (e.g. a word not in the vocabulary)
                        try:
                            said = json.loads(r["raw_response"]).get("answer")
                        except (ValueError, AttributeError):
                            said = r["raw_response"][:40]
                    row[side][k] = {"answer": said, "correct": r["correct"]}
        tasks.append(row)
    right = {k: [sum(t[s].get(k, {}).get("correct", False) for t in tasks) for s in ("photo",
             "render")] for k in SETTINGS}  # fmt: skip
    n = len(tasks)
    photo_right, render_right = sum(v[0] for v in right.values()), sum(v[1] for v in right.values())
    obj = measured["objects"]
    spot, width = tape["detail"]["spot_gap_m"], tape["detail"]["width_max_m"]
    out = {
        "photo": measured["photo"], "focal_35mm": measured["focal_35mm"], "pose": measured["pose"],
        "g8_planned": {"passed": planned_reg["passed"], "reason": planned_reg["reason"]},
        "g8_as_placed": {"passed": reg["passed"], "objects": [
            {k: o[k] for k in ("name", "measured", "error_mm")} for o in reg["g8"]["objects"]]},
        "objects": obj,
        "tape_question": {"verdict": tape.get("rejected", "accepted"), "spot_gap_cm":
                          round(spot * 100, 1), "tape_cm": round(width * 100, 1),
                          "spare_cm": round((spot - width) * 100, 1), "yes_needs_spare_cm": 2.0},
        "clean_conflicts": len(screen["clean_conflicts"]), "questions_screened": len(screen["every"]),
        "chosen": {"params": chosen["params"], "answer": chosen["answer"],
                   "margin_cm": round(chosen["margin_m"] * 100, 2), "conflict": chosen["conflict"]},
        "preregistered": {"commit": "3eb3737", "time": "2026-12-03 21:44:39 +0530"},
        "ending": "the factory measures the sim-to-real gap" if not screen["clean_conflicts"]
                  else "pending",
        "tasks": tasks, "right_of": {k: {"photo": v[0], "render": v[1], "of": n}
                                     for k, v in right.items()},
        "live_call": live,
        "sim_to_real_summary": {k: {"accuracy_real": v.get("accuracy_real"),
                                    "accuracy_sim": v.get("accuracy_sim")} for k, v in s2r.items()},
    }  # fmt: skip
    misses = [(LABELS[k].split(" (")[0], t[side][k]["answer"], t["truth"]) for t in tasks
              for k in SETTINGS for side in ("render",) if t[side].get(k) and not t[side][k]["correct"]]  # fmt: skip
    miss = "; ".join(f"{who} called the rendered {truth} “{a}”" for who, a, truth in misses)
    out["findings_section"] = {
        "order": 3,
        "title": "A real photo, rebuilt as placed",
        "text": (
            f"One phone photo of hero layout H1 on the printed mat passed gate G8 (four markers, "
            f"pose {measured['pose']['reprojection_rms_px']:.2f} px), and the scene was rebuilt as "
            f"placed: each object at the centre measured on the photo, the tape, lime and bottle at "
            f"their measured sizes. The stand-ins were a red onion, a white bleach bottle, a tape "
            f"roll {obj[TAPE]['across_cm']:.1f} cm across (the asset is {obj[TAPE]['planned_across_cm']:.1f}) "
            f"and a lime {obj[LIME]['across_cm']:.1f} cm across ({obj[LIME]['planned_across_cm']:.1f}). "
            f"On the real table H1's trap question is a near tie: the tape fits a "
            f"{spot * 100:.1f} cm spot with {(spot - width) * 100:.1f} cm to spare, inside the 2 cm the "
            f"program asks for a yes, so it is not asked; no clean 2D-shortcut trap remains among "
            f"the {len(screen['every'])} questions screened, and the factory shows none. On the "
            f"photo's {n} tasks, chosen and checked before any model call, the four Claude settings "
            f"we tested answer {photo_right} of {n * len(SETTINGS)} right on the photo and "
            f"{render_right} of {n * len(SETTINGS)} on its renders" + (f" ({miss})" if miss else "")
            + f". Opus 5.5, asked once live on the cleanest question, answered "
            f"{ {True: 'yes', False: 'no'}.get(live['answer'], live['answer'])}, as the scene file "
            f"says. Details: [real_h1.md](../../twins/real_h1.md)."
        ),
    }  # fmt: skip
    REPORT.write_text(json.dumps(out, indent=1) + "\n")
    print(out["findings_section"]["text"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["measure", "build", "screen", "nudge", "pack", "report"])
    ap.add_argument("--photo", type=Path, default=PHOTO)
    ap.add_argument("--sizes", nargs="*", help="founder's sizes, cm across: tape=5.8 lime=4.3")
    args = ap.parse_args()
    {"measure": cmd_measure, "build": cmd_build, "screen": cmd_screen, "nudge": cmd_nudge,
     "pack": cmd_pack, "report": cmd_report}[args.command](args)  # fmt: skip


if __name__ == "__main__":
    main()
