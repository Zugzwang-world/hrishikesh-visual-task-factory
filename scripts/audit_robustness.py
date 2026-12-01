"""Does the headline survive the audit's systematic patterns? (VTF-08 Phase 2, step 5.)

The founder's blind audit found causes that repeat: two bugs (an object the question needs is
mostly outside the picture; a free-space "no" although the item fits beside the object in the
way), wording a person can read two ways, and names a person cannot match to what they see.
Each pattern below is a rule on the task file and the scene file, so it finds every v1 task
that shares it, not only the audited ones. For each pattern, and for all of them together, this
counts the v1 tasks that share it (all 3,181, and the 1,567 the models answered), then
recomputes the headline shortcut gap (accuracy when the 2D shortcut agrees minus when it
conflicts) with those tasks left out, per Claude setting, with the same scene bootstrap as
findings.md.

  uv run python scripts/audit_robustness.py --run out/v1

Writes docs/reports/v1/audit_robustness.json and .md. The in-frame share of every evidence object
that touches the image border (mesh ray cast on a frame three times wider) is cached in
docs/reports/v1/audit/frame_share.json; delete it to recompute (about 15 minutes).
Reads docs/reports/v1/audit/labels.json to say which audited tasks led to each pattern.
"""

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import shortcut_findings as sf  # noqa: E402

from vtf.core.io import read_index_png, read_scene, read_task  # noqa: E402
from vtf.core.layout import RunLayout  # noqa: E402
from vtf.eval.runner import manifest_rows  # noqa: E402
from vtf.validate.gates import g3_evidence_visible as g3  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "docs/reports/v1/audit/labels.json"
FRAME_SHARE = ROOT / "docs/reports/v1/audit/frame_share.json"
WIDE = 3  # the frame-share ray cast covers a frame this many times wider and taller
CONE_EDGE_DEG = 20.0  # relation answers this far or more off the asked direction
ZONE_NEAR_M = 0.03  # reachability: an object centre this close to the zone boundary


# --- helpers ----------------------------------------------------------------------------------


def wide_shares(scene: Any, cam_id: str, k: int = WIDE) -> dict[str, float]:
    """Share of each object's full silhouette inside the image: the scene's mesh ray cast on a
    k-times wider and taller frame with the same focal length in pixels and principal point."""
    from vtf.core.raycast import raycast

    cams = []
    for c in scene.cameras:
        if c.id == cam_id:
            w, h = c.resolution
            c = c.model_copy(
                update={"resolution": (w * k, h * k), "sensor_width_mm": c.sensor_width_mm * k}
            )
        cams.append(c)
    rc = raycast(scene.model_copy(update={"cameras": cams}), cam_id)
    x0, y0 = w * (k - 1) // 2, h * (k - 1) // 2
    out = {}
    for o in scene.objects:
        a = rc.amodal.get(o.pass_index)
        full = int(a.sum()) if a is not None else 0
        if full:
            out[o.id] = round(int(a[y0 : y0 + h, x0 : x0 + w].sum()) / full, 4)
    return out


class Ctx:
    """What the pattern rules may look at for one task."""

    def __init__(self, lay: RunLayout, task: Any, shares: dict[str, dict[str, float]]) -> None:
        self.task = task
        self.lay = lay.twin_layout() if "_twin_" in task.scene_id else lay
        self._scene = None
        self.shares = shares.get(f"{task.scene_id}|{task.camera_id}", {})

    @property
    def scene(self) -> Any:
        if self._scene is None:
            self._scene = read_scene(self.lay.render_dir(self.task.scene_id) / "scene.settled.json")
        return self._scene

    def g1_step(self, step: str) -> dict:
        g1 = self.task.gates["G1"]
        ev = g1.evidence if hasattr(g1, "evidence") else g1["evidence"]
        return next((s for s in ev.get("trace", []) if s.get("step") == step), {})


def named_categories(task: Any) -> set[str]:
    by_id = {o.id: o for o in task.scene_objects}
    by_name = {o.name: o for o in task.scene_objects}
    cats = {by_id[v].category for v in (task.program.params or {}).values()
            if isinstance(v, str) and v in by_id}  # fmt: skip
    cats |= {str(v) for k, v in (task.program.params or {}).items() if k == "category"}
    answers = task.answer if isinstance(task.answer, list) else [task.answer]
    cats |= {by_name[a].category for a in answers if isinstance(a, str) and a in by_name}
    return cats


# --- the patterns -----------------------------------------------------------------------------


def frame_cut(c: Ctx) -> bool:
    """Bug (G3): an evidence object's visible share of its FULL silhouette, counting the part
    outside the picture, is below G3's threshold (0.4; 0.15 for counted objects)."""
    t = c.task
    g = t.gates["G3"]
    objs = (g.evidence if hasattr(g, "evidence") else g["evidence"]).get("objects", {})
    for oid in t.evidence_object_ids:
        share = c.shares.get(oid)
        if share is None or oid not in objs:
            continue
        _, frac = g3.thresholds(t.family, t.program.params, oid)
        if objs[oid]["visible_fraction"] * share < frac:
            return True
    return False


def blocker_leaves_room(c: Ctx) -> bool:
    """Bug (free space): v1 said no because another object entered the corridor between a and b;
    the fixed program (programs 0.4.0) finds a spot between them where the item fits with 1 cm
    to spare and says yes, or calls it a near tie."""
    from vtf.core.program import ProgramReject
    from vtf.programs import run_program

    t = c.task
    if t.family != "free_space" or c.g1_step("decision").get("reason") != "blocked":
        return False
    try:
        now = run_program(t.program.name, t.program.params, c.scene, t.camera_id)
        return now.answer != t.answer
    except ProgramReject:
        return True


def centred_within(c: Ctx) -> bool:
    """Wording: "Which objects are centred within the <colour> reach zone?" reads as "placed at
    the zone's centre"; the program means "whose centre lies inside the zone"."""
    return c.task.template_id == "in_zone.p2"


def relation_cone_edge(c: Ctx) -> bool:
    """Wording: "directly to the left/right" with the answer 20 degrees or more off that line
    (the program accepts up to 30), so a farther object straight in line also fits."""
    d = c.task.difficulty or {}
    return c.task.family == "relation" and float(d.get("answer_angle_deg", 0)) >= CONE_EDGE_DEG


def can_tin(c: Ctx) -> bool:
    """Naming: the question or answer is about a can or a tin in a scene that has both; to a
    person a tin is a can."""
    cats = {o.category for o in c.scene.objects}
    return {"can", "tin"} <= cats and bool(named_categories(c.task) & {"can", "tin"})


def zone_boundary(c: Ctx) -> bool:
    """Image: a reachability answer hinges on an object centre within 3 cm of the zone boundary,
    under the 1.2 cm painted line, judged from a raised object."""
    d = c.task.difficulty or {}
    return c.task.family == "reachability" and float(d.get("margin_m", 1)) < ZONE_NEAR_M


def free_space_perspective(c: Ctx) -> bool:
    """Image: free space where the truth is yes but the picture's gap looks too small (the 2D
    shortcut says no), because tall objects lean into it; the camera cannot show the table gap."""
    t = c.task
    return t.family == "free_space" and t.shortcut_conflict is True and t.answer is True


def gripper_view_centre(c: Ctx) -> bool:
    """Wording: "which object is at the centre of the image" when the object under the centre
    point rests on or in another object that fills the frame's middle."""
    d = c.task.difficulty or {}
    return c.task.family == "gripper_view" and d.get("placement") not in (None, "table")


PATTERNS: dict[str, tuple[str, str, Callable[[Ctx], bool]]] = {
    "frame_cut": ("bug", "an object the question needs is mostly outside the picture",
                  frame_cut),
    "blocker_leaves_room": ("bug", "free space says no, but the item fits beside the object in "
                            "the way", blocker_leaves_room),
    "centred_within": ("wording", "'centred within the zone' (template in_zone.p2)",
                       centred_within),
    "relation_cone_edge": ("wording", "'directly left/right' answer 20 to 30 degrees off the "
                           "line", relation_cone_edge),
    "can_tin": ("naming", "a can or a tin, in a scene with both", can_tin),
    "zone_boundary": ("image", "a zone answer that hinges on a centre within 3 cm of the "
                      "boundary", zone_boundary),
    "free_space_perspective": ("image", "free space yes that looks like no (tall objects lean "
                               "into the gap)", free_space_perspective),
    "gripper_view_centre": ("wording", "'at the centre of the image' when the object sits on or "
                            "in another", gripper_view_centre),
}  # fmt: skip


# --- frame shares -----------------------------------------------------------------------------


def frame_shares(lay: RunLayout, tasks: dict[str, Any]) -> dict[str, dict[str, float]]:
    """In-frame share of every evidence object whose index pixels touch the image border."""
    if FRAME_SHARE.is_file():
        return json.loads(FRAME_SHARE.read_text())["shares"]
    todo: dict[str, set[str]] = {}
    for t in tasks.values():
        L = lay.twin_layout() if "_twin_" in t.scene_id else lay
        key = f"{t.scene_id}|{t.camera_id}"
        idx = read_index_png(L.render_dir(t.scene_id) / t.camera_id / "index.png")
        border = set(np.unique(np.concatenate([idx[0], idx[-1], idx[:, 0], idx[:, -1]])).tolist())
        scene = read_scene(L.render_dir(t.scene_id) / "scene.settled.json")
        pmap = {o.id: o.pass_index for o in scene.objects}
        touch = {o for o in t.evidence_object_ids if pmap.get(o) in border}
        if touch:
            todo.setdefault(key, set()).update(touch)
    shares = {}
    for i, key in enumerate(sorted(todo)):
        sid, cam = key.split("|")
        L = lay.twin_layout() if "_twin_" in sid else lay
        scene = read_scene(L.render_dir(sid) / "scene.settled.json")
        s = wide_shares(scene, cam)
        shares[key] = {o: s[o] for o in sorted(todo[key]) if o in s}
        if i % 25 == 0:
            print(f"  frame share {i + 1}/{len(todo)} {key}", flush=True)
    FRAME_SHARE.parent.mkdir(parents=True, exist_ok=True)
    FRAME_SHARE.write_text(json.dumps({
        "what": "share of each evidence object's full silhouette inside the image, for objects "
                f"touching the image border (mesh ray cast on a {WIDE}x wider frame); "
                "scripts/audit_robustness.py",
        "shares": shares}, indent=1) + "\n")  # fmt: skip
    return shares


# --- the gap without a set of tasks -----------------------------------------------------------


def gap_without(boot: sf.SceneBoot, rows_by: dict[str, list[dict]], drop: set[str]) -> dict:
    out = {}
    for key, rows in rows_by.items():
        acc = sf.accuracy_table(boot, [r for r in rows if r["task_id"] not in drop])
        bc = acc["by_conflict"]
        out[key] = {
            "no_conflict": {k: bc["no_conflict"][k] for k in ("n", "accuracy", "ci95")},
            "conflict": {k: bc["conflict"][k] for k in ("n", "accuracy", "ci95")},
            "gap": {"points": acc["gap"]["points"], "ci95": acc["gap"]["ci95"]},
            "_draws": acc["gap"]["_draws"],
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", default="docs/reports/v1")
    args = ap.parse_args()
    run = Path(args.run).resolve()
    lay = RunLayout(run)
    labels = json.loads(LABELS.read_text()).get("tasks", {}) if LABELS.is_file() else {}

    every = manifest_rows(run)
    tasks_all = {r.task_id: read_task(lay.root / r.path) for r in every}
    shares = frame_shares(lay, tasks_all)
    hits: dict[str, set[str]] = {name: set() for name in PATTERNS}
    for tid, task in tasks_all.items():
        c = Ctx(lay, task, shares)
        for name, (_, _, rule) in PATTERNS.items():
            if rule(c):
                hits[name].add(tid)

    ids = json.loads((run / "sweep" / "task_set.json").read_text())["task_ids"]
    tasks = sf.load_tasks(run, ids)
    rows_by = {k: rows for k, _, _ in sf.MODELS if (rows := sf.load_model(run, k, tasks))}
    common = set.intersection(*(set(r["task_id"] for r in rs) for rs in rows_by.values()))
    rows_by = {k: [r for r in rs if r["task_id"] in common] for k, rs in rows_by.items()}
    boot = sf.SceneBoot(sorted({t["cluster"] for t in tasks.values()}))
    base = gap_without(boot, rows_by, set())

    def entry(hit: set[str]) -> dict[str, Any]:
        in_eval = hit & common
        g = gap_without(boot, rows_by, hit)
        return {
            "v1_tasks": len(hit),
            "v1_share": round(len(hit) / len(every), 4),
            "eval_tasks": len(in_eval),
            "eval_spatial": sum(tasks[t]["conflict"] is not None for t in in_eval),
            "eval_conflict": sum(tasks[t]["conflict"] is True for t in in_eval),
            "gap_without": sf.strip(g),
            "gap_change": {
                k: {"points": round(g[k]["gap"]["points"] - base[k]["gap"]["points"], 4),
                    "ci95": sf.ci(g[k]["_draws"] - base[k]["_draws"])}
                for k in g
            },  # fmt: skip
        }

    result: dict[str, Any] = {
        "run": f"out/{run.name}",
        "v1_tasks": len(every),
        "eval_tasks": len(common),
        "baseline": sf.strip(base),
        "patterns": {},
    }
    for name, (kind, why, rule) in PATTERNS.items():
        audit = sorted(t for t, lab in labels.items() if name in lab.get("patterns", []))
        caught = [t for t in audit if t in hits[name]]
        result["patterns"][name] = {
            "kind": kind,
            "why": why,
            "rule": (rule.__doc__ or "").strip().replace("\n    ", " "),
            "audit_tasks": audit,
            "audit_tasks_caught_by_rule": caught,
            **entry(hits[name]),
            "task_ids": sorted(hits[name]),
        }
    union = set().union(*hits.values())
    bugs = set().union(*(hits[n] for n, (k, _, _) in PATTERNS.items() if k == "bug"))
    result["bugs_only"] = entry(bugs)
    result["all_patterns"] = entry(union)
    out_dir = Path(args.out)
    (out_dir / "audit_robustness.json").write_text(json.dumps(result, indent=1) + "\n")
    (out_dir / "audit_robustness.md").write_text(markdown(result))
    print(markdown(result))


def markdown(r: dict[str, Any]) -> str:
    lab = {k: f"{n} ({e})" for k, n, e in sf.MODELS}
    keys = list(r["baseline"])

    def gtxt(e: dict) -> str:
        c = e["gap"]["ci95"]
        return (
            f"{e['gap']['points'] * 100:.0f} ({c[0] * 100:.0f} to {c[1] * 100:.0f})"
            f" [{e['no_conflict']['accuracy'] * 100:.0f}% vs "
            f"{e['conflict']['accuracy'] * 100:.0f}%]"
        )

    def row(name: str, p: dict, audit: str) -> str:
        return (
            f"| {name} | {audit} | {p['v1_tasks']} ({p['v1_share'] * 100:.1f}%) | "
            f"{p['eval_tasks']} ({p['eval_spatial']}, {p['eval_conflict']}) | "
            + " | ".join(gtxt(p["gap_without"][k]) for k in keys)
            + " |"
        )

    b = r["baseline"]
    L = [
        "# Does the headline survive the audit's patterns?",
        "",
        "Generated by `scripts/audit_robustness.py` from the founder's blind audit "
        "([human_vs_models.md](human_vs_models.md), labels in "
        "[audit/labels.json](audit/labels.json)). "
        "Each cause the audit found more than once is written as a rule on the task and scene "
        "files, so it finds every v1 task that shares it, not only the audited ones. The "
        "headline shortcut gap (accuracy when the 2D shortcut agrees minus when it conflicts, "
        "points, 95% scene-bootstrap interval; the two accuracies in brackets) is recomputed with "
        f"those tasks left out of the {r['eval_tasks']} tasks every model answered. Only spatial "
        "tasks enter the gap, so a pattern in a non-spatial family cannot move it.",
        "",
        "| Pattern | Audit tasks (caught by the rule) | v1 tasks | "
        "Eval tasks (spatial, conflict) | "
        + " | ".join(lab[k] for k in keys)
        + " |",
        "| --- | --- | --- | --- | " + " | ".join("---" for _ in keys) + " |",
        f"| Headline, nothing left out | – | {r['v1_tasks']} | {r['eval_tasks']} | "
        + " | ".join(gtxt(b[k]) for k in keys)
        + " |",
    ]
    for p in r["patterns"].values():
        audit = f"{len(p['audit_tasks'])} ({len(p['audit_tasks_caught_by_rule'])})"
        L.append(row(f"{p['kind']}: {p['why']}", p, audit))
    L.append(row("**The two bugs together**", r["bugs_only"], "–"))
    L.append(row("**Every pattern together**", r["all_patterns"], "–"))
    L += ["", "Rules:", ""]
    for name, p in r["patterns"].items():
        L.append(f"- `{name}`: {p['rule']}")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
