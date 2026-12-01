"""What a wrong answer costs a robot (improvement sprint VTF-10, lane A).

Turns answers we already have into robot outcomes, by rule. Reads, and never writes, the
headline answers of frozen v1 (out/v1/sweep/<model>/results.jsonl: all four settings, the same
1,567 tasks) and their task packages, through the loaders in scripts/shortcut_findings.py.

  Nearest to the gripper (the gripper is sent to the named object):
    right pick       the answer is the true nearest object
    wrong grasp      the answer names another object in the image
    names no object  the scorer reads the answer, but it names no single object in the image
                     (an object that is not there, or a name two objects share)
    no usable answer the scorer cannot read the answer
  and, on trap tasks (shortcut_conflict true), the share of wrong grasps that go to the object
  nearest in the image (the task's 2D-shortcut answer, scored with the eval scorer).

  Free space ("would X fit in the gap"; the robot places when the answer is yes):
    collision         the truth is no, the answer is yes
    missed placement  the truth is yes, the answer is no
    no usable answer  the scorer cannot read the answer
    right call        the answer matches the truth

Every outcome is a rate per 100 decisions of the family, per setting, on all tasks of the
family and on trap tasks, with 95% intervals from the same scene bootstrap as findings.json
(2,000 resamples of whole scenes, seed 20261124).

Writes docs/reports/improvements/robot_cost.json (every number), robot_cost.md (definitions,
one table, three sentences) and docs/media/robot_cost.png (+ .svg).

Usage: uv run python scripts/robot_cost.py --run out/v1
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortcut_findings as sf  # noqa: E402

from vtf.core.vocab import resolve_object  # noqa: E402
from vtf.eval.scorer import extract_answer  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NEAREST, FREE = "nearest_to_gripper", "free_space"
NEAREST_OUTCOMES = ("right_pick", "wrong_grasp", "names_no_object", "no_usable_answer")
FREE_OUTCOMES = ("right_call", "collision", "missed_placement", "no_usable_answer")
NAMES = {
    "right_pick": "right pick",
    "wrong_grasp": "wrong grasp",
    "names_no_object": "names no object in the image",
    "no_usable_answer": "no usable answer",
    "right_call": "right call",
    "collision": "collision",
    "missed_placement": "missed placement",
}


def nearest_outcome(rec: dict, task) -> str:
    if rec["correct"]:
        return "right_pick"
    if not rec["parse_ok"] or rec.get("error"):
        return "no_usable_answer"
    try:
        value = extract_answer(rec["raw_response"])
    except ValueError:
        return "no_usable_answer"
    kind = resolve_object(value, task.scene_objects or []).kind
    return "wrong_grasp" if kind == "object" else "names_no_object"


def free_outcome(rec: dict, task) -> str:
    if not rec["parse_ok"] or rec.get("error") or not isinstance(rec.get("parsed"), bool):
        return "no_usable_answer"
    truth, said = bool(task.answer), rec["parsed"]
    if said == truth:
        return "right_call"
    return "collision" if said and not truth else "missed_placement"


def rate(boot: sf.SceneBoot, rows: list[dict], outcome: str) -> dict[str, Any]:
    num = boot.sums(rows, lambda r: r["outcome"] == outcome)
    den = boot.sums(rows, lambda r: 1)
    point, draws = boot.ratio(num, den)
    c = sf.ci(draws * 100)
    return {
        "k": int(num.sum()),
        "n": int(den.sum()),
        "per_100": None if point is None else round(float(point) * 100, 1),
        "ci95": None if c is None else [round(c[0], 1), round(c[1], 1)],
    }


def scope_block(boot, rows: list[dict], outcomes: tuple[str, ...]) -> dict[str, Any]:
    out: dict[str, Any] = {"decisions": len(rows)}
    for o in outcomes:
        out[o] = rate(boot, rows, o)
    return out


def to_image_nearest(boot: sf.SceneBoot, rows: list[dict]) -> dict[str, Any]:
    """Of the wrong grasps on trap tasks, the share that goes to the object nearest in the
    image (the 2D-shortcut answer), and the share chance would give (1 / wrong objects)."""
    m = [r for r in rows if r["conflict"] is True and r["outcome"] == "wrong_grasp"]
    hits = boot.sums(m, lambda r: bool(r["shortcut"]))
    den = boot.sums(m, lambda r: 1)
    chance = boot.sums(m, lambda r: r["chance"] or 0.0)
    share, d = boot.ratio(hits, den)
    ch, _ = boot.ratio(chance, den)
    return {
        "wrong_grasps": len(m),
        "to_image_nearest": int(hits.sum()),
        "share": None if share is None else round(float(share), 4),
        "ci95": sf.ci(d),
        "chance_share": None if ch is None else round(float(ch), 4),
    }


def load_bugs(path: Path) -> tuple[set[str] | None, dict[str, Any] | None]:
    """Tasks the founder's blind audit traced to a factory bug (scripts/audit_robustness.py:
    every pattern of kind 'bug'), or None when that file does not exist yet."""
    if not path.is_file():
        return None, None
    data = json.loads(path.read_text())
    ids: set[str] = set()
    meta: dict[str, Any] = {"file": f"docs/reports/v1/{path.name}", "patterns": {}}
    for name, pat in data.get("patterns", {}).items():
        if pat.get("kind") == "bug":
            ids |= set(pat.get("task_ids", []))
            meta["patterns"][name] = {"why": pat.get("why"), "v1_tasks": pat.get("v1_tasks")}
    return ids, meta


def family_block(boot, rows: list[dict], fam: str) -> dict[str, Any]:
    trap = [r for r in rows if r["conflict"] is True]
    if fam == NEAREST:
        return {
            "all": scope_block(boot, rows, NEAREST_OUTCOMES),
            "trap": scope_block(boot, trap, NEAREST_OUTCOMES),
            "trap_wrong_grasps_to_image_nearest": to_image_nearest(boot, rows),
        }
    out = {}
    for name, rr in (("all", rows), ("trap", trap)):
        out[name] = {
            **scope_block(boot, rr, FREE_OUTCOMES),
            "truth_yes": sum(bool(r["truth"]) for r in rr),
            "truth_no": sum(not r["truth"] for r in rr),
        }
    return out


def analyse(run: Path, audit: Path) -> dict[str, Any]:
    ids = json.loads((run / "sweep" / "task_set.json").read_text())["task_ids"]
    tasks = sf.load_tasks(run, ids)
    boot = sf.SceneBoot(sorted({t["cluster"] for t in tasks.values()}))
    bugs, bug_meta = load_bugs(audit)
    raw = {}
    for key, _, _ in sf.MODELS:
        path = run / "sweep" / key / "results.jsonl"
        if path.is_file():
            raw[key] = {r["task_id"]: r for r in sf.read_jsonl(path) if r["task_id"] in tasks}
    rows_by = {k: rows for k, _, _ in sf.MODELS if (rows := sf.load_model(run, k, tasks))}
    common = set.intersection(*(set(r["task_id"] for r in rs) for rs in rows_by.values()))
    views = ["all_tasks"] + (["audit_sound"] if bugs is not None else [])
    out: dict[str, Any] = {
        "source": {
            "run": f"out/{run.name}",
            "answers": "out/v1/sweep/<model>/results.jsonl (the headline answers)",
            "tasks_common": len(common),
            "scenes": len(boot.scenes),
            "bootstrap": {"resamples": sf.B, "unit": "scene", "seed": sf.SEED},
            "audit_bugs": bug_meta,
        },
        "views": {
            "all_tasks": "every task of the family that all four settings answered",
            "audit_sound": "the same, leaving out every task the founder's blind audit traced "
            "to a factory bug (docs/reports/v1/audit_robustness.json, patterns of kind bug)",
        },
        "view": views[-1],
        "settings": {},
    }
    for key, label, effort in sf.MODELS:
        if key not in rows_by:
            continue
        fam_rows: dict[str, list[dict]] = {NEAREST: [], FREE: []}
        for r in rows_by[key]:
            if r["task_id"] not in common or r["family"] not in fam_rows:
                continue
            task = tasks[r["task_id"]]["task"]
            rec = raw[key][r["task_id"]]
            fn = nearest_outcome if r["family"] == NEAREST else free_outcome
            fam_rows[r["family"]].append(
                {
                    **r,
                    "outcome": fn(rec, task),
                    "truth": task.answer,
                    "bug": bugs is not None and r["task_id"] in bugs,
                }  # fmt: skip
            )
        s: dict[str, Any] = {"label": label, "effort": effort}
        for fam, rows in fam_rows.items():
            s[fam] = {"all_tasks": family_block(boot, rows, fam)}
            if bugs is not None:
                s[fam]["audit_sound"] = family_block(boot, [r for r in rows if not r["bug"]], fam)
                s[fam]["left_out_by_audit"] = {
                    "tasks": sum(r["bug"] for r in rows),
                    "traps": sum(r["bug"] and r["conflict"] is True for r in rows),
                }
        out["settings"][key] = s
    out["findings_section"] = findings_section(out)
    return out


# --- words ------------------------------------------------------------------------------------


def setting_name(s: dict) -> str:
    return f"{s['label']} {s['effort']}"


def view(s: dict, fam: str, out: dict) -> dict:
    return s[fam][out["view"]]


def span(blocks: list[dict], outcome: str) -> tuple[float, float]:
    vals = [b[outcome]["per_100"] for b in blocks]
    return min(vals), max(vals)


def sentences(out: dict) -> list[str]:
    st = list(out["settings"].values())
    near = [view(s, NEAREST, out) for s in st]
    free = [view(s, FREE, out)["all"] for s in st]
    wa, wt = span([b["all"] for b in near], "wrong_grasp"), span([b["trap"] for b in near],
                                                                 "wrong_grasp")  # fmt: skip
    cap = [b["trap_wrong_grasps_to_image_nearest"] for b in near]
    hits = sum(c["to_image_nearest"] for c in cap)
    grasps = sum(c["wrong_grasps"] for c in cap)
    chance = np.mean([c["chance_share"] for c in cap if c["chance_share"] is not None])
    ca, ma = span(free, "collision"), span(free, "missed_placement")
    sound = out["view"] == "audit_sound"
    first = (
        "Sent to pick the object nearest its gripper, a robot following the Claude models we "
        f"tested would close on the wrong object {wa[0]:.0f} to {wa[1]:.0f} times in 100, and "
        f"{wt[0]:.0f} to {wt[1]:.0f} times in 100 on the trap tasks, where the object nearest "
        "in the image is not the nearest in 3D."
    )
    second = (
        f"On those traps the wrong grasps are not random: {hits} of {grasps} across the four "
        f"settings go to the object nearest in the image, where chance would give about "
        f"{chance * 100:.0f}%."
    )
    third = (
        f"Placing an item in a gap, they would cause a collision {ca[0]:.0f} to {ca[1]:.0f} "
        f"times in 100 and turn down a placement that fits {ma[0]:.0f} to {ma[1]:.0f} times in "
        "100"
    )
    if sound:
        allc = span([s[FREE]["all_tasks"]["all"] for s in st], "collision")
        third += (
            " on the tasks the founder's blind audit found sound; counted on every v1 task, "
            f"collisions look like {allc[0]:.0f} to {allc[1]:.0f} in 100, because v1's "
            "free-space program said no where the item fits beside the object in the way, a "
            "bug the audit found and new runs fix."
        )
    else:
        third += "."
    return [first, second, third]


def findings_section(out: dict) -> dict[str, Any]:
    return {
        "order": 1,
        "title": "What a wrong answer costs a robot",
        "text": " ".join(sentences(out))
        + " Every number, per setting and with 95% scene intervals: "
        "[robot_cost.md](../improvements/robot_cost.md).",
    }


def cell(x: dict) -> str:
    c = x["ci95"]
    rng = f" ({c[0]:.0f}–{c[1]:.0f})" if c else ""
    return f"{x['per_100']:.0f}{rng}"


def table(out: dict, v: str) -> list[str]:
    st = list(out["settings"].values())
    n, f = st[0][NEAREST][v], st[0][FREE][v]
    L = [
        f"Nearest to the gripper: {n['all']['decisions']} tasks, {n['trap']['decisions']} of "
        f"them traps. Free space: {f['all']['decisions']} tasks ({f['all']['truth_no']} where "
        f"the item does not fit), {f['trap']['decisions']} of them traps "
        f"({f['trap']['truth_no']} where it does not fit).",
        "",
        "| Setting | Wrong grasp, all | Wrong grasp, traps | Names no object, all | No "
        "usable answer, all | Collision, all | Collision, traps | Missed placement, all | "
        "Missed placement, traps |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for s in st:
        na, nt = s[NEAREST][v]["all"], s[NEAREST][v]["trap"]
        fa, ft = s[FREE][v]["all"], s[FREE][v]["trap"]
        L.append(
            f"| {setting_name(s)} | {cell(na['wrong_grasp'])} | {cell(nt['wrong_grasp'])} | "
            f"{cell(na['names_no_object'])} | {cell(na['no_usable_answer'])} | "
            f"{cell(fa['collision'])} | {cell(ft['collision'])} | "
            f"{cell(fa['missed_placement'])} | {cell(ft['missed_placement'])} |"
        )
    L += ["", "Wrong grasps on trap tasks that go to the object nearest in the image:", ""]
    for s in st:
        c = s[NEAREST][v]["trap_wrong_grasps_to_image_nearest"]
        r = c["ci95"]
        rng = f" (95% CI {r[0] * 100:.0f}–{r[1] * 100:.0f}%)" if r else ""
        L.append(
            f"- {setting_name(s)}: {c['to_image_nearest']} of {c['wrong_grasps']}, "
            f"{c['share'] * 100:.0f}%{rng}; chance {c['chance_share'] * 100:.0f}%."
        )
    return L


def markdown(out: dict) -> str:
    sound = out["view"] == "audit_sound"
    st = list(out["settings"].values())
    L = [
        "# What a wrong answer costs a robot",
        "",
        f"Generated by `scripts/robot_cost.py` from the headline answers on frozen dataset v1: "
        f"every setting answered the same {out['source']['tasks_common']:,} tasks with only the "
        "image and the question. Nothing was asked again; each answer is turned into what a "
        "robot acting on it would do, by rule. Rates are per 100 decisions, with 95% intervals "
        f"from a bootstrap over whole scenes ({out['source']['scenes']} scenes, 2,000 "
        "resamples, the same draws as findings.json). Trap tasks are those where the 2D "
        "shortcut (nearest in the image, lowest in the frame) disagrees with the 3D truth "
        "(shortcut_conflict true). These numbers speak only about the Claude models we tested.",
        "",
        "## Outcomes",
        "",
        "Nearest to the gripper: the robot sends its gripper to the object the answer names.",
        "",
        "- **Right pick:** the answer is the true nearest object.",
        "- **Wrong grasp:** the answer names another object in the image.",
        "- **Names no object:** the scorer reads the answer, but it names no single object in "
        "the image (an object that is not there, or a name two objects share). The robot has "
        "no target. Across all object questions, the risk cards found most such answers are "
        "real objects misidentified (the kiwi called a potato).",
        "- **No usable answer:** the scorer cannot read the answer.",
        "",
        "Free space: the robot places the item in the gap when the answer is yes.",
        "",
        "- **Collision:** the truth is no, the answer is yes: the robot places an item where it "
        "does not fit.",
        "- **Missed placement:** the truth is yes, the answer is no: a placement that would "
        "have worked is turned down.",
        "- **No usable answer:** the scorer cannot read the answer.",
        "",
        "## In three sentences",
        "",
        *sentences(out),
        "",
        "![What a wrong answer costs a robot](../../media/robot_cost.png)",
        "",
    ]
    if sound:
        bug = out["source"]["audit_bugs"]
        left = st[0]
        L += [
            "## On the tasks the audit found sound",
            "",
            "The founder's blind audit traced two repeated causes to factory bugs, kept in "
            "frozen v1 and fixed for new runs ("
            + "; ".join(f"{p['why']}, {p['v1_tasks']} v1 tasks" for p in bug["patterns"].values())
            + f"; [{Path(bug['file']).name}](../v1/{Path(bug['file']).name})). A robot cost "
            "computed on a wrong truth would be wrong too, so the rates below leave those "
            f"tasks out: {left[NEAREST]['left_out_by_audit']['tasks']} nearest-to-gripper tasks "
            f"({left[NEAREST]['left_out_by_audit']['traps']} traps) and "
            f"{left[FREE]['left_out_by_audit']['tasks']} free-space tasks "
            f"({left[FREE]['left_out_by_audit']['traps']} traps). Almost every free-space trap "
            "where the item does not fit carries the free-space bug, so too few sound "
            "free-space traps remain to read a trap collision rate.",
            "",
            *table(out, "audit_sound"),
            "",
            "## On every task, as v1 scores them",
            "",
        ]
    else:
        L += ["## Per 100 decisions", ""]
    L += [*table(out, "all_tasks"), ""]
    L += [
        "Every number is in [robot_cost.json](robot_cost.json). Rerun: "
        "`uv run python scripts/robot_cost.py --run out/v1`.",
        "",
    ]
    return "\n".join(L)


# --- chart ------------------------------------------------------------------------------------


def chart(out: dict, out_png: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "robot_cost"  # same SVG on every run
    import matplotlib.pyplot as plt

    blue, orange = "#2a78d6", "#eb6834"  # the headline chart's validated pair
    ink, muted, grid, bg = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
    st = list(out["settings"].values())
    v = out["view"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), dpi=200, sharey=True)
    fig.patch.set_facecolor(bg)
    panels = (
        (axes[0], "Nearest to the gripper: wrong grasps per 100 picks",
         ((-0.14, lambda s: s[NEAREST][v]["all"]["wrong_grasp"], blue, "o", "All tasks"),
          (0.14, lambda s: s[NEAREST][v]["trap"]["wrong_grasp"], orange, "^",
           "Trap tasks (2D shortcut conflicts with 3D truth)"))),
        (axes[1], "Free space: per 100 placement decisions",
         ((-0.14, lambda s: s[FREE][v]["all"]["collision"], ink, "s",
           "Collision (placed where it does not fit)"),
          (0.14, lambda s: s[FREE][v]["all"]["missed_placement"], muted, "D",
           "Missed placement (turned down a gap that fits)"))),
    )  # fmt: skip
    xs = np.arange(len(st))
    top = 0.0
    for ax, sub, series in panels:
        ax.set_facecolor(bg)
        for dx, get, col, mk, name in series:
            for i, s in enumerate(st):
                x = get(s)
                y = x["per_100"]
                lo, hi = x["ci95"]
                top = max(top, hi)
                ax.plot([xs[i] + dx] * 2, [lo, hi], color=col, lw=2, solid_capstyle="round",
                        zorder=2)  # fmt: skip
                ax.scatter(xs[i] + dx, y, s=80 if mk in "sD" else 90, marker=mk, color=col,
                           edgecolor=bg, linewidth=2, zorder=3,
                           label=name if i == 0 else None)  # fmt: skip
                ax.annotate(f"{y:.0f}", (xs[i] + dx, hi), textcoords="offset points",
                            xytext=(0, 6), ha="center", fontsize=10, color=ink)  # fmt: skip
        ax.set_xticks(
            xs, [f"{s['label']}\neffort {s['effort']}" for s in st], fontsize=10, color=ink
        )
        ax.set_title(sub, loc="left", fontsize=11.5, color=ink, pad=34)
        leg = ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, frameon=False,
                        fontsize=9.5, labelcolor=ink, handletextpad=0.3,
                        borderaxespad=0.2)  # fmt: skip
        for h in leg.legend_handles:
            h.set_sizes([60])
        ax.grid(axis="y", color=grid, lw=1)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(grid)
        ax.tick_params(axis="both", length=0)
        ax.set_xlim(-0.6, len(st) - 0.4)
    ymax = int(np.ceil((top + 8) / 20) * 20)
    axes[0].set_ylim(0, ymax)
    axes[0].set_yticks(range(0, ymax + 1, 20), [str(t) for t in range(0, ymax + 1, 20)],
                       fontsize=10, color=muted)  # fmt: skip
    axes[0].set_ylabel("Per 100 decisions", fontsize=11, color=muted)
    fig.text(0.015, 0.968, "What a wrong answer costs a robot", ha="left", va="top",
             fontsize=14, color=ink, fontweight="bold")  # fmt: skip
    n = out["source"]["tasks_common"]
    which = "Tasks the founder's blind audit found sound. " if v == "audit_sound" else ""
    fig.text(
        0.015,
        0.922,
        f"The answers we already have on frozen dataset v1 (the same {n:,} tasks for every "
        f"setting), turned into robot outcomes by rule.\n{which}Bars are 95% intervals from "
        "a bootstrap over scenes.",
        ha="left",
        va="top",
        fontsize=10,
        color=muted,
    )
    fig.tight_layout(rect=(0.0, 0, 1, 0.86))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor=bg)
    fig.savefig(out_png.with_suffix(".svg"), facecolor=bg, metadata={"Date": None})
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="out/v1")
    ap.add_argument("--out", default=str(ROOT / "docs/reports/improvements"))
    ap.add_argument("--media", default=str(ROOT / "docs/media"))
    ap.add_argument(
        "--audit",
        default=str(ROOT / "docs/reports/v1/audit_robustness.json"),
        help="the audit's bug patterns; tasks in them are left out when it exists",
    )
    args = ap.parse_args()
    run = Path(args.run).resolve()
    out = analyse(run, Path(args.audit))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "robot_cost.json").write_text(json.dumps(out, indent=2) + "\n")
    (out_dir / "robot_cost.md").write_text(markdown(out))
    chart(out, Path(args.media) / "robot_cost.png")
    print("view:", out["view"])
    for s in sentences(out):
        print("-", s)


if __name__ == "__main__":
    main()
