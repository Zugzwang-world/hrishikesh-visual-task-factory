"""The founder's blind audit beside every model, on the same tasks (brief 06, phase C item 5).

Scores the audit export with `vtf audit score` (the eval scorer), then puts each sweep model's
answers to the same audited tasks next to it: overall and split by shortcut_conflict, with 95%
intervals from a scene bootstrap, and the paired human-minus-model difference.

Run it once the founder has exported the audit page's JSON:

  uv run python scripts/audit_vs_models.py --run <out/v1> --answers <audit export .json>

Writes docs/reports/v1/human_vs_models.json and .md (and <run>/audit/score.json via the scorer).

Distance and free-space answers come from the "scale stated" condition (<run>/sweep_scale/,
brief VTF-08): the founder audits with the grid scale known, so the models must have it too.
--scale-not-stated uses the original answers instead.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from shortcut_findings import MODELS, SceneBoot, ci  # noqa: E402

from vtf.core.io import read_jsonl  # noqa: E402
from vtf.eval.runner import manifest_rows  # noqa: E402
from vtf.package.audit import _entries, score_audit  # noqa: E402


def label(v: bool | None) -> str:
    return "n/a" if v is None else ("conflict" if v else "no_conflict")


def stats(boot: SceneBoot, rows: list[dict], who: str, mask=lambda r: True) -> dict[str, Any]:
    num = boot.sums(rows, lambda r: r[who], mask)
    den = boot.sums(rows, lambda r: 1, mask)
    point, draws = boot.ratio(num, den)
    return {
        "n": int(den.sum()),
        "correct": int(num.sum()),
        "accuracy": None if point is None else round(float(point), 4),
        "ci95": ci(draws),
        "_draws": draws,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--out", default="docs/reports/v1")
    ap.add_argument("--audit-dir", default=None, help="default <run>/audit")
    ap.add_argument("--labels", default="docs/reports/v1/audit/labels.json",
                    help="the re-check of every disagreement, if it exists")  # fmt: skip
    ap.add_argument("--scale-not-stated", action="store_true",
                    help="distance, free space: original answers, not sweep_scale/")  # fmt: skip
    args = ap.parse_args()
    run = Path(args.run).resolve()

    full = score_audit(run, args.answers, audit_dir=args.audit_dir)
    # the scorer returns the misses; every other audited task (answered or flagged) is correct
    entries = _entries(json.loads(Path(args.answers).read_text()))
    miss_ids = {m["task_id"] for m in full["misses"]}
    scene = {r.task_id: r.scene_id for r in manifest_rows(run)}
    conflict = {r.task_id: r.shortcut_conflict for r in manifest_rows(run)}
    audited = [
        t
        for t, e in entries.items()
        if t in scene and (e.get("answer") not in (None, "") or e.get("flag"))
    ]
    human = {t: t not in miss_ids for t in audited}

    # the 1,567-task sweep, plus scripts/twin_sweep.py's answers (the twin pairs and the one
    # task of the refreshed audit, sample_v2, that no model had answered); first, for distance
    # and free space, the scale-stated answers (scripts/ask_sweep.py --condition scale)
    folders = ("sweep", "sweep_twins") if args.scale_not_stated else (
        "sweep_scale", "sweep", "sweep_twins")  # fmt: skip
    models: dict[str, dict[str, Any]] = {}
    for key, name, effort in MODELS:
        got: dict[str, bool] = {}
        for folder in folders:
            path = run / folder / key / "results.jsonl"
            if path.is_file():
                for r in read_jsonl(path):
                    if r.get("error") != "no reply":
                        got.setdefault(r["task_id"], bool(r["correct"]))
        if got:
            models[key] = {"label": f"{name} ({effort})", "answers": got}

    flagged = {t for t in audited if entries[t].get("flag")}
    cant_tell = {t for t in flagged if entries[t].get("answer") in (None, "")}
    rows = []
    for t in audited:
        base = scene[t].split("_twin_")[0]  # a G6 twin is clustered with its source scene
        row = {"task_id": t, "cluster": base, "conflict": conflict[t], "human": human[t],
               "cant_tell": t in cant_tell}  # fmt: skip
        for key, m in models.items():
            row[key] = m["answers"].get(t)
        rows.append(row)
    boot = SceneBoot(sorted({r["cluster"] for r in rows}))

    def splits(rows: list[dict]) -> dict[str, Any]:
        res: dict[str, Any] = {}
        for split in ("all", "conflict", "no_conflict", "n/a"):

            def mask(r: dict, split: str = split) -> bool:
                return split == "all" or label(r["conflict"]) == split

            h = stats(boot, rows, "human", mask)
            entry = {"human": h, "models": {}}
            for key, m in models.items():
                have = [r for r in rows if r[key] is not None]
                s = stats(boot, have, key, mask)
                hs = stats(boot, have, "human", mask)
                diff = (
                    None
                    if s["accuracy"] is None or hs["accuracy"] is None
                    else round(hs["accuracy"] - s["accuracy"], 4)
                )
                entry["models"][key] = {
                    "label": m["label"],
                    **s,
                    "human_minus_model": diff,
                    "human_minus_model_ci95": ci(hs["_draws"] - s["_draws"]),
                }
            res[split] = entry
        # the shortcut gap (no conflict minus conflict) for the founder and each model, and how
        # much bigger the model's gap is than the founder's on the same tasks (paired draws)
        hc, hn = res["conflict"]["human"], res["no_conflict"]["human"]
        h_gap = hn["_draws"] - hc["_draws"]
        gap: dict[str, Any] = {
            "human": {"points": round(hn["accuracy"] - hc["accuracy"], 4), "ci95": ci(h_gap)},
            "models": {},
        }
        for key in models:
            mc, mn = res["conflict"]["models"][key], res["no_conflict"]["models"][key]
            m_gap = mn["_draws"] - mc["_draws"]
            pts = round(mn["accuracy"] - mc["accuracy"], 4)
            gap["models"][key] = {
                "points": pts,
                "ci95": ci(m_gap),
                "model_minus_human_gap": round(pts - gap["human"]["points"], 4),
                "model_minus_human_gap_ci95": ci(m_gap - h_gap),
            }
        res["gap"] = gap
        return res

    # nulls with a note and no flag: the founder saw the object but could not name it from the
    # options (naming problems); not audited, so not scored, but counted here
    naming = sorted(
        t for t, e in entries.items()
        if t in scene and e.get("answer") in (None, "") and not e.get("flag") and e.get("note")
    )  # fmt: skip
    out: dict[str, Any] = {
        "audited": len(rows),
        "human_accuracy_from_scorer": full.get("accuracy"),
        "cant_tell": {
            "rule": "Can't tell with no answer; the main splits count it as wrong (the scorer's "
            "rule), splits_cant_tell_excluded leave those tasks out for every row",
            "n": len(cant_tell),
            "rate": round(len(cant_tell) / len(rows), 4) if rows else None,
            "conflict_n": sum(conflict[t] is True for t in cant_tell),
            "flagged_with_answer": len(flagged - cant_tell),
            "task_ids": sorted(cant_tell),
        },
        "naming_nulls": {"n": len(naming), "task_ids": naming},
        "splits": splits(rows),
        "splits_cant_tell_excluded": splits([r for r in rows if not r["cant_tell"]]),
    }
    # the re-check of every disagreement (docs/reports/v1/audit/labels.json): on the tasks a
    # careful person can answer (no task labelled our_bug or ambiguous), every row again
    labels_path = Path(args.labels)
    if labels_path.is_file():
        lab = json.loads(labels_path.read_text())["tasks"]
        unclear = {t for t, v in lab.items() if v["label"] in ("our_bug", "ambiguous")}
        clear = [r for r in rows if r["task_id"] not in unclear]
        out["labels"] = {
            "file": str(labels_path),
            "summary": json.loads(labels_path.read_text()).get("summary"),
            "audited_left_out": len(rows) - len(clear),
        }
        out["splits_clear_tasks"] = splits(clear)

    def strip(o: Any) -> Any:
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if not k.startswith("_")}
        return o

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "human_vs_models.json").write_text(json.dumps(strip(out), indent=2) + "\n")

    def cell(s: dict) -> str:
        if not s["n"] or s["accuracy"] is None:
            return "–"
        lo, hi = s["ci95"] or (None, None)
        rng = f" ({lo * 100:.0f} to {hi * 100:.0f}%)" if lo is not None else ""
        return f"{s['accuracy'] * 100:.0f}%{rng}, n {s['n']}"

    def table(sp: dict[str, Any]) -> list[str]:
        lines = [
            "| Who | All tasks | Shortcut conflicts | No conflict | Non-spatial |",
            "| --- | --- | --- | --- | --- |",
            "| Founder | "
            + " | ".join(cell(sp[s]["human"]) for s in ("all", "conflict", "no_conflict", "n/a"))
            + " |",
        ]
        for key, m in models.items():
            lines.append(
                f"| {m['label']} | "
                + " | ".join(
                    cell(sp[s]["models"][key]) for s in ("all", "conflict", "no_conflict", "n/a")
                )
                + " |"
            )
        lines += ["", "Founder minus model, percentage points (95% interval):", ""]
        for key, m in models.items():
            parts = []
            for s in ("all", "conflict", "no_conflict"):
                e = sp[s]["models"][key]
                if e["human_minus_model"] is None:
                    continue
                c = e["human_minus_model_ci95"]
                rng = f" ({c[0] * 100:+.0f} to {c[1] * 100:+.0f})" if c else ""
                parts.append(f"{s.replace('_', ' ')} {e['human_minus_model'] * 100:+.0f}{rng}")
            lines.append(f"- {m['label']}: " + "; ".join(parts))
        g = sp["gap"]

        def gtxt(p: float, c: list[float] | None, signed: bool = False) -> str:
            f = "+.0f" if signed else ".0f"
            r = f" ({c[0] * 100:{f}} to {c[1] * 100:{f}})" if c else ""
            return f"{p * 100:{f}}{r}"

        lines += [
            "",
            "Shortcut gap (no conflict minus conflict, points, 95% interval), and how much larger "
            "each model's gap is than the founder's on the same tasks:",
            "",
            f"- Founder: {gtxt(g['human']['points'], g['human']['ci95'])}",
        ]
        for key, m in models.items():
            e = g["models"][key]
            lines.append(
                f"- {m['label']}: {gtxt(e['points'], e['ci95'])}; larger by "
                f"{gtxt(e['model_minus_human_gap'], e['model_minus_human_gap_ci95'], True)}"
            )
        return lines

    ct = out["cant_tell"]
    lines = [
        "# Founder audit beside the models",
        "",
        f"The founder answered {len(rows)} of the 150 blind audit tasks without seeing the truth. "
        "Every answer is scored by the same scorer as the models, and every model answered every "
        "one of these tasks, so each row is on exactly the same tasks. Intervals are 95%, from a "
        "bootstrap over scenes. "
        + ("Distance and free-space model answers are the original ones (scale not stated)."
           if args.scale_not_stated else
           "Distance and free-space model answers come from the scale-stated condition (the "
           "question names the grid's 1 cm squares, or the reference object's size), as the "
           "founder saw the grid's scale too."),  # fmt: skip
        "",
        f"Can't tell: {ct['n']} of {len(rows)} audited tasks ({ct['rate'] * 100:.1f}%; "
        f"{ct['conflict_n']} of them conflict tasks), plus {ct['flagged_with_answer']} flagged "
        f"but answered anyway (scored on the answer). {out['naming_nulls']['n']} more tasks were "
        "left blank with a note because no option named the object the founder saw; they are "
        "naming problems, not audited.",
        "",
        "## Can't tell counted as wrong (the scorer's rule)",
        "",
        *table(out["splits"]),
        "",
        f"## Can't tell left out ({len(rows) - ct['n']} tasks, for the founder and every model)",
        "",
        *table(out["splits_cant_tell_excluded"]),
    ]
    if "splits_clear_tasks" in out:
        n_clear = out["splits_clear_tasks"]["all"]["human"]["n"]
        lines += [
            "",
            f"## Clear tasks only ({n_clear} tasks)",
            "",
            "Every disagreement, Can't tell and unsure answer was re-checked against the "
            "factory's own evidence ([audit/labels.json](audit/labels.json)). Left out here: the "
            f"{out['labels']['audited_left_out']} audited tasks labelled our bug or ambiguous "
            "(a careful person could not answer from the image, or the wording allows two "
            "readings). Can't tell on the rest counts as wrong. Only the founder's misses were "
            "re-checked, so this view can only drop tasks the founder got wrong: it flatters the "
            "founder and is an upper bound; the models' rows are on exactly the same tasks.",
            "",
            *table(out["splits_clear_tasks"]),
        ]
    (out_dir / "human_vs_models.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
