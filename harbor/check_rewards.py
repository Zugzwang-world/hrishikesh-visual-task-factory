"""Check a Harbor job's rewards: every packaged task ran once, without an error, and scored `want`.

    python3 harbor/check_rewards.py <jobs_dir>/<job_name> <want> [--out summary.json]

Reads each trial's result.json (Harbor 0.25: task_name, verifier_result.rewards, exception_info)
and harbor/index.json (the packaged tasks). Exit 1 on any missing task, error or other reward.
Standard library only, so it runs before or without the repo's environment.
"""

import argparse
import json
import sys
from pathlib import Path

INDEX = Path(__file__).resolve().parent / "index.json"


def trial_results(job_dir: Path) -> list[dict]:
    out = []
    for path in sorted(job_dir.glob("*/result.json")):
        data = json.loads(path.read_text())
        if "trial_name" in data:
            out.append(data)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("job_dir", type=Path)
    ap.add_argument("want", type=float)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    expected = {e["harbor_name"]: e for e in json.loads(INDEX.read_text())["tasks"]}
    rows, problems = [], []
    for r in trial_results(args.job_dir):
        rewards = (r.get("verifier_result") or {}).get("rewards") or {}
        error = (r.get("exception_info") or {}).get("exception_type")
        reward = rewards.get("reward")
        rows.append(
            {
                "task": r["task_name"],
                "trial": r["trial_name"],
                "agent": (r.get("agent_info") or {}).get("name"),
                "reward": reward,
                "error": error,
            }
        )
        if error or reward is None or float(reward) != args.want:
            problems.append(f"{r['task_name']}: reward {reward}, error {error}")

    seen = [row["task"] for row in rows]
    for name in expected:
        if seen.count(name) != 1:
            problems.append(f"{name}: {seen.count(name)} trials, want 1")
    for name in set(seen) - set(expected):
        problems.append(f"{name}: not a packaged task")

    for row in sorted(rows, key=lambda x: x["task"]):
        agent = str(row["agent"])
        print(f"{row['task']:<45} {agent:<7} reward={row['reward']}  error={row['error']}")
    summary = {
        "job_dir": str(args.job_dir),
        "want": args.want,
        "n_tasks": len(expected),
        "n_trials": len(rows),
        "ok": not problems,
        "problems": problems,
        "trials": sorted(rows, key=lambda x: x["task"]),
    }
    if args.out:
        args.out.write_text(json.dumps(summary, indent=1) + "\n")
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print(f"PASS: {len(rows)} of {len(expected)} tasks scored {args.want}")


if __name__ == "__main__":
    main()
