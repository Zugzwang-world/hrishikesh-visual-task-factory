# ruff: noqa: E501  (source keys read better unwrapped)
"""Lane C (the deck, VTF-13): numbers the submission deck needs that numbers.json did not hold yet.

Every entry is {"value", "text", "source", "key"}, read from a committed file; nothing is computed
except rounding and spans. scripts/site_data.py loads this module with the others; the deck
(scripts/build_slides.py) reads the result from web/public/site/numbers.json.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent
FINDINGS = "docs/reports/v1/findings.json"
HUNT = "docs/reports/improvements/hunt.json"
EVAL = "docs/EVAL_PROTOCOL.md"
QUICK = "docs/reports/quickstart_check.md"
RERUN_MD = "docs/reports/improvements/rerun.md"
RECIPE = "recipes/v1.yaml"
ASSETS = "assets/manifest.yaml"
ROBOT = "docs/reports/improvements/robot_cost.json"

SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5-5-xhigh"]
LABELS = {
    "claude-haiku-5-5": "Haiku 5.5",
    "claude-sonnet-5-5": "Sonnet 5.5",
    "claude-opus-5-5": "Opus 5.5",
    "claude-opus-5-5-xhigh": "Opus 5.5, thinking harder",
}
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text())


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {
        "value": value,
        "text": text if text is not None else str(value),
        "source": source,
        "key": key,
    }


def pct(x: float) -> int:
    return round(100 * x)


def find(rel: str, pattern: str) -> re.Match:
    m = re.search(pattern, (ROOT / rel).read_text())
    if not m:
        raise SystemExit(f"numbers_deck: {rel}: no match for {pattern!r}")
    return m


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    f = load(FINDINGS)
    # ---- strengths and weaknesses: accuracy by kind of question, every setting ----
    fams = list(f["models"]["claude-opus-5-5"]["acc"]["by_family"])
    by_family = {
        fam: {"n": f["models"]["claude-opus-5-5"]["acc"]["by_family"][fam]["n"],
              **{k: pct(f["models"][k]["acc"]["by_family"][fam]["accuracy"]) for k in SETTINGS}}
        for fam in fams
    }  # fmt: skip
    n["DECK_ACC_BY_FAMILY"] = e(
        by_family, "", FINDINGS, "models.<setting>.acc.by_family.<family>.{accuracy,n}"
    )
    for fam in fams:
        a = by_family[fam]["claude-opus-5-5"]
        n[f"DECK_OPUS_{fam.upper()}"] = e(
            a, f"{a}%", FINDINGS, f"models.claude-opus-5-5.acc.by_family.{fam}.accuracy"
        )
    # ---- the gap with its intervals ----
    gap = []
    for k in SETTINGS:
        bc = f["models"][k]["acc"]["by_conflict"]
        gap.append({"setting": k, "label": LABELS[k],
                    "agree": pct(bc["no_conflict"]["accuracy"]), "agree_ci95": [pct(x) for x in bc["no_conflict"]["ci95"]],
                    "conflict": pct(bc["conflict"]["accuracy"]), "conflict_ci95": [pct(x) for x in bc["conflict"]["ci95"]]})  # fmt: skip
    n["DECK_GAP_CI"] = e(
        gap, "", FINDINGS, "models.<setting>.acc.by_conflict.{no_conflict,conflict}.{accuracy,ci95}"
    )
    # ---- what it cost: model calls from the repo's own records ----
    sweep = {}
    for k, row in (("claude-haiku-5-5", "Haiku 5.5 high"), ("claude-sonnet-5-5", "Sonnet 5.5 high"),
                   ("claude-opus-5-5", "Opus 5.5 high"), ("claude-opus-5-5-xhigh", "Opus 5.5 xhigh")):  # fmt: skip
        m = find(EVAL, rf"\| {re.escape(row)} \| ([0-9,]+)[^|]*\|[^|]*\|[^|]*\| \$([0-9.]+) \|")
        sweep[k] = {
            "label": LABELS[k],
            "tasks": int(m.group(1).replace(",", "")),
            "usd": float(m.group(2)),
        }
    n["DECK_SWEEP_COST"] = e(
        sweep,
        ", ".join(f"{v['label']} ${v['usd']:.2f}" for v in sweep.values()),
        EVAL,
        "## Costs (table: Model | Tasks | ... | Cost)",
    )
    tot = find(EVAL, r"The sweep came to \$([0-9.]+)")
    n["DECK_SWEEP_TOTAL"] = e(
        float(tot.group(1)), f"${tot.group(1)}", EVAL, "'The sweep came to $…'"
    )
    tc = f["twin_flip"]["cost"]
    n["DECK_TWIN_COST"] = e(
        tc["total_usd"], f"${tc['total_usd']:.2f}", FINDINGS, "twin_flip.cost.total_usd"
    )
    n["DECK_TWIN_ANSWERS"] = e(
        tc["answers"], f"{tc['answers']:,}", FINDINGS, "twin_flip.cost.answers"
    )
    hp = load(HUNT)["answers"]["plan"]
    n["DECK_HUNT_COST"] = e(
        round(hp["cost_usd"], 2), f"${hp['cost_usd']:.2f}", HUNT, "answers.plan.cost_usd"
    )
    per = hp["per_task_usd"]
    n["DECK_PER_TASK"] = e(
        {k: per[k] for k in per},
        ", ".join(f"{LABELS[k]} ${per[k]:.4f}" for k in per),
        HUNT,
        "answers.plan.per_task_usd.<setting>",
    )
    n["DECK_PER_TASK_OPUS"] = e(
        per["claude-opus-5-5"],
        f"${per['claude-opus-5-5']:.4f}",
        HUNT,
        "answers.plan.per_task_usd.claude-opus-5-5",
    )
    n["DECK_PER_TASK_HAIKU"] = e(
        per["claude-haiku-5-5"],
        f"${per['claude-haiku-5-5']:.4f}",
        HUNT,
        "answers.plan.per_task_usd.claude-haiku-5-5",
    )
    # ---- time: a fresh clone on the laptop, and the rerun on GitHub ----
    q = find(QUICK, r"Total (\d+) minutes (\d+) seconds from `git clone` to a verified run")
    n["DECK_QUICKSTART_TIME"] = e(
        int(q.group(1)) * 60 + int(q.group(2)),
        f"{q.group(1)} min {q.group(2)} s",
        QUICK,
        "'Total … minutes … seconds from `git clone` to a verified run' (run 2)",
    )
    r = find(
        RERUN_MD, r"About (\d+) minutes, (\d+) of them the quickstart rendering on (\d+) CPU cores"
    )
    n["DECK_RERUN_MIN"] = e(int(r.group(1)), r.group(1), RERUN_MD, "'About … minutes' (first run)")
    n["DECK_RERUN_CORES"] = e(int(r.group(3)), r.group(3), RERUN_MD, "'… CPU cores' (first run)")
    u = find(RERUN_MD, r"\[Run (\d+)\]\((https://github\.com/[^)]+/actions/runs/\d+)\)")
    n["DECK_RERUN_URL"] = e(u.group(2), u.group(2), RERUN_MD, "## First run: the run link")
    # ---- the dials: what the v1 recipe varies ----
    rec = yaml.safe_load((ROOT / RECIPE).read_text())
    cl = rec["objects"]["clutter"]
    lo, hi = min(v["count"][0] for v in cl.values()), max(v["count"][1] for v in cl.values())
    n["DECK_OBJECTS_RANGE"] = e(
        [lo, hi], f"{lo} to {hi}", RECIPE, "objects.clutter.<level>.count (min to max)"
    )
    nl = len(rec["lighting"]["conditions"])
    n["DECK_LIGHTING_N"] = e(nl, WORDS.get(nl, str(nl)), RECIPE, "lighting.conditions (count)")
    nq = len(rec["cameras"]["quality"]["weights"])
    n["DECK_CAMERA_QUALITY_N"] = e(
        nq, WORDS.get(nq, str(nq)), RECIPE, "cameras.quality.weights (count)"
    )
    na = len(yaml.safe_load((ROOT / ASSETS).read_text())["assets"])
    n["DECK_ASSETS"] = e(na, str(na), ASSETS, "assets (count)")
    # ---- the robot's wrong grasps on the traps go to the object nearest in the picture ----
    text = load(ROBOT)["findings_section"]["text"]
    m = re.search(
        r"(\d+) of (\d+) across the four settings go to the object nearest in the image, where chance would give about (\d+)%",
        text,
    )
    if not m:
        raise SystemExit(f"numbers_deck: {ROBOT}: findings_section.text changed")
    n["DECK_TRAP_TO_IMAGE"] = e(
        [int(m.group(1)), int(m.group(2))],
        f"{m.group(1)} of {m.group(2)}",
        ROBOT,
        "findings_section.text ('… of … across the four settings go to the object nearest in the image')",
    )
    n["DECK_TRAP_CHANCE"] = e(
        int(m.group(3)),
        f"{m.group(3)}%",
        ROBOT,
        "findings_section.text ('where chance would give about …%')",
    )
    return n
