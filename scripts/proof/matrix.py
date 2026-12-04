"""The validation matrix (brief VTF-13, 4.2): three agents, one real scorer, every family.

  uv run python scripts/proof/matrix.py RUN [RUN ...] [--json PATH] [--markdown PATH]

A RUN is a run folder with manifest.jsonl and tasks/ (for example out/v1, out/v1_hard,
out/twins_real/real, out/quick_ref, or a fresh quickstart run). Write NAME=RUN to choose the
set's name in the report; by default it is the folder's path under out/.

| Row    | The agent                                        | Must score                  |
| Nop    | answers nothing: the fake-unparseable adapter's  | 0 on every family           |
|        | reply, and an empty reply                        |                             |
| Oracle | returns the true answer: the fake-oracle adapter | 1 on every family           |
| Blind  | sees the question and no image (gate G5)         | whatever the run's own G5   |
|        |                                                  | files recorded; no new call |

Nop proves that nothing scores without an answer; Oracle that the answer key and the checker
agree; Blind that the picture is needed. Nop and Oracle are asked exactly as `vtf eval` asks
(vtf.eval.runner._ask, with its missing-image check) and scored by the runner's own call into
the scorer (vtf.eval.runner.score_task), but in memory. The Blind row reads
<run>/baselines/blind.json or <run>/eval/*__blind/summary.json and re-scores the stored blind
replies with today's scorer to confirm them; it never calls a model.

Reads only: nothing is written inside any run folder. No Blender, no model calls, no network.
Prints a table by family and overall per run, and exits 1 if any Nop score is not 0 or any
Oracle score is not 1.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from vtf.core.io import read_jsonl, read_task
from vtf.core.task import TaskPackage
from vtf.eval.adapters.fake import FAKES
from vtf.eval.runner import _ask, manifest_rows, score_task

MATRIX_VERSION = "1.0.0"
NOP_AGENTS = ("fake-unparseable", "empty-reply")
ORACLE_AGENT = "fake-oracle"
ROWS = {
    "nop": "Nop: an agent that answers nothing (fake-unparseable's prose, and an empty reply) "
    "must score 0 on every family. Proves that nothing scores without an answer.",
    "oracle": "Oracle: an agent that returns the true answer (fake-oracle, which reads the "
    "task's own answer key) must score 1 on every family. Proves that the answer key and the "
    "checker agree.",
    "blind": "Blind: the question with no image (gate G5), as recorded by the run's own G5 "
    "files; no new model call. Shows that the picture is needed.",
}
DOCKER_NOTE = (
    "The Docker check and full runs add their own rows (the same script, inside the image): "
    "see docs/reports/docker.md and docs/reports/docker.json."
)


# --- one run ----------------------------------------------------------------------------------


class _EmptyReply:
    """An agent that returns nothing at all (an empty reply)."""

    model_id = "empty-reply"

    def answer(self, image_path: Path, question: str, answer_type: str) -> Any:
        from vtf.eval.adapters.base import AdapterResponse

        return AdapterResponse(raw_text="", stop_reason="end_turn")


def _agents() -> dict[str, Any]:
    return {
        "fake-unparseable": FAKES["fake-unparseable"](),
        "empty-reply": _EmptyReply(),
        ORACLE_AGENT: FAKES[ORACLE_AGENT](),
    }


def load_run_tasks(run: Path) -> list[tuple[TaskPackage, Path]]:
    """Every task in the manifest, in order, with its image path (as `vtf eval` loads them)."""
    tasks = []
    for row in manifest_rows(run):
        task_file = run / row.path
        task = read_task(task_file)
        tasks.append((task, task_file.parent / task.image))
    return tasks


def _rate(correct: int, n: int) -> float | None:
    return round(correct / n, 4) if n else None


def _cell(correct: int, n: int) -> dict[str, Any]:
    return {"correct": correct, "n": n, "score": _rate(correct, n)}


def score_agents(tasks: list[tuple[TaskPackage, Path]]) -> dict[str, Any]:
    """Nop and Oracle by family and overall, on the real scorer."""
    agents = _agents()
    fam_n: Counter = Counter()
    correct: dict[str, Counter] = {a: Counter() for a in agents}
    nop_any: Counter = Counter()
    missing_images = 0
    for task, image in tasks:
        fam_n[task.family] += 1
        missing_images += not image.is_file()
        nop_hit = False
        for name, agent in agents.items():
            response = _ask(agent, task, image)
            ok = score_task(task, response.raw_text).correct
            correct[name][task.family] += int(ok)
            if name in NOP_AGENTS and ok:
                nop_hit = True
        nop_any[task.family] += int(nop_hit)

    n = sum(fam_n.values())
    families: dict[str, Any] = {}
    for fam in sorted(fam_n):
        families[fam] = {
            "n": fam_n[fam],
            "nop": {
                **_cell(nop_any[fam], fam_n[fam]),
                "agents": {a: _cell(correct[a][fam], fam_n[fam]) for a in NOP_AGENTS},
            },
            "oracle": _cell(correct[ORACLE_AGENT][fam], fam_n[fam]),
        }
    nop = {
        **_cell(sum(nop_any.values()), n),
        "agents": {a: _cell(sum(correct[a].values()), n) for a in NOP_AGENTS},
    }
    nop["pass"] = n > 0 and nop["correct"] == 0
    oracle = _cell(sum(correct[ORACLE_AGENT].values()), n)
    oracle["agent"] = ORACLE_AGENT
    oracle["pass"] = n > 0 and oracle["correct"] == n
    return {
        "tasks": n,
        "missing_images": missing_images,
        "nop": nop,
        "oracle": oracle,
        "families": families,
    }


# --- the blind row ----------------------------------------------------------------------------


def _blind_dirs(run: Path) -> list[Path]:
    root = run / "eval"
    return sorted(p for p in root.glob("*__blind") if p.is_dir()) if root.is_dir() else []


def blind_record(run: Path, display: str, tasks: list[tuple[TaskPackage, Path]]) -> dict[str, Any]:
    """What the run's G5 files record for the question-only baseline, or recorded: False."""
    source = run / "baselines" / "blind.json"
    data: dict[str, Any] | None = None
    if source.is_file():
        data = json.loads(source.read_text(encoding="utf-8"))
    else:
        for d in _blind_dirs(run):
            if (d / "summary.json").is_file():
                source = d / "summary.json"
                data = json.loads(source.read_text(encoding="utf-8"))
                break
    if data is None:
        return {"recorded": False, "note": "not recorded"}

    fams = data.get("families", {})
    out: dict[str, Any] = {
        "recorded": True,
        "source": f"{display}/{source.relative_to(run).as_posix()}",
        "model": data.get("model"),
        "prompt_version": data.get("prompt_version"),
        "n": data.get("n"),
        "correct": data.get("correct", sum(int(f.get("correct", 0)) for f in fams.values())),
        "score": data.get("accuracy"),
        "ci95": data.get("ci95"),
        "prior_score": data.get("prior_accuracy"),
        "per_family_sample": data.get("per_family"),
        "families": {
            f: {
                "n": v.get("n"),
                "correct": v.get("correct"),
                "score": v.get("accuracy"),
                "prior_score": v.get("prior_accuracy"),
                "parse_failures": v.get("parse_failures"),
            }
            for f, v in sorted(fams.items())
        },
    }
    out["rescored"] = rescore_blind(run, tasks)
    return out


def rescore_blind(run: Path, tasks: list[tuple[TaskPackage, Path]]) -> dict[str, Any] | None:
    """Re-score the stored blind replies with today's scorer (in memory), to confirm the record."""
    by_id = {t.task_id: t for t, _ in tasks}
    for d in _blind_dirs(run):
        results = d / "results.jsonl"
        if not results.is_file():
            continue
        n = correct = agree = unknown = 0
        fam: dict[str, Counter] = defaultdict(Counter)
        blind_ok: dict[str, bool] = {}
        for rec in read_jsonl(results):
            task = by_id.get(rec["task_id"])
            if task is None:
                unknown += 1
                continue
            ok = score_task(task, rec.get("raw_response") or "").correct
            blind_ok[task.task_id] = ok
            n += 1
            correct += int(ok)
            agree += int(ok == bool(rec.get("correct")))
            fam[task.family]["n"] += 1
            fam[task.family]["correct"] += int(ok)
        return {
            "source": f"{d.name}/results.jsonl",
            **_cell(correct, n),
            "agrees_with_record": agree,
            "not_in_manifest": unknown,
            "families": {f: _cell(c["correct"], c["n"]) for f, c in sorted(fam.items())},
            "with_image_same_tasks": _with_image(d, blind_ok, by_id),
        }
    return None


def _with_image(
    blind_dir: Path, blind_ok: dict[str, bool], by_id: dict[str, TaskPackage]
) -> dict[str, Any] | None:
    """The same model WITH the image on the blind-sample tasks it also answered (stored replies,
    re-scored in memory), beside its blind score on those same tasks; None when it was not run."""
    results = blind_dir.parent / blind_dir.name.removesuffix("__blind") / "results.jsonl"
    if not results.is_file():
        return None
    n = correct = blind = 0
    for rec in read_jsonl(results):
        tid = rec["task_id"]
        if tid in blind_ok:
            n += 1
            correct += int(score_task(by_id[tid], rec.get("raw_response") or "").correct)
            blind += int(blind_ok[tid])
    if not n:
        return None
    return {
        "model": blind_dir.name.removesuffix("__blind"),
        **_cell(correct, n),
        "blind_on_same_tasks": _cell(blind, n),
    }


# --- sets, the report -------------------------------------------------------------------------


def display_path(path: Path) -> str:
    """The run's path from its out/ folder on (out/v1), else as given."""
    parts = path.resolve().parts
    if "out" in parts:
        i = len(parts) - 1 - parts[::-1].index("out")
        return "/".join(parts[i:])
    return path.as_posix()


def default_name(path: Path) -> str:
    shown = display_path(path)
    shown = shown[4:] if shown.startswith("out/") else Path(shown).name
    return re.sub(r"[^A-Za-z0-9]+", "_", shown).strip("_") or "run"


def parse_run(spec: str) -> tuple[str, Path]:
    if "=" in spec and not Path(spec).exists():
        name, path = spec.split("=", 1)
        return name, Path(path)
    return default_name(Path(spec)), Path(spec)


def matrix_for_run(name: str, run: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    display = display_path(run)
    tasks = load_run_tasks(run)
    result = score_agents(tasks)
    blind = blind_record(run, display, tasks)
    for fam, row in result["families"].items():
        row["blind"] = (
            blind["families"].get(fam, {"recorded": False}) if blind["recorded"] else None
        )
    return {
        "name": name,
        "run": display,
        **{k: result[k] for k in ("tasks", "missing_images", "nop", "oracle")},
        "blind": blind,
        "pass": result["nop"]["pass"] and result["oracle"]["pass"],
        "families": result["families"],
        "seconds": round(time.perf_counter() - t0, 2),
    }


def build_matrix(specs: list[str]) -> dict[str, Any]:
    sets: dict[str, Any] = {}
    for spec in specs:
        name, run = parse_run(spec)
        if name in sets:
            raise SystemExit(f"matrix: two runs named {name!r}; write NAME=RUN to tell them apart")
        sets[name] = matrix_for_run(name, run)
    total_n = sum(s["tasks"] for s in sets.values())
    return {
        "matrix_version": MATRIX_VERSION,
        "command": "uv run python scripts/proof/matrix.py " + " ".join(specs),
        "rows": ROWS,
        "pass": bool(sets) and all(s["pass"] for s in sets.values()),
        "total": {
            "sets": len(sets),
            "tasks": total_n,
            "nop_correct": sum(s["nop"]["correct"] for s in sets.values()),
            "oracle_correct": sum(s["oracle"]["correct"] for s in sets.values()),
        },
        "sets": sets,
        "docker": DOCKER_NOTE,
    }


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.0%}" if x in (0, 1) else f"{x:.1%}"


def _blind_cell(b: dict[str, Any] | None) -> str:
    if not b or not b.get("recorded", True) or b.get("score") is None:
        return "not recorded"
    return f"{_pct(b['score'])} ({b['correct']}/{b['n']})"


def format_table(s: dict[str, Any]) -> list[str]:
    head = f"{s['name']} ({s['run']}): {s['tasks']} tasks"
    lines = [head, "-" * len(head)]
    lines.append(f"  {'family':<20} {'n':>5}  {'nop':>10}  {'oracle':>14}  blind (question only)")
    for fam, row in s["families"].items():
        nop, ora = row["nop"], row["oracle"]
        lines.append(
            f"  {fam:<20} {row['n']:>5}  {_pct(nop['score']):>4} {nop['correct']:>2}/"
            f"{nop['n']:<3}  {_pct(ora['score']):>5} {ora['correct']:>4}/{ora['n']:<4}  "
            f"{_blind_cell(row['blind'])}"
        )
    nop, ora = s["nop"], s["oracle"]
    lines.append(
        f"  {'overall':<20} {s['tasks']:>5}  {_pct(nop['score']):>4} {nop['correct']:>2}/"
        f"{nop['n']:<3}  {_pct(ora['score']):>5} {ora['correct']:>4}/{ora['n']:<4}  "
        f"{_blind_cell(s['blind'])}"
    )
    verdict = "PASS" if s["pass"] else "FAIL"
    lines.append(f"  {verdict}: nop {_pct(nop['score'])}, oracle {_pct(ora['score'])}")
    if s["missing_images"]:
        lines.append(f"  {s['missing_images']} task image(s) missing: the runner marks those wrong")
    return lines


def format_markdown(m: dict[str, Any]) -> str:
    out = [
        "# Validation matrix",
        "",
        "Three agents answer every task of each set, and the factory's own scorer "
        "(`vtf.eval.scorer`, called exactly as `vtf eval` calls it) marks them. Regenerate with:",
        "",
        "```",
        m["command"],
        "```",
        "",
        "## What each row proves",
        "",
        f"- **Nop** must score 0 on every family. {ROWS['nop'].split('. ', 1)[1]}",
        f"- **Oracle** must score 1 on every family. {ROWS['oracle'].split('. ', 1)[1]}",
        "- **Blind** is the question with no image, read from the run's own gate G5 files (no "
        "new model call). A blind score near or under the prior-only baseline shows that the "
        "picture is needed. The stored blind replies are re-scored with today's scorer to "
        "confirm the record.",
        "",
        f"**Result: {'PASS' if m['pass'] else 'FAIL'}.** "
        f"{m['total']['tasks']:,} tasks in {m['total']['sets']} sets; nop scored "
        f"{m['total']['nop_correct']} of them, oracle {m['total']['oracle_correct']:,}.",
        "",
        "| Set | Run | Tasks | Nop | Oracle | Blind (question only) | Prior only | Verdict |",
        "| --- | --- | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for s in m["sets"].values():
        b = s["blind"]
        prior = _pct(b.get("prior_score")) if b.get("recorded") else "n/a"
        out.append(
            f"| {s['name']} | `{s['run']}` | {s['tasks']:,} | {_pct(s['nop']['score'])} "
            f"({s['nop']['correct']}) | {_pct(s['oracle']['score'])} "
            f"({s['oracle']['correct']:,}) | {_blind_cell(b)} | {prior} | "
            f"{'PASS' if s['pass'] else 'FAIL'} |"
        )
    out += ["", f"Docker: {m['docker']}", ""]
    for s in m["sets"].values():
        b = s["blind"]
        out += [f"## {s['name']}: `{s['run']}`", ""]
        if b.get("recorded"):
            r = b.get("rescored")
            out.append(
                f"Blind source: `{b['source']}` ({b['model']}, prompt {b['prompt_version']}, "
                f"{b['per_family_sample'] or '?'} tasks per family, seeded). "
                + (
                    f"Re-scored from the stored replies with today's scorer: "
                    f"{r['correct']}/{r['n']} right, {r['agrees_with_record']} of {r['n']} "
                    "marks unchanged."
                    if r
                    else "No stored replies to re-score."
                )
            )
            w = r.get("with_image_same_tasks") if r else None
            if w:
                out.append(
                    f"\nOn the {w['n']} of these tasks that {w['model']} also answered with the "
                    f"image: {_pct(w['score'])} right with the image, "
                    f"{_pct(w['blind_on_same_tasks']['score'])} without it."
                )
        else:
            out.append("Blind: not recorded for this set (no G5 question-only files).")
        out += [
            "",
            "| Family | Tasks | Nop | Oracle | Blind | Prior only |",
            "| --- | ---: | ---: | ---: | --- | ---: |",
        ]
        for fam, row in s["families"].items():
            fb = row["blind"]
            prior = _pct(fb.get("prior_score")) if fb and fb.get("score") is not None else "n/a"
            out.append(
                f"| {fam} | {row['n']:,} | {_pct(row['nop']['score'])} | "
                f"{_pct(row['oracle']['score'])} ({row['oracle']['correct']:,}) | "
                f"{_blind_cell(fb)} | {prior} |"
            )
        out += [
            f"| **overall** | **{s['tasks']:,}** | **{_pct(s['nop']['score'])}** | "
            f"**{_pct(s['oracle']['score'])}** | {_blind_cell(b)} | "
            f"{_pct(b.get('prior_score')) if b.get('recorded') else 'n/a'} |",
            "",
        ]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", metavar="RUN", help="run folder, or NAME=RUN")
    ap.add_argument("--json", type=Path, help="write the matrix as JSON here")
    ap.add_argument("--markdown", type=Path, help="write the matrix as Markdown here")
    args = ap.parse_args(argv)
    runs = [parse_run(spec)[1].resolve() for spec in args.runs]
    for path in (args.json, args.markdown):
        if path is not None and any(path.resolve().is_relative_to(r) for r in runs):
            raise SystemExit(f"matrix: refusing to write {path} inside a run folder (read only)")
    m = build_matrix(args.runs)
    for s in m["sets"].values():
        print("\n".join(format_table(s)))
        print()
    for path, text in (
        (args.json, json.dumps(m, indent=2) + "\n"),
        (args.markdown, format_markdown(m) + "\n"),
    ):
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
    print(f"matrix: {'PASS' if m['pass'] else 'FAIL'} (nop 0 and oracle 1 on every family)")
    return 0 if m["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
