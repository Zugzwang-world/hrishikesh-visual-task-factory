# ruff: noqa: E501  (source keys read better unwrapped)
"""Lane C's numbers for the site (VTF-12, chapters 5 to 9 and the judges' hub).

Loaded by scripts/site_data.py: `entries()` returns tokens in numbers.json's entry shape
{"value", "text", "source", "key"}. Everything is read from a file; nothing is computed that the
file does not hold, except picking examples by a stated rule and summing counts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
README = "README.md"
RERUN_MD = "docs/reports/improvements/rerun.md"
REAL = "docs/reports/improvements/real_h1.json"
CHECKLIST = "docs/thinking-partner/CHECKLIST.md"
PACK_V1 = "web/public/data/index.json"
PACK_REAL = "web/public/data_real/index.json"
FINDINGS = "docs/reports/v1/findings.json"
FROZEN = "docs/reports/v1/FROZEN.json"
AUDIT_FLAGS = "docs/reports/v1/audit_robustness.json"

# the breaking-point bins, as scripts/robustness_findings.py draws them
VISIBLE_BINS = ["fully", "80–99%", "60–79%", "under 60%"]


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text())


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {
        "value": value,
        "text": text if text is not None else str(value),
        "source": source,
        "key": key,
    }


def visible_bin(v: float) -> int:
    # scripts/robustness_findings.py visible_bin
    return 0 if v >= 0.9999 else 1 if v >= 0.8 else 2 if v >= 0.6 else 3


def objects_bin(n: int) -> int:
    # scripts/robustness_findings.py objects_bin: 2-5, 6-10, ..., 21-25
    return min(4, max(0, (int(n) - 1) // 5))


def quickstart() -> dict[str, Any]:
    src = (ROOT / README).read_text()
    sec = src[src.index("## Quickstart") :]
    # VTF-13: the section now opens with the Docker block; the quickstart is the block that runs
    # `uv run vtf quickstart` (the one chapter 8 copies and the judges' page checks with)
    blocks = re.findall(r"```bash\n(.*?)```", sec, re.S)
    cmd = next((b.strip() for b in blocks if "uv run vtf quickstart" in b), None)
    assert cmd, "README quickstart: no bash block with `uv run vtf quickstart`"
    return e(cmd, cmd, README, "## Quickstart (the bash block with `uv run vtf quickstart`)")


def rerun_rows() -> dict[str, Any]:
    """The Linux-against-the-Mac table in rerun.md: each row's truth, match or differ, and count."""
    src = (ROOT / RERUN_MD).read_text()
    sec = src[src.index("| Truth | Linux against the Mac |") :]
    rows = []
    for line in sec.splitlines()[2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip().strip("*") for c in line.strip("|").split("|")]
        truth, verdict = cells[0], cells[1].replace("*", "")
        m = re.match(r"(match|differ)\s*\((\d+) of (\d+)", verdict)
        assert m, f"rerun.md row: {line}"
        rows.append(
            {"truth": truth, "status": m.group(1), "n": int(m.group(2)), "of": int(m.group(3))}
        )
    return e(rows, "", RERUN_MD, "Linux against the Mac (table)")


def dial_examples() -> dict[str, dict[str, Any]]:
    """Real examples for the dials. Objects: the pack's scenes (not twins) with the fewest, the
    middle and the most objects, each in its bin. Hidden: the first task in the pack's scene order
    whose least-visible evidence object falls in each bin and whose picture no other level uses
    (no twins, and no task an audit rule flags)."""
    out: dict[str, dict[str, Any]] = {}
    idx = load(PACK_V1)
    scenes = [s for s in idx["scenes"] if not s.get("twin_of") and "_twin_" not in s["scene_id"]]
    by_n = sorted(scenes, key=lambda s: (s["n_objects"], s["scene_id"]))
    picks = {"fewest": by_n[0], "middle": by_n[len(by_n) // 2], "most": by_n[-1]}
    objs = []
    for role, s in picks.items():
        objs.append({"role": role, "scene": s["scene_id"], "n_objects": s["n_objects"], "bin": objects_bin(s["n_objects"]),
                     "image": f"/data/{s['scene_id']}/overhead.jpg"})  # fmt: skip
    out["DIAL_OBJECT_EXAMPLES"] = e(
        objs, "", PACK_V1, "scenes.<i>.n_objects (fewest, middle, most; twins left out)"
    )
    vis: dict[int, dict[str, Any]] = {}
    used: set[str] = set()
    flagged = {t for p in load(AUDIT_FLAGS)["patterns"].values() for t in p["task_ids"]}
    for s in scenes:
        sj = load(f"web/public/data/{s['path']}")
        for t in sj["tasks"]:
            d = t.get("difficulty") or {}
            v = d.get("min_visible_fraction", d.get("evidence_min_visible"))
            if v is None or t.get("twin_of") or t["task_id"] in flagged:
                continue
            b = visible_bin(v)
            cam = t["camera_id"]
            if b in vis or f"{s['scene_id']}/{cam}" in used:
                continue
            used.add(f"{s['scene_id']}/{cam}")
            vis[b] = {"bin": b, "label": VISIBLE_BINS[b], "scene": s["scene_id"], "task_id": t["task_id"], "camera": cam,
                      "visible": round(100 * v), "question": t["question"], "image": f"/data/{s['scene_id']}/{cam}.jpg"}  # fmt: skip
    out["DIAL_VISIBLE_EXAMPLES"] = e(
        [vis[b] for b in sorted(vis)],
        "",
        PACK_V1,
        "scenes -> scene.json tasks.<i>.difficulty.min_visible_fraction (first per bin; audit_robustness.json flags skipped)",
    )
    return out


def real_chosen() -> dict[str, Any]:
    """The question asked on the real photo: real_h1.json -> chosen, matched to its task in the real pack."""
    rl = load(REAL)
    ch = rl["chosen"]
    idx = load(PACK_REAL)
    s = idx["scenes"][0]
    sj = load(f"web/public/data_real/{s['path']}")
    for i, t in enumerate(sj["tasks"]):
        if t["program"]["params"] == ch["params"]:
            val = {"scene": s["scene_id"], "task_index": i, "task_id": t["task_id"], "question": t["question"],
                   "answer": t.get("answer_text") or ("yes" if ch["answer"] else "no"), "margin_cm": ch["margin_cm"]}  # fmt: skip
            return e(
                val,
                t["question"],
                REAL,
                "chosen.params, matched to web/public/data_real scene.json tasks.<i>.program.params",
            )
    raise SystemExit("real_h1 chosen: no matching task in the real pack")


def real_plan() -> dict[str, dict[str, Any]]:
    """The real table's top view: the mat's size, each object's size, and the planned question's numbers."""
    out = {}
    rl = load(REAL)
    idx = load(PACK_REAL)
    sj = load(f"web/public/data_real/{idx['scenes'][0]['path']}")
    w, d = sj["table"]["size_xy"]
    out["REAL_MAT_CM"] = e(
        [round(100 * w, 1), round(100 * d, 1)],
        f"{100 * w:.0f} by {100 * d:.0f}",
        "web/public/data_real/hero_0297_asplaced/scene.json",
        "table.size_xy (m, as cm)",
    )
    out["REAL_OBJECT_SIZES"] = e(
        {
            k: {"across_cm": v["across_cm"], "planned_across_cm": v["planned_across_cm"]}
            for k, v in rl["objects"].items()
        },
        "",
        REAL,
        "objects.<id>.{across_cm,planned_across_cm}",
    )
    tq = rl["tape_question"]
    out["REAL_SPARE"] = e(tq["spare_cm"], f"{tq['spare_cm']:.1f}", REAL, "tape_question.spare_cm")
    out["REAL_YES_NEEDS"] = e(
        tq["yes_needs_spare_cm"],
        f"{tq['yes_needs_spare_cm']:.0f}",
        REAL,
        "tape_question.yes_needs_spare_cm",
    )
    # the planned trap's objects: TAPE_Q in scripts/real_h1.py ("room for the tape between a and b")
    src = (ROOT / "scripts/real_h1.py").read_text()
    ids = dict(
        zip(
            re.search(r"^TAPE, BOTTLE, ONION, KIWI, LIME = (.+)$", src, re.M)
            .group(1)
            .replace('"', "")
            .split(", "),
            ["TAPE", "BOTTLE", "ONION", "KIWI", "LIME"],
            strict=True,
        )
    )
    names = {v: k for k, v in ids.items()}
    m = re.search(
        r'TAPE_Q = \{"program": "(\w+)", "params": \{"a": (\w+), "b": (\w+), "item": (\w+)\}\}', src
    )
    assert m, "scripts/real_h1.py: TAPE_Q not found"
    pair = {
        "program": m.group(1),
        "a": names[m.group(2)],
        "b": names[m.group(3)],
        "item": names[m.group(4)],
    }
    out["REAL_TRAP_PAIR"] = e(
        pair, "", "scripts/real_h1.py", "TAPE_Q.params (object ids from the constants)"
    )
    return out


def submission_links() -> dict[str, dict[str, Any]]:
    """The video and slides links, only when docs/submission_inputs.json holds them."""
    rel = "docs/submission_inputs.json"
    if not (ROOT / rel).is_file():
        return {}
    si = load(rel)
    out = {}
    for k, v in si.items():
        if isinstance(v, str) and v.startswith("http"):
            if "video" in k.lower():
                out["SUBMIT_VIDEO_URL"] = e(v, v, rel, k)
            elif "slide" in k.lower():
                out["SUBMIT_SLIDES_URL"] = e(v, v, rel, k)
    return out


def judge_weights() -> dict[str, dict[str, Any]]:
    src = (ROOT / CHECKLIST).read_text()
    out = {}
    for m in re.finditer(r"^\| (J\d) \| ([^|]+?) \((\d+)%\) \|", src, re.M):
        out[f"WEIGHT_{m.group(1)}"] = e(
            int(m.group(3)), f"{m.group(3)}%", CHECKLIST, f"{m.group(1)} criterion weight"
        )
    assert len(out) == 5, out
    return out


def hub_facts() -> dict[str, dict[str, Any]]:
    """Counts the hub's notes quote, each from its file."""
    out = {}
    fz = load(FROZEN)
    m = re.search(r"\((\d+) of (\d+) generated\)", fz["scenes_in_v1"])
    assert m
    out["V1_SCENES"] = e(int(m.group(1)), m.group(1), FROZEN, "scenes_in_v1")
    out["V1_GENERATED"] = e(int(m.group(2)), m.group(2), FROZEN, "scenes_in_v1")
    hd = load("web/public/data_hard/index.json")
    out["HARD_CASES"] = e(
        len(hd["gallery"]),
        str(len(hd["gallery"])),
        "web/public/data_hard/index.json",
        "gallery (count)",
    )
    return out


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    n["QUICKSTART_COMMAND"] = quickstart()
    n["RERUN_ROWS"] = rerun_rows()
    n.update(dial_examples())
    n["REAL_CHOSEN"] = real_chosen()
    n.update(real_plan())
    n.update(judge_weights())
    n.update(submission_links())
    n.update(hub_facts())
    return n


if __name__ == "__main__":
    print(json.dumps(entries(), indent=1, ensure_ascii=False)[:4000])
