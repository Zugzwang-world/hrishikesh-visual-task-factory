# ruff: noqa: E501  (source keys read better unwrapped)
"""VTF-13 (lock for submission): the numbers tonight's proof adds, for the site, the deck and the form.

Every entry is {"value", "text", "source", "key"}, read from a committed file. A file that does not
exist yet adds no entry, so its tokens stay unresolved (and visible) until it lands:

  docs/reports/docker.json             DOCKER_*      the Docker image's green runs, times and size
  docs/reports/validation_matrix.json  MATRIX_*      nop 0, oracle 1, blind as recorded, per set
  docs/reports/mutation.json           MUT_*         mutants made and caught, survivors named
  docs/reports/lock/gate.json          TESTS_PASSED  the lock gate's test count
  docs/reports/harbor.json             HARBOR_*      the Harbor export, only when green

GATES_ON_TASKS counts the gate modules that judge a generated task (G1 to G7); G8 judges photos.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
DOCKER = "docs/reports/docker.json"
MATRIX = "docs/reports/validation_matrix.json"
MUTATION = "docs/reports/mutation.json"
GATE = "docs/reports/lock/gate.json"
HARBOR = "docs/reports/harbor.json"
ROBOT = "docs/reports/improvements/robot_cost.json"
EXPLORER = "web/public/data/index.json"  # the Explorer's v1 pack (vtf.package.explorer)
V1_SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5-5-xhigh"]
GATES_DIR = "packages/vtf/src/vtf/validate/gates"
ASSETS = "assets/manifest.json"
RECIPE = "recipes/v1.yaml"
WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
}


def load(rel: str) -> Any:
    p = ROOT / rel
    return json.loads(p.read_text()) if p.is_file() else None


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {
        "value": value,
        "text": text if text is not None else str(value),
        "source": source,
        "key": key,
    }


def dig(d: Any, path: str) -> Any:
    for part in path.split("."):
        if not isinstance(d, dict) or part not in d:
            return None
        d = d[part]
    return d


def fmt(n: Any) -> str:
    if isinstance(n, int):
        return f"{n:,}"
    if isinstance(n, float):
        return f"{n:.1f}".rstrip("0").rstrip(".") if n < 10 else f"{round(n):,}"
    return str(n)


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    gates = sorted(p.stem.split("_")[0].upper() for p in (ROOT / GATES_DIR).glob("g[0-9]_*.py"))
    on_tasks = [g for g in gates if g != "G8"]
    n["GATES_ON_TASKS"] = e(
        len(on_tasks),
        WORDS.get(len(on_tasks), str(len(on_tasks))),
        GATES_DIR,
        "g1_*.py to g7_*.py (G8 judges photos)",
    )

    am = load(ASSETS)["assets"]
    cc0 = sum(1 for a in am if a["source"] == "polyhaven")
    n["ASSETS_TOTAL"] = e(len(am), str(len(am)), ASSETS, "assets (count)")
    n["ASSETS_CC0"] = e(cc0, str(cc0), ASSETS, "assets[source == polyhaven] (count)")
    n["ASSETS_PROCEDURAL"] = e(
        len(am) - cc0, str(len(am) - cc0), ASSETS, "assets[source == procedural] (count)"
    )
    import yaml

    rc = yaml.safe_load((ROOT / RECIPE).read_text())
    light = list(rc["lighting"]["conditions"])
    quality = list(rc["cameras"]["quality"]["weights"])
    n["V1_LIGHTING"] = e(
        len(light),
        WORDS.get(len(light), str(len(light))),
        RECIPE,
        "lighting.conditions: " + ", ".join(light),
    )
    n["V1_QUALITY"] = e(
        len(quality),
        WORDS.get(len(quality), str(len(quality))),
        RECIPE,
        "cameras.quality.weights: " + ", ".join(quality),
    )

    d = load(DOCKER)
    if d:
        # Only a green run is quoted: a claim never runs ahead of its proof.
        for token, path in (
            ("DOCKER_CHECK_MIN", "check.minutes"),
            ("DOCKER_FULL_MIN", "full.minutes"),
            ("DOCKER_IMAGE_GB", "image_size_gb"),
            ("DOCKER_CHECK_URL", "runs.check_url"),
            ("DOCKER_FULL_URL", "runs.full_url"),
            ("DOCKER_CHECK_SCENES", "check.scenes"),
            ("DOCKER_CHECK_TASKS", "check.tasks"),
        ):
            mode = path.split(".")[0]
            green = dig(d, f"{mode}.green") if mode in ("check", "full") else True
            if token.endswith("_URL"):
                green = dig(d, f"{token.split('_')[1].lower()}.green")
            v = dig(d, path)
            if v is not None and green:
                n[token] = e(v, fmt(round(v) if token.endswith("_MIN") else v), DOCKER, path)
        # GitHub's machines vary by about a quarter: quote the span over every green run
        for mode in ("check", "full"):
            if not dig(d, f"{mode}.green"):
                continue
            runs = [dig(d, f"{mode}.minutes")]
            runs += [r.get(f"{mode}_minutes") for r in dig(d, "runs.also_green") or []]
            mins = sorted(round(m) for m in runs if isinstance(m, (int, float)))
            if mins:
                text = str(mins[0]) if mins[0] == mins[-1] else f"{mins[0]} to {mins[-1]}"
                n[f"DOCKER_{mode.upper()}_MIN"] = e(
                    mins,
                    text,
                    DOCKER,
                    f"{mode}.minutes and runs.also_green[].{mode}_minutes (span)",
                )

    if d:
        for mode in ("check", "full"):
            tail = dig(d, f"{mode}.tail")
            if tail and dig(d, f"{mode}.green"):
                text = "\n".join(tail) if isinstance(tail, list) else str(tail)
                n[f"DOCKER_{mode.upper()}_TAIL"] = e(
                    tail, text, DOCKER, f"{mode}.tail (a real log's last lines)"
                )

    m = load(MATRIX)
    if m and isinstance(m.get("sets"), dict):
        sets = m["sets"]
        tasks = sum(int(dig(s, "n") or dig(s, "tasks") or 0) for s in sets.values())
        n["MATRIX_SETS"] = e(
            len(sets), WORDS.get(len(sets), str(len(sets))), MATRIX, "sets (count)"
        )
        if tasks:
            n["MATRIX_TASKS"] = e(tasks, f"{tasks:,}", MATRIX, "sets.<set>.tasks (sum)")

    mu = load(MUTATION)
    if mu:
        made, caught = dig(mu, "total.made"), dig(mu, "total.caught")
        if made is not None and caught is not None:
            n["MUT_MADE"] = e(made, f"{made:,}", MUTATION, "total.made")
            n["MUT_CAUGHT"] = e(caught, f"{caught:,}", MUTATION, "total.caught")
            n["MUT_SURVIVORS"] = e(
                made - caught, f"{made - caught:,}", MUTATION, "total.made - total.caught"
            )

    h = load(HARBOR)
    if h and h.get("status") == "green":
        green = [r for r in h.get("runs", []) if r.get("conclusion") == "success"]
        n["HARBOR_TASKS"] = e(len(h["tasks"]), str(len(h["tasks"])), HARBOR, "tasks (count)")
        final = h.get("run_on_final_code") or {}
        if final.get("conclusion") == "success":
            n["HARBOR_URL"] = e(final["url"], final["url"], HARBOR, "run_on_final_code.url")
        elif green:
            n["HARBOR_URL"] = e(
                green[-1]["url"], green[-1]["url"], HARBOR, "runs[-1].url (last green)"
            )

    for key, label in (("answers", "ANSWERS"), ("gates", "TASKS"), ("programs", "PROGRAMS")):
        lay = dig(mu, f"layers.{key}") if mu else None
        if lay and "made" in lay and "caught" in lay:
            for part in ("made", "caught"):
                v = lay[part]
                n[f"MUT_{label}_{part.upper()}"] = e(v, f"{v:,}", MUTATION, f"layers.{key}.{part}")

    rc = load(ROBOT)
    if rc:  # the rest of the nearest-to-gripper picks, beside the wrong grasps (audit-sound tasks)
        for outcome, token in (
            ("right_pick", "ROBOT_RIGHT_PICK"),
            ("names_no_object", "ROBOT_NAMES_NO_OBJECT"),
            ("no_usable_answer", "ROBOT_NO_USABLE"),
        ):
            vals = [
                rc["settings"][k]["nearest_to_gripper"]["audit_sound"]["all"][outcome]["per_100"]
                for k in V1_SETTINGS
            ]
            lo, hi = round(min(vals)), round(max(vals))
            key = f"settings.<setting>.nearest_to_gripper.audit_sound.all.{outcome}.per_100"
            n[token] = e(
                [round(v) for v in vals], f"{lo} to {hi}" if lo != hi else str(lo), ROBOT, key
            )

    ex = load(EXPLORER)
    if ex and ex.get("scenes"):
        sc = ex["scenes"]
        tasks = sum(s.get("n_tasks", 0) for s in sc)
        n["EXPLORER_SCENES"] = e(len(sc), str(len(sc)), EXPLORER, "scenes (count)")
        n["EXPLORER_TASKS"] = e(tasks, f"{tasks:,}", EXPLORER, "scenes[].n_tasks (sum)")

    g = load(GATE)
    if g and dig(g, "tests.passed") is not None:
        ci = dig(g, "tests.ci")
        if ci:
            n["CI_TESTS_PASSED"] = e(ci["passed"], f"{ci['passed']:,}", GATE, "tests.ci.passed")
            n["CI_TESTS_SKIPPED"] = e(ci["skipped"], f"{ci['skipped']:,}", GATE, "tests.ci.skipped")
        n["TESTS_PASSED"] = e(
            g["tests"]["passed"], f"{g['tests']['passed']:,}", GATE, "tests.passed"
        )
    return n
