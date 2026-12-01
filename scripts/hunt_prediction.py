"""Hunt mode's prediction, written before the first hard-split scene is rendered (sprint VTF-10,
lane B3).

Per setting: frozen v1's accuracy on its trap tasks (shortcut_conflict true), family by family,
reweighted to the family mix of the traps hunt mode pinned in the hard split, with a 95%
interval from the same scene bootstrap as findings.json. Free-space answers are v1's
scale-stated ones (out/v1/sweep_scale), because new runs state the scale; every other family
uses the headline answers (out/v1/sweep). Reads only; writes one JSON file.

Usage: uv run python scripts/hunt_prediction.py --v1 out/v1 --hard out/v1_hard
"""

import argparse
import datetime as dt
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shortcut_findings as sf  # noqa: E402

from vtf.core.program import PROGRAM_FAMILY  # noqa: E402
from vtf.validate.pipeline import PINNED_FILE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
SCALE_FAMILY = "free_space"


def family_mix(hard: Path) -> tuple[dict[str, float], dict[str, int], str]:
    path = hard / PINNED_FILE
    pins = json.loads(path.read_text())
    counts: Counter[str] = Counter()
    for items in pins.values():
        for p in items:
            counts[PROGRAM_FAMILY[p["program"]]] += 1
    total = sum(counts.values())
    mix = {f: round(n / total, 4) for f, n in sorted(counts.items())}
    return mix, dict(sorted(counts.items())), hashlib.sha256(path.read_bytes()).hexdigest()


def trap_rows(v1: Path, key: str, tasks: dict) -> list[dict]:
    rows = [r for r in sf.load_model(v1, key, tasks) if r["family"] != SCALE_FAMILY]
    scale = v1 / "sweep_scale" / key / "results.jsonl"
    for rec in sf.read_jsonl(scale):
        info = tasks.get(rec["task_id"])
        if info and info["family"] == SCALE_FAMILY:
            rows.append({**info, "task_id": rec["task_id"], "correct": bool(rec["correct"])})
    return [r for r in rows if r["conflict"] is True]


def predict(v1: Path, hard: Path) -> dict[str, Any]:
    ids = json.loads((v1 / "sweep" / "task_set.json").read_text())["task_ids"]
    tasks = sf.load_tasks(v1, ids)
    boot = sf.SceneBoot(sorted({t["cluster"] for t in tasks.values()}))
    mix, counts, pins_sha = family_mix(hard)
    out: dict[str, Any] = {
        "made_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "what": "frozen v1's accuracy on trap tasks, family by family, reweighted to the family "
        "mix of the traps hunt mode pinned in the hard split; free space from the scale-stated "
        "answers",
        "hard_split": {"run": f"out/{hard.name}", "pinned_traps": sum(counts.values()),
                       "by_family": counts, "family_mix": mix,
                       "pinned_questions_sha256": pins_sha},  # fmt: skip
        "v1": {"run": f"out/{v1.name}", "answers": "sweep (free space: sweep_scale)",
               "bootstrap": {"resamples": sf.B, "unit": "scene", "seed": sf.SEED}},  # fmt: skip
        "settings": {},
    }
    labels = {k: (lab, eff) for k, lab, eff in sf.MODELS}
    for key in SETTINGS:
        rows = trap_rows(v1, key, tasks)
        point = 0.0
        draws = np.zeros(sf.B)
        per_family = {}
        for fam, w in mix.items():
            fr = [r for r in rows if r["family"] == fam]
            num = boot.sums(fr, lambda r: r["correct"])
            den = boot.sums(fr, lambda r: 1)
            p, d = boot.ratio(num, den)
            per_family[fam] = {"v1_trap_tasks": int(den.sum()), "v1_accuracy": round(float(p), 4),
                               "ci95": sf.ci(d), "weight": w}  # fmt: skip
            point += w * float(p)
            draws += w * d
        lab, eff = labels[key]
        out["settings"][key] = {
            "label": lab,
            "effort": eff,
            "predicted_trap_accuracy": round(point, 4),
            "ci95": sf.ci(draws),
            "v1_trap_accuracy_unweighted": round(
                sum(r["correct"] for r in rows) / max(1, len(rows)), 4
            ),
            "by_family": per_family,
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", default="out/v1")
    ap.add_argument("--hard", default="out/v1_hard")
    ap.add_argument("--out", default=str(ROOT / "docs/reports/improvements/hunt_prediction.json"))
    args = ap.parse_args()
    out = predict(Path(args.v1).resolve(), Path(args.hard).resolve())
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    for k, s in out["settings"].items():
        print(f"{k}: predicted trap accuracy {s['predicted_trap_accuracy']:.3f} {s['ci95']}")


if __name__ == "__main__":
    main()
