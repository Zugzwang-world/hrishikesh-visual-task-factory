# ruff: noqa: E501  (source keys read better unwrapped)
"""Lane B's numbers for the story's chapters 0 to 4 (VTF-12), read by scripts/site_data.py.

Every value is read from a file: the Explorer's v1 pack (web/public/data/, built from out/v1), the
frozen run's task files and sweep results (out/v1/), and the audit's rules
(docs/reports/v1/audit_robustness.json). Nothing is recomputed here except rounding and a fixed
order for the answer choices (by a hash of the task id, so every visitor and the film see the same).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
PACK = "web/public/data"
AUDIT = "docs/reports/v1/audit_robustness.json"
SETTINGS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5-5-xhigh"]
LABELS = {
    "claude-haiku-5-5": "Haiku 5.5",
    "claude-sonnet-5-5": "Sonnet 5.5",
    "claude-opus-5-5": "Opus 5.5",
    "claude-opus-5-5-xhigh": "Opus 5.5, thinking harder",
}
WORDS = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}

# Chapter 1's trap (brief section 6): v1 pack, scene_0103, front camera, task 4.
TRAP_SCENE, TRAP_TASK = "scene_0103", "t08138724d906efd6"
N_CHOICES = 6


def load(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text())


def e(value: Any, text: str, source: str, key: str) -> dict[str, Any]:
    return {"value": value, "text": text, "source": source, "key": key}


def flagged() -> set[str]:
    a = load(AUDIT)
    return set().union(*(set(p["task_ids"]) for p in a["patterns"].values()))


def hkey(task_id: str, s: str) -> str:
    return hashlib.sha256(f"{task_id}|{s}".encode()).hexdigest()


def answer_word(a: Any) -> str:
    if isinstance(a, bool):
        return "yes" if a else "no"
    if isinstance(a, list):
        return ", ".join(str(x) for x in a) if a else "none"
    return str(a)


def choices(scene: dict[str, Any], task: dict[str, Any], n: int = N_CHOICES) -> list[str]:
    """The scene's own objects as answer words, always with the truth and the shortcut, in an
    order fixed by the task id. An object is named by its kind, or by colour and kind when the
    kind repeats in the scene (as the questions name them)."""
    tid = task["task_id"]
    if task["answer_type"] == "bool":
        return sorted(["yes", "no"], key=lambda w: hkey(tid, w))
    truth, short = answer_word(task["answer"]), answer_word(task.get("shortcut_answer"))
    # a question that names its two objects ("Of the bowl and the lime, ...") offers just those two
    if task["family"] == "front_to_back" and short and short != truth:
        return sorted([truth, short], key=lambda w: hkey(tid, w))
    taken = set(task.get("truth_object_ids") or []) | set(task.get("shortcut_object_ids") or [])
    question = task["question"].lower()
    cats: dict[str, int] = {}
    for o in scene["objects"]:
        cats[o["category"]] = cats.get(o["category"], 0) + 1
    names: list[str] = []
    for o in scene["objects"]:
        if o["id"] in taken:
            continue
        w = o["category"] if cats[o["category"]] == 1 else o["name"]
        # never offer the object the question itself uses as its reference ("hidden by the bowl")
        if re.search(rf"\b{re.escape(o['category'].lower())}\b", question):
            continue
        if w not in names and w not in (truth, short):
            names.append(w)
    names.sort(key=lambda w: hkey(tid, w))
    pick = [truth] + ([short] if short and short != truth else []) + names
    pick = pick[:n]
    return sorted(pick, key=lambda w: hkey(tid, w))


def model_answers(task: dict[str, Any]) -> list[dict[str, Any]]:
    by = {m["label"]: m for m in task.get("models", [])}
    out = []
    for k in SETTINGS:
        m = by.get(k)
        if m is None:
            continue
        out.append({"setting": k, "label": LABELS[k], "answer": answer_word(m["answer"]),
                    "correct": bool(m["correct"]), "took_shortcut": bool(m.get("took_shortcut"))})  # fmt: skip
    return out


def task_in_pack(scene_id: str, task_id: str) -> tuple[str, int, dict[str, Any], dict[str, Any]]:
    rel = f"{PACK}/{scene_id}/scene.json"
    scene = load(rel)
    for i, t in enumerate(scene["tasks"]):
        if t["task_id"] == task_id:
            return rel, i, scene, t
    raise SystemExit(f"{task_id} not in {rel}")


def card(scene_id: str, scene: dict[str, Any], task: dict[str, Any]) -> dict[str, Any]:
    cam = task["camera_id"]
    return {
        "scene": scene_id, "task_id": task["task_id"], "family": task["family"], "camera": cam,
        "image": f"/data/{scene_id}/{cam}.jpg", "question": task["question"],
        "truth": answer_word(task["answer"]), "shortcut": answer_word(task.get("shortcut_answer")),
        "truth_object_ids": task.get("truth_object_ids") or [], "shortcut_object_ids": task.get("shortcut_object_ids") or [],
        "choices": choices(scene, task), "models": model_answers(task),
    }  # fmt: skip


def ch1() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    rel, i, scene, task = task_in_pack(TRAP_SCENE, TRAP_TASK)
    c = card(TRAP_SCENE, scene, task)
    trace_all = task["gates"]["G1"]["evidence"]["trace"]
    trace = {s["object_id"]: s for s in trace_all if isinstance(s, dict) and "object_id" in s}
    cam = next(cm for cm in scene["cameras"] if cm["camera_id"] == task["camera_id"])
    w, h = cam["image_size"]
    tip = next(s for s in trace_all if isinstance(s, dict) and s.get("step") == "gripper_tip")[
        "image_point"
    ]
    c["tip_uv"] = [round(tip[0] / w, 4), round(tip[1] / h, 4)]
    c["image_size"] = [w, h]
    g = next(x for x in load(f"{PACK}/index.json")["gallery"] if x["task_id"] == TRAP_TASK)
    c["marks"] = [
        {"object_id": m["object_id"], "role": m["role"], "name": m["name"], "uv": m["uv"]}
        for m in g["marks"]
    ]
    n["B_TRAP"] = e(
        c,
        task["question"],
        rel,
        f"tasks[{i}] (question, answer, shortcut_answer, models, objects); G1 trace gripper_tip image_point; {PACK}/index.json gallery[{TRAP_TASK}].marks",
    )
    for tok, ids in (
        ("B_TRAP_TRUTH_CM", c["truth_object_ids"]),
        ("B_TRAP_SHORTCUT_CM", c["shortcut_object_ids"]),
    ):
        oid = ids[0]
        cm = round(100 * trace[oid]["distance_m"], 1)
        n[tok] = e(
            cm,
            f"{cm:.1f}",
            rel,
            f"tasks[{i}].gates.G1.evidence.trace[object_id={oid}].distance_m (x100, cm)",
        )
    took = sum(1 for m in c["models"] if m["took_shortcut"])
    n["B_TRAP_TOOK_SHORTCUT"] = e(
        took, WORDS.get(took, str(took)), rel, f"tasks[{i}].models[].took_shortcut (count)"
    )
    n["B_TRAP_SETTINGS"] = e(
        len(c["models"]),
        WORDS.get(len(c["models"]), str(len(c["models"]))),
        rel,
        f"tasks[{i}].models (count)",
    )
    return n


def ch2() -> dict[str, dict[str, Any]]:
    """You against Claude: the first gallery task of each kind, in gallery order, skipping the
    chapter 1 scene and any task the audit's rules flag; when fewer than five kinds remain, the
    next unused gallery tasks in gallery order fill the five."""
    n: dict[str, dict[str, Any]] = {}
    gal = load(f"{PACK}/index.json")["gallery"]
    bad = flagged()
    pool = [g for g in gal if g["scene_id"] != TRAP_SCENE and g["task_id"] not in bad]
    picked: list[dict[str, Any]] = []
    kinds: set[str] = set()
    for g in pool:
        if g["family"] not in kinds:
            kinds.add(g["family"])
            picked.append(g)
    # The card promises one of each kind. When the gallery has fewer than five unflagged kinds,
    # the rest come from the pack's other scenes, in index order: the first unflagged trap (the
    # picture misleads) of a kind not yet used, with an object answer and every setting's record.
    idx = load(f"{PACK}/index.json")
    for s in idx["scenes"]:
        if len(picked) >= 5:
            break
        if s["scene_id"] == TRAP_SCENE:
            continue
        for t in load(f"{PACK}/{s['scene_id']}/scene.json")["tasks"]:
            if len(picked) >= 5:
                break
            if (
                t["family"] in kinds
                or t["task_id"] in bad
                or not t.get("shortcut_conflict")
                or t["answer_type"] not in ("object", "bool")
                or len(t.get("models", [])) < len(SETTINGS)
            ):
                continue
            kinds.add(t["family"])
            picked.append(
                {"scene_id": s["scene_id"], "task_id": t["task_id"], "family": t["family"]}
            )
    picked = picked[:5]
    cards = []
    for g in picked:
        rel, _i, scene, task = task_in_pack(g["scene_id"], g["task_id"])
        cards.append(card(g["scene_id"], scene, task))
    totals = {
        k: sum(1 for c in cards for m in c["models"] if m["setting"] == k and m["correct"])
        for k in SETTINGS
    }
    n["B_YOU"] = e({"tasks": cards, "models": [{"setting": k, "label": LABELS[k], "right": totals[k], "of": len(cards)} for k in SETTINGS]},
                   f"{len(cards)}", f"{PACK}/index.json",
                   "gallery (first of each family in gallery order, scene_0103 and audit-flagged tasks skipped); each task from <scene>/scene.json tasks[].models")  # fmt: skip
    n["B_YOU_N"] = e(
        len(cards),
        WORDS.get(len(cards), str(len(cards))),
        f"{PACK}/index.json",
        "gallery (the tasks chosen, count)",
    )
    return n


# Chapter 3: the first three scenes in the v1 pack's index with a 3D file that are not gallery scenes.
FAMILY_ORDER = ["count", "count_attribute", "nearest_to_gripper", "distance", "front_to_back", "relation",
                "support", "containment", "occlusion", "reachability", "free_space", "gripper_view"]  # fmt: skip


def ch3() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    idx = load(f"{PACK}/index.json")
    scenes = [s for s in idx["scenes"] if s.get("gltf") and not s.get("gallery")][:3]
    out = []
    for s in scenes:
        sid = s["scene_id"]
        sc = load(f"{PACK}/{sid}/scene.json")
        d = sc["difficulty"]
        out.append({
            "scene": sid, "seed": str(sc["seed"]), "n_objects": d["n_objects"], "clutter": d["clutter"],
            "lighting": d["lighting"], "n_stacks": d["n_stacks"], "n_containers": d["n_containers"],
            "objects": [o["name"] for o in sc["objects"]],
            "images": {c["camera_id"]: f"/data/{sid}/{c['image']}" for c in sc["cameras"]},
            "known": {"outline": f"/site/media/b/{sid}_front_outline.jpg", "distance": f"/site/media/b/{sid}_front_distance.jpg"},
        })  # fmt: skip
    n["B_MAKE"] = e(out, ", ".join(o["scene"] for o in out), f"{PACK}/index.json",
                    "scenes (first three with gltf and not gallery); <scene>/scene.json seed, difficulty, cameras")  # fmt: skip
    # twelve kinds: one real, unflagged task of each kind from the pack, in scene order
    bad = flagged()
    ex: dict[str, Any] = {}
    for s in idx["scenes"]:
        sc = load(f"{PACK}/{s['scene_id']}/scene.json")
        for t in sc["tasks"]:
            f = t["family"]
            if f in ex or t["task_id"] in bad:
                continue
            ex[f] = {"family": f, "scene": s["scene_id"], "task_id": t["task_id"], "camera": t["camera_id"],
                     "image": f"/data/{s['scene_id']}/{t['camera_id']}.jpg", "question": t["question"],
                     "truth": t.get("answer_text") or answer_word(t["answer"])}  # fmt: skip
    kinds = [ex[f] for f in FAMILY_ORDER if f in ex]
    n["B_KINDS"] = e(kinds, str(len(kinds)), f"{PACK}/index.json",
                     "families; first unflagged task of each family in scene order from <scene>/scene.json tasks[]")  # fmt: skip
    return n


# Chapter 4: the task that passes the seven checks, and the twin.
# The video's pair (ta2f65762a12d745d -> t8148039cbc8d78da) has its second task flagged by the
# audit's free_space_perspective rule, so by the brief's fallback this is the first unflagged pair
# in the v1 pack: an original task in the Explorer pack whose answer flips in its twin and where
# every setting kept its first answer, as in the video's pair (scene_0046, front camera).
CHECK_SCENE, CHECK_TASK = "scene_0046", "td5984c012527a9cd"
GATE_ORDER = ["G1", "G2", "G3", "G4", "G5", "G6", "G7"]


def sweep_answers(task_id: str) -> dict[str, Any]:
    got: dict[str, Any] = {}
    for base in ("sweep", "sweep_twins"):
        for k in SETTINGS:
            p = ROOT / "out/v1" / base / k / "results.jsonl"
            if k in got or not p.is_file():
                continue
            for line in p.open():
                if task_id in line:
                    r = json.loads(line)
                    if r["task_id"] == task_id:
                        got[k] = {
                            "answer": answer_word(r["parsed"]),
                            "correct": bool(r["correct"]),
                            "src": f"out/v1/{base}/{k}/results.jsonl",
                        }
                        break
    return got


def ch4() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    rel, i, scene, task = task_in_pack(CHECK_SCENE, CHECK_TASK)
    gates = [
        {"gate": g, "pass": bool(task["gates"][g]["pass"])}
        for g in GATE_ORDER
        if g in task["gates"]
    ]
    n["B_CHECK"] = e({"task": card(CHECK_SCENE, scene, task), "gates": gates}, task["question"], rel,
                     f"tasks[{i}].gates.{{G1..G7}}.pass")  # fmt: skip
    g6 = dict(task["gates"]["G6"]["key"])
    twin_id = task["twin_id"]
    after = load(f"out/v1/tasks/{twin_id}/task.json")
    before_a, after_a = sweep_answers(CHECK_TASK), sweep_answers(twin_id)
    moved = g6.get("moved object")
    name = next((o["name"] for o in scene["objects"] if o["id"] == moved), moved)
    cm = round(100 * float(g6["distance moved m"]))
    models = [{"setting": k, "label": LABELS[k], "before": before_a[k]["answer"], "before_correct": before_a[k]["correct"],
               "after": after_a[k]["answer"], "after_correct": after_a[k]["correct"]} for k in SETTINGS if k in before_a and k in after_a]  # fmt: skip
    n["B_TWIN"] = e({
        "question": task["question"], "camera": task["camera_id"], "moved": name, "moved_id": moved,
        "before": {"task_id": CHECK_TASK, "truth": answer_word(task["answer"]), "image": "/site/media/b/twin_before.jpg"},
        "after": {"task_id": twin_id, "truth": answer_word(after["answer"]), "image": "/site/media/b/twin_after.jpg"},
        "models": models,
    }, task["question"], f"{rel}; out/v1/tasks/{twin_id}/task.json; out/v1/sweep*/<setting>/results.jsonl",
        f"tasks[{i}].gates.G6.key (moved object); answer; twin answer; parsed answers")  # fmt: skip
    n["B_TWIN_MOVED_CM"] = e(
        cm, str(cm), rel, f"tasks[{i}].gates.G6.key['distance moved m'] (x100, cm)"
    )
    # the funnel, step by step, with what was dropped at each step
    src = "scripts/make_media_pack.py"
    sys_path_funnel = _funnel()
    steps = [{"count": row[1], "text": row[0]} for row in sys_path_funnel]
    for a, b in zip(steps, steps[1:], strict=False):
        b["change"] = b["count"] - a["count"]
        b["change_text"] = f"{abs(b['change']):,}"
    n["B_FUNNEL"] = e(
        steps,
        " → ".join(s["text"] for s in steps),
        src,
        "FUNNEL (counts; change = each step minus the one before)",
    )
    return n


def _funnel() -> list[tuple]:
    s = (ROOT / "scripts/make_media_pack.py").read_text()
    start = s.index("FUNNEL = [")
    end = s.index("]\n", start) + 1
    ns: dict[str, Any] = {}
    exec(s[start:end], ns)  # noqa: S102 -- our own file, a literal list
    return ns["FUNNEL"]


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    n.update(ch1())
    n.update(ch2())
    n.update(ch3())
    n.update(ch4())
    return n


if __name__ == "__main__":
    for k, v in entries().items():
        print(k, json.dumps(v["value"])[:200], "|", v["text"])
