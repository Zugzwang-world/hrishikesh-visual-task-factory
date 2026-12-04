# ruff: noqa: E501  (source keys read better unwrapped)
"""Lane D (under the hood): counts the diagrams need that scripts/site_data.py does not build.

Every entry is {"value", "text", "source", "key"}, read from a committed file. Where a count is the
difference of two counts that the files hold (a drop between two funnel steps), the key says so.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
FROZEN = "docs/reports/v1/FROZEN.json"
REPORT = "docs/reports/v1/report_data.json"
HUMAN = "docs/reports/v1/human_vs_models.json"
ROBUST = "docs/reports/v1/audit_robustness.json"
HUNT = "docs/reports/improvements/hunt.json"
REAL = "docs/reports/improvements/real_h1.json"
RERUN = "docs/reports/improvements/rerun_reference.json"
FINDINGS = "docs/reports/v1/findings.json"
MEDIA = "scripts/make_media_pack.py"


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text())


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {"value": value, "text": text if text is not None else str(value), "source": source, "key": key}


def c(n: int) -> str:
    return f"{n:,}"


def _funnel() -> dict[str, int]:
    src = (ROOT / MEDIA).read_text()
    start = src.index("FUNNEL = [")
    end = src.index("]\n", start) + 1
    ns: dict[str, Any] = {}
    exec(src[start:end], ns)  # noqa: S102 -- our own file, a literal list
    return {row[2]: row[1] for row in ns["FUNNEL"]}


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    fz = load(FROZEN)
    tiles = load(REPORT)["tiles"]
    fu = _funnel()
    g = fz["gates"]

    # ---- the v1 run: scenes ----
    st = fz["scene_status"]
    n["HOOD_SCENES_GENERATED"] = e(tiles["scenes"], c(tiles["scenes"]), REPORT, "tiles.scenes")
    v1 = sum(st.values())
    n["HOOD_SCENES_V1"] = e(v1, c(v1), FROZEN, "scene_status (sum: validated + settle + validation_failed)")
    n["HOOD_SCENES_VALIDATED"] = e(st["validated"], c(st["validated"]), FROZEN, "scene_status.validated")
    n["HOOD_SCENES_SETTLE"] = e(st["settle"], c(st["settle"]), FROZEN, "scene_status.settle")
    n["HOOD_BLENDER"] = e(fz["versions"]["blender"], ".".join(fz["versions"]["blender"].split(".")[:2]), FROZEN, "versions.blender")
    rig = fz["tasks"]["by_rig"]
    n["HOOD_SHIPPED_BY_RIG"] = e(rig, ", ".join(f"{k} {c(v)}" for k, v in rig.items()), FROZEN, "tasks.by_rig")

    # ---- the v1 funnel: drops between steps ----
    cand, reached, passed, twins, shipped = (fu["candidate questions"], fu["reached the gates"], fu["passed G1 to G4, G7"], fu["with G6 twins"], fu["shipped (frozen v1)"])
    n["HOOD_COMPILE_DROPPED"] = e(cand - reached, c(cand - reached), MEDIA, "FUNNEL: candidate questions - reached the gates")
    n["HOOD_GATE_REJECTED"] = e(reached - passed, c(reached - passed), MEDIA, "FUNNEL: reached the gates - passed G1 to G4, G7")
    n["HOOD_G5_DROPPED"] = e(twins - shipped, c(twins - shipped), MEDIA, "FUNNEL: with G6 twins - shipped (frozen v1)")
    n["HOOD_DROPS_LOGGED"] = e(tiles["rejected"], c(tiles["rejected"]), REPORT, "tiles.rejected")
    for k in ("G2", "G3", "G4"):
        r = g[k]["run"] - g[k]["pass"]
        n[f"HOOD_{k}_REJECTED"] = e(r, c(r), FROZEN, f"gates.{k}.run - gates.{k}.pass")
    shipped_pct = round(100 * shipped / cand)
    n["HOOD_SHIPPED_SHARE"] = e(shipped_pct, f"{shipped_pct}%", MEDIA, "FUNNEL: shipped / candidate questions")

    # ---- the audit's loop ----
    h = load(HUMAN)
    labels = h["labels"]["summary"]
    tot: dict[str, int] = {}
    for row in labels.values():
        for k, v in row.items():
            tot[k] = tot.get(k, 0) + v
    n["HOOD_AUDIT_OUR_BUG"] = e(tot.get("our_bug", 0), str(tot.get("our_bug", 0)), HUMAN, "labels.summary.<kind>.our_bug (sum)")
    n["HOOD_AUDIT_AMBIGUOUS"] = e(tot.get("ambiguous", 0), str(tot.get("ambiguous", 0)), HUMAN, "labels.summary.<kind>.ambiguous (sum)")
    n["HOOD_AUDIT_HUMAN_ERROR"] = e(tot.get("human_error", 0), str(tot.get("human_error", 0)), HUMAN, "labels.summary.<kind>.human_error (sum)")
    n["HOOD_AUDIT_CANT_TELL"] = e(h["cant_tell"]["n"], str(h["cant_tell"]["n"]), HUMAN, "cant_tell.n")
    rb = load(ROBUST)
    bugs = [k for k, v in rb["patterns"].items() if v.get("kind") == "bug"]
    n["HOOD_AUDIT_BUGS"] = e(len(bugs), {1: "one", 2: "two", 3: "three"}.get(len(bugs), str(len(bugs))), ROBUST, "patterns.<id>.kind == bug (count)")
    n["HOOD_AUDIT_BUG_NAMES"] = e({k: rb["patterns"][k]["why"] for k in bugs}, "", ROBUST, "patterns.<id>.why (bugs)")
    bo = rb["bugs_only"]
    n["HOOD_BUG_TASKS"] = e(bo["v1_tasks"], c(bo["v1_tasks"]), ROBUST, "bugs_only.v1_tasks")
    n["HOOD_BUG_SHARE"] = e(round(100 * bo["v1_share"], 1), f"{100 * bo['v1_share']:.1f}%", ROBUST, "bugs_only.v1_share")
    gw = bo["gap_without"]
    gaps = [round(100 * v["gap"]["points"]) for v in gw.values()]
    n["HOOD_GAP_WITHOUT_BUGS"] = e(gaps, f"{min(gaps)} to {max(gaps)}", ROBUST, "bugs_only.gap_without.<setting>.gap.points")

    # ---- the hunt's own funnel ----
    hu = load(HUNT)
    sc, fn = hu["screen"], hu["funnel"]
    n["HOOD_HUNT_WITH_TRAP"] = e(sc["with_trap"], c(sc["with_trap"]), HUNT, "screen.with_trap")
    n["HOOD_HUNT_PINNED"] = e(sc["traps_pinned"], c(sc["traps_pinned"]), HUNT, "screen.traps_pinned")
    n["HOOD_HUNT_RENDERED"] = e(fn["scenes_rendered"], c(fn["scenes_rendered"]), HUNT, "funnel.scenes_rendered")
    n["HOOD_HUNT_SETTLE"] = e(fn["scene_status"]["settle"], c(fn["scene_status"]["settle"]), HUNT, "funnel.scene_status.settle")
    n["HOOD_HUNT_QUESTIONS"] = e(fn["candidate_questions"], c(fn["candidate_questions"]), HUNT, "funnel.candidate_questions")
    n["HOOD_HUNT_REACHED"] = e(fn["reached_gates"], c(fn["reached_gates"]), HUNT, "funnel.reached_gates")
    n["HOOD_HUNT_PASSED"] = e(fn["passed_g1_g4_g7"], c(fn["passed_g1_g4_g7"]), HUNT, "funnel.passed_g1_g4_g7")
    n["HOOD_HUNT_TWINS"] = e(fn["twin_tasks"], c(fn["twin_tasks"]), HUNT, "funnel.twin_tasks")
    n["HOOD_HUNT_BALANCE_DROPPED"] = e(fn["balance"]["dropped"], c(fn["balance"]["dropped"]), HUNT, "funnel.balance.dropped")
    ps = hu["pinned_shipped"]
    n["HOOD_HUNT_PINNED_SHIPPED"] = e(ps["shipped"], c(ps["shipped"]), HUNT, "pinned_shipped.shipped")
    n["HOOD_HUNT_STILL_TRAP"] = e(ps["shipped_still_a_trap"], c(ps["shipped_still_a_trap"]), HUNT, "pinned_shipped.shipped_still_a_trap")
    n["HOOD_HUNT_MAX_PER_CAMERA"] = e(sc["rules"]["max_per_camera"], str(sc["rules"]["max_per_camera"]), HUNT, "screen.rules.max_per_camera")
    pt = hu["prediction_timing"]
    made, ca, fb = (datetime.fromisoformat(pt[k]) for k in ("made_at", "committed_at", "first_batch_at"))
    n["HOOD_PREDICTION_MADE"] = e(pt["made_at"], f"{made:%H:%M:%S}", HUNT, "prediction_timing.made_at")
    lead = int((fb - ca).total_seconds())
    n["HOOD_PREDICTION_LEAD_S"] = e(lead, str(lead), HUNT, "prediction_timing.first_batch_at - committed_at (seconds)")
    n["HOOD_PREDICTION_COMMIT"] = e(pt["commit"], pt["commit"], HUNT, "prediction_timing.commit")
    return n


if __name__ == "__main__":
    for k, v in entries().items():
        print(k, "|", v["text"] or json.dumps(v["value"])[:80])
