"""Ask the hard split once (sprint VTF-10, lane B3): every shipped task of a hunt run, by the three
Claude settings at effort high, through scripts/ask_sweep.py (Message Batches, the shared reply
cache, condition none).

  1. pilot   a seeded 100 tasks per setting; their cost projects the whole split
  2. choose  every shipped task, or, if the projection would take the lane past --budget (USD,
             counting --spent already), every trap task plus a seeded sample of the rest that fits
  3. ask     the chosen tasks (the pilot's answers come from the cache, never asked twice)
  4. cut-off at --cutoff (local time) the driver is stopped and results are written from what came
             back; the counts say how many replies are missing

Writes <run>/sweep/ (ask_sweep's files) and <run>/sweep/plan.json (pilot, projection, choice).

Usage: uv run python scripts/hunt_ask.py --run out/v1_hard --budget 20 --cutoff "2026-12-03 12:00"
"""

import argparse
import datetime as dt
import json
import random
import subprocess
import sys
from pathlib import Path

from vtf.core.io import read_task
from vtf.eval.runner import manifest_rows

SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
NAME = "sweep"
PILOT = 100
SEED = 20261201
ASK = [sys.executable, str(Path(__file__).resolve().parent / "ask_sweep.py")]


def log(msg: str) -> None:
    print(f"[{dt.datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)


def ask(run: Path, ids: list[str], label: str, deadline: dt.datetime) -> bool:
    """One ask_sweep run on ids; False if the cut-off stopped it."""
    path = run / NAME / f"{label}_ids.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"task_ids": ids}, indent=1) + "\n")
    cmd = [*ASK, "run", "--run", str(run), "--name", NAME, "--tasks", str(path),
           "--condition", "none", "--models", *SETTINGS]  # fmt: skip
    left = (deadline - dt.datetime.now().astimezone()).total_seconds()
    if left <= 0:
        log(f"{label}: past the cut-off, not asked")
        return False
    try:
        subprocess.run(cmd, check=True, timeout=left)
        return True
    except subprocess.TimeoutExpired:
        log(f"{label}: stopped at the cut-off")
        return False


def results(run: Path, ids_file: Path) -> None:
    subprocess.run([*ASK, "results", "--run", str(run), "--name", NAME, "--tasks", str(ids_file),
                    "--condition", "none", "--models", *SETTINGS], check=True)  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="out/v1_hard")
    ap.add_argument("--budget", type=float, default=20.0, help="Lane B's cap in USD")
    ap.add_argument("--spent", type=float, default=0.0, help="USD the lane already spent")
    ap.add_argument("--cutoff", default="2026-12-03 12:00", help="local time")
    args = ap.parse_args()
    run = Path(args.run).resolve()
    deadline = dt.datetime.strptime(args.cutoff, "%Y-%m-%d %H:%M").astimezone()
    rows = manifest_rows(run)
    ids = sorted(r.task_id for r in rows)
    traps = sorted(r.task_id for r in rows if read_task(run / r.path).shortcut_conflict is True)
    rng = random.Random(SEED)
    pilot = sorted(rng.sample(ids, min(PILOT, len(ids))))
    plan = {"shipped": len(ids), "traps": len(traps), "pilot": len(pilot), "budget": args.budget,
            "spent_before": args.spent, "cutoff": args.cutoff}  # fmt: skip
    log(f"{len(ids)} shipped tasks, {len(traps)} traps; pilot of {len(pilot)}")
    ask(run, pilot, "pilot", deadline)
    costs = json.loads((run / NAME / "costs.json").read_text())
    per_task = {k: costs[k]["cost_usd"] / max(1, costs[k]["replies"]) for k in SETTINGS}
    projected = sum(per_task.values()) * len(ids)
    plan.update(pilot_cost_usd=round(sum(costs[k]["cost_usd"] for k in SETTINGS), 4),
                per_task_usd=per_task, projected_all_usd=round(projected, 2))  # fmt: skip
    chosen = ids
    if args.spent + projected > args.budget:
        room = int((args.budget - args.spent) / sum(per_task.values())) - len(traps)
        rest = [t for t in ids if t not in set(traps)]
        sample = sorted(random.Random(SEED + 1).sample(rest, max(0, min(room, len(rest)))))
        chosen = sorted(set(traps) | set(sample) | set(pilot))
        plan.update(choice="every trap task plus a seeded sample of the rest",
                    sample_of_rest=len(sample))  # fmt: skip
    else:
        plan.update(choice="every shipped task")
    plan.update(chosen=len(chosen))
    (run / NAME / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    log(f"projected ${projected:.2f} for every task; asking {len(chosen)} ({plan['choice']})")
    finished = ask(run, chosen, "chosen", deadline)
    if not finished:
        results(run, run / NAME / "chosen_ids.json")
    plan.update(finished_before_cutoff=finished,
                ended_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"))  # fmt: skip
    costs = json.loads((run / NAME / "costs.json").read_text())
    plan.update(replies={k: costs[k]["replies"] for k in SETTINGS},
                cost_usd=round(sum(costs[k]["cost_usd"] for k in SETTINGS), 4))  # fmt: skip
    (run / NAME / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    log(f"done: {plan['replies']} replies, ${plan['cost_usd']:.2f}")


if __name__ == "__main__":
    main()
