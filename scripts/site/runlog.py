# ruff: noqa: E501  (the command lines in the docstring read better unwrapped)
"""Read a real GitHub Actions run log, line by line with its timestamps (VTF-13, the judges' page).

    gh run view RUN_ID --log > run.log                       # every job: "job<TAB>step<TAB>time line"
    gh run view RUN_ID --log --job JOB_ID > job.log          # one job, the same shape
    uv run python scripts/site/runlog.py steps run.log       # the steps and their line counts
    uv run python scripts/site/runlog.py tail run.log --key full_run \
        --step "Quickstart (CPU, no API key)" --last 4 --run-url URL   # into tails.json

The raw job log (the API's, or the "View raw logs" page) has no job or step columns, only
"<ISO time> line"; both shapes are read. GitHub prints each step's command and environment between
"##[group]" and "##[endgroup]": those lines are the workflow's, not the run's output, and are
dropped. `gh` shows the escape character as "^[", which is turned back into ESC so colours replay.

`tail` copies the last lines of the chosen steps, verbatim, into docs/reports/lock/site/tails.json
under a key, with the run's address, the steps and the time of the last line. The judges' page
shows them as "the last lines a judge should expect" through scripts/site/numbers_judges.py.
Nothing is rewritten: a line is copied whole or not at all.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TAILS = ROOT / "docs/reports/lock/site/tails.json"

STAMP = re.compile(r"^\ufeff?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z) ?(.*)$")


@dataclass
class Line:
    job: str
    step: str
    t: datetime
    text: str


def _when(s: str) -> datetime:
    # GitHub writes seven decimals; Python reads at most six
    head, _, frac = s.rstrip("Z").partition(".")
    return datetime.fromisoformat(f"{head}.{(frac + '000000')[:6]}+00:00")


def read(path: Path, keep_groups: bool = False) -> list[Line]:
    """Every output line of the log, in order, with its time. Group blocks are dropped."""
    out: list[Line] = []
    depth = 0
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        job, step, rest = "", "", raw
        parts = raw.split("\t", 2)
        if len(parts) == 3 and STAMP.match(parts[2]):
            job, step, rest = parts
        m = STAMP.match(rest)
        if not m:
            continue  # a line without a time is not a log line (a blank tail, a gh message)
        t, text = _when(m.group(1)), m.group(2).replace("^[", "\x1b")
        if text.startswith("##[group]"):
            depth += 1
            if not keep_groups:
                continue
        if text.startswith("##[endgroup]"):
            depth = max(0, depth - 1)
            continue
        if depth and not keep_groups:
            continue
        if text.startswith("##["):  # GitHub's own annotations (##[error], ##[warning])
            text = text.split("]", 1)[-1]
        out.append(Line(job, step, t, text))
    return out


def pick(lines: list[Line], steps: list[str] | None = None) -> list[Line]:
    """The lines of these steps (all lines when none are named, or when the log has no steps)."""
    if not steps or not any(ln.step for ln in lines):
        return lines
    return [ln for ln in lines if ln.step in steps]


def steps(lines: list[Line]) -> list[tuple[str, int, float]]:
    """(step, lines, seconds from its first to its last line), in order."""
    seen: dict[str, list[Line]] = {}
    for ln in lines:
        seen.setdefault(ln.step, []).append(ln)
    return [(s, len(v), (v[-1].t - v[0].t).total_seconds()) for s, v in seen.items()]


def runner_image(path: Path) -> str | None:
    """The runner image GitHub names in "Set up job" (for example ubuntu-26.04)."""
    for ln in read(path, keep_groups=True):
        m = re.match(r"Image: (\S+)", ln.text)
        if m:
            return m.group(1)
    return None


def plain(text: str) -> str:
    """The text without terminal colours (for the page; the reel keeps them)."""
    return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text)


def tail(
    path: Path, key: str, step_names: list[str], last: int, run_url: str, match: str | None = None
) -> dict:
    lines = [ln for ln in pick(read(path), step_names) if plain(ln.text).strip()]
    if match:
        lines = [ln for ln in lines if re.search(match, plain(ln.text))]
    if not lines:
        raise SystemExit(f"{path}: no output lines in steps {step_names}")
    chosen = lines[-last:]
    entry = {
        "lines": [plain(ln.text) for ln in chosen],
        "run_url": run_url,
        "steps": step_names,
        "last_line_at": chosen[-1].t.isoformat().replace("+00:00", "Z"),
        "machine": runner_image(path),
        "how": f"the last {len(chosen)} non-blank lines of these steps"
        + (f" matching {match!r}" if match else "")
        + ", copied verbatim from `gh run view <run> --log` (scripts/site/runlog.py tail)",
    }
    doc = json.loads(TAILS.read_text()) if TAILS.is_file() else {}
    doc[key] = entry
    TAILS.parent.mkdir(parents=True, exist_ok=True)
    TAILS.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return entry


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("steps", help="list the log's steps")
    s.add_argument("log", type=Path)
    t = sub.add_parser("tail", help="copy the last lines of steps into tails.json")
    t.add_argument("log", type=Path)
    t.add_argument("--key", required=True)
    t.add_argument("--step", action="append", default=[])
    t.add_argument("--last", type=int, default=5)
    t.add_argument("--run-url", required=True)
    t.add_argument("--match", help="keep only lines matching this regular expression")
    a = ap.parse_args()
    if a.cmd == "steps":
        for name, n, sec in steps(read(a.log)):
            print(f"{n:6d} lines {sec:8.1f} s  {name or '(no step column)'}")
    else:
        e = tail(a.log, a.key, a.step, a.last, a.run_url, a.match)
        print("\n".join(e["lines"]))
        print(f"-> {TAILS.relative_to(ROOT)} [{a.key}]")


if __name__ == "__main__":
    main()
