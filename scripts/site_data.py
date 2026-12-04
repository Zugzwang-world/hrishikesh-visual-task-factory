# ruff: noqa: E501  (source keys read better unwrapped)
"""Build web/public/site/ from the repo's files: numbers.json and the site's media (VTF-12).

    uv run python scripts/site_data.py            # numbers and every lane's media
    uv run python scripts/site_data.py --numbers  # numbers only

Every number on the site comes from a file through numbers.json. Each entry is
{"value", "text", "source", "key"}: the value, how it is shown, the repo-relative file and the key
inside it. The core numbers are built here; each lane may add a module scripts/site/numbers_*.py
with `entries() -> dict` (same entry shape) and scripts/site/media_*.py with `build(out_dir)`
(writes media under web/public/site/media/, gitignored). Nothing is computed that the source
files do not already hold, except rounding and spans. No model is called.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import demo_numbers  # noqa: E402

OUT = ROOT / "web/public/site"
FINDINGS = "docs/reports/v1/findings.json"
FROZEN = "docs/reports/v1/FROZEN.json"
REPORT = "docs/reports/v1/report_data.json"
HUMAN = "docs/reports/v1/human_vs_models.json"
ROBOT = "docs/reports/improvements/robot_cost.json"
HUNT = "docs/reports/improvements/hunt.json"
REAL = "docs/reports/improvements/real_h1.json"
RERUN = "docs/reports/improvements/rerun_reference.json"
PRIOR = "out/v1/baselines/prior.json"
BLIND = "out/v1/baselines/blind.json"

V1_SETTINGS = [k for k, _ in demo_numbers.MODELS]  # four settings on v1
HARD_SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]  # three on the hard split
LABELS = {
    "claude-haiku-5-5": "Haiku 5.5",
    "claude-sonnet-5-5": "Sonnet 5.5",
    "claude-opus-5-5": "Opus 5.5",
    "claude-opus-5-5-xhigh": "Opus 5.5, thinking harder",
}


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text())


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {"value": value, "text": text if text is not None else str(value), "source": source, "key": key}


def pct(x: float) -> int:
    return round(100 * x)


def span(vals: list[float], unit: str = "") -> str:
    lo, hi = round(min(vals)), round(max(vals))
    return f"{lo}{unit}" if lo == hi else f"{lo} to {hi}{unit}"


def core() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    f = load(FINDINGS)
    d = demo_numbers.v1_numbers(f)
    # ---- chapter 2: the gap ----
    n["GAP_ABOUT"] = e(int(d["GAP_ABOUT"]), d["GAP_ABOUT"], FINDINGS, "models.<setting>.acc.gap.points (mean of four, to the nearest 5)")
    n["CONFLICT_TASKS"] = e(int(d["CONFLICT_TASKS"]), d["CONFLICT_TASKS"], FINDINGS, "models.claude-opus-5-5.acc.by_conflict.conflict.n")
    n["TASKS_PER_MODEL"] = e(f["tasks_common"], d["TASKS_PER_MODEL"], FINDINGS, "tasks_common")
    n["XHIGH_GAP_POINTS"] = e(d["XHIGH_GAP_POINTS"], d["XHIGH_GAP_POINTS"], FINDINGS, "comparisons.claude-opus-5-5-xhigh vs claude-opus-5-5.gap_change_points")
    c = f["comparisons"]["claude-opus-5-5-xhigh vs claude-opus-5-5"]
    n["XHIGH_GAP_CI"] = e([round(100 * x) for x in c["gap_change_ci95"]], demo_numbers.pts(c["gap_change_ci95"][0]) + " to " + demo_numbers.pts(c["gap_change_ci95"][1]), FINDINGS, "comparisons.claude-opus-5-5-xhigh vs claude-opus-5-5.gap_change_ci95")
    gap_models = []
    for k in V1_SETTINGS:
        a = f["models"][k]["acc"]
        gap_models.append({
            "setting": k, "label": LABELS[k],
            "agree": pct(a["by_conflict"]["no_conflict"]["accuracy"]),
            "conflict": pct(a["by_conflict"]["conflict"]["accuracy"]),
            "gap": pct(a["gap"]["points"]),
            "n_agree": a["by_conflict"]["no_conflict"]["n"], "n_conflict": a["by_conflict"]["conflict"]["n"],
        })  # fmt: skip
    n["GAP_BY_MODEL"] = e(gap_models, ", ".join(f"{g['label']} {g['agree']}% vs {g['conflict']}%" for g in gap_models), FINDINGS, "models.<setting>.acc.by_conflict.{no_conflict,conflict}.accuracy")
    # ---- chapter 2: the robot's cost ----
    r = load(ROBOT)
    allp = {k: r["settings"][k]["nearest_to_gripper"]["audit_sound"]["all"]["wrong_grasp"]["per_100"] for k in V1_SETTINGS}
    trap = {k: r["settings"][k]["nearest_to_gripper"]["audit_sound"]["trap"]["wrong_grasp"]["per_100"] for k in V1_SETTINGS}
    n["WRONG_GRASP_RANGE"] = e([round(v) for v in allp.values()], span(list(allp.values())), ROBOT, "settings.<setting>.nearest_to_gripper.audit_sound.all.wrong_grasp.per_100")
    n["WRONG_GRASP_TRAPS_MAX"] = e(round(max(trap.values())), str(round(max(trap.values()))), ROBOT, "settings.<setting>.nearest_to_gripper.audit_sound.trap.wrong_grasp.per_100 (max)")
    n["WRONG_GRASP_TRAPS_RANGE"] = e([round(v) for v in trap.values()], span(list(trap.values())), ROBOT, "settings.<setting>.nearest_to_gripper.audit_sound.trap.wrong_grasp.per_100")
    n["WRONG_GRASP_BY_MODEL"] = e([{"setting": k, "label": LABELS[k], "all": round(allp[k]), "trap": round(trap[k])} for k in V1_SETTINGS], "", ROBOT, "settings.<setting>.nearest_to_gripper.audit_sound.{all,trap}.wrong_grasp.per_100")
    # ---- chapter 4: the funnel, the gates, the baseline, the twin, the audit ----
    tiles = load(REPORT)["tiles"]
    fz = load(FROZEN)
    n["CANDIDATES"] = e(tiles["candidates"], f"{tiles['candidates']:,}", REPORT, "tiles.candidates")
    n["SHIPPED"] = e(fz["tasks"]["manifest"], f"{fz['tasks']['manifest']:,}", FROZEN, "tasks.manifest")
    g = fz["gates"]
    n["REACHED_GATES"] = e(g["G1"]["run"], f"{g['G1']['run']:,}", FROZEN, "gates.G1.run")
    funnel = {row[2]: row[1] for row in _media_pack_funnel()}
    passed_all = funnel["passed G1 to G4, G7"]
    n["PASSED_GATES"] = e(passed_all, f"{passed_all:,}", "scripts/make_media_pack.py", "FUNNEL (from docs/VALIDATION.md, FROZEN.json and validate_report.json)")
    n["TWIN_TASKS"] = e(g["G6"]["pass"], f"{g['G6']['pass']:,}", FROZEN, "gates.G6.pass")
    n["WITH_TWINS"] = e(funnel["with G6 twins"], f"{funnel['with G6 twins']:,}", "scripts/make_media_pack.py", "FUNNEL")
    n["GATES"] = e({k: {"run": v["run"], "pass": v["pass"], "rate": v["pass_rate"]} for k, v in g.items()}, "", FROZEN, "gates")
    n["TWIN_PAIRS"] = e(int(d["TWIN_PAIRS"]), d["TWIN_PAIRS"], FINDINGS, "twin_flip.pairs_total")
    n["TWIN_BOTH_SPAN"] = e(d["TWIN_BOTH_SPAN"], d["TWIN_BOTH_SPAN"], FINDINGS, "twin_flip.models.<setting>.both_right.share")
    if (ROOT / BLIND).is_file() and (ROOT / PRIOR).is_file():
        b, p = load(BLIND), load(PRIOR)
        n["BLIND_NO_IMAGE"] = e(pct(b["accuracy"]), f"{pct(b['accuracy'])}%", BLIND, "accuracy")
        n["BLIND_PRIOR"] = e(pct(p["after"]["accuracy"]), f"{pct(p['after']['accuracy'])}%", PRIOR, "after.accuracy")
    h = load(HUMAN)["splits"]["all"]
    n["AUDIT_ANSWERED"] = e(h["human"]["n"], str(h["human"]["n"]), HUMAN, "splits.all.human.n")
    n["AUDIT_SAMPLED"] = e(fz["audit"]["tasks"], str(fz["audit"]["tasks"]), FROZEN, "audit.tasks")
    n["AUDIT_HUMAN"] = e(pct(h["human"]["accuracy"]), f"{pct(h['human']['accuracy'])}%", HUMAN, "splits.all.human.accuracy")
    accs = {k: h["models"][k]["accuracy"] for k in V1_SETTINGS}
    n["AUDIT_MODELS_SPAN"] = e([pct(v) for v in accs.values()], span([100 * v for v in accs.values()], "%"), HUMAN, "splits.all.models.<setting>.accuracy")
    n["AUDIT_BY_MODEL"] = e([{"setting": k, "label": LABELS[k], "accuracy": pct(accs[k])} for k in V1_SETTINGS], "", HUMAN, "splits.all.models.<setting>.accuracy")
    # ---- chapter 5: the dials ----
    n["HIDDEN_COST"] = e(d["HIDDEN_COST"], d["HIDDEN_COST"], FINDINGS, "breaking_point.axes.visible.models.<setting>.last_minus_first.adjusted")
    n["HARSH_COST"] = e(d["HARSH_COST_SONNET_OPUS"], d["HARSH_COST_SONNET_OPUS"], FINDINGS, "breaking_point.axes.camera.models.<setting>.vs_first.harsh.adjusted (Sonnet and Opus)")
    curves = {}
    for axis, ax in f["breaking_point"]["axes"].items():
        curves[axis] = {"title": ax.get("title"), "bins": ax.get("bins"),
                        "models": {k: [{"bin": b["bin"], "accuracy": pct(b["accuracy"]), "ci95": [pct(x) for x in b["ci95"]]} for b in ax["models"][k]["adjusted"]] for k in V1_SETTINGS}}  # fmt: skip
    n["DIAL_CURVES"] = e(curves, "", FINDINGS, "breaking_point.axes.{visible,camera,objects}.models.<setting>.adjusted")
    # ---- chapter 6: the hunt ----
    hu = load(HUNT)
    n["HUNT_CANDIDATES"] = e(hu["screen"]["candidates"], f"{hu['screen']['candidates']:,}", HUNT, "screen.candidates")
    n["HUNT_KEPT"] = e(hu["screen"]["kept"], str(hu["screen"]["kept"]), HUNT, "screen.kept")
    n["HUNT_VALIDATED"] = e(hu["funnel"]["scene_status"]["validated"], str(hu["funnel"]["scene_status"]["validated"]), HUNT, "funnel.scene_status.validated")
    n["HUNT_SHIPPED"] = e(hu["funnel"]["balance"]["kept"], f"{hu['funnel']['balance']['kept']:,}", HUNT, "funnel.balance.kept")
    y1, yh = hu["yield"]["v1"]["traps_per_rendered_scene"], hu["yield"]["v1_hard"]["traps_per_rendered_scene"]
    n["YIELD_V1"] = e(round(y1, 1), f"{y1:.1f}", HUNT, "yield.v1.traps_per_rendered_scene")
    n["YIELD_HARD"] = e(round(yh, 1), f"{yh:.1f}", HUNT, "yield.v1_hard.traps_per_rendered_scene")
    n["HUNT_YIELD"] = e(round(yh / y1, 1), f"{yh / y1:.1f}", HUNT, "yield.v1_hard / yield.v1 traps_per_rendered_scene")
    acc = hu["accuracy"]["sound"]["settings"]
    ntg = [100 * acc[k]["v1_hard"]["trap_by_family"]["nearest_to_gripper"]["accuracy"] for k in HARD_SETTINGS]
    n["HUNT_NTG_RANGE"] = e([round(v) for v in ntg], span(ntg, "%"), HUNT, "accuracy.sound.settings.<setting>.v1_hard.trap_by_family.nearest_to_gripper.accuracy")
    n["HUNT_PREDICTION"] = e([{"setting": k, "label": LABELS[k], "predicted": pct(acc[k]["prediction"]["predicted_trap_accuracy"]), "predicted_ci95": [pct(x) for x in acc[k]["prediction"]["predicted_ci95"]], "observed": pct(acc[k]["prediction"]["observed_trap_accuracy"]), "inside": acc[k]["prediction"]["observed_inside_predicted_interval"]} for k in HARD_SETTINGS], "", HUNT, "accuracy.sound.settings.<setting>.prediction")  # fmt: skip
    pt = hu["prediction_timing"]
    ca, fb = datetime.fromisoformat(pt["committed_at"]), datetime.fromisoformat(pt["first_batch_at"])
    n["HUNT_DATE"] = e(ca.date().isoformat(), f"{ca.day} {ca:%B %Y}", HUNT, "prediction_timing.committed_at")
    n["PREDICTION_COMMITTED"] = e(pt["committed_at"], f"{ca:%H:%M:%S}", HUNT, "prediction_timing.committed_at")
    n["PREDICTION_FIRST_BATCH"] = e(pt["first_batch_at"], f"{fb:%H:%M:%S}", HUNT, "prediction_timing.first_batch_at")
    n["HUNT_SETTINGS"] = e(len(HARD_SETTINGS), "three", HUNT, "answers.settings")
    # ---- chapter 7: the real table ----
    rl = load(REAL)
    n["REAL_GAP"] = e(rl["tape_question"]["spot_gap_cm"], f"{rl['tape_question']['spot_gap_cm']:.1f}", REAL, "tape_question.spot_gap_cm")
    n["REAL_TAPE"] = e(rl["tape_question"]["tape_cm"], f"{rl['tape_question']['tape_cm']:.1f}", REAL, "tape_question.tape_cm")
    ph = sum(v["photo"] for v in rl["right_of"].values())
    rn = sum(v["render"] for v in rl["right_of"].values())
    of = sum(v["of"] for v in rl["right_of"].values())
    n["REAL_PHOTO_RIGHT"] = e(ph, f"{ph} of {of}", REAL, "right_of.<setting>.photo (sum)")
    n["REAL_RENDER_RIGHT"] = e(rn, f"{rn} of {of}", REAL, "right_of.<setting>.render (sum)")
    n["REAL_OBJECTS"] = e({k: {"name": v["name"], "planned_cm": v["planned_cm"], "measured_cm": v["measured_cm"], "offset_cm": v["offset_cm"]} for k, v in rl["objects"].items()}, "", REAL, "objects.<id>")
    offs = [v["offset_cm"] for v in rl["objects"].values()]
    n["REAL_MOVES"] = e([min(offs), max(offs)], f"{min(offs):.1f} to {max(offs):.1f}", REAL, "objects.<id>.offset_cm")
    # ---- chapter 8: the rerun ----
    rr = load(RERUN)["counts"]
    n["RERUN_SCENES"] = e(rr["scene_files"], str(rr["scene_files"]), RERUN, "counts.scene_files")
    n["RERUN_IMAGES"] = e(rr["masks_depth"], str(rr["masks_depth"]), RERUN, "counts.masks_depth")
    n["RERUN_TASKS"] = e(rr["task_ids"], str(rr["task_ids"]), RERUN, "counts.task_ids")
    # ---- site-wide ----
    n["V1_SETTINGS"] = e(len(V1_SETTINGS), "four", FINDINGS, "models (four settings)")
    n["FAMILIES"] = e(tiles["families"], str(tiles["families"]), REPORT, "tiles.families")
    n["CAMERAS"] = e(tiles["rigs"], str(tiles["rigs"]), REPORT, "tiles.rigs")
    return n


def _media_pack_funnel() -> list[tuple]:
    src = (ROOT / "scripts/make_media_pack.py").read_text()
    # read the FUNNEL literal without importing the module (it imports image libraries)
    start = src.index("FUNNEL = [")
    end = src.index("]\n", start) + 1
    ns: dict[str, Any] = {}
    exec(src[start:end], ns)  # noqa: S102 -- our own file, a literal list
    return ns["FUNNEL"]


def lane_modules(prefix: str) -> list[Any]:
    mods = []
    for p in sorted((ROOT / "scripts/site").glob(f"{prefix}_*.py")):
        spec = importlib.util.spec_from_file_location(p.stem, p)
        assert spec and spec.loader
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        mods.append(m)
    return mods


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--numbers", action="store_true", help="numbers only, no media")
    a = ap.parse_args()
    nums = core()
    for m in lane_modules("numbers"):
        extra = m.entries()
        clash = set(extra) & set(nums)
        if clash:
            raise SystemExit(f"{m.__name__}: tokens already defined: {sorted(clash)}")
        nums.update(extra)
    for k, v in nums.items():
        if not v.get("source") or not v.get("key"):
            raise SystemExit(f"{k}: no source")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "numbers.json").write_text(json.dumps(dict(sorted(nums.items())), indent=1, ensure_ascii=False) + "\n")
    print(f"{OUT / 'numbers.json'}: {len(nums)} entries")
    if not a.numbers:
        media = OUT / "media"
        media.mkdir(parents=True, exist_ok=True)
        for m in lane_modules("media"):
            m.build(media)
            print(f"media: {m.__name__}")


if __name__ == "__main__":
    main()
