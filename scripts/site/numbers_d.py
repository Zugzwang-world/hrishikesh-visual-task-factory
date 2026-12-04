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
    return {
        "value": value,
        "text": text if text is not None else str(value),
        "source": source,
        "key": key,
    }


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
    n["HOOD_SCENES_V1"] = e(
        v1, c(v1), FROZEN, "scene_status (sum: validated + settle + validation_failed)"
    )
    n["HOOD_SCENES_VALIDATED"] = e(
        st["validated"], c(st["validated"]), FROZEN, "scene_status.validated"
    )
    n["HOOD_SCENES_SETTLE"] = e(st["settle"], c(st["settle"]), FROZEN, "scene_status.settle")
    n["HOOD_BLENDER"] = e(
        fz["versions"]["blender"],
        ".".join(fz["versions"]["blender"].split(".")[:2]),
        FROZEN,
        "versions.blender",
    )
    rig = fz["tasks"]["by_rig"]
    n["HOOD_SHIPPED_BY_RIG"] = e(
        rig, ", ".join(f"{k} {c(v)}" for k, v in rig.items()), FROZEN, "tasks.by_rig"
    )

    # ---- the v1 funnel: drops between steps ----
    cand, reached, passed, twins, shipped = (
        fu["candidate questions"],
        fu["reached the gates"],
        fu["passed G1 to G4, G7"],
        fu["with G6 twins"],
        fu["shipped (frozen v1)"],
    )
    n["HOOD_COMPILE_DROPPED"] = e(
        cand - reached, c(cand - reached), MEDIA, "FUNNEL: candidate questions - reached the gates"
    )
    n["HOOD_GATE_REJECTED"] = e(
        reached - passed,
        c(reached - passed),
        MEDIA,
        "FUNNEL: reached the gates - passed G1 to G4, G7",
    )
    n["HOOD_G5_DROPPED"] = e(
        twins - shipped, c(twins - shipped), MEDIA, "FUNNEL: with G6 twins - shipped (frozen v1)"
    )
    n["HOOD_DROPS_LOGGED"] = e(tiles["rejected"], c(tiles["rejected"]), REPORT, "tiles.rejected")
    # G2 is the first pixel gate, so its failures are exactly its rejections (docs/VALIDATION.md: 167);
    # G3's and G4's run - pass overlap G2's, so they are not rejection counts and are not built here
    r = g["G2"]["run"] - g["G2"]["pass"]
    n["HOOD_G2_REJECTED"] = e(r, c(r), FROZEN, "gates.G2.run - gates.G2.pass")
    shipped_pct = round(100 * shipped / cand)
    n["HOOD_SHIPPED_SHARE"] = e(
        shipped_pct, f"{shipped_pct}%", MEDIA, "FUNNEL: shipped / candidate questions"
    )

    # ---- the audit's loop ----
    h = load(HUMAN)
    labels = h["labels"]["summary"]
    tot: dict[str, int] = {}
    for row in labels.values():
        for k, v in row.items():
            tot[k] = tot.get(k, 0) + v
    n["HOOD_AUDIT_OUR_BUG"] = e(
        tot.get("our_bug", 0),
        str(tot.get("our_bug", 0)),
        HUMAN,
        "labels.summary.<kind>.our_bug (sum)",
    )
    n["HOOD_AUDIT_AMBIGUOUS"] = e(
        tot.get("ambiguous", 0),
        str(tot.get("ambiguous", 0)),
        HUMAN,
        "labels.summary.<kind>.ambiguous (sum)",
    )
    n["HOOD_AUDIT_HUMAN_ERROR"] = e(
        tot.get("human_error", 0),
        str(tot.get("human_error", 0)),
        HUMAN,
        "labels.summary.<kind>.human_error (sum)",
    )
    n["HOOD_AUDIT_CANT_TELL"] = e(
        h["cant_tell"]["n"], str(h["cant_tell"]["n"]), HUMAN, "cant_tell.n"
    )
    rb = load(ROBUST)
    bugs = [k for k, v in rb["patterns"].items() if v.get("kind") == "bug"]
    n["HOOD_AUDIT_BUGS"] = e(
        len(bugs),
        {1: "one", 2: "two", 3: "three"}.get(len(bugs), str(len(bugs))),
        ROBUST,
        "patterns.<id>.kind == bug (count)",
    )
    n["HOOD_AUDIT_BUG_NAMES"] = e(
        {k: rb["patterns"][k]["why"] for k in bugs}, "", ROBUST, "patterns.<id>.why (bugs)"
    )
    bo = rb["bugs_only"]
    n["HOOD_BUG_TASKS"] = e(bo["v1_tasks"], c(bo["v1_tasks"]), ROBUST, "bugs_only.v1_tasks")
    n["HOOD_BUG_SHARE"] = e(
        round(100 * bo["v1_share"], 1), f"{100 * bo['v1_share']:.1f}%", ROBUST, "bugs_only.v1_share"
    )
    gw = bo["gap_without"]
    gaps = [round(100 * v["gap"]["points"]) for v in gw.values()]
    n["HOOD_GAP_WITHOUT_BUGS"] = e(
        gaps, f"{min(gaps)} to {max(gaps)}", ROBUST, "bugs_only.gap_without.<setting>.gap.points"
    )

    # ---- the hunt's own funnel ----
    hu = load(HUNT)
    sc, fn = hu["screen"], hu["funnel"]
    n["HOOD_HUNT_WITH_TRAP"] = e(sc["with_trap"], c(sc["with_trap"]), HUNT, "screen.with_trap")
    n["HOOD_HUNT_PINNED"] = e(
        sc["traps_pinned"], c(sc["traps_pinned"]), HUNT, "screen.traps_pinned"
    )
    n["HOOD_HUNT_RENDERED"] = e(
        fn["scenes_rendered"], c(fn["scenes_rendered"]), HUNT, "funnel.scenes_rendered"
    )
    n["HOOD_HUNT_SETTLE"] = e(
        fn["scene_status"]["settle"],
        c(fn["scene_status"]["settle"]),
        HUNT,
        "funnel.scene_status.settle",
    )
    n["HOOD_HUNT_QUESTIONS"] = e(
        fn["candidate_questions"], c(fn["candidate_questions"]), HUNT, "funnel.candidate_questions"
    )
    n["HOOD_HUNT_REACHED"] = e(
        fn["reached_gates"], c(fn["reached_gates"]), HUNT, "funnel.reached_gates"
    )
    n["HOOD_HUNT_PASSED"] = e(
        fn["passed_g1_g4_g7"], c(fn["passed_g1_g4_g7"]), HUNT, "funnel.passed_g1_g4_g7"
    )
    n["HOOD_HUNT_TWINS"] = e(fn["twin_tasks"], c(fn["twin_tasks"]), HUNT, "funnel.twin_tasks")
    n["HOOD_HUNT_BALANCE_DROPPED"] = e(
        fn["balance"]["dropped"], c(fn["balance"]["dropped"]), HUNT, "funnel.balance.dropped"
    )
    ps = hu["pinned_shipped"]
    n["HOOD_HUNT_PINNED_SHIPPED"] = e(
        ps["shipped"], c(ps["shipped"]), HUNT, "pinned_shipped.shipped"
    )
    n["HOOD_HUNT_STILL_TRAP"] = e(
        ps["shipped_still_a_trap"],
        c(ps["shipped_still_a_trap"]),
        HUNT,
        "pinned_shipped.shipped_still_a_trap",
    )
    n["HOOD_HUNT_MAX_PER_CAMERA"] = e(
        sc["rules"]["max_per_camera"],
        str(sc["rules"]["max_per_camera"]),
        HUNT,
        "screen.rules.max_per_camera",
    )
    pt = hu["prediction_timing"]
    made, ca, fb = (
        datetime.fromisoformat(pt[k]) for k in ("made_at", "committed_at", "first_batch_at")
    )
    n["HOOD_PREDICTION_MADE"] = e(
        pt["made_at"], f"{made:%H:%M:%S}", HUNT, "prediction_timing.made_at"
    )
    lead = int((fb - ca).total_seconds())
    n["HOOD_PREDICTION_LEAD_S"] = e(
        lead, str(lead), HUNT, "prediction_timing.first_batch_at - committed_at (seconds)"
    )
    n["HOOD_PREDICTION_COMMIT"] = e(pt["commit"], pt["commit"], HUNT, "prediction_timing.commit")

    n.update(_h1())
    n.update(_h2_h5())
    n.update(_h7())
    n.update(_h8())
    return n


H1_TASK = "t08138724d906efd6"


def _h1() -> dict[str, dict[str, Any]]:
    """Chapter 1's trap: the program's own trace (G1), G2's pixel recomputation and G4's margins."""
    rel = f"out/v1/tasks/{H1_TASK}/task.json"
    if (ROOT / rel).is_file():
        task = load(rel)
    else:
        rel = "web/public/data/scene_0103/scene.json"
        if not (ROOT / rel).is_file():
            return {}
        task = next(t for t in load(rel)["tasks"] if t["task_id"] == H1_TASK)
        rel = f"{rel} (tasks[task_id={H1_TASK}])"
    g = task["gates"]
    tr = g["G1"]["evidence"]["trace"]
    objs = [s for s in tr if "distance_m" in s]
    dec = next(s for s in tr if s.get("step") == "decision")
    sc = next(s for s in tr if s.get("step") == "shortcut")
    g2 = g["G2"]["evidence"]
    g4 = g["G4"]["evidence"]
    near = g2["detail"]["nearest_point_m"]
    cm = lambda m: round(100 * m, 1)  # noqa: E731
    k = "gates.G1.evidence.trace"
    n: dict[str, dict[str, Any]] = {}
    n["HOOD_H1_TRACE"] = e(
        {"truth": dec["nearest"], "shortcut": sc["object_id"], "runner_up": dec["runner_up"],
         "objects": [{"id": s["object_id"], "name": s["name"], "cm": cm(s["distance_m"]), "g2_cm": cm(near[s["object_id"]]) if s["object_id"] in near else None} for s in objs]},
        "", rel, f"{k}[object_id].distance_m; gates.G2.evidence.detail.nearest_point_m",
    )  # fmt: skip
    by = {s["object_id"]: s for s in objs}
    t, s = by[dec["nearest"]], by[sc["object_id"]]
    n["HOOD_H1_OBJECTS"] = e(len(objs), str(len(objs)), rel, f"{k} (objects measured)")
    n["HOOD_H1_TRUTH"] = e(t["name"], t["name"], rel, f"{k}[decision].nearest")
    n["HOOD_H1_SHORTCUT"] = e(s["name"], s["name"], rel, f"{k}[shortcut].object_id")
    n["HOOD_H1_TRUTH_CM"] = e(
        cm(t["distance_m"]), f"{cm(t['distance_m']):.1f}", rel, f"{k}[{t['object_id']}].distance_m"
    )
    n["HOOD_H1_SHORTCUT_CM"] = e(
        cm(s["distance_m"]), f"{cm(s['distance_m']):.1f}", rel, f"{k}[{s['object_id']}].distance_m"
    )
    n["HOOD_H1_RULE"] = e(sc["rule"], sc["rule"], rel, f"{k}[shortcut].rule")
    n["HOOD_H1_SHORTCUT_PX"] = e(
        round(sc["footprint_px_distance"], 1),
        f"{sc['footprint_px_distance']:.1f}",
        rel,
        f"{k}[shortcut].footprint_px_distance",
    )
    n["HOOD_H1_G2_TRUTH_CM"] = e(
        cm(near[t["object_id"]]),
        f"{cm(near[t['object_id']]):.1f}",
        rel,
        f"gates.G2.evidence.detail.nearest_point_m.{t['object_id']}",
    )
    n["HOOD_H1_G2_SHORTCUT_CM"] = e(
        cm(near[s["object_id"]]),
        f"{cm(near[s['object_id']]):.1f}",
        rel,
        f"gates.G2.evidence.detail.nearest_point_m.{s['object_id']}",
    )
    n["HOOD_H1_G2_AGREE"] = e(
        g2["agree"], "agrees" if g2["agree"] else "disagrees", rel, "gates.G2.evidence.agree"
    )
    n["HOOD_H1_MARGIN_CM"] = e(
        cm(g4["metric_margin_m"]),
        f"{cm(g4['metric_margin_m']):.1f}",
        rel,
        "gates.G4.evidence.metric_margin_m",
    )
    n["HOOD_H1_MARGIN_MIN_CM"] = e(
        cm(g4["metric_threshold_m"]),
        f"{cm(g4['metric_threshold_m']):.0f}",
        rel,
        "gates.G4.evidence.metric_threshold_m",
    )
    n["HOOD_H1_MARGIN_PX"] = e(
        round(g4["pixel_margin_px"], 1),
        f"{g4['pixel_margin_px']:.0f}",
        rel,
        "gates.G4.evidence.pixel_margin_px",
    )
    n["HOOD_H1_MARGIN_MIN_PX"] = e(
        g4["pixel_threshold_px"],
        f"{g4['pixel_threshold_px']:.0f}",
        rel,
        "gates.G4.evidence.pixel_threshold_px",
    )
    return n


def _h2_h5() -> dict[str, dict[str, Any]]:
    f = load(FINDINGS)
    n: dict[str, dict[str, Any]] = {}
    bs = f["bootstrap"]
    n["HOOD_BOOT_RESAMPLES"] = e(
        bs["resamples"], c(bs["resamples"]), FINDINGS, "bootstrap.resamples"
    )
    n["HOOD_BOOT_SCENES"] = e(
        f["scenes"],
        c(f["scenes"]) if isinstance(f["scenes"], int) else str(f["scenes"]),
        FINDINGS,
        "scenes",
    )
    lp = f["logit_pooled"]
    i = lp["columns"].index("conflict")
    n["HOOD_CONFLICT_LOGODDS"] = e(
        round(lp["coef"][i], 2),
        f"{lp['coef'][i]:.2f}".replace("-", "−"),
        FINDINGS,
        "logit_pooled.coef[conflict]",
    )
    n["HOOD_CONFLICT_SE"] = e(
        round(lp["se_cluster"][i], 2),
        f"{lp['se_cluster'][i]:.2f}",
        FINDINGS,
        "logit_pooled.se_cluster[conflict]",
    )
    n["HOOD_LOGIT_TERMS"] = e(
        [x for x in lp["columns"] if x != "intercept"], "", FINDINGS, "logit_pooled.columns"
    )
    rp = f["breaking_point"]["regression_pooled"]
    n["HOOD_REG_N"] = e(rp["n"], c(rp["n"]), FINDINGS, "breaking_point.regression_pooled.n")
    n["HOOD_REG_TERMS"] = e(
        {k: {"or": v["odds_ratio"], "ci95": v["or_ci95"]} for k, v in rp["terms"].items()},
        "",
        FINDINGS,
        "breaking_point.regression_pooled.terms.<term>.{odds_ratio,or_ci95}",
    )
    rc = load(ROBOT)["source"]
    n["HOOD_ROBOT_TASKS"] = e(
        rc["tasks_common"], c(rc["tasks_common"]), ROBOT, "source.tasks_common"
    )
    return n


ROBOT = "docs/reports/improvements/robot_cost.json"


def _h7() -> dict[str, dict[str, Any]]:
    r = load(REAL)
    n: dict[str, dict[str, Any]] = {}
    n["HOOD_REAL_MARKERS"] = e(
        len(r["pose"]["markers"]), str(len(r["pose"]["markers"])), REAL, "pose.markers (count)"
    )
    n["HOOD_REAL_POSE_PX"] = e(
        round(r["pose"]["reprojection_rms_px"], 2),
        f"{r['pose']['reprojection_rms_px']:.2f}",
        REAL,
        "pose.reprojection_rms_px",
    )
    n["HOOD_REAL_G8_PLANNED"] = e(
        r["g8_planned"]["passed"], r["g8_planned"]["reason"], REAL, "g8_planned.{passed,reason}"
    )
    ap = r["g8_as_placed"]
    n["HOOD_REAL_G8_AS_PLACED"] = e(
        ap, "passed" if ap["passed"] else "failed", REAL, "g8_as_placed"
    )
    n["HOOD_REAL_SCREENED"] = e(
        r["questions_screened"], str(r["questions_screened"]), REAL, "questions_screened"
    )
    tq = r["tape_question"]
    n["HOOD_REAL_SPARE"] = e(
        tq["spare_cm"], f"{tq['spare_cm']:.1f}", REAL, "tape_question.spare_cm"
    )
    n["HOOD_REAL_SPARE_NEEDED"] = e(
        tq["yes_needs_spare_cm"],
        f"{tq['yes_needs_spare_cm']:.0f}",
        REAL,
        "tape_question.yes_needs_spare_cm",
    )
    n["HOOD_REAL_QUESTIONS"] = e(len(r["tasks"]), str(len(r["tasks"])), REAL, "tasks (count)")
    pr = r["preregistered"]
    n["HOOD_REAL_PREREG"] = e(
        pr, f"{pr['time'][11:19]} ({pr['commit']})", REAL, "preregistered.{time,commit}"
    )
    return n


def _h8() -> dict[str, dict[str, Any]]:
    import re

    rel = "docs/reports/improvements/rerun.md"
    src = (ROOT / rel).read_text()
    sec = src[src.index("| Truth | Linux against the Mac |") :]
    rows = []
    for line in sec.splitlines()[2:]:
        if not line.startswith("|"):
            break
        a, b = (x.strip().replace("**", "") for x in line.strip("|").split("|"))
        m = re.match(r"(\w+) \((\d+) of (\d+)", b)
        if m:
            rows.append(
                {"what": a, "verdict": m.group(1), "n": int(m.group(2)), "of": int(m.group(3))}
            )
    n: dict[str, dict[str, Any]] = {}
    n["HOOD_RERUN_ROWS"] = e(rows, "", rel, "table: Truth | Linux against the Mac")
    ref = load(RERUN)["source"]
    n["HOOD_RERUN_MAC"] = e(ref["machine"], ref["machine"], RERUN, "source.machine")
    return n


if __name__ == "__main__":
    for k, v in entries().items():
        print(k, "|", v["text"] or json.dumps(v["value"])[:80])
