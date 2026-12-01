"""Hunt mode's report on the hard split (sprint VTF-10, lane B4).

Reads, and never writes, a hunt run (out/v1_hard: hunt_summary.json, pinned_questions.json,
validate_report.json, baselines/balance.json, manifest.jsonl, the task packages, the render
folders, sweep/<model>/results.jsonl and sweep/plan.json, logs/chain.log), frozen v1 (out/v1:
scene files, manifest.jsonl, validate_report.json, baselines/balance.json) and v1's published
numbers (docs/reports/v1/findings.json and FROZEN.json, never retyped), and writes:

  docs/reports/improvements/hunt.json   every number; the hard cases under "gallery" (the shape
                                        `vtf export --format explorer --gallery` reads); a
                                        findings_section that scripts/shortcut_findings.py prints
  docs/reports/improvements/hunt.md     the write-up
  docs/media/hunt_mode.png (+ .svg)     left: trap tasks per rendered scene, v1 and hunt; right:
                                        accuracy per setting, v1 and the hard split
  docs/media/hunt_hard_cases.jpg        the hard cases: truth outlined in blue, the 2D shortcut in
                                        orange (from the object masks), question, truth, answers

Hunt mode chooses scenes by geometry alone (the mesh ray cast of the scene file) and never reads a
model's answer; the answers below were asked once, after the split was fixed.

Intervals are 95%, from the same scene bootstrap as findings.json (2,000 resamples of whole
scenes; a G6 twin counts with the scene it was made from).

Usage: uv run python scripts/hunt_report.py --run out/v1_hard
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortcut_findings as sf  # noqa: E402

from vtf.core.io import read_index_png, read_jsonl  # noqa: E402
from vtf.core.layout import RunLayout  # noqa: E402
from vtf.eval.runner import manifest_rows  # noqa: E402
from vtf.package.explorer import _nameables, _scene_layout, highlight_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
LABELS = {k: (lab, eff) for k, lab, eff in sf.MODELS}
NEAREST = "nearest_to_gripper"
N_CASES = 12
NO_REPLY = "no reply"
SWEEP = "sweep"  # <run>/sweep/<model>/results.jsonl: the folder shortcut_findings.load_model reads
QUALITY_LEVELS = ("clean", "mild", "harsh", "cctv")
BLUE, ORANGE = "#2a78d6", "#eb6834"  # the headline chart's validated pair
INK, MUTED, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return f"out/{path.name}" if path.parent.name == "out" else str(path)


def read_json(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.is_file() else None


def sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


# --- scenes: rendered, objects, camera quality, traps per scene --------------------------------


def v1_scene_ids(v1: Path, frozen: dict) -> list[str]:
    """The scenes of frozen v1: the first sum(scene_status) scene ids (FROZEN.json)."""
    n = int(sum(frozen["scene_status"].values()))
    return RunLayout(v1).scene_ids()[:n]


def rendered_ids(run: Path) -> list[str]:
    lay = RunLayout(run)
    return [s for s in lay.scene_ids() if lay.render_manifest(s).is_file()]


def scene_mix(run: Path, ids: list[str]) -> dict[str, Any]:
    """Mean objects per scene and the camera-quality mix (share of cameras per level)."""
    lay = RunLayout(run)
    objects, levels = [], Counter()
    for sid in ids:
        spec = json.loads(lay.scene_file(sid).read_text())
        objects.append(len(spec["objects"]))
        for cam in spec["cameras"]:
            levels[(cam.get("quality") or {}).get("level", "clean")] += 1
    cams = sum(levels.values())
    return {
        "scenes": len(ids),
        "mean_objects": round(float(np.mean(objects)), 2) if objects else None,
        "cameras": cams,
        "camera_quality": {lv: round(levels[lv] / cams, 4) if cams else None
                           for lv in QUALITY_LEVELS},
    }  # fmt: skip


def traps_per_scene(run: Path, ids: list[str]) -> dict[str, Any]:
    """Shipped trap tasks (shortcut_conflict true, after balance) per rendered scene, with a 95%
    scene-bootstrap interval; G6 twin tasks count with their scene."""
    per = Counter()
    shipped = 0
    for row in manifest_rows(run):
        shipped += 1
        if row.shortcut_conflict is True:
            per[sf.base_scene(row.scene_id)] += 1
    boot = sf.SceneBoot(ids)
    rows = [{"cluster": s, "traps": per.get(s, 0)} for s in ids]
    num = boot.sums(rows, lambda r: r["traps"])
    den = boot.sums(rows, lambda r: 1)
    point, draws = boot.ratio(num, den)
    return {
        "rendered_scenes": len(ids),
        "shipped_tasks": shipped,
        "shipped_traps": int(num.sum()),
        "traps_per_rendered_scene": None if point is None else round(float(point), 3),
        "ci95": sf.ci(draws),
        "scenes_with_a_trap": sum(1 for s in ids if per.get(s)),
    }


# --- the screen and the funnel ----------------------------------------------------------------


def screen_block(run: Path) -> dict[str, Any]:
    s = read_json(run / "hunt_summary.json") or {}
    return {k: s.get(k) for k in (
        "hunt_version", "recipe", "run_seed", "candidates", "fitted", "with_trap",
        "with_pinnable_trap", "keep", "kept", "traps_pinned", "pinned_by_family",
        "pinned_by_camera", "largest_family_share", "rules")}  # fmt: skip


def pinned_shipped(run: Path) -> dict[str, Any]:
    """How many pinned traps reached the shipped manifest (same scene, camera, program, params;
    original scenes only)."""
    pins = read_json(run / "pinned_questions.json") or {}
    keys = {
        (sid, p.get("camera"), p["program"], json.dumps(p["params"], sort_keys=True))
        for sid, items in pins.items()
        for p in items
    }
    shipped, shipped_trap = 0, 0
    for row in manifest_rows(run):
        if "_twin_" in row.scene_id:
            continue
        task = json.loads((run / row.path).read_text())
        prog = task.get("program") or {}
        k = (row.scene_id, task.get("camera_id"), prog.get("name"),
             json.dumps(prog.get("params"), sort_keys=True))  # fmt: skip
        if k in keys:
            shipped += 1
            shipped_trap += task.get("shortcut_conflict") is True
    return {"pinned": len(keys), "shipped": shipped, "shipped_still_a_trap": shipped_trap}


def funnel(run: Path, rendered: int | None = None, generated: int | None = None) -> dict[str, Any]:
    """The same steps as VALIDATION.md's v1 funnel, from validate_report.json and balance.json."""
    rep = read_json(run / "validate_report.json")
    if rep is None:
        return {"available": False}
    bal = read_json(run / "baselines" / "balance.json") or {}
    status = rep.get("scene_status") or {}
    reasons = rep.get("rejection_reasons") or {}
    compile_ = {k.split(":", 1)[1]: v for k, v in reasons.items() if k.startswith("compile:")}
    gate_rej = Counter()
    for k, v in reasons.items():
        if re.match(r"G\d:", k):  # scene-level reasons (settle) are in scene_status
            gate_rej[k.split(":", 1)[0]] += v
    gates = rep.get("gates") or {}
    reached = (gates.get("G1") or {}).get("run")
    fam_drop = {f: d["dropped"] for f, d in (bal.get("families") or {}).items()
                if d.get("dropped")}  # fmt: skip
    return {
        "available": True,
        "validate_version": rep.get("validate_version"),
        "scenes_generated": generated if generated is not None else rep.get("scenes"),
        "scenes_rendered": rendered,
        "scene_status": status,
        "candidate_questions": rep.get("candidates"),
        "reached_gates": reached,
        "rejected_compiling": sum(compile_.values()),
        "compile_reasons": dict(sorted(compile_.items(), key=lambda kv: (-kv[1], kv[0]))),
        "passed_g1_g4_g7": rep.get("accepted"),
        "rejected_at_gates": dict(sorted(gate_rej.items())),
        "twin_tasks": rep.get("twin_tasks"),
        "with_twins": rep.get("tasks_in_manifest"),
        "balance": {"pool": bal.get("pool"), "kept": bal.get("kept"),
                    "dropped": bal.get("dropped"),
                    "dropped_by_family": dict(sorted(fam_drop.items(), key=lambda kv: -kv[1]))}
        if bal else None,
        "gates": {g: {k: v for k, v in d.items() if k in ("run", "pass", "pass_rate")}
                  for g, d in sorted(gates.items())},
        "rejected_rows": rep.get("rejected"),
        "shortcut_conflict_before_balance": rep.get("shortcut_conflict"),
    }  # fmt: skip


# --- answers ----------------------------------------------------------------------------------


def answer_rows(run: Path) -> tuple[dict[str, list[dict]], dict[str, Any], dict]:
    """Rows per setting on the tasks every setting with results answered by the cut-off, the
    counts, and the task infos (shortcut_findings' loaders). A setting with no results file is
    listed under missing_settings."""
    present = [k for k in SETTINGS if (run / SWEEP / k / "results.jsonl").is_file()]
    counts: dict[str, Any] = {"settings": present, "per_setting": {},
                              "missing_settings": [k for k in SETTINGS if k not in present]}
    if not present:
        return {}, counts, {}
    raw = {k: list(read_jsonl(run / SWEEP / k / "results.jsonl")) for k in present}
    asked = sorted({r["task_id"] for rs in raw.values() for r in rs})
    tasks = sf.load_tasks(run, asked)
    answered = {}
    for k, rs in raw.items():
        got = {r["task_id"] for r in rs if r.get("error") != NO_REPLY}
        answered[k] = got
        counts["per_setting"][k] = {"asked": len(rs), "answered": len(got),
                                    "no_reply": len(rs) - len(got)}  # fmt: skip
    common = set.intersection(*answered.values()) if answered else set()
    counts["asked"] = len(asked)
    counts["scored_ids"] = sorted(common)
    counts["answered_by_every_setting"] = len(common)
    rows_by = {}
    for k in present:
        rows_by[k] = [r for r in sf.load_model(run, k, tasks) if r["task_id"] in common]
    return rows_by, counts, tasks


def every_setting(ans: dict) -> str:
    """'every setting', or which settings when one has no results."""
    if not ans.get("missing_settings"):
        return "every setting"
    return "every setting with results (" + ", ".join(
        LABELS[k][0] for k in ans["settings"]) + ")"


def sampling_weights(run: Path, scored_ids: set[str]) -> dict[str, float]:
    """Weight per stratum (trap / not a trap) = shipped tasks / scored tasks (those every setting
    answered), so 'overall' stands for every shipped task when hunt_ask.py asked every trap but
    only a sample of the rest, or replies were missing at the cut-off; 1.0 when every shipped
    task was scored."""
    rows = manifest_rows(run)
    shipped = Counter(r.shortcut_conflict is True for r in rows)
    scored = Counter(r.shortcut_conflict is True for r in rows if r.task_id in scored_ids)
    return {str(s): (shipped[s] / scored[s] if scored[s] else 0.0) for s in (True, False)}


def weighted_overall(boot: sf.SceneBoot, rows: list[dict], w: dict[str, float]) -> dict:
    def wt(r: dict) -> float:
        return w[str(r["conflict"] is True)]

    num = boot.sums(rows, lambda r: wt(r) * r["correct"])
    den = boot.sums(rows, wt)
    point, draws = boot.ratio(num, den)
    return {"n": len(rows), "accuracy": None if point is None else round(float(point), 4),
            "ci95": sf.ci(draws), "_draws": draws}  # fmt: skip


def v1_side(findings: dict, key: str) -> dict[str, Any] | None:
    m = (findings.get("models") or {}).get(key)
    if not m:
        return None
    a = m["acc"]
    return {
        "overall": a["overall"],
        "shortcut_agrees": a["by_conflict"]["no_conflict"],
        "shortcut_conflicts": a["by_conflict"]["conflict"],
        "gap": a["gap"],
        "trap_by_family": {k.split("|")[0]: v for k, v in a["by_family_conflict"].items()
                           if k.endswith("|conflict")},
    }  # fmt: skip


def recombined(v1: Path, prediction: dict, rows_by: dict) -> dict[str, Any]:
    """The prediction's per-family v1 trap accuracies (its by_family, kept exactly), recombined
    with the family mix of the traps actually scored on the hard split, with a 95% interval from
    the same v1 scene bootstrap as scripts/hunt_prediction.py. A scored family the prediction has
    no v1 number for is listed, never filled in; the weights then cover the other families."""
    import hunt_prediction as hp

    first = next(iter(rows_by.values()))
    mix = Counter(r["family"] for r in first if r["conflict"] is True)
    total = sum(mix.values())
    ids = json.loads((v1 / "sweep" / "task_set.json").read_text())["task_ids"]
    tasks = sf.load_tasks(v1, ids)
    boot = sf.SceneBoot(sorted({t["cluster"] for t in tasks.values()}))
    out: dict[str, Any] = {
        "scored_traps": total,
        "scored_trap_mix": {f: round(n / total, 4) for f, n in sorted(mix.items())},
        "pinned_mix": (prediction.get("hard_split") or {}).get("family_mix"),
        "settings": {},
    }
    for key in rows_by:
        pred = (prediction.get("settings") or {}).get(key)
        if not pred:
            continue
        by = pred.get("by_family") or {}
        used = {f: n for f, n in mix.items() if f in by and by[f].get("v1_accuracy") is not None}
        missing = {f: n for f, n in mix.items() if f not in used}
        covered = sum(used.values())
        rows = hp.trap_rows(v1, key, tasks)
        point, draws = 0.0, np.zeros(sf.B)
        for f, n in sorted(used.items()):
            fr = [r for r in rows if r["family"] == f]
            _, d = boot.ratio(boot.sums(fr, lambda r: r["correct"]), boot.sums(fr, lambda r: 1))
            point += n / covered * by[f]["v1_accuracy"]
            draws += n / covered * d
        out["settings"][key] = {
            "recombined_trap_accuracy": round(point, 4) if covered else None,
            "ci95": sf.ci(draws) if covered else None,
            "weights": {f: round(n / covered, 4) for f, n in sorted(used.items())},
            "families_without_a_v1_number": dict(sorted(missing.items())),
            "scored_traps_left_out": sum(missing.values()),
        }
    return out


def compare(obs: dict, value: float | None, ci95: list[float] | None) -> dict[str, Any]:
    a = obs.get("accuracy")
    return {
        "observed_minus": None if a is None or value is None else round(a - value, 4),
        "observed_inside_interval": None if a is None or not ci95
        else bool(ci95[0] <= a <= ci95[1]),
    }  # fmt: skip


def accuracy(run: Path, rows_by: dict, scored: set[str], findings: dict,
             prediction: dict | None, v1: Path | None = None) -> dict:  # fmt: skip
    if not rows_by:
        return {}
    scenes = sorted({r["cluster"] for rs in rows_by.values() for r in rs})
    boot = sf.SceneBoot(scenes)
    w = sampling_weights(run, scored)
    out: dict[str, Any] = {"scenes": len(scenes), "sampling_weights": w, "settings": {}}
    for key, rows in rows_by.items():
        acc = sf.accuracy_table(boot, rows)
        overall = weighted_overall(boot, rows, w)
        lab, eff = LABELS[key]
        hard = {
            "overall": overall,
            "overall_unweighted": acc["overall"],
            "shortcut_agrees": acc["by_conflict"]["no_conflict"],
            "shortcut_conflicts": acc["by_conflict"]["conflict"],
            "gap": acc["gap"],
            "trap_by_family": {k.split("|")[0]: v for k, v in acc["by_family_conflict"].items()
                               if k.endswith("|conflict")},
            "capture": sf.capture(boot, rows),
            "unparseable": acc["unparseable"],
        }  # fmt: skip
        entry: dict[str, Any] = {"label": lab, "effort": eff, "v1_hard": hard,
                                 "v1": v1_side(findings, key)}  # fmt: skip
        pred = ((prediction or {}).get("settings") or {}).get(key)
        if pred:
            obs = hard["shortcut_conflicts"]
            c1 = compare(obs, pred["predicted_trap_accuracy"], pred["ci95"])
            entry["prediction"] = {
                "predicted_trap_accuracy": pred["predicted_trap_accuracy"],  # as committed
                "predicted_ci95": pred["ci95"],
                "observed_trap_accuracy": obs["accuracy"],
                "observed_ci95": obs["ci95"],
                "observed_minus_predicted": c1["observed_minus"],
                "observed_inside_predicted_interval": c1["observed_inside_interval"],
            }
        out["settings"][key] = entry
    if prediction and v1 is not None and any(e.get("prediction") for e in out["settings"].values()):
        rec = recombined(v1, prediction, rows_by)
        out["prediction_recombined"] = {k: v for k, v in rec.items() if k != "settings"}
        for key, r in rec["settings"].items():
            e = out["settings"][key]["prediction"]
            c2 = compare(out["settings"][key]["v1_hard"]["shortcut_conflicts"],
                         r["recombined_trap_accuracy"], r["ci95"])  # fmt: skip
            e["recombined"] = {**r, "observed_minus_recombined": c2["observed_minus"],
                               "observed_inside_recombined_interval":
                                   c2["observed_inside_interval"]}  # fmt: skip
    return out


# --- hard cases -------------------------------------------------------------------------------


def hard_cases(rows_by: dict, tasks: dict, n: int = N_CASES) -> tuple[list[dict], int]:
    """Trap tasks where every setting gave the 2D-shortcut answer; one per scene and at most three
    per family, as gallery() in shortcut_findings.py picks, nearest to the gripper first."""
    if len(rows_by) < len(SETTINGS):
        return [], 0
    took = {k: {r["task_id"]: r for r in rs if r["shortcut"]} for k, rs in rows_by.items()}
    every = sorted(set.intersection(*(set(t) for t in took.values())))
    order = sorted(every, key=lambda t: (tasks[t]["family"] != NEAREST, t))
    picked, scenes, fam_count = [], set(), Counter()
    for tid in order:
        info = tasks[tid]
        if info["cluster"] in scenes or fam_count[info["family"]] >= 3:
            continue  # one per scene: a G6 twin counts with the scene it was made from
        task = info["task"]
        picked.append({
            "task_id": tid,
            "scene_id": info["scene_id"],
            "family": info["family"],
            "camera": info["camera"],
            "question": task.question,
            "truth": task.answer_text,
            "shortcut_answer": task.shortcut_answer,
            "models_taking_shortcut": list(SETTINGS),
            "answers": {k: took[k][tid]["parsed"] for k in SETTINGS},
        })  # fmt: skip
        scenes.add(info["cluster"])
        fam_count[info["family"]] += 1
        if len(picked) >= n:
            break
    return picked, len(every)


def _font(size: int, bold: bool = False):
    from matplotlib import font_manager
    from PIL import ImageFont

    path = font_manager.findfont(font_manager.FontProperties(
        family="DejaVu Sans", weight="bold" if bold else "normal"))  # fmt: skip
    return ImageFont.truetype(path, size)


def _outline(mask: np.ndarray, width: int):
    """The ring just outside a mask, `width` px thick, as a PIL mask."""
    from PIL import Image, ImageFilter

    m = Image.fromarray((mask * 255).astype(np.uint8))
    grown = m.filter(ImageFilter.MaxFilter(2 * width + 1))
    ring = np.asarray(grown) > 0
    return Image.fromarray(((ring & ~mask) * 255).astype(np.uint8))


def sheet(run: Path, cases: list[dict], out_jpg: Path, cols: int = 3) -> None:
    """Contact sheet: each case's camera image with the truth outlined in blue and the shortcut in
    orange (visible pixels of the object index pass), the question, the truth, every answer."""
    from PIL import Image, ImageDraw

    tw, th, pad, text_h = 640, 480, 18, 190
    head = 96
    rows_n = max(1, -(-len(cases) // cols))
    W = cols * tw + (cols + 1) * pad
    H = head + rows_n * (th + text_h + pad) + pad
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    f_title, f_sub = _font(30, True), _font(19)
    f_q, f_a, f_b = _font(17), _font(16), _font(16, True)
    d.text((pad, 18), "Hunt mode: tasks every Claude model we tested got wrong the 2D way",
           font=f_title, fill=INK)  # fmt: skip
    d.text((pad, 58), "Blue outline: the true answer. Orange outline: the 2D-shortcut answer "
           "(nearest in the image, lowest in the frame). Truth computed from the scene file.",
           font=f_sub, fill=MUTED)  # fmt: skip
    for i, c in enumerate(cases):
        x0 = pad + (i % cols) * (tw + pad)
        y0 = head + (i // cols) * (th + text_h + pad)
        task = json.loads((run / "tasks" / c["task_id"] / "task.json").read_text())
        rdir = _scene_layout(run, c["scene_id"]).render_dir(c["scene_id"])
        settled = json.loads((rdir / "scene.settled.json").read_text())
        man = json.loads((rdir / "render_manifest.json").read_text())
        cam = next(x for x in man["cameras"] if x["camera_id"] == task["camera_id"])
        img = Image.open(run / "tasks" / c["task_id"] / task["image"]).convert("RGB")
        index = read_index_png(rdir / cam["index"])
        pidx = {o["id"]: o["pass_index"] for o in settled["objects"]}
        truth_ids, short_ids = highlight_ids(task, _nameables(settled["objects"]))
        width = max(2, img.width // 256)
        for ids, colour in ((short_ids, ORANGE), (truth_ids, BLUE)):
            for oid in ids:
                if oid in pidx:
                    ring = _outline(index == pidx[oid], width)
                    img.paste(Image.new("RGB", img.size, colour), (0, 0), ring)
        img = img.resize((tw, th), Image.LANCZOS)
        canvas.paste(img, (x0, y0))
        tag = f"{sf.fam(c['family'])} · {c['camera']} camera"
        d.rectangle([x0, y0 + th - 26, x0 + 12 + d.textlength(tag, font=f_a), y0 + th], fill=BG)
        d.text((x0 + 6, y0 + th - 23), tag, font=f_a, fill=INK)
        ty = y0 + th + 8
        for line in textwrap.wrap(c["question"], 70)[:3]:
            d.text((x0, ty), line, font=f_q, fill=INK)
            ty += 22
        ty += 4
        d.text((x0, ty), f"Truth: {fmt_answer(c['truth'])}", font=f_b, fill=BLUE)
        ty += 22
        d.text((x0, ty), f"2D shortcut: {fmt_answer(c['shortcut_answer'])}", font=f_b,
               fill=ORANGE)  # fmt: skip
        ty += 24
        for k in SETTINGS:
            lab, eff = LABELS[k]
            d.text((x0, ty), f"{lab} {eff}: {fmt_answer(c['answers'][k])}", font=f_a, fill=MUTED)
            ty += 21
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, quality=88, optimize=True)


def fmt_answer(v: Any) -> str:
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, list):
        return ", ".join(map(str, v)) if v else "none"
    return "—" if v is None else str(v)


# --- timing of the prediction -----------------------------------------------------------------


def prediction_timing(pred_path: Path, chain_log: Path) -> dict[str, Any]:
    """The prediction's commit time (git) and the first render batch's time (the chain log)."""
    out: dict[str, Any] = {"file": rel(pred_path), "committed_at": None, "commit": None,
                           "first_batch_at": None, "made_before_first_batch": None}  # fmt: skip
    if pred_path.is_file():
        try:
            log = subprocess.run(
                ["git", "log", "--diff-filter=A", "--format=%H %cI", "--", str(pred_path)],
                cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
            if log:
                out["commit"], out["committed_at"] = log[-2][:7], log[-1]
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        out["made_at"] = (read_json(pred_path) or {}).get("made_at")
    if chain_log.is_file():
        m = re.search(r"^\[([\d-]+ [\d:]+)\] step 4 batch 1:", chain_log.read_text(), re.M)
        if m:
            first = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").astimezone()
            out["first_batch_at"] = first.isoformat(timespec="seconds")
            if out["committed_at"]:
                out["made_before_first_batch"] = (
                    dt.datetime.fromisoformat(out["committed_at"]) < first)
    return out


# --- chart ------------------------------------------------------------------------------------


def chart(out: dict, out_png: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "hunt_mode"  # same SVG on every run
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.8), dpi=200,
                                   gridspec_kw={"width_ratios": [1, 2.2]})  # fmt: skip
    fig.patch.set_facecolor(BG)
    y = out["yield"]
    series = (("v1", y["v1"], BLUE, "o", "v1 (seeded draw)"),
              ("hunt", y["v1_hard"], ORANGE, "^", "Hard split (hunt mode)"))  # fmt: skip
    top = 0.0
    for i, (_, s, col, mk, _name) in enumerate(series):
        v, c = s["traps_per_rendered_scene"], s["ci95"]
        if v is None:
            continue
        if c:
            ax1.plot([i, i], c, color=col, lw=2, solid_capstyle="round", zorder=2)
            top = max(top, c[1])
        top = max(top, v)
        ax1.scatter(i, v, s=110, marker=mk, color=col, edgecolor=BG, linewidth=2, zorder=3)
        ax1.annotate(f"{v:.1f}", (i, c[1] if c else v), textcoords="offset points",
                     xytext=(0, 6), ha="center", fontsize=10, color=INK)  # fmt: skip
    ax1.set_xticks([0, 1], ["v1\nseeded draw", "Hard split\nhunt mode"], fontsize=10, color=INK)
    ax1.set_xlim(-0.6, 1.6)
    ax1.set_ylim(0, max(1.0, top * 1.25))
    ax1.set_title("Trap tasks per rendered scene", loc="left", fontsize=11.5, color=INK, pad=34)
    ax1.tick_params(axis="y", labelsize=10, labelcolor=MUTED)

    acc = out.get("accuracy", {}).get("settings", {})
    keys = [k for k in SETTINGS if k in acc]
    xs = np.arange(len(keys))
    off = 0.14
    for dx, side, col, mk, name in ((-off, "v1", BLUE, "o", "v1"),
                                    (off, "v1_hard", ORANGE, "^", "Hard split")):  # fmt: skip
        for i, k in enumerate(keys):
            s = acc[k].get(side)
            if not s:
                continue
            st = s["overall"]
            if st.get("accuracy") is None:
                continue
            v = st["accuracy"] * 100
            c = st.get("ci95")
            if c:
                ax2.plot([xs[i] + dx] * 2, [c[0] * 100, c[1] * 100], color=col, lw=2,
                         solid_capstyle="round", zorder=2)  # fmt: skip
            ax2.scatter(xs[i] + dx, v, s=90, marker=mk, color=col, edgecolor=BG, linewidth=2,
                        zorder=3, label=name if i == 0 else None)  # fmt: skip
            ax2.annotate(f"{v:.0f}%", (xs[i] + dx, (c[1] * 100) if c else v),
                         textcoords="offset points", xytext=(0, 6), ha="center", fontsize=10,
                         color=INK)  # fmt: skip
    if keys:
        ax2.set_xticks(xs, [f"{LABELS[k][0]}\neffort {LABELS[k][1]}" for k in keys], fontsize=10,
                       color=INK)  # fmt: skip
        leg = ax2.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False,
                         fontsize=9.5, labelcolor=INK, handletextpad=0.3, borderaxespad=0.2)
        for h in leg.legend_handles:
            h.set_sizes([60])
    else:
        ax2.text(0.5, 0.5, "Answers pending", transform=ax2.transAxes, ha="center",
                 color=MUTED, fontsize=12)  # fmt: skip
        ax2.set_xticks([])
    ax2.set_xlim(-0.6, max(len(keys), 1) - 0.4)
    ax2.set_ylim(0, 105)
    ax2.set_yticks(range(0, 101, 20), [f"{v}%" for v in range(0, 101, 20)], fontsize=10,
                   color=MUTED)  # fmt: skip
    ax2.set_title("Accuracy per setting, every answered task", loc="left", fontsize=11.5,
                  color=INK, pad=34)  # fmt: skip
    for ax in (ax1, ax2):
        ax.set_facecolor(BG)
        ax.grid(axis="y", color=GRID, lw=1)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="both", length=0)
    fig.text(0.015, 0.968, "Hunt mode: ask the factory for the tasks a model fails", ha="left",
             va="top", fontsize=14, color=INK, fontweight="bold")  # fmt: skip
    fig.text(0.015, 0.922, "Scenes chosen by geometry alone (no model answer is read), then "
             "rendered and gated like v1. The Claude models we tested, effort high.\nBars are "
             "95% intervals from a bootstrap over scenes.", ha="left", va="top", fontsize=10,
             color=MUTED)  # fmt: skip
    fig.tight_layout(rect=(0.0, 0, 1, 0.86))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=BG)
    fig.savefig(out_png.with_suffix(".svg"), facecolor=BG, metadata={"Date": None})
    plt.close(fig)


# --- words ------------------------------------------------------------------------------------


def p(x: float | None, d: int = 0) -> str:
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def ci_pts(c: list[float] | None) -> str:
    return f" ({c[0] * 100:.0f}–{c[1] * 100:.0f})" if c else ""


def cell(s: dict | None) -> str:
    if not s or s.get("accuracy") is None:
        return "–"
    n = f"; n {s['n']}" if s.get("n") is not None else ""
    return f"{s['accuracy'] * 100:.1f}%{ci_pts(s.get('ci95'))}{n}"


def gap_cell(g: dict | None) -> str:
    if not g or g.get("points") is None:
        return "–"
    c = g.get("ci95")
    return f"{g['points'] * 100:.0f}" + (f" ({c[0] * 100:.0f} to {c[1] * 100:.0f})" if c else "")


def headline(out: dict) -> list[str]:
    y = out["yield"]
    v, h = y["v1"], y["v1_hard"]
    lines = [
        "Hunt mode chooses scenes by geometry alone, from the mesh ray cast of each candidate's "
        "scene file, and never reads a model's answer; the answers below were asked once, after "
        "the split was fixed.",
    ]
    if h["traps_per_rendered_scene"] is not None:
        ratio = h["traps_per_rendered_scene"] / v["traps_per_rendered_scene"]
        lines.append(
            f"Yield: {h['traps_per_rendered_scene']:.1f} shipped trap tasks per rendered scene on "
            f"the hard split{ci_txt(h['ci95'])}, against {v['traps_per_rendered_scene']:.1f} in "
            f"v1{ci_txt(v['ci95'])}: {ratio:.1f} times as many."
        )
    acc = out.get("accuracy", {}).get("settings", {})
    if acc:
        parts = []
        for e in acc.values():
            hh, vv = e["v1_hard"], e.get("v1") or {}
            parts.append(
                f"{e['label']} {e['effort']} {p(hh['overall']['accuracy'])} overall "
                f"(v1 {p((vv.get('overall') or {}).get('accuracy'))}), "
                f"{p(hh['shortcut_conflicts']['accuracy'])} on traps "
                f"(v1 {p((vv.get('shortcut_conflicts') or {}).get('accuracy'))})"
            )
        lines.append("Accuracy on the hard split: " + "; ".join(parts) + ".")
        missing = out["answers"].get("missing_settings") or []
        if missing:
            lines.append("No results yet for " + ", ".join(
                f"{LABELS[k][0]} {LABELS[k][1]}" for k in missing) + ".")
        preds = {k: e["prediction"] for k, e in acc.items() if e.get("prediction")}
        if preds:
            inside = sum(bool(x["observed_inside_predicted_interval"]) for x in preds.values())
            line = (
                f"{pred_when(out['prediction_timing'])}. Observed trap accuracy falls inside the "
                f"pre-registered 95% interval for {inside} of {len(preds)} settings ("
                + "; ".join(f"{acc[k]['label']} predicted {p(x['predicted_trap_accuracy'])}, "
                            f"observed {p(x['observed_trap_accuracy'])}"
                            for k, x in preds.items()) + ")"
            )  # fmt: skip
            rec = [x["recombined"] for x in preds.values() if x.get("recombined")]
            if rec:
                r_in = sum(bool(r["observed_inside_recombined_interval"]) for r in rec)
                line += (f", and inside the interval of the same v1 family accuracies "
                         f"recombined with the scored traps' family mix for {r_in} of "
                         f"{len(rec)}")  # fmt: skip
            lines.append(line + ".")
    else:
        lines.append("The answers are not in yet.")
    return lines


def signed(x: float | None) -> str:
    return "–" if x is None else f"{x * 100:+.1f}"


def yes_no(x: bool | None) -> str:
    return "–" if x is None else ("yes" if x else "no")


def pred_when(pt: dict) -> str:
    """Whether the prediction came before the first render batch, from the commit time, else
    the time it was made; the times themselves when neither settles it."""
    first = pt.get("first_batch_at")
    before, basis = pt.get("made_before_first_batch"), "by its commit time"
    if before is None and pt.get("made_at") and first:
        before = dt.datetime.fromisoformat(pt["made_at"]) < dt.datetime.fromisoformat(first)
        basis = "by the time it was made; it was not committed"
    if before is True:
        return f"Predicted before the first render batch ({basis})"
    made = (f"committed {pt['committed_at']}" if pt.get("committed_at")
            else f"made {pt.get('made_at') or 'at an unknown time'}")  # fmt: skip
    times = f"prediction {made}; first render batch {first or 'not in the chain log'}"
    if before is False:
        return f"Not predicted before the first render batch ({times})"
    return f"Prediction timing not settled ({times})"


def mix_sentence(rec: dict, one: dict) -> str:
    """The pinned and the scored trap mixes, compared from the numbers."""
    pinned, scored = rec.get("pinned_mix") or {}, rec.get("scored_trap_mix") or {}
    if not scored:
        return ""
    fams = sorted(set(pinned) | set(scored))
    tvd = 0.5 * sum(abs(pinned.get(f, 0) - scored.get(f, 0)) for f in fams)

    def mix(m: dict) -> str:
        return ", ".join(f"{sf.fam(f)} {m.get(f, 0) * 100:.0f}%" for f in fams)

    text = (f"The pre-registered number weights v1's families by the pinned traps ({mix(pinned)}); "
            f"the {rec.get('scored_traps')} scored traps are {mix(scored)}: "
            f"{tvd * 100:.0f}% of the weight sits in different families.")  # fmt: skip
    miss = one.get("families_without_a_v1_number") or {}
    if miss:
        names = ", ".join(f"{sf.fam(f)} ({n})" for f, n in miss.items())
        text += (f" {names}: {sum(miss.values())} scored traps in families the prediction has "
                 "no v1 number for, so the recombined number covers the other families only.")
    return text


def ci_txt(c: list[float] | None) -> str:
    return f" (95% CI {c[0]:.1f} to {c[1]:.1f})" if c else ""


def findings_section(out: dict) -> dict[str, Any]:
    y = out["yield"]
    acc = out.get("accuracy", {}).get("settings", {})
    text = (
        "`vtf hunt` samples many candidate scenes from the unchanged v1 recipe, screens every "
        "camera on the exact mesh ray cast for questions where the 2D shortcut conflicts with "
        "the 3D truth, renders only the richest, and runs them through the same gates. It "
        "chooses scenes by geometry alone and never reads a model's answer. "
    )
    if y["v1_hard"]["traps_per_rendered_scene"] is not None:
        text += (
            f"The hard split ships {y['v1_hard']['traps_per_rendered_scene']:.1f} trap tasks per "
            f"rendered scene against {y['v1']['traps_per_rendered_scene']:.1f} in v1. "
        )
    if acc:
        text += "On it, the Claude models we tested score " + ", ".join(
            f"{e['label']} {p(e['v1_hard']['overall']['accuracy'])} "
            f"(v1 {p((e.get('v1') or {}).get('overall', {}).get('accuracy'))})"
            for e in acc.values()
        ) + " overall, and " + ", ".join(
            f"{e['label']} {p(e['v1_hard']['shortcut_conflicts']['accuracy'])}"
            for e in acc.values()
        ) + " on the traps. "
    text += ("Details, the hard cases and the prediction made before the first render: "
             "[hunt.md](../improvements/hunt.md).")
    return {"order": 2, "title": "Hunt mode: ask the factory for the tasks a model fails",
            "text": text}  # fmt: skip


def markdown(out: dict, chart_rel: str, sheet_rel: str) -> str:
    sc, y = out["screen"], out["yield"]
    L = [
        "# Hunt mode: ask the factory for the tasks a model fails",
        "",
        f"Generated by `scripts/hunt_report.py` from `{out['run']}` (made by `vtf hunt`) and "
        "frozen v1. v1's numbers are read from docs/reports/v1/findings.json and FROZEN.json and "
        "from out/v1; nothing is retyped. Intervals are 95%, from a bootstrap that resamples "
        "whole scenes (2,000 resamples; a G6 twin counts with the scene it was made from). These "
        "numbers speak only about the Claude models we tested.",
        "",
        "## Headline",
        "",
        *[f"- {x}" for x in headline(out)],
        "",
        f"![Hunt mode: trap yield and accuracy, v1 against the hard split]({chart_rel})",
        "",
        "## 1. The screen",
        "",
        f"`vtf hunt` sampled {sc.get('candidates')} candidate scenes from `{sc.get('recipe')}` "
        f"(run seed {sc.get('run_seed')}; candidate i gets the seed `vtf generate` gives scene i). "
        f"{sc.get('fitted')} fitted on the table; {sc.get('with_trap')} had at least one trap "
        f"question on some camera ({sc.get('with_pinnable_trap')} with a trap that also clears "
        "G4's margins on the ray cast); the top "
        f"{sc.get('kept')} were kept, scored by their traps (at most two per family and three per "
        "camera, so every camera keeps two questions from the usual seeded draw), with no family "
        "above 35% of the pinned traps. Each kept scene's traps are pinned, so they are asked "
        "first. The screen reads the scene file only, before the physics settle, so a pin is an "
        "estimate the renders and gates then check.",
        "",
        f"Traps pinned: {sc.get('traps_pinned')}. By family: "
        + ", ".join(f"{sf.fam(f)} {n}" for f, n in (sc.get("pinned_by_family") or {}).items())
        + ". By camera: "
        + ", ".join(f"{c} {n}" for c, n in (sc.get("pinned_by_camera") or {}).items())
        + ".",
    ]
    ps = out.get("pinned_shipped")
    if ps:
        L += [
            "",
            f"Of the {ps['pinned']} pinned traps, {ps['shipped']} reached the shipped split, "
            f"{ps['shipped_still_a_trap']} of them still a trap after the settle and the gates "
            "(the other shipped traps come from the seeded draw and the G6 twins).",
        ]
    f = out["funnel"]
    L += ["", "## 2. The gates on the hard split", ""]
    if not f.get("available"):
        L += ["Not validated yet."]
    else:
        st = f["scene_status"]
        reasons = ", ".join(f"{k.replace('_', ' ')} ({v})"
                            for k, v in list(f["compile_reasons"].items())[:8])  # fmt: skip
        gate_rej = ", ".join(f"{g} ({n})" for g, n in f["rejected_at_gates"].items()) or "none"
        bal = f.get("balance") or {}
        dropped = (bal.get("dropped_by_family") or {}).items()
        drops = ", ".join(f"{sf.fam(k)} {v}" for k, v in dropped)
        L += [
            "The same funnel as v1's in [VALIDATION.md](../../VALIDATION.md#the-v1-funnel), from "
            f"the run's validate_report.json and baselines/balance.json (validate "
            f"{f.get('validate_version')}):",
            "",
            "| Step | Count | What was dropped |",
            "| --- | --- | --- |",
            f"| Scenes kept by the hunt | {f['scenes_generated']} | |",
            f"| Scenes rendered | {f['scenes_rendered']} | "
            + ("" if f["scenes_rendered"] == f["scenes_generated"] else
               f"{f['scenes_generated'] - f['scenes_rendered']} not rendered before the run "
               "stopped") + " |",
            f"| Scenes validated | {st.get('validated', 0)} | {st.get('settle', 0)} rejected by "
            f"the settle check; {st.get('not_validated', 0)} failed in validation |",
            f"| Candidate questions | {f['candidate_questions']} | |",
            f"| Reached the gates | {f['reached_gates']} | {f['rejected_compiling']} rejected "
            f"while compiling: {reasons} |",
            f"| Passed G1 to G4 and G7 | {f['passed_g1_g4_g7']} | {gate_rej} |",
            f"| With G6 twin tasks | {f['with_twins']} | +{f['twin_tasks']} twin tasks whose "
            "answer changed |",
            f"| After G5 balance (shipped) | **{bal.get('kept', '–')}** | "
            f"{bal.get('dropped', '–')} dropped to flatten answer distributions"
            + (f" ({drops})" if drops else "") + " |",
            "",
            "| Gate | Hard split: passed / run | v1: passed / run |",
            "| --- | --- | --- |",
        ]  # fmt: skip
        v1g = out["v1_gates"]
        for g in ("G1", "G2", "G3", "G4", "G6", "G7"):
            a, b = f["gates"].get(g), v1g.get(g)

            def gc(x: dict | None) -> str:
                if not x or not x.get("run"):
                    return "–"
                return f"{x['pass']:,} / {x['run']:,} ({x['pass'] / x['run'] * 100:.1f}%)"

            L.append(f"| {g} | {gc(a)} | {gc(b)} |")
        L += ["", "Every drop is logged in the run's rejected.jsonl and baselines/balance.json. "
              f"sha256: manifest.jsonl `{out['hashes']['manifest.jsonl']}`, rejected.jsonl "
              f"`{out['hashes']['rejected.jsonl']}`."]  # fmt: skip
    vm, hm = out["scene_mix"]["v1"], out["scene_mix"]["v1_hard"]
    L += [
        "",
        "## 3. Yield",
        "",
        "Shipped trap tasks (shortcut_conflict true, after balance, twins counted with their "
        "scene) per rendered scene. Busier scenes are harder by themselves, so the object count "
        "and the camera-quality mix sit beside it.",
        "",
        "| | v1 | Hard split |",
        "| --- | --- | --- |",
        f"| Rendered scenes | {y['v1']['rendered_scenes']} | {y['v1_hard']['rendered_scenes']} |",
        f"| Shipped tasks | {y['v1']['shipped_tasks']:,} | {y['v1_hard']['shipped_tasks']:,} |",
        f"| Shipped trap tasks | {y['v1']['shipped_traps']} | {y['v1_hard']['shipped_traps']} |",
        f"| Trap tasks per rendered scene | {tps(y['v1'])} | {tps(y['v1_hard'])} |",
        f"| Scenes with a shipped trap | {y['v1']['scenes_with_a_trap']} | "
        f"{y['v1_hard']['scenes_with_a_trap']} |",
        f"| Mean objects per scene | {vm['mean_objects']} | {hm['mean_objects']} |",
        "| Cameras clean / mild / harsh / CCTV | "
        + " / ".join(p(vm["camera_quality"][lv]) for lv in QUALITY_LEVELS) + " | "
        + " / ".join(p(hm["camera_quality"][lv]) for lv in QUALITY_LEVELS) + " |",
        "",
        "## 4. Accuracy",
        "",
    ]  # fmt: skip
    ans = out["answers"]
    acc = out.get("accuracy", {}).get("settings", {})
    plan = ans.get("plan") or {}
    if not acc:
        L += ["The answers are not in yet."]
    else:
        L += [
            f"Asked once, condition none (the task's own question), effort high, through "
            f"scripts/hunt_ask.py: {plan.get('choice', 'see plan.json')}. "
            f"{ans['asked']:,} tasks asked; {ans['answered_by_every_setting']:,} answered by "
            f"{every_setting(ans)} by the cut-off ({ans.get('cutoff') or '–'}), and only those "
            "are scored. "
            + "; ".join(f"{LABELS[k][0]} {c['answered']:,} of {c['asked']:,} back"
                        for k, c in ans["per_setting"].items()) + ".",
        ]  # fmt: skip
        if ans.get("missing_settings"):
            L += ["", "No results for " + ", ".join(f"{LABELS[k][0]} {LABELS[k][1]}"
                  for k in ans["missing_settings"]) + "; this section covers the other "
                  "settings only."]  # fmt: skip
        w = out["accuracy"]["sampling_weights"]
        if abs(w["True"] - 1) > 1e-9 or abs(w["False"] - 1) > 1e-9:
            why = []
            if (plan.get("choice") or "").startswith("every trap"):
                why.append("hunt_ask.py asked every trap task but only a sample of the rest")
            if any(c["no_reply"] for c in ans["per_setting"].values()):
                why.append("some replies were missing at the cut-off")
            L += ["", "The scored tasks are not every shipped task ("
                  + ("; ".join(why) or "see plan.json") + "), so 'overall' weights each "
                  "stratum back to its shipped share: trap tasks x"
                  f"{w['True']:.2f}, the rest x{w['False']:.2f}."]  # fmt: skip
        L += [
            "",
            "| Setting | Split | Overall | Shortcut agrees | Shortcut conflicts (traps) | "
            "Gap, points |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for e in acc.values():
            name = f"{e['label']} {e['effort']}"
            for split, s in (("v1", e.get("v1")), ("hard split", e["v1_hard"])):
                if not s:
                    continue
                L.append(f"| {name} | {split} | {cell(s['overall'])} | "
                         f"{cell(s['shortcut_agrees'])} | {cell(s['shortcut_conflicts'])} | "
                         f"{gap_cell(s['gap'])} |")  # fmt: skip
        fams = sorted({f for e in acc.values() for f in e["v1_hard"]["trap_by_family"]})
        L += [
            "",
            "Trap accuracy by family, hard split (v1 in brackets):",
            "",
            "| Family | " + " | ".join(f"{e['label']} {e['effort']}" for e in acc.values()) + " |",
            "| --- | " + " | ".join("---" for _ in acc) + " |",
        ]
        for fm in fams:
            row = []
            for e in acc.values():
                h = e["v1_hard"]["trap_by_family"].get(fm)
                v = ((e.get("v1") or {}).get("trap_by_family") or {}).get(fm)
                txt = "–" if not h or not h["n"] else f"{h['accuracy'] * 100:.0f}% (n {h['n']})"
                if v and v.get("n"):
                    txt += f" [{v['accuracy'] * 100:.0f}%]"
                row.append(txt)
            L.append(f"| {sf.fam(fm)} | " + " | ".join(row) + " |")
        pt = out["prediction_timing"]
        preds = {k: e["prediction"] for k, e in acc.items() if e.get("prediction")}
        L += ["", "## 5. Predicted against observed", ""]
        if preds:
            when = (f"committed {pt['committed_at']} ({pt['commit']})" if pt.get("committed_at")
                    else f"made {pt.get('made_at')}, not committed")  # fmt: skip
            batch = pt.get("first_batch_at") or "not in the chain log"
            L += [
                "scripts/hunt_prediction.py wrote a prediction "
                f"([{Path(pt['file']).name}]({Path(pt['file']).name})): per setting, v1's "
                "accuracy on its trap tasks, family by family, reweighted to the family mix of "
                "the traps hunt mode pinned, with free space from v1's scale-stated answers. "
                f"{pred_when(pt)}: prediction {when}; first render batch {batch}. The "
                "pre-registered number is kept exactly as written. Beside it, the same per-family "
                "v1 accuracies are recombined with the family mix of the traps actually scored, "
                "with an interval from the same v1 scene bootstrap.",
                "",
                "| Setting | Pre-registered (pinned mix) | Recombined (scored mix) | Observed | "
                "Observed minus pre-registered | Observed minus recombined | Inside pre-registered "
                "interval | Inside recombined interval |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
            for k, x in preds.items():
                r = x.get("recombined") or {}
                L.append(
                    f"| {LABELS[k][0]} {LABELS[k][1]} | "
                    f"{p(x['predicted_trap_accuracy'], 1)}{ci_pts(x['predicted_ci95'])} | "
                    f"{p(r.get('recombined_trap_accuracy'), 1)}{ci_pts(r.get('ci95'))} | "
                    f"{p(x['observed_trap_accuracy'], 1)}{ci_pts(x['observed_ci95'])} | "
                    f"{signed(x['observed_minus_predicted'])} | "
                    f"{signed(r.get('observed_minus_recombined'))} | "
                    f"{yes_no(x['observed_inside_predicted_interval'])} | "
                    f"{yes_no(r.get('observed_inside_recombined_interval'))} |"
                )
            first = next(iter(preds.values())).get("recombined") or {}
            L += ["", mix_sentence(out["accuracy"].get("prediction_recombined") or {}, first)]
        else:
            L += ["No prediction file was found."]
    cases = out["gallery"]
    L += ["", "## 6. Hard cases", ""]
    missing = out["answers"].get("missing_settings") or []
    if not acc:
        L += ["Pending the answers."]
    elif missing:
        L += ["Hard cases need the answers of all three settings; there are no results yet for "
              + ", ".join(f"{LABELS[k][0]} {LABELS[k][1]}" for k in missing)
              + ", so none are shown."]  # fmt: skip
    else:
        n_every = out["hard_cases"]["tasks_all_settings_took_shortcut"]
        short = (f" Only {len(cases)} qualify, so the sheet shows {len(cases)}."
                 if len(cases) < N_CASES else "")  # fmt: skip
        L += [
            f"{n_every} trap tasks were answered with the 2D-shortcut answer by all three "
            f"settings. {len(cases)} are shown, one per scene and at most three per family, "
            "nearest to the gripper first (the rule of the v1 conflict gallery)." + short,
            "",
            f"![Hard cases]({sheet_rel})",
            "",
            "| Scene | Family | Camera | Question | Truth | 2D shortcut |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for c in cases:
            L.append(f"| {c['scene_id']} | {sf.fam(c['family'])} | {c['camera']} | "
                     f"{c['question']} | {fmt_answer(c['truth'])} | "
                     f"{fmt_answer(c['shortcut_answer'])} |")  # fmt: skip
    L += [
        "",
        "## Method notes",
        "",
        "- The screen poses every candidate as sampled, before the physics settle; pins are "
        "questions, not answers, and every shipped answer is computed again by the programs on "
        "the settled scene and passes G1 to G4 and G7 like any other task.",
        "- Versions: the hard split was made with programs "
        f"{out['versions']['v1_hard'].get('programs')} "
        f"and validate {f.get('validate_version')}; frozen v1 with programs "
        f"{out['versions']['v1'].get('programs')} and validate "
        f"{out['versions']['v1'].get('validate')}. New runs state the scale in distance and "
        "free-space questions, and G3 counts the part of an object outside the frame, so v1's "
        "free-space and visibility numbers are not exactly like for like.",
        "- Unparseable answers count as wrong. Tasks a setting did not answer by the cut-off are "
        "left out for every setting, so all settings are compared on the same tasks.",
        "",
        "Every number is in [hunt.json](hunt.json). Rerun: `uv run python scripts/hunt_report.py "
        f"--run {out['run']}`.",
        "",
    ]  # fmt: skip
    return re.sub(r"\n{3,}", "\n\n", "\n".join(L))


def tps(s: dict) -> str:
    v = s["traps_per_rendered_scene"]
    return "–" if v is None else f"{v:.2f}{ci_txt(s['ci95']).replace('95% CI ', '')}"


# --- main -------------------------------------------------------------------------------------


def task_versions(run: Path) -> dict:
    for row in manifest_rows(run):
        return json.loads((run / row.path).read_text()).get("versions") or {}
    return {}


def build(args: argparse.Namespace) -> dict[str, Any]:
    run, v1 = Path(args.run).resolve(), Path(args.v1).resolve()
    findings = json.loads(Path(args.findings).read_text())
    frozen = json.loads(Path(args.frozen).read_text())
    pred_path = Path(args.prediction)
    prediction = read_json(pred_path)
    v1_ids = v1_scene_ids(v1, frozen)
    hard_ids = rendered_ids(run)
    v1_yield = traps_per_scene(v1, v1_ids)
    if v1_yield["shipped_traps"] != frozen["tasks"]["by_shortcut_conflict"]["True"]:
        raise SystemExit("v1's manifest does not match FROZEN.json's trap count")
    hunt_info = (read_json(run / "run.json") or {}).get("hunt") or {}
    rows_by, counts, tasks = answer_rows(run)
    plan = read_json(run / SWEEP / "plan.json")
    counts.update(plan=plan, cutoff=(plan or {}).get("cutoff"))
    out: dict[str, Any] = {
        "run": rel(run),
        "chosen_by": "scene geometry only (mesh ray cast of the scene file); no model answer is "
                     "read",
        "screen": screen_block(run),
        "pinned_shipped": pinned_shipped(run) if (run / "manifest.jsonl").is_file() else None,
        "funnel": funnel(run, rendered=len(hard_ids),
                         generated=len(RunLayout(run).scene_ids()) or hunt_info.get("keep")),
        "v1_gates": frozen["gates"],
        "hashes": {n: sha256(run / n) for n in ("manifest.jsonl", "rejected.jsonl")},
        "yield": {"v1": v1_yield, "v1_hard": traps_per_scene(run, hard_ids)},
        "scene_mix": {"v1": scene_mix(v1, v1_ids), "v1_hard": scene_mix(run, hard_ids)},
        "versions": {"v1": frozen["versions"], "v1_hard": task_versions(run)},
        "answers": counts,
        "accuracy": accuracy(run, rows_by, set(counts.pop("scored_ids", [])), findings,
                             prediction, v1),
        "prediction_timing": prediction_timing(pred_path, run / "logs" / "chain.log"),
        "bootstrap": {"resamples": sf.B, "unit": "scene", "seed": sf.SEED},
    }  # fmt: skip
    cases, n_every = hard_cases(rows_by, tasks)
    out["hard_cases"] = {"tasks_all_settings_took_shortcut": n_every, "shown": len(cases),
                         "rule": "every setting gave the shortcut answer; one per scene, at most "
                                 "three per family, nearest to the gripper first"}  # fmt: skip
    out["gallery"] = cases
    out["findings_section"] = findings_section(out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="out/v1_hard")
    ap.add_argument("--v1", default="out/v1")
    ap.add_argument("--findings", default=str(ROOT / "docs/reports/v1/findings.json"))
    ap.add_argument("--frozen", default=str(ROOT / "docs/reports/v1/FROZEN.json"))
    ap.add_argument("--prediction",
                    default=str(ROOT / "docs/reports/improvements/hunt_prediction.json"))
    ap.add_argument("--out", default=str(ROOT / "docs/reports/improvements"))
    ap.add_argument("--media", default=str(ROOT / "docs/media"))
    args = ap.parse_args()
    out = build(args)
    out_dir, media = Path(args.out), Path(args.media)
    out_dir.mkdir(parents=True, exist_ok=True)
    chart_png, sheet_jpg = media / "hunt_mode.png", media / "hunt_hard_cases.jpg"
    chart(out, chart_png)
    if out["gallery"]:
        sheet(Path(args.run).resolve(), out["gallery"], sheet_jpg)
    rel_c = os.path.relpath(chart_png.resolve(), out_dir.resolve())
    rel_s = os.path.relpath(sheet_jpg.resolve(), out_dir.resolve())
    (out_dir / "hunt.json").write_text(json.dumps(sf.strip(out), indent=2) + "\n")
    (out_dir / "hunt.md").write_text(markdown(sf.strip(out), rel_c, rel_s))
    for line in headline(out):
        print("-", line)
    n_every = out["hard_cases"]["tasks_all_settings_took_shortcut"]
    print(f"hard cases: {len(out['gallery'])} of {n_every} -> {out_dir / 'hunt.json'}")


if __name__ == "__main__":
    main()
