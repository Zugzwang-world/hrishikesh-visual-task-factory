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
    truth, short = answer_word(task["answer"]), answer_word(task.get("shortcut_answer"))
    taken = set(task.get("truth_object_ids") or []) | set(task.get("shortcut_object_ids") or [])
    cats: dict[str, int] = {}
    for o in scene["objects"]:
        cats[o["category"]] = cats.get(o["category"], 0) + 1
    names: list[str] = []
    for o in scene["objects"]:
        if o["id"] in taken:
            continue
        w = o["category"] if cats[o["category"]] == 1 else o["name"]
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
    tip = next(s for s in trace_all if isinstance(s, dict) and s.get("step") == "gripper_tip")["image_point"]
    c["tip_uv"] = [round(tip[0] / w, 4), round(tip[1] / h, 4)]
    c["image_size"] = [w, h]
    g = next(x for x in load(f"{PACK}/index.json")["gallery"] if x["task_id"] == TRAP_TASK)
    c["marks"] = [{"object_id": m["object_id"], "role": m["role"], "name": m["name"], "uv": m["uv"]} for m in g["marks"]]
    n["B_TRAP"] = e(c, task["question"], rel, f"tasks[{i}] (question, answer, shortcut_answer, models, objects); G1 trace gripper_tip image_point; {PACK}/index.json gallery[{TRAP_TASK}].marks")
    for tok, ids in (("B_TRAP_TRUTH_CM", c["truth_object_ids"]), ("B_TRAP_SHORTCUT_CM", c["shortcut_object_ids"])):
        oid = ids[0]
        cm = round(100 * trace[oid]["distance_m"], 1)
        n[tok] = e(cm, f"{cm:.1f}", rel, f"tasks[{i}].gates.G1.evidence.trace[object_id={oid}].distance_m (x100, cm)")
    took = sum(1 for m in c["models"] if m["took_shortcut"])
    n["B_TRAP_TOOK_SHORTCUT"] = e(took, WORDS.get(took, str(took)), rel, f"tasks[{i}].models[].took_shortcut (count)")
    n["B_TRAP_SETTINGS"] = e(len(c["models"]), WORDS.get(len(c["models"]), str(len(c["models"]))), rel, f"tasks[{i}].models (count)")
    return n


def entries() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    n.update(ch1())
    return n


if __name__ == "__main__":
    for k, v in entries().items():
        print(k, json.dumps(v["value"])[:200], "|", v["text"])
