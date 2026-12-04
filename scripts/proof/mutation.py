"""Mutation testing (brief VTF-13, 4.3): break things on purpose and count what notices.

  uv run python scripts/proof/mutation.py [--run DIR] [--json PATH] [--markdown PATH] [--quick]

Three layers, each a set of deliberately broken copies ("mutants"):

1. Broken answers, against the scorer. For every task of the run, wrong answers made by rule for
   its answer type (another object of the same scene, the flat-picture answer among them; a
   count off by one or two; the opposite yes or no; a set with one item dropped or added; a
   distance just outside tolerance and far outside it; malformed replies) must score wrong, and
   right answers said differently (case, articles, order within a set, units, a distance inside
   tolerance) must score right. Scored in memory with vtf.eval.runner.score_task.
2. Broken tasks, against the gates. On a seeded sample of validated scenes, stratified by family
   and camera, one thing is broken at a time on a copy under out/mutation/gates/ (the answer
   key, an object's pose, two objects' identities, the image, the object a question points at,
   a near tie, the seed, a version, the task ID) and the gates of `vtf validate` (G1, G2, G3,
   G4, G7, with the program re-run and the camera and settle checks) are re-run on the copy with
   no new render. Each task's unmutated copy must pass first. Checks outside the gates are
   reported beside them: the G7 hashes recorded at validation (as `vtf verify` compares them),
   the task ID recomputed as a content hash, and FROZEN.json's sha256 when the run has one.
3. Broken programs, against the tests and the second computation. Hand-written faults
   (scripts/proof/faults.py) for each of the 12 question families, and the two faults the
   founder's blind audit found in v1, are loaded in a subprocess in place of the real module
   (the patched copy is written under out/mutation/programs/; the repository is never changed).
   For each: do the program and gate tests fail, and do the recomputed answers on a sample of
   the run's tasks disagree with the shipped answers or with G2's answer from the pixels?

Everything is seeded, reads the run without writing into it, and needs no Blender, no model and
no network. A survivor is a finding to state, not a failure to hide: the exit code is non-zero
only when a mutant that must be caught survives and is not a documented finding (KNOWN).
--quick samples fewer tasks and one program fault per family, for a small or fresh run.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUITE_VERSION = "1.0.0"
SEED = 13
MOVE_M = 0.10  # how far a "moved" object moves on the table
HIDDEN_PER_TASK = 3  # hidden, out-of-frame or cut objects a question is re-pointed at, per kind
NEAR_DISTANCE_M = 0.05  # distance near tie: b moved this close to a (G4 needs 8 cm)
# The program and gate tests; the last file holds the tests this suite added for rules no test
# covered (each names the fault it kills).
PROGRAM_TESTS = ["tests/test_programs.py", "tests/test_programs_v2.py", "tests/test_gates.py",
                 "tests/test_proof_program_rules.py"]  # fmt: skip
ADDED_TESTS = "tests/test_proof_program_rules.py"

# Mutants that survive the checks they are aimed at, for a reason this report states. A known
# survivor is a finding, not a failure; anything else that survives fails the run.
KNOWN: dict[str, str] = {
    "image_swap_beauty": "The gates read the scene file and the data passes (object index, depth, "
    "masks), never the colour picture, so a swapped picture with the right passes beside it "
    "passes every gate. `vtf verify` catches it by re-rendering and comparing the picture (SSIM "
    "at least 0.999); this suite cannot render, so it reports the SSIM the swapped picture "
    "scores against the stored one.",
    "task_seed": "The gates rebuild a task from the scene file; the seed copied into task.json is "
    "read by no gate and is not part of the task ID. Only a cross-check of task.json against "
    "the scene file catches it (this suite's identity check).",
    "task_version": "No gate reads task.json's versions; the task ID, a content hash over them, "
    "catches the edit when it is recomputed (this suite's identity check).",
    "task_id": "No gate reads the task ID; recomputing it as a content hash catches the edit "
    "(this suite's identity check), and on a frozen run FROZEN.json's manifest hash does.",
}


# Program faults no check notices, each with what it means (filled from the report's findings).
PROGRAM_SURVIVORS: dict[str, str] = {}


# =============================================================================================
# worker mode: runs in a subprocess with one module replaced by its patched copy
# =============================================================================================


def _install_patch(module: str, patched_file: str) -> None:
    """Load `module` from `patched_file` instead of its real source (same __file__, so paths
    computed from it still point into the repository)."""
    import importlib.abc
    import importlib.machinery

    source = Path(patched_file).read_text(encoding="utf-8")

    class _Loader(importlib.abc.Loader):
        def __init__(self, origin: str) -> None:
            self.origin = origin

        def create_module(self, spec):  # noqa: ANN001
            return None

        def exec_module(self, mod) -> None:  # noqa: ANN001
            exec(compile(source, self.origin, "exec"), mod.__dict__)  # noqa: S102

    class _Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path, target=None):  # noqa: ANN001
            if name != module:
                return None
            spec = importlib.machinery.PathFinder.find_spec(name, path)
            if spec is not None:
                spec.loader = _Loader(spec.origin)
            return spec

    sys.meta_path.insert(0, _Finder())


def _worker(argv: list[str]) -> int:
    mode, spec_path, *rest = argv
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    if spec.get("module"):
        _install_patch(spec["module"], spec["patched_file"])
    if mode == "pytest":
        import pytest
        from hypothesis import settings

        # Property tests draw seeded examples and keep no example database, so whether a fault
        # is caught does not depend on the run before it.
        settings.register_profile("mutation", derandomize=True, database=None)
        settings.load_profile("mutation")
        return int(pytest.main(rest))
    if mode == "recompute":
        out = _recompute(spec)
        Path(spec["out"]).write_text(json.dumps(out) + "\n", encoding="utf-8")
        return 0
    raise SystemExit(f"unknown worker mode {mode}")


def _recompute(spec: dict) -> list[dict]:
    """Each task's answer recomputed by the (patched) program, and G2's pixel check of it."""
    from vtf.core.hashing import sha256_json
    from vtf.core.io import read_manifest, read_scene, read_task
    from vtf.core.layout import RENDER_MANIFEST, RunLayout
    from vtf.core.program import CompiledQuestion, ProgramReject
    from vtf.programs import run_program
    from vtf.validate.gates.g2_second_computation import check_g2
    from vtf.validate.pixels import CameraPasses

    run = Path(spec["run"])
    lay = RunLayout(run)
    cache: dict[tuple[str, str], Any] = {}
    out = []
    tasks = sorted((read_task(run / rel) for rel in spec["tasks"]),
                   key=lambda t: (t.scene_id, t.camera_id, t.task_id))  # fmt: skip
    for task in tasks:
        rec: dict[str, Any] = {"task_id": task.task_id, "family": task.family}
        key = (task.scene_id, task.camera_id)
        if key not in cache:
            cache.clear()  # one scene and camera at a time: passes and masks are large
            rdir = lay.render_dir(task.scene_id)
            manifest = read_manifest(rdir / RENDER_MANIFEST)
            settled = read_scene(rdir / manifest.settled_scene_file)
            cam = settled.camera(task.camera_id)
            cache[key] = (settled, CameraPasses.load(rdir, cam, manifest.camera(task.camera_id)))
        settled, passes = cache[key]
        try:
            res = run_program(task.program.name, task.program.params, settled, task.camera_id)
        except ProgramReject as exc:
            rec.update(status="rejected", reason=exc.reason)
            out.append(rec)
            continue
        except Exception as exc:  # a fault can crash a program: that is a detection too
            rec.update(status="error", reason=f"{type(exc).__name__}: {str(exc)[:120]}")
            out.append(rec)
            continue
        same = sha256_json(res.answer) == sha256_json(task.answer)
        if same and task.answer_type == "number" and res.tolerance is not None:
            same = abs(float(res.tolerance) - float(task.tolerance or 0)) < 1e-9
        q = CompiledQuestion(family=task.family, template_id=task.template_id,
                             question=task.question, camera_id=task.camera_id,
                             program=task.program, result=res)  # fmt: skip
        try:
            g2 = check_g2(q, settled, passes, None)
            g2_ok, g2_reason = g2.passed, g2.evidence.get("reason")
        except Exception as exc:  # noqa: BLE001
            g2_ok, g2_reason = False, f"error: {type(exc).__name__}"
        rec.update(status="answered", same=same, g2_ok=bool(g2_ok), g2_reason=g2_reason,
                   answer=res.answer)  # fmt: skip
        out.append(rec)
    return out


# =============================================================================================
# shared helpers
# =============================================================================================


def _j(value: Any) -> str:
    return json.dumps({"answer": value})


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        parts = path.resolve().parts
        if "out" in parts:
            i = len(parts) - 1 - parts[::-1].index("out")
            return "/".join(parts[i:])
        return path.as_posix()


def _rng(*keys: Any):
    from vtf.core.rng import derive_seed, make_rng

    return make_rng(derive_seed(SEED, *[str(k) for k in keys]))


def load_rows(run: Path) -> list:
    from vtf.eval.runner import manifest_rows

    return manifest_rows(run)


# =============================================================================================
# layer 1: broken answers against the scorer
# =============================================================================================


def _objects(task) -> tuple[list, str | None]:
    """The task's scene objects and the id its answer names ('table', or None)."""
    from vtf.core.vocab import resolve_object

    objs = list(task.scene_objects or [])
    if task.answer_type != "object" or not objs:
        return objs, None
    r = resolve_object(task.answer, objs)
    return objs, ("table" if r.kind == "table" else r.ids[0] if r.kind == "object" else None)


def wrong_values(task) -> list[tuple[str, Any]]:
    """Plausible wrong answers (canonical values) by rule for the task's answer type."""
    t, out = task.answer, []
    at = task.answer_type
    if at == "int":
        for d in (1, 2, -1, -2):
            v = int(t) + d
            if v >= 0 and not (task.tolerance is not None and abs(d) <= task.tolerance):
                out.append((f"count_{'plus' if d > 0 else 'minus'}_{abs(d)}", v))
    elif at == "bool":
        out.append(("opposite", not bool(t)))
    elif at == "number":
        tol = float(task.tolerance or 0.0)
        truth = float(t)
        out.append(("just_outside_above", round(truth + tol + 0.05, 2)))
        if truth - tol - 0.05 > 0:
            out.append(("just_outside_below", round(truth - tol - 0.05, 2)))
        out.append(("far_outside", round(truth + 10 * tol + 10, 1)))
    elif at == "object":
        objs, truth_id = _objects(task)
        for o in objs:
            if o.id != truth_id:
                out.append(("other_object", o.name))
        if truth_id != "table":
            out.append(("table", "table"))
    elif at == "set":
        from vtf.core.vocab import resolve_object

        objs = list(task.scene_objects or [])
        truth = list(t) if isinstance(t, list) else []
        ids = set()
        for name in truth:
            r = resolve_object(name, objs)
            ids.update(r.ids)
        others = [o for o in objs if o.id not in ids]
        for i in range(len(truth)):
            out.append(("set_drop_one", truth[:i] + truth[i + 1 :]))
        for o in others:
            out.append(("set_add_one", [*truth, o.name]))
        if truth and others:
            out.append(("set_swap_one", [*truth[1:], others[0].name]))
        if truth:
            out.append(("set_empty", []))
        all_names = [o.name for o in objs]
        if sorted(all_names) != sorted(truth) and len(all_names) > len(truth) + 1:
            out.append(("set_all_objects", all_names))
        out.append(("set_table", ["table"]))
    flat = task.shortcut_answer
    if flat is not None and flat != t:
        out.append(("flat_picture", flat))
    return out


def right_values(task) -> list[tuple[str, Any]]:
    """The right answer said differently, within what the scorer documents."""
    from vtf.core.vocab import NUMBER_WORDS, full_name

    t, at, out = task.answer, task.answer_type, []
    if at == "int":
        words = {v: k for k, v in NUMBER_WORDS.items()}
        out += [("digits_as_text", str(t)), ("with_noun", f"{t} objects"),
                ("float", float(t)), ("sentence", f"There are {t}.")]  # fmt: skip
        if int(t) in words:
            out.append(("number_word", words[int(t)]))
    elif at == "bool":
        word = "yes" if t else "no"
        out += [("word", word), ("capitalised", word.capitalize() + "."),
                ("true_false", "true" if t else "false")]  # fmt: skip
    elif at == "number":
        tol, truth = float(task.tolerance or 0.0), float(t)
        out += [("inside_half_tolerance", round(truth + tol / 2, 2)),
                ("inside_below", round(truth - tol / 2, 2)),
                ("with_cm", f"{truth} cm"), ("in_mm", f"{truth * 10:.1f} mm"),
                ("in_m", f"{truth / 100:.4f} m")]  # fmt: skip
        if tol > 0.2:
            out.append(("just_inside", round(truth + tol - 0.1, 2)))
    elif at == "object":
        out += [("upper_case", str(t).upper()), ("article", f"The {t}.")]
        objs, truth_id = _objects(task)
        obj = next((o for o in objs if o.id == truth_id), None)
        if obj is not None and full_name(obj) != t:
            out.append(("full_name", full_name(obj)))
    elif at == "set":
        truth = list(t) if isinstance(t, list) else []
        if truth:
            out += [("reversed", truth[::-1]), ("upper_case", [x.upper() for x in truth]),
                    ("articles", [f"the {x}" for x in truth]),
                    ("one_string", ", ".join(truth[:-1]) + (" and " if len(truth) > 1 else "")
                     + truth[-1])]  # fmt: skip
        else:
            out += [("none_word", "none"), ("nothing", "nothing"), ("empty_list", []),
                    ("none_sentence", "There are none.")]  # fmt: skip
    return out


def malformed(task, wrong: list[tuple[str, Any]]) -> list[tuple[str, str]]:
    """Replies with no readable answer, or one that hedges or changes its mind (raw text)."""
    t, at = task.answer, task.answer_type
    out = [
        ("empty_reply", ""),
        ("prose", "I cannot tell from this image."),
        ("null", _j(None)),
        ("empty_string", _j("")),
        ("empty_object", _j({})),
        ("wrong_key", json.dumps({"result": t})),
        ("truncated_json", '{"answer": ' + json.dumps(t)),
        ("bare_value", json.dumps(t) if not isinstance(t, str) else t),
    ]
    if at == "int":
        out.append(("hedge", _j(f"{t} or {int(t) + 1}")))
    elif at == "bool":
        out.append(("hedge", _j("yes or no")))
    elif at == "number":
        tol = float(task.tolerance or 1.0)
        out.append(("hedge", _j(f"between {float(t) - tol / 2:.1f} and {float(t) + tol / 2:.1f}")))
    elif at == "object":
        other = next((v for k, v in wrong if k == "other_object"), None)
        if other:
            out.append(("hedge", _j(f"{t} or {other}")))
    elif at == "set":
        objs = [o.name for o in task.scene_objects or []]
        if len(objs) >= 2:
            out.append(("hedge", _j([*(t or []), f"{objs[0]} or {objs[1]}"])))
    if wrong:
        out.append(("changes_its_mind", f"{_j(t)}\nOn reflection: {_j(wrong[0][1])}"))
    return out


def answer_mutants(task) -> list[tuple[str, str, bool]]:
    """(kind, raw reply, must score right) for one task."""
    wrong = wrong_values(task)
    out = [(f"wrong.{k}", _j(v), False) for k, v in wrong]
    out += [(f"malformed.{k}", raw, False) for k, raw in malformed(task, wrong)]
    out += [(f"right.{k}", _j(v), True) for k, v in right_values(task)]
    return out


SCORER_FINDINGS = {
    "scorer.no_visible_objects": "A task whose picture shows no object (scene_objects empty) is "
    "scored by the old v0.1 rule for sets: 'none' and 'nothing' cannot be read and score wrong, "
    "while an empty string scores right. Only the empty list [] is read as intended.",
    "scorer.colourless_object": "An object with no colour word in the scene file cannot be ruled "
    "out by a colour, and words the vocabulary does not know are dropped, so a reply such as "
    "'blue cup' (no blue object, no cup) resolves to the one visible object without a colour "
    "word, and scores right when that object is the answer.",
}


def explain_answer_survivor(task, raw: str) -> str | None:
    """Which documented scorer finding explains a layer-1 survivor, or None."""
    from vtf.core.vocab import parse_name_words, resolve_object

    if task.answer_type in ("object", "set") and not task.scene_objects:
        return "scorer.no_visible_objects"
    if task.answer_type == "object":
        try:
            value = json.loads(raw)["answer"]
        except (ValueError, KeyError, TypeError):
            return None
        r = resolve_object(value, task.scene_objects)
        if r.kind == "object":
            obj = next(o for o in task.scene_objects if o.id == r.ids[0])
            cats = {o.category for o in task.scene_objects}
            words = parse_name_words(value, extra_nouns=cats)
            if obj.color_name is None and (words.colours or not words.nouns):
                return "scorer.colourless_object"
    return None


def scorer_findings(run: Path) -> dict:
    """What the two scorer findings touch, measured from the run's stored files: tasks that
    show no object, and stored model replies marked right on a colour word with no noun the
    vocabulary knows (split by whether the object they resolve to has a colour word at all)."""
    from vtf.core.io import read_jsonl, read_task
    from vtf.core.vocab import parse_name_words, resolve_object, split_items

    tasks = {r.task_id: read_task(run / r.path) for r in load_rows(run)}
    empty = [t for t in tasks.values() if not t.scene_objects]
    empty_sets = [t for t in empty if t.answer_type in ("object", "set")]
    files = [*sorted(run.glob("sweep/*/results.jsonl")),
             *sorted((run / "eval").glob("*/results.jsonl"))]
    replies = Counter()
    colour_only: dict[str, Counter] = defaultdict(Counter)
    examples: list[dict] = []
    task_ids: dict[str, set] = defaultdict(set)
    on_empty = Counter()
    for f in files:
        source = f"{f.parent.parent.name}/{f.parent.name}"
        for rec in read_jsonl(f):
            t = tasks.get(rec["task_id"])
            if t is None:
                continue
            if t in empty_sets:
                on_empty["replies"] += 1
                on_empty["marked_right"] += bool(rec.get("correct"))
            if t.answer_type not in ("object", "set") or not rec.get("correct"):
                continue
            replies[source] += 1
            from vtf.eval.scorer import extract_answer

            value = extract_answer(rec.get("raw_response") or "")
            items = [value] if t.answer_type == "object" else (split_items(value) or [])
            cats = {o.category for o in t.scene_objects}
            for it in items:
                if not isinstance(it, str):
                    continue
                w = parse_name_words(it, extra_nouns=cats)
                if w.nouns or w.table or w.none or not w.colours:
                    continue
                r = resolve_object(it, t.scene_objects)
                obj = next((o for o in t.scene_objects if r.ids and o.id == r.ids[0]), None)
                unchecked = obj is not None and obj.color_name is None
                key = "colour_unchecked" if unchecked else "colour_matches"
                colour_only[source][key] += 1
                task_ids[key].add(t.task_id)
                if unchecked and len(examples) < 8:
                    examples.append({"source": source, "task_id": t.task_id, "family": t.family,
                                     "reply": it, "truth": t.answer})  # fmt: skip
                break
    total = Counter()
    for c in colour_only.values():
        total.update(c)
    return {
        "no_visible_objects": {
            "tasks": len(empty), "object_or_set_tasks": len(empty_sets),
            "task_ids": [t.task_id for t in empty_sets],
            "families": dict(Counter(t.family for t in empty_sets)),
            "stored_replies": on_empty["replies"], "stored_marked_right": on_empty["marked_right"],
        },
        "colourless_object": {
            "result_files": [_rel(f) for f in files],
            "right_object_or_set_marks": dict(replies),
            "right_on_colour_alone": {k: dict(v) for k, v in sorted(colour_only.items())},
            "colour_matches_replies": total["colour_matches"],
            "colour_unchecked_replies": total["colour_unchecked"],
            "colour_matches_tasks": len(task_ids["colour_matches"]),
            "colour_unchecked_tasks": len(task_ids["colour_unchecked"]),
            "unchecked_examples": examples,
        },
    }  # fmt: skip


def layer_answers(run: Path) -> dict:
    from vtf.core.io import read_task
    from vtf.eval.runner import score_task

    t0 = time.perf_counter()
    made = caught = 0
    by_kind: dict[str, Counter] = defaultdict(Counter)
    by_family: dict[str, Counter] = defaultdict(Counter)
    survivors: dict[str, list] = defaultdict(list)
    rows = load_rows(run)
    for row in rows:
        task = read_task(run / row.path)
        for kind, raw, must_right in answer_mutants(task):
            ok = score_task(task, raw).correct
            good = ok == must_right
            made += 1
            caught += good
            by_kind[kind]["made"] += 1
            by_kind[kind]["caught"] += good
            by_family[task.family]["made"] += 1
            by_family[task.family]["caught"] += good
            if not good:
                why = explain_answer_survivor(task, raw)
                survivors[kind].append({"task_id": task.task_id, "family": task.family,
                                        "truth": task.answer, "reply": raw,
                                        "explained_by": why})  # fmt: skip
    wrong = {k: v for k, v in by_kind.items() if not k.startswith("right.")}
    right = {k: v for k, v in by_kind.items() if k.startswith("right.")}
    return {
        "tasks": len(rows),
        "made": made,
        "caught": caught,
        "survivors": sum(len(v) for v in survivors.values()),
        "must_score_wrong": {"made": sum(c["made"] for c in wrong.values()),
                             "caught": sum(c["caught"] for c in wrong.values())},
        "must_score_right": {"made": sum(c["made"] for c in right.values()),
                             "caught": sum(c["caught"] for c in right.values())},
        "by_kind": {k: dict(v) for k, v in sorted(by_kind.items())},
        "by_family": {k: dict(v) for k, v in sorted(by_family.items())},
        "survivor_kinds": {k: {"n": len(v), "examples": v[:3],
                               "explained": dict(Counter(str(x["explained_by"]) for x in v))}
                           for k, v in sorted(survivors.items())},
        "findings_measured": scorer_findings(run),
        "seconds": round(time.perf_counter() - t0, 1),
    }  # fmt: skip


# =============================================================================================
# layer 2: broken tasks against the gates
# =============================================================================================

GATE_EXPECT: dict[str, tuple[str, ...]] = {
    "key_swap": ("G1",),
    "moved_in_scene_file": ("G2", "G7"),
    "moved_in_settled_file": ("G2", "G7"),
    "identity_swap": ("G2",),
    "image_swap_render": ("G2",),
    "image_swap_beauty": ("G2",),
    "hidden_target_occluded": ("G3",),
    "hidden_target_out_of_frame": ("G3",),
    "hidden_target_cut_by_frame": ("G3",),
    "near_tie_scene": ("G4",),
    "near_tie_metric_margin": ("G4",),
    "near_tie_pixel_margin": ("G4",),
    "seed_in_run_file": ("G7",),
    "seed_in_scene_file": ("G7",),
    "generator_version": ("G7",),
    "recipe_version": ("G7",),
    "task_seed": ("G7",),
    "task_version": ("G7",),
    "task_id": ("G7",),
}
GATE_CHECKS = ("settle", "camera", "program", "G1", "G2", "G3", "G4", "G7")
SWAP_FIELDS = ("source", "shape", "category", "color_name", "size_word", "rgb", "roughness",
               "metallic", "dimensions", "scale")  # fmt: skip


class GateLab:
    """Copies of sampled scenes under out/mutation/gates/, and the gates re-run on them."""

    def __init__(self, run: Path, work: Path) -> None:
        from vtf.core.layout import RunLayout

        self.run = run
        self.lay = RunLayout(run)
        self.work = work
        self.base_dir = work / "base"
        frozen = run / "FROZEN.json"
        self.frozen = json.loads(frozen.read_text())["sha256"] if frozen.is_file() else None
        self._regen: dict[tuple, bytes | None] = {}
        self._ctx: dict[tuple, Any] = {}

    # --- copies ---------------------------------------------------------------------------

    def base(self, scene_id: str, task_paths: list[str]) -> Path:
        """A copy of one scene (scene file, render folder without the 3D export), the run file,
        the manifest and the given tasks, laid out as a run."""
        from vtf.core.layout import RunLayout

        root = self.base_dir / scene_id
        if root.exists():
            for rel in task_paths:
                if not (root / rel).exists():
                    (root / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(self.run / rel, root / rel)
            return root
        lay = RunLayout(root)
        src = self.lay.scene_dir(scene_id)
        skip = shutil.ignore_patterns("scene.glb", "render.log", "validate")
        shutil.copytree(src, lay.scene_dir(scene_id), ignore=skip)
        for name in ("run.json", "manifest.jsonl"):
            shutil.copy2(self.run / name, root / name)
        for rel in task_paths:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.run / rel, root / rel)
        return root

    def overlay(self, base: Path, name: str, changes: dict[str, bytes]) -> Path:
        """A mutant folder: every file of `base` linked, except `changes` (path -> new bytes)."""
        dst = self.work / name
        if dst.exists():
            shutil.rmtree(dst)
        for path in base.rglob("*"):
            if path.is_file():
                rel = path.relative_to(base).as_posix()
                out = dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                if rel in changes:
                    out.write_bytes(changes[rel])
                else:
                    out.symlink_to(path.resolve())
        for rel, data in changes.items():
            if not (dst / rel).exists():
                (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                (dst / rel).write_bytes(data)
        return dst

    # --- the gates on a copy ---------------------------------------------------------------

    def evaluate(self, root: Path, task_rel: str, *, rerun_key: bool = False,
                 result_edit: dict | None = None) -> dict:  # fmt: skip
        """Re-run validate's checks for one task on a copy: settle, camera, the program, G1, G2,
        G3, G4, G7. Then the checks outside the gates. Returns what failed, and context."""
        from vtf.core.hashing import sha256_array, sha256_file, sha256_json
        from vtf.core.io import read_manifest, read_model, read_scene, read_task
        from vtf.core.layout import RENDER_MANIFEST, RunLayout
        from vtf.core.program import CompiledQuestion, ProgramReject
        from vtf.core.scene import RunInfo
        from vtf.package.writer import make_task_id
        from vtf.programs import run_program
        from vtf.validate.pipeline import (
            CameraContext,
            question_gates,
            regenerate_scene_bytes,
            scene_determinism,
            settle_problems,
        )

        lay = RunLayout(root)
        task = read_task(root / task_rel)
        sid = task.scene_id
        run_info = read_model(lay.run_file, RunInfo)
        scene_file, rdir = lay.scene_file(sid), lay.render_dir(sid)
        manifest = read_manifest(rdir / RENDER_MANIFEST)
        settled = read_scene(rdir / manifest.settled_scene_file)
        failed: dict[str, Any] = {}
        sp = settle_problems(manifest, settled)
        if sp:
            failed["settle"] = sorted(sp)
        recipe = Path(run_info.recipe)
        recipe_key = recipe.read_bytes() if recipe.is_file() else b""
        rkey = (run_info.model_dump_json(), recipe_key, sid)
        if rkey not in self._regen:
            self._regen[rkey] = regenerate_scene_bytes(run_info, root, sid)
        regen = self._regen[rkey]

        def hashes_fn(index, depth):  # noqa: ANN001
            return scene_determinism(scene_file, rdir, manifest, index, depth, regen)

        cam_out = manifest.camera(task.camera_id)
        ckey = (task.camera_id, sha256_file(rdir / manifest.settled_scene_file),
                sha256_file(rdir / cam_out.index), sha256_file(rdir / cam_out.depth))
        if ckey in self._ctx:  # same scene and passes: reuse the ray casts, redo the hashes
            ctx = copy.copy(self._ctx[ckey])
            ctx.hashes = hashes_fn(ctx.passes.index, ctx.passes.depth)
        else:
            ctx = self._ctx[ckey] = CameraContext(settled, rdir, cam_out, hashes_fn, True)
            while len(self._ctx) > 4:  # passes and masks are large: keep the latest few
                self._ctx.pop(next(iter(self._ctx)))
        if not ctx.render_check["camera_ok"]:
            failed["camera"] = "camera_mismatch"
        result = None
        try:
            result = run_program(task.program.name, task.program.params, settled, task.camera_id)
        except ProgramReject as exc:
            failed["program"] = exc.reason
        except Exception as exc:  # noqa: BLE001 - a crash stops validate: noticed, loudly
            failed["program"] = f"crash: {type(exc).__name__}: {str(exc)[:80]}"
        if result is not None:
            if not rerun_key:
                result = result.model_copy(update={"answer": task.answer})
            if result_edit:
                result = result.model_copy(update=result_edit)
            q = CompiledQuestion(family=task.family, template_id=task.template_id,
                                 question=task.question, camera_id=task.camera_id,
                                 program=task.program, result=result)  # fmt: skip
            gates = question_gates(q, settled, ctx.passes, ctx.vis, ctx.hashes, ctx.rig,
                                   ctx.render_check)  # fmt: skip
            for g, res in gates.items():
                if not res.passed:
                    failed[g] = res.evidence.get("reason", "failed")

        # outside the gates ------------------------------------------------------------------
        outside: dict[str, Any] = {}
        q0 = CompiledQuestion(family=task.family, template_id=task.template_id,
                              question=task.question, camera_id=task.camera_id,
                              program=task.program)  # fmt: skip
        ident = []
        if make_task_id(task.scene_hash, q0, task.answer, task.versions) != task.task_id:
            ident.append("task_id")
        if sha256_json(settled) != task.scene_hash:
            ident.append("scene_hash")
        if settled.meta.seed != task.seed:
            ident.append("seed")
        if ident:
            outside["identity"] = ident
        g7 = task.gates["G7"].evidence if "G7" in task.gates else {}
        now = {
            "scene_sha256": sha256_file(scene_file),
            "settled_sha256": sha256_file(rdir / manifest.settled_scene_file),
            "index_sha256": sha256_array(ctx.passes.index),
            "depth_sha256": sha256_array(ctx.passes.depth),
            "answer_sha256": sha256_json(task.answer),
        }
        diff = sorted(k for k, v in now.items() if k in g7 and g7[k] != v)
        if diff:
            outside["recorded_hashes"] = diff
        if self.frozen and "manifest.jsonl" in self.frozen:
            if sha256_file(root / "manifest.jsonl") != self.frozen["manifest.jsonl"]:
                outside["freeze"] = ["manifest.jsonl"]
        return {"failed": failed, "outside": outside, "ctx": ctx, "settled": settled,
                "task": task, "result": result}  # fmt: skip


def _model_bytes(model) -> bytes:
    from vtf.core.io import model_json

    return model_json(model).encode("utf-8")


def _move(scene, object_id: str, dxy: tuple[float, float]):
    objs = []
    for o in scene.objects:
        if o.id == object_id:
            p = list(o.pose.position)
            p[0] += dxy[0]
            p[1] += dxy[1]
            o = o.model_copy(update={"pose": o.pose.model_copy(update={"position": tuple(p)})})
        objs.append(o)
    return scene.model_copy(update={"objects": objs})


def _forged(task, **update):
    """The task with `update` applied and a task ID recomputed to match (a consistent forgery,
    so that only the gates can tell)."""
    from vtf.core.program import CompiledQuestion
    from vtf.package.writer import make_task_id

    t = task.model_copy(update=update)
    q = CompiledQuestion(family=t.family, template_id=t.template_id, question=t.question,
                         camera_id=t.camera_id, program=t.program)  # fmt: skip
    return t.model_copy(update={"task_id": make_task_id(t.scene_hash, q, t.answer, t.versions)})


def _decision(trace: list[dict]) -> dict:
    return next((s for s in trace if s.get("step") == "decision"), {})


def gate_mutants(lab: GateLab, root: Path, base_eval: dict, task_rel: str,
                 other_scene: tuple[str, str] | None) -> list[dict]:  # fmt: skip
    """Every applicable broken copy of one task: [{kind, root, rerun_key, result_edit, note}]."""
    from vtf.core.layout import RENDER_MANIFEST, RunLayout
    from vtf.core.program import ProgramRef
    from vtf.core.projection import world_to_camera
    from vtf.core.scene import RunInfo
    from vtf.programs import run_program
    from vtf.validate.gates.g3_evidence_visible import thresholds
    from vtf.validate.gates.g4_no_near_ties import metric_threshold, pixel_threshold

    task, settled, ctx, result = (base_eval[k] for k in ("task", "settled", "ctx", "result"))
    lay = RunLayout(root)
    sid, cam_id = task.scene_id, task.camera_id
    rng = _rng("gates", task.task_id)
    scene_rel = lay.scene_file(sid).relative_to(root).as_posix()
    rdir_rel = lay.render_dir(sid).relative_to(root).as_posix()
    settled_rel = f"{rdir_rel}/scene.settled.json"
    manifest = json.loads((root / rdir_rel / RENDER_MANIFEST).read_text())
    cam_out = next(c for c in manifest["cameras"] if c["camera_id"] == cam_id)
    by_id = {o.id: o for o in settled.objects}
    evidence = [o for o in task.evidence_object_ids if o in by_id]
    muts: list[dict] = []
    name = f"m/{task.task_id}"

    def add(kind: str, changes: dict[str, bytes], note: str, tag: str = "", **kw) -> None:
        muts.append({"kind": kind, "root": lab.overlay(root, f"{name}/{kind}{tag}", changes),
                     "note": note, **kw})  # fmt: skip

    # 1. the answer key swapped for another plausible answer (task ID recomputed to match)
    wrong = wrong_values(task)
    pick = next((v for k, v in wrong if k in ("other_object", "count_plus_1", "opposite",
                                              "far_outside", "set_drop_one", "set_add_one")),
                wrong[0][1] if wrong else None)  # fmt: skip
    if pick is not None:
        forged = _forged(task, answer=pick)
        add("key_swap", {task_rel: _model_bytes(forged)}, f"key {task.answer!r} -> {pick!r}")

    # 2-3. an evidence object moved 10 cm, in the sampled scene file or the settled one
    if evidence:
        oid = evidence[int(rng.integers(len(evidence)))]
        ang = float(rng.uniform(0, 2 * math.pi))
        dxy = (MOVE_M * math.cos(ang), MOVE_M * math.sin(ang))
        from vtf.core.io import read_scene

        sampled = read_scene(root / scene_rel)
        add("moved_in_scene_file", {scene_rel: _model_bytes(_move(sampled, oid, dxy))},
            f"{oid} moved 10 cm in scene.json", moved=oid)
        add("moved_in_settled_file", {settled_rel: _model_bytes(_move(settled, oid, dxy))},
            f"{oid} moved 10 cm in scene.settled.json", moved=oid)

    # 4. two objects' identities swapped (everything but pose and index)
    if evidence and len(settled.objects) > 1:
        oid = evidence[0]
        a = by_id[oid]
        vis = ctx.vis
        pool = [o for o in settled.objects if o.id != oid and o.category != a.category
                and vis[o.pass_index].visible_pixels > 0] or \
               [o for o in settled.objects if o.id != oid]  # fmt: skip
        b = pool[int(rng.integers(len(pool)))]
        fa, fb = ({f: getattr(x, f) for f in SWAP_FIELDS} for x in (a, b))
        objs = [o.model_copy(update=fb) if o.id == a.id else o.model_copy(update=fa)
                if o.id == b.id else o for o in settled.objects]  # fmt: skip
        swapped = settled.model_copy(update={"objects": objs})
        add("identity_swap", {settled_rel: _model_bytes(swapped)},
            f"{a.id} ({a.category}) and {b.id} ({b.category}) swapped")

    # 5-6. the image swapped for another scene's (the whole render, or the picture only)
    if other_scene is not None:
        other_root, other_sid = other_scene
        olay = RunLayout(Path(other_root))
        oman = json.loads((olay.render_dir(other_sid) / RENDER_MANIFEST).read_text())
        ocam = next((c for c in oman["cameras"] if c["camera_id"] == cam_id), None)
        if ocam is not None and tuple(ocam["resolution"]) == tuple(cam_out["resolution"]):
            odir = olay.render_dir(other_sid)
            beauty = {f"{rdir_rel}/{cam_out['beauty']}": (odir / ocam["beauty"]).read_bytes()}
            add("image_swap_beauty", beauty, f"picture from {other_sid}")
            render = dict(beauty)
            render[f"{rdir_rel}/{cam_out['index']}"] = (odir / ocam["index"]).read_bytes()
            if Path(cam_out["depth"]).suffix == Path(ocam["depth"]).suffix:
                render[f"{rdir_rel}/{cam_out['depth']}"] = (odir / ocam["depth"]).read_bytes()
            add("image_swap_render", render, f"picture, index and depth from {other_sid}")

    # 7. the question pointed at an object that is hidden, out of frame, or cut by the frame
    params = dict(task.program.params)
    obj_keys = [k for k, v in params.items()
                if isinstance(v, str) and v in by_id and k != "container"]  # fmt: skip
    vis, in_frame = ctx.vis, ctx.in_frame
    groups: dict[str, list] = {"hidden_target_occluded": [], "hidden_target_out_of_frame": [],
                               "hidden_target_cut_by_frame": []}  # fmt: skip
    for o in settled.objects:
        if o.id in evidence:
            continue
        v = vis[o.pass_index]
        share = in_frame.get(o.pass_index, 1.0)
        raw = v.visible_pixels / v.amodal_pixels if v.amodal_pixels else 0.0
        px, frac = thresholds(task.family, task.program.params, o.id)  # G3's own, per family
        if v.amodal_pixels == 0:
            groups["hidden_target_out_of_frame"].append(o)
        elif share < 1.0 and v.visible_pixels >= px and raw >= frac > v.fraction:
            groups["hidden_target_cut_by_frame"].append(o)
        elif share >= 1.0 and 0 < v.visible_pixels and (v.visible_pixels < px or v.fraction < frac):
            groups["hidden_target_occluded"].append(o)
    picks = [(kind, cands[int(i)]) for kind, cands in groups.items()
             for i in rng.permutation(len(cands))[:HIDDEN_PER_TASK]]  # fmt: skip
    for kind, h in picks:
        new = dict(params)
        if obj_keys:
            new[obj_keys[-1]] = h.id
        elif task.program.name == "count_category":
            new["category"] = h.category
        elif task.program.name == "count_color" and h.color_name:
            new["color"] = h.color_name
        else:
            continue
        program = ProgramRef(name=task.program.name, params=new)
        try:  # the task the factory would write for this question: its answer and ID match
            res = run_program(program.name, program.params, settled, cam_id)
            forged = _forged(task, program=program, answer=res.answer)
        except Exception:  # noqa: BLE001 - the program refuses (or crashes on) it
            forged = _forged(task, program=program)
        add(kind, {task_rel: _model_bytes(forged)}, f"question now about {h.id} ({h.category})",
            tag=f"_{h.id}", rerun_key=True)

    # 8. a near tie: the runner-up moved inside the margin (scene), or the program's margin
    dec = _decision(result.trace) if result is not None else {}
    moved = None
    if task.family == "nearest_to_gripper" and dec.get("runner_up"):
        tip = settled.gripper.tip.position
        r = by_id[dec["runner_up"]]
        d = (tip[0] - r.pose.position[0], tip[1] - r.pose.position[1])
        n = math.hypot(*d) or 1.0
        step = float(dec["gap_m"]) - float(dec["threshold_m"]) / 2
        moved = (r.id, (d[0] / n * step, d[1] / n * step))
    elif task.family == "front_to_back" and dec.get("farther"):
        r = by_id[dec["farther"]]
        fwd = world_to_camera(settled.camera(cam_id))[2, :3]
        fxy = math.hypot(fwd[0], fwd[1]) or 1.0
        step = (float(dec["gap_m"]) - float(dec["threshold_m"]) / 2) / fxy
        moved = (r.id, (-fwd[0] / fxy * step, -fwd[1] / fxy * step))
    elif task.family == "distance":
        a, b = by_id[params["a"]], by_id[params["b"]]
        d = (b.pose.position[0] - a.pose.position[0], b.pose.position[1] - a.pose.position[1])
        n = math.hypot(*d) or 1.0
        moved = (b.id, (d[0] / n * NEAR_DISTANCE_M - d[0], d[1] / n * NEAR_DISTANCE_M - d[1]))
    if moved is not None:
        add("near_tie_scene", {settled_rel: _model_bytes(_move(settled, moved[0], moved[1]))},
            f"{moved[0]} moved inside the margin")
    if result is not None:
        m_thr, p_thr = metric_threshold(task.family, task.rig), pixel_threshold(task.family)
        if m_thr is not None:
            add("near_tie_metric_margin", {}, f"program margin {m_thr / 2} m (< {m_thr})",
                result_edit={"margin": m_thr / 2})
        if p_thr is not None:
            add("near_tie_pixel_margin", {}, f"program pixel margin {p_thr / 2} (< {p_thr})",
                result_edit={"margin_px": p_thr / 2})

    # 9. the seed, a version or the task ID edited
    from vtf.core.io import read_model, read_scene

    run_info = read_model(root / "run.json", RunInfo)
    seeds = dict(run_info.scenes)
    if sid in seeds:
        seeds[sid] = seeds[sid] + 1
        info = run_info.model_copy(update={"scenes": seeds})
        add("seed_in_run_file", {"run.json": _model_bytes(info)}, "run.json seed + 1")
    sampled = read_scene(root / scene_rel)
    meta = sampled.meta
    add("seed_in_scene_file", {scene_rel: _model_bytes(sampled.model_copy(update={
        "meta": meta.model_copy(update={"seed": meta.seed + 1})}))}, "scene.json seed + 1")
    add("generator_version", {scene_rel: _model_bytes(sampled.model_copy(update={
        "meta": meta.model_copy(update={"generator_version": meta.generator_version + "+edit"})}))},
        "scene.json generator_version edited")  # fmt: skip
    recipe = Path(run_info.recipe)
    recipe = recipe if recipe.is_absolute() else ROOT / recipe
    if recipe.is_file():
        text = recipe.read_text(encoding="utf-8")
        edited, n = re.subn(r'(?m)^(recipe_version:\s*")([^"]*)(")', r"\g<1>\g<2>+edit\g<3>", text)
        if n:
            copy = lab.work / "recipes" / f"{task.task_id}_{recipe.name}"
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_text(edited, encoding="utf-8")
            info = run_info.model_copy(update={"recipe": str(copy)})
            add("recipe_version", {"run.json": _model_bytes(info)}, "recipe_version edited")
    add("task_seed", {task_rel: _model_bytes(task.model_copy(update={"seed": task.seed + 1}))},
        "task.json seed + 1")
    versions = task.versions.model_copy(update={"programs": "9.9.9"})
    add("task_version", {task_rel: _model_bytes(task.model_copy(update={"versions": versions}))},
        "task.json versions.programs edited")
    new_id = task.task_id[:-1] + ("0" if task.task_id[-1] != "0" else "1")
    manifest_text = (root / "manifest.jsonl").read_text(encoding="utf-8")
    add("task_id", {task_rel: _model_bytes(task.model_copy(update={"task_id": new_id})),
                    "manifest.jsonl": manifest_text.replace(task.task_id, new_id).encode()},
        "task ID edited in task.json and the manifest")  # fmt: skip
    return muts


def _ssim(a: Path, b: Path) -> float:
    from skimage.metrics import structural_similarity

    from vtf.core.io import read_rgb_png

    x, y = read_rgb_png(a), read_rgb_png(b)
    return float(structural_similarity(x, y, channel_axis=2, data_range=255))


def layer_gates(run: Path, work: Path, per_family: int) -> dict:
    from vtf.eval.runner import per_group_sample

    t0 = time.perf_counter()
    work = work / "gates"
    if work.exists():
        shutil.rmtree(work)
    lab = GateLab(run, work)
    rows = [r for r in load_rows(run) if "_twin_" not in r.scene_id]
    picked = per_group_sample(rows, per_family, "family", ("rig",), SEED)
    by_scene: dict[str, list] = defaultdict(list)
    for r in picked:
        by_scene[r.scene_id].append(r.path)
    bases = {sid: lab.base(sid, paths) for sid, paths in by_scene.items()}
    scene_order = sorted(bases)

    results: list[dict] = []
    excluded: list[dict] = []
    for row in picked:
        base = bases[row.scene_id]
        ev = lab.evaluate(lab.overlay(base, f"m/{row.task_id}/unmutated", {}), row.path)
        if ev["failed"] or ev["outside"]:
            rec = {"task_id": row.task_id, "family": row.family, "failed": ev["failed"],
                   "outside": ev["outside"]}
            if "G3" in ev["failed"]:  # the audit's G3 fault: would v1's rule have passed it?
                rec["g3_passes_without_frame_share"] = _g3_without_frame_share(ev)
            excluded.append(rec)
            continue
        others = [s for s in scene_order if s != row.scene_id]
        other = None
        if others:
            o = others[int(_rng("other", row.task_id).integers(len(others)))]
            other = (str(bases[o]), o)
        for m in gate_mutants(lab, base, ev, row.path, other):
            res = lab.evaluate(m["root"], row.path, rerun_key=m.get("rerun_key", False),
                               result_edit=m.get("result_edit"))  # fmt: skip
            gates = sorted(res["failed"])
            outside = sorted(res["outside"])
            expect = GATE_EXPECT[m["kind"]]
            rec = {"kind": m["kind"], "task_id": row.task_id, "family": row.family,
                   "note": m["note"], "failed": res["failed"], "outside": res["outside"],
                   "caught_by_gates": bool(gates), "caught": bool(gates or outside),
                   "as_expected": any(g in gates for g in expect),
                   "rerun_evidence": res["result"].evidence_object_ids if res["result"] else None,
                   "moved": m.get("moved")}  # fmt: skip
            rec["cause"] = None if gates else gate_survivor_cause(rec)
            if m["kind"] == "image_swap_beauty":
                cam = res["ctx"].out
                rec["verify_ssim"] = round(_ssim(m["root"] / _render_rel(row, cam.beauty, lab),
                                                 base / _render_rel(row, cam.beauty, lab)), 4)
            results.append(rec)

    by_kind: dict[str, dict] = {}
    for kind in GATE_EXPECT:
        recs = [r for r in results if r["kind"] == kind]
        if not recs:
            continue
        catchers = Counter(c for r in recs for c in [*r["failed"], *r["outside"]])
        entry = {
            "made": len(recs),
            "caught": sum(r["caught"] for r in recs),
            "caught_by_gates": sum(r["caught_by_gates"] for r in recs),
            "caught_as_expected": sum(r["as_expected"] for r in recs),
            "expected": list(GATE_EXPECT[kind]),
            "caught_by": dict(catchers.most_common()),
            "survived": sum(not r["caught"] for r in recs),
            "survived_gates": sum(not r["caught_by_gates"] for r in recs),
        }
        if kind == "image_swap_beauty":
            ss = [r["verify_ssim"] for r in recs]
            entry["verify_ssim_max"] = max(ss)
            entry["verify_ssim_min_required"] = 0.999
        by_kind[kind] = entry
    survivors = [r for r in results if not r["caught_by_gates"]]
    return {
        "sample": {"per_family": per_family, "tasks": len(picked), "scenes": len(bases),
                   "seed": SEED, "stratified_by": ["family", "rig"]},
        "baseline": {"passed": len(picked) - len(excluded), "excluded": len(excluded),
                     "excluded_tasks": excluded,
                     "excluded_reasons": dict(Counter(f"{k}:{v}" for e in excluded
                                                      for k, v in {**e["failed"],
                                                                   **e["outside"]}.items()))},
        "made": len(results),
        "caught": sum(r["caught"] for r in results),
        "caught_by_gates": sum(r["caught_by_gates"] for r in results),
        "caught_as_expected": sum(r["as_expected"] for r in results),
        "caught_only_outside_gates": sum(r["caught"] and not r["caught_by_gates"] for r in results),
        "program_crashes": [{k: r[k] for k in ("kind", "task_id", "family", "note", "failed")}
                            for r in results
                            if str(r["failed"].get("program", "")).startswith("crash")],
        "survivors": sum(not r["caught"] for r in results),
        "gate_survivors": [{k: r[k] for k in ("kind", "task_id", "family", "note", "outside",
                                              "cause")} for r in survivors],
        "by_kind": by_kind,
        "mutants": results,
        "seconds": round(time.perf_counter() - t0, 1),
    }  # fmt: skip


def _g3_without_frame_share(ev: dict) -> bool:
    """G3 as validate 0.2.1 ran it (visibility inside the frame only) on an evaluated copy."""
    from vtf.validate.gates import g3_evidence_visible as g3

    ctx, settled, result = ev["ctx"], ev["settled"], ev["result"]
    if result is None:
        return False
    old = g3.visibility_table(ctx.passes.index, ctx.passes.amodal,
                              [o.pass_index for o in settled.objects])  # fmt: skip
    task = ev["task"]
    return g3.check_g3(result.evidence_object_ids, {o.id: o.pass_index for o in settled.objects},
                       old, family=task.family, params=task.program.params,
                       scene=settled).passed  # fmt: skip


GATE_CAUSES: dict[str, str] = {
    **KNOWN,
    "moved_non_evidence": "An object moved in the settled scene file stopped being evidence (the "
    "runner-up moved away, so the answer and the evidence objects are unchanged). G2 compares "
    "render and scene file only for the objects the answer depends on, so the gates pass; the "
    "task is still right for its picture. The hashes G7 recorded (`vtf verify`) and the scene "
    "hash in the task catch the edited file.",
}


def gate_survivor_cause(rec: dict) -> str | None:
    """Why a broken task passed every gate, when the reason is a documented one."""
    if rec["kind"] in KNOWN:
        return rec["kind"]
    if (rec["kind"] == "moved_in_settled_file" and rec.get("rerun_evidence") is not None
            and rec.get("moved") not in rec["rerun_evidence"]):  # fmt: skip
        return "moved_non_evidence"
    return None


def _render_rel(row, rel: str, lab: GateLab) -> str:
    return (lab.lay.render_dir(row.scene_id) / rel).relative_to(lab.run).as_posix()


def identity_census(run: Path) -> dict:
    """Every task of the run: does its ID recompute as a content hash, and do its scene hash and
    seed match the settled scene file? (The check the gate layer uses outside the gates.)"""
    from vtf.core.hashing import sha256_json
    from vtf.core.io import read_scene, read_task
    from vtf.core.layout import RunLayout
    from vtf.core.program import CompiledQuestion
    from vtf.package.writer import make_task_id

    lay = RunLayout(run)
    c: Counter = Counter()
    scenes: dict[tuple[bool, str], Any] = {}
    for row in load_rows(run):
        t = read_task(run / row.path)
        q = CompiledQuestion(family=t.family, template_id=t.template_id, question=t.question,
                             camera_id=t.camera_id, program=t.program)  # fmt: skip
        c["tasks"] += 1
        c["id_recomputes"] += make_task_id(t.scene_hash, q, t.answer, t.versions) == t.task_id
        key = ("_twin_" in t.scene_id, t.scene_id)
        if key not in scenes:
            L = lay.twin_layout() if key[0] else lay
            p = L.render_dir(t.scene_id) / "scene.settled.json"
            scenes[key] = read_scene(p) if p.is_file() else None
        s = scenes[key]
        if s is not None:
            c["scene_hash_matches"] += sha256_json(s) == t.scene_hash
            c["seed_matches"] += s.meta.seed == t.seed
    return dict(c)


def g8_records(out_dir: Path) -> dict:
    """G8 (physical twin) is not re-run here (it needs photos): the records it already holds,
    read from the out/ folder the run sits in."""
    out: dict[str, Any] = {"note": "G8 compares a real photo with its layout; its negative "
                           "controls are on file and are cited, not re-run."}  # fmt: skip
    digital = out_dir / "twins_digital/g8_check.json"
    if digital.is_file():
        s = json.loads(digital.read_text())["summary"]
        out["digital"] = {"source": "out/twins_digital/g8_check.json "
                                    "(docs/twins/g8_digital_check.md)",
                          "misplaced_views": s["misplaced_views"],
                          "misplaced_rejected": s["misplaced_reject"],
                          "misplaced_error_mm": s["misplaced_object_error_mm"],
                          "correct_views": s["correct_views"],
                          "correct_pass": s["correct_pass"]}  # fmt: skip
    planned = out_dir / "twins_real/planned/summary.json"
    if planned.is_file():
        p = json.loads(planned.read_text())
        out["real_photo_planned"] = {
            "source": "out/twins_real/planned/summary.json (docs/twins/real_h1.md, section 2)",
            "photos": p["photos"], "accepted": p["accepted"],
            "rejected": [r["reason"] for r in p["rejected"]]}  # fmt: skip
    placed = out_dir / "twins_real/summary.json"
    if placed.is_file():
        p = json.loads(placed.read_text())
        out["real_photo_as_placed"] = {"source": "out/twins_real/summary.json",
                                       "photos": p["photos"], "accepted": p["accepted"],
                                       "real_tasks": p.get("real_tasks")}  # fmt: skip
    return out


# =============================================================================================
# layer 3: broken programs against the tests and the second computation
# =============================================================================================


def _module_file(module: str) -> Path:
    import importlib.util

    return Path(importlib.util.find_spec(module).origin)


def _spawn(mode: str, spec: dict, spec_path: Path, extra: list[str] = (), timeout: int = 1800):
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", mode, str(spec_path), *extra]
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                          timeout=timeout)  # fmt: skip


def _pytest(spec: dict, spec_path: Path, tests: list[str]) -> dict:
    t0 = time.perf_counter()
    p = _spawn("pytest", spec, spec_path,
               ["-x", "-q", "-p", "no:cacheprovider", "-rf", "--no-header", *tests])  # fmt: skip
    failed = re.findall(r"^FAILED (\S+)", p.stdout, flags=re.M)
    errors = re.findall(r"^ERROR (\S+)", p.stdout, flags=re.M)
    return {"exit": p.returncode, "failed": failed[:3] or errors[:3],
            "seconds": round(time.perf_counter() - t0, 1),
            "tail": p.stdout.strip().splitlines()[-1:] if p.stdout
            else p.stderr[-300:]}  # fmt: skip


def _recompute_run(spec: dict, spec_path: Path) -> list[dict]:
    p = _spawn("recompute", spec, spec_path)
    if p.returncode != 0:
        raise RuntimeError(f"recompute worker failed: {p.stderr[-800:]}")
    return json.loads(Path(spec["out"]).read_text())


def _program_sample(run: Path, per_family: int) -> dict[str, list[str]]:
    from vtf.eval.runner import per_group_sample

    rows = [r for r in load_rows(run) if "_twin_" not in r.scene_id]
    picked = per_group_sample(rows, per_family, "family", ("rig",), SEED + 1)
    out: dict[str, list[str]] = defaultdict(list)
    for r in picked:
        out[r.family].append(r.path)
    return out


def _blocked_free_space(run: Path) -> list[str]:
    """Free-space tasks whose shipped answer is 'no' because something entered the corridor
    (the cases the audit's free-space fault touches)."""
    from vtf.core.io import read_task

    out = []
    for r in load_rows(run):
        if r.family != "free_space" or "_twin_" in r.scene_id:
            continue
        t = read_task(run / r.path)
        dec = _decision(t.gates["G1"].evidence.get("trace", []))
        if dec.get("reason") == "blocked":
            out.append(r.path)
    return out


def layer_programs(run: Path, work: Path, per_family: int, quick: bool, jobs: int) -> dict:
    sys.path.insert(0, str(HERE))
    from faults import AUDIT_FAULTS, FAULTS

    t0 = time.perf_counter()
    work = work / "programs"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    faults = list(FAULTS)
    if quick:
        seen: set[str] = set()
        faults = [f for f in faults if not (f["family"] in seen or seen.add(f["family"]))]
    faults += AUDIT_FAULTS
    sample = _program_sample(run, per_family)
    blocked = _blocked_free_space(run)
    all_tasks = sorted({p for ps in sample.values() for p in ps} | set(blocked))

    # baseline: today's unpatched code must pass the tests for a failing test to count as a
    # catch (in a container without the full asset cache it may not); its answers set what
    # "agrees" means for the second computation
    base_tests = _pytest({}, work / "baseline" / "spec.json", PROGRAM_TESTS)
    tests_usable = base_tests["exit"] == 0
    if not tests_usable:
        print(f"mutation: the unpatched program tests do not pass here ({base_tests['failed']}); "
              "tests are not counted as a catcher in this run", flush=True)
    base = {r["task_id"]: r for r in _recompute_run(
        {"run": str(run), "tasks": all_tasks, "out": str(work / "baseline" / "recompute.json")},
        work / "baseline" / "recompute_spec.json")}  # fmt: skip

    def one(f: dict) -> dict:
        d = work / f["id"]
        src = _module_file(f["module"])
        text = src.read_text(encoding="utf-8")
        if text.count(f["old"]) != 1:
            return {**_fault_meta(f), "error": "fault text not found exactly once"}
        patched = d / f["module"].replace(".", "/")
        patched = patched.with_suffix(".py")
        patched.parent.mkdir(parents=True, exist_ok=True)
        patched.write_text(text.replace(f["old"], f["new"]), encoding="utf-8")
        spec = {"module": f["module"], "patched_file": str(patched)}
        tests = _pytest(spec, d / "pytest_spec.json", PROGRAM_TESTS)
        if f["id"] == "audit.free_space_between":
            fam_tasks = blocked  # every shipped 'no, blocked' free-space task
        elif f["module"].endswith("g3_evidence_visible"):
            fam_tasks = []  # a gate, not a program: the tests are the check (and layer 2)
        else:
            fam_tasks = sample.get(f["family"], [])
        rspec = {**spec, "run": str(run), "tasks": fam_tasks, "out": str(d / "recompute.json")}
        rec = _recompute_run(rspec, d / "recompute_spec.json")
        return {**_fault_meta(f), "tests": tests, **_compare(rec, base, f)}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(one, faults))

    for r in results:
        caught_by = []
        if tests_usable and r.get("tests", {}).get("exit", 0) != 0:
            caught_by.append("tests")
        if r.get("recompute_disagree", 0) or r.get("recompute_rejects", 0):
            caught_by.append("recompute")
        if r.get("g2_disagree", 0):
            caught_by.append("G2")
        r["caught_by"] = caught_by
        r["caught"] = bool(caught_by)
    hand = [r for r in results if not r["id"].startswith("audit.")]
    audit = [r for r in results if r["id"].startswith("audit.")]
    fam: dict[str, Counter] = defaultdict(Counter)
    for r in hand:
        fam[r["family"]]["made"] += 1
        fam[r["family"]]["caught"] += r["caught"]
    return {
        "sample": {"per_family": per_family, "tasks": len(all_tasks), "seed": SEED + 1,
                   "blocked_free_space_tasks": len(blocked)},
        "tests_run": PROGRAM_TESTS,
        "tests_usable": tests_usable,
        "baseline": {"tests": base_tests,
                     "answers_agree": sum(r.get("same", False) for r in base.values()),
                     "g2_agree": sum(r.get("g2_ok", False) for r in base.values()),
                     "tasks": len(base)},
        "made": len(hand),
        "caught": sum(r["caught"] for r in hand),
        "caught_by": dict(Counter(c for r in hand for c in r["caught_by"]).most_common()),
        "caught_by_tests": sum("tests" in r["caught_by"] for r in hand),
        "caught_by_second_computation": sum(bool({"recompute", "G2"} & set(r["caught_by"]))
                                            for r in hand),
        "survivors": sum(not r["caught"] for r in hand),
        "survivor_ids": [r["id"] for r in hand if not r["caught"]],
        "killed_only_by_added_tests": [
            r["id"] for r in hand if r["caught_by"] == ["tests"]
            and all(t.startswith(ADDED_TESTS) for t in r["tests"].get("failed", []))],
        "by_family": {k: dict(v) for k, v in sorted(fam.items())},
        "faults": hand,
        "audit": audit,
        "seconds": round(time.perf_counter() - t0, 1),
    }  # fmt: skip


def _fault_meta(f: dict) -> dict:
    keep = ("id", "family", "module", "kind", "what", "tests", "measured")
    return {("named_tests" if k == "tests" else k): f[k] for k in keep if k in f}


def _compare(rec: list[dict], base: dict[str, dict], f: dict) -> dict:
    """How the patched answers differ from the shipped ones and from G2's pixels, on the tasks
    where today's unpatched code agrees with both (the audit faults: on every task given)."""
    n = disagree = rejects = g2_bad = 0
    examples = []
    audit = f["id"].startswith("audit.")
    for r in rec:
        b = base.get(r["task_id"], {})
        clean = b.get("status") == "answered" and b.get("same") and b.get("g2_ok")
        if not (clean or audit):
            continue
        n += 1
        if r["status"] != "answered":
            rejects += 1
            if len(examples) < 3:
                examples.append({"task_id": r["task_id"], "status": r["status"],
                                 "reason": r.get("reason")})  # fmt: skip
            continue
        if not r["same"]:
            disagree += 1
        if not r["g2_ok"] and (b.get("g2_ok") or audit):
            g2_bad += 1
        if (not r["same"] or not r["g2_ok"]) and len(examples) < 3:
            examples.append({"task_id": r["task_id"], "answer": r.get("answer"),
                             "same_as_shipped": r["same"], "g2": r.get("g2_reason")})  # fmt: skip
    return {"recompute_tasks": n, "recompute_disagree": disagree, "recompute_rejects": rejects,
            "g2_disagree": g2_bad, "examples": examples}  # fmt: skip


# =============================================================================================
# the report
# =============================================================================================


def _pct(a: int, b: int) -> str:
    return f"{a / b:.0%}" if b else "n/a"


def support_probe() -> dict:
    """Demonstrate the support finding: an object resting on nothing should be refused with
    ProgramReject('unclear_support'); today the refusal itself raises TypeError."""
    from vtf.core.geometry import Pose, look_at_camera_quat
    from vtf.core.program import ProgramReject
    from vtf.core.scene import (
        CameraSpec,
        Lighting,
        SceneMeta,
        SceneObject,
        SceneSpec,
        Table,
        build_gripper,
    )
    from vtf.programs import run_program

    top, eye = 0.75, (0.0, 0.0, 1.75)
    cam = CameraSpec(id="overhead", rig="overhead", focal_mm=28.0, resolution=(480, 360),
                     pose=Pose(position=eye, rotation=look_at_camera_quat(eye, (0, 0, top),
                                                                          (0, 1, 0))))
    box = SceneObject(id="obj_00", shape="box", category="box", color_name="red",
                      rgb=(0.5, 0.2, 0.2), dimensions=(0.06, 0.06, 0.06),
                      pose=Pose(position=(0.1, 0.0, top + 0.08)), pass_index=1)
    scene = SceneSpec(meta=SceneMeta(scene_id="probe", generator_version="probe", seed=0,
                                     recipe_hash="0" * 64, settled=True),
                      table=Table(size_xy=(1.0, 0.7), height=top), objects=[box],
                      gripper=build_gripper(Pose(position=(0.3, 0.25, top + 0.35))),
                      cameras=[cam], lighting=Lighting(hdri_id="studio_small_09"))  # fmt: skip
    try:
        run_program("support", {"a": "obj_00"}, scene, "overhead")
        return {"outcome": "answered"}
    except ProgramReject as exc:
        return {"outcome": "refused", "reason": exc.reason}
    except Exception as exc:  # noqa: BLE001
        return {"outcome": "crash", "error": f"{type(exc).__name__}: {exc}"}


def program_findings(run: Path, gates: dict | None) -> dict:
    """Faults found in the shipped programs while running the layers, with what they touch."""
    probe = support_probe()
    rejected = run / "rejected.jsonl"
    unclear = 0
    if rejected.is_file():
        unclear = sum('"unclear_support"' in line for line in rejected.open(encoding="utf-8"))
    return {"support_refusal_crashes": {
        "probe": probe,
        "found_by": [c for c in (gates or {}).get("program_crashes", [])
                     if "TypeError" in str(c["failed"].get("program"))],
        "unclear_support_rejections_in_run": unclear,
        "shipped_tasks_touched": 0,
        "why_none": "a shipped support task is one whose support resolved, and the crash is "
                    "on the refusal path only, so it can stop a validate run but never changes "
                    "a shipped answer.",
    }}  # fmt: skip


def build_report(run: Path, layers: dict, args: argparse.Namespace, seconds: dict) -> dict:
    ans, gates, progs = (layers.get(k) for k in ("answers", "gates", "programs"))
    made = sum(x["made"] for x in (ans, gates, progs) if x)
    caught = sum(x["caught"] for x in (ans, gates, progs) if x)
    findings: list[dict] = []
    failures: list[str] = []
    if ans:
        by_cause: dict[str, list] = defaultdict(list)
        for kind, s in ans["survivor_kinds"].items():
            for cause, n in s["explained"].items():
                by_cause[cause].append((kind, n))
        for cause, kinds in by_cause.items():
            meaning = SCORER_FINDINGS.get(cause)
            findings.append({"layer": "answers", "name": cause if meaning else "unexplained",
                             "n": sum(n for _, n in kinds),
                             "mutants": {k: n for k, n in kinds},
                             "meaning": meaning or "UNEXPECTED: the scorer marks these replies "
                             "the opposite of what it should"})  # fmt: skip
            if not meaning:
                failures.extend(f"answers:{k}" for k, _ in kinds)
    if gates:
        groups: dict[tuple, list] = defaultdict(list)
        for r in gates["gate_survivors"]:
            groups[(r["kind"], r["cause"])].append(r)
        for (kind, cause), recs in groups.items():
            of = gates["by_kind"][kind]["made"]
            findings.append({"layer": "gates", "name": kind if cause in (None, kind)
                             else f"{kind} ({cause})", "n": len(recs), "of": of,
                             "caught_outside_gates": sum(bool(r["outside"]) for r in recs),
                             "tasks": [r["task_id"] for r in recs][:5],
                             "meaning": GATE_CAUSES.get(cause) or "UNEXPECTED: the gates let "
                             "this broken task through"})  # fmt: skip
            if cause not in GATE_CAUSES:
                failures.append(f"gates:{kind}")
    if progs:
        for r in progs["faults"] + progs["audit"]:
            if not r["caught"]:
                meaning = PROGRAM_SURVIVORS.get(r["id"])
                findings.append({"layer": "programs", "name": r["id"], "n": 1,
                                 "what": r["what"], "meaning": meaning or "UNEXPECTED: no test "
                                 "and no second computation notices this fault"})  # fmt: skip
                if not meaning:
                    failures.append(f"programs:{r['id']}")
    return {
        "suite_version": SUITE_VERSION,
        "command": "uv run python scripts/proof/mutation.py --run " + _rel(run)
        + (" --quick" if args.quick else ""),
        "run": _rel(run),
        "seed": SEED,
        "quick": args.quick,
        "layers": layers,
        "total": {"made": made, "caught": caught, "survivors": made - caught},
        "findings": findings,
        "program_findings": program_findings(run, gates),
        "failures": failures,
        "pass": not failures,
        "seconds": seconds,
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--worker"]:
        return _worker(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, default=Path("out/v1"))
    ap.add_argument("--work", type=Path, default=Path("out/mutation"),
                    help="where the broken copies go (default out/mutation)")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--markdown", type=Path)
    ap.add_argument("--quick", action="store_true", help="fewer tasks, one fault per family")
    ap.add_argument("--layers", default="answers,gates,programs")
    ap.add_argument("--jobs", type=int, default=max(1, min(8, (os.cpu_count() or 2) // 2)))
    args = ap.parse_args(argv)
    run, work = args.run.resolve(), args.work.resolve()
    for p in (work, *(x.resolve() for x in (args.json, args.markdown) if x)):
        if p.is_relative_to(run):
            raise SystemExit(f"mutation: refusing to write {p} inside the run (read only)")
    os.chdir(ROOT)  # run.json names its recipe relative to the repository
    layers_wanted = [x.strip() for x in args.layers.split(",") if x.strip()]
    layers: dict[str, Any] = {}
    seconds: dict[str, float] = {}
    if "answers" in layers_wanted:
        layers["answers"] = layer_answers(run)
        seconds["answers"] = layers["answers"]["seconds"]
        _say_answers(layers["answers"])
    if "gates" in layers_wanted:
        layers["gates"] = layer_gates(run, work, 1 if args.quick else 3)
        layers["gates"]["identity_census"] = identity_census(run)
        layers["gates"]["g8"] = g8_records(run.parent)
        seconds["gates"] = layers["gates"]["seconds"]
        _say_gates(layers["gates"])
    if "programs" in layers_wanted:
        layers["programs"] = layer_programs(run, work, 6 if args.quick else 30, args.quick,
                                            args.jobs)  # fmt: skip
        seconds["programs"] = layers["programs"]["seconds"]
        _say_programs(layers["programs"])
    report = build_report(run, layers, args, seconds)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(_jsonable(report), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.json}")
    if args.markdown:
        from mutation_report import format_markdown

        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(format_markdown(report) + "\n", encoding="utf-8")
        print(f"wrote {args.markdown}")
    t = report["total"]
    print(f"mutation: {t['caught']} of {t['made']} mutants caught; "
          f"{len(report['findings'])} finding(s); "
          f"{'PASS' if report['pass'] else 'FAIL: ' + ', '.join(report['failures'])}")
    return 0 if report["pass"] else 1


def _jsonable(x: Any) -> Any:
    if isinstance(x, dict):
        drop = ("ctx", "settled", "task", "result")
        return {str(k): _jsonable(v) for k, v in x.items() if k not in drop}
    if isinstance(x, list | tuple):
        return [_jsonable(v) for v in x]
    if isinstance(x, Path):
        return _rel(x)
    return x


def _say_answers(a: dict) -> None:
    print(f"layer 1, answers: {a['caught']} of {a['made']} mutants caught on {a['tasks']} tasks "
          f"(wrong {a['must_score_wrong']['caught']}/{a['must_score_wrong']['made']}, right "
          f"{a['must_score_right']['caught']}/{a['must_score_right']['made']}) in {a['seconds']} s")
    for k, s in a["survivor_kinds"].items():
        print(f"  survivor: {k} x{s['n']}, e.g. {s['examples'][0]}")


def _say_gates(g: dict) -> None:
    print(f"layer 2, gates: {g['caught']} of {g['made']} caught ({g['caught_by_gates']} by the "
          f"gates); {g['baseline']['passed']} of {g['sample']['tasks']} sampled tasks pass "
          f"unmutated, in {g['seconds']} s")
    for k, s in g["by_kind"].items():
        print(f"  {k:<28} {s['caught']:>3}/{s['made']:<3} gates {s['caught_by_gates']:>3}  "
              f"expected {'/'.join(s['expected'])} {s['caught_as_expected']:>3}  {s['caught_by']}")


def _say_programs(p: dict) -> None:
    print(f"layer 3, programs: {p['caught']} of {p['made']} faults caught "
          f"(tests {p['caught_by_tests']}, second computation "
          f"{p['caught_by_second_computation']}) in {p['seconds']} s")
    for r in p["faults"] + p["audit"]:
        print(f"  {r['id']:<36} {','.join(r['caught_by']) or 'SURVIVED':<20} "
              f"tests={r.get('tests', {}).get('failed')} recompute={r.get('recompute_disagree')}"
              f"/{r.get('recompute_tasks')} rejects={r.get('recompute_rejects')} "
              f"g2={r.get('g2_disagree')}")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
