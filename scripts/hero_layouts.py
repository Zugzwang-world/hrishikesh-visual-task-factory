"""Hero layouts (brief VTF-08, Phase 1): physical-twin layouts that show the 2D-shortcut trap on a
real photo from the front phone spot.

The 11 photo layouts hold about 3 objects each and give only 8 conflict tasks (1 on the front
spot), so a real photo where Claude takes the 2D shortcut is unlikely. Here:

  sample   sample layouts from recipes/hero_twin.yaml (5 to 7 of the 15 shopping-list assets on
           the mat) one seed at a time, skipping seeds whose objects do not fit; writes
           out/twins_hero/scenes/ and run.json (so G7 can re-sample any kept scene)
  screen   for each layout, the front-spot digital twin's question candidates in the families
           with a 2D shortcut (free_space, front_to_back, relation), run through the programs on
           the exact mesh ray cast (no Blender; poses as sampled, so this is an estimate); rank by
           the chance that the questions validate asks include a conflict, then by pieces to buy
           beyond the current shopping list -> out/twins_hero/screen.json
  digital  front-spot digital twins of the top layouts -> out/twins_hero_digital/scenes/hero_NNNN
           (render with `vtf render`, validate with `vtf validate --no-twins`)
  tasks    the conflict tasks of the rendered hero twins -> out/twins_hero_digital/conflict_ids.json
  pick     after Sonnet and Opus answered them (scripts/ask_sweep.py --name trap_hero): keep up to
           3 layouts where both models give the shortcut answer on at least one conflict question
           (fallback: one model; --ids gives the order by hand); write the hero block of
           docs/twins/selection.json and the hero sheets docs/twins/hero_layouts.pdf

Every step is a pure function of the recipe, the seed and the code.

Backup re-pick on programs 0.4.0 (1 Dec, OPEN 22): the same steps on recipes/hero_twin_kit.yaml
(only the pieces already on the shopping list) into their own runs, keeping H1 from the first
round; scene ids start at 1000 so they never collide with the first round's:

  uv run python scripts/hero_layouts.py sample --kit --n 600 --start 1000
  uv run python scripts/hero_layouts.py screen --kit
  uv run python scripts/hero_layouts.py digital --kit --clean --top 10
  (render and validate out/twins_hero_kit_digital, ask_sweep --name trap_hero)
  uv run python scripts/hero_layouts.py tasks --kit
  uv run python scripts/hero_layouts.py pick --kit --keep 1 --clean-only
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from vtf.core.io import read_jsonl, read_scene, read_task, write_model
from vtf.core.layout import RunLayout, scene_id_for
from vtf.core.program import PROGRAM_FAMILY, ProgramReject
from vtf.core.rng import derive_seed, make_rng
from vtf.core.scene import RunInfo
from vtf.eval.runner import score_task
from vtf.programs.compile import _Proposer
from vtf.programs.library import run_program
from vtf.programs.view import hidden_evidence
from vtf.scene.generate import generator_version, sample_any
from vtf.scene.recipe import load_recipe
from vtf.scene.sampler_v1 import LayoutError
from vtf.twin.digital import spot, spot_camera, twin_scene
from vtf.validate.pipeline import PINNED_FILE

RECIPE = Path("recipes/hero_twin.yaml")
SAMPLED = Path("out/twins_hero")
DIGITAL = Path("out/twins_hero_digital")
# --kit: the backup re-pick from the pieces already on the shopping list (programs 0.4.0)
KIT = (Path("recipes/hero_twin_kit.yaml"), Path("out/twins_hero_kit"),
       Path("out/twins_hero_kit_digital"))  # fmt: skip
SELECTION = Path("docs/twins/selection.json")
SEED = 808
FAMILIES = ("free_space", "front_to_back", "relation")
# Share of front-rig conflict tasks on frozen v1 where Sonnet and Opus (high) both gave the 2D
# shortcut answer, roughly (free_space 8 and 11 of 18, front_to_back 2 and 3 of 3, relation 4 and
# 2 of 37): the screen weights conflicts by how often they fool the models.
FOOL_WEIGHT = {"free_space": 0.5, "front_to_back": 0.7, "relation": 0.05}
ASKED_PER_FAMILY = 2  # compile_questions: at most 2 rounds, one accepted question per visit


def hero_id(scene_id: str) -> str:
    return "hero_" + scene_id.split("_")[-1]


def front_twin(scene, scene_id: str | None = None):
    return twin_scene(scene, [spot_camera(spot("front"), scene)], scene_id=scene_id)


# --- sample -----------------------------------------------------------------------------------


def cmd_sample(args: argparse.Namespace) -> None:
    rec = load_recipe(RECIPE)
    lay = RunLayout(SAMPLED)
    seeds: dict[str, int] = {}
    failed = 0
    for i in range(args.start, args.start + args.n):
        sid, seed = scene_id_for(i), derive_seed(args.seed, i)
        try:
            scene = sample_any(rec, sid, seed)
        except LayoutError:
            failed += 1
            continue
        write_model(lay.scene_file(sid), scene)
        seeds[sid] = seed
    info = RunInfo(recipe=str(RECIPE), recipe_hash=rec.recipe_hash, run_seed=args.seed,
                   n=len(seeds), generator_version=generator_version(rec), scenes=seeds)
    write_model(lay.run_file, info)
    counts = Counter(len(read_scene(lay.scene_file(s)).objects) for s in seeds)
    print(f"hero sample: {len(seeds)} layouts kept, {failed} seeds did not fit; objects "
          f"{dict(sorted(counts.items()))} -> {SAMPLED}")  # fmt: skip


# --- screen -----------------------------------------------------------------------------------


def screen_scene(scene) -> dict[str, Any]:
    twin = front_twin(scene)
    twin = twin.model_copy(update={"meta": twin.meta.model_copy(update={"settled": True})})
    prop = _Proposer(twin, "front", make_rng(0))
    fams: dict[str, dict[str, Any]] = {}
    for fam in FAMILIES:
        ok, conflicts = 0, []
        for prog, params, slots in getattr(prop, fam)():
            try:
                res = run_program(prog, params, twin, "front")
            except ProgramReject:
                continue
            if hidden_evidence(prop.view, res.evidence_object_ids, PROGRAM_FAMILY[prog], params):
                continue
            ok += 1
            if res.shortcut_conflict:
                conflicts.append({"params": params, "slots": slots, "answer": res.answer,
                                  "shortcut": res.shortcut_answer,
                                  "clean": clean_conflict(fam, res, twin)})  # fmt: skip
        n_clean = sum(c["clean"] for c in conflicts)
        conflicts.sort(key=lambda c: not c["clean"])
        fams[fam] = {"passing": ok, "conflicts": len(conflicts), "clean": n_clean,
                     "examples": conflicts[:3]}  # fmt: skip
    # chance that none of the (up to 2) asked questions per family is a conflict
    p_none = p_none_clean = 1.0
    expected_fooled = expected_clean = 0.0
    for fam, f in fams.items():
        if f["passing"]:
            share, clean = f["conflicts"] / f["passing"], f["clean"] / f["passing"]
            k = min(ASKED_PER_FAMILY, f["passing"])
            p_none *= (1 - share) ** k
            p_none_clean *= (1 - clean) ** k
            expected_fooled += k * share * FOOL_WEIGHT[fam]
            expected_clean += k * clean * FOOL_WEIGHT[fam]
    return {"families": fams, "p_conflict_asked": round(1 - p_none, 3),
            "p_clean_asked": round(1 - p_none_clean, 3),
            "expected_fooled": round(expected_fooled, 3),
            "expected_clean": round(expected_clean, 3)}  # fmt: skip


TALL_M = 0.12  # front_to_back: an object this tall moves its centre well above the table


def clean_conflict(family: str, res, scene) -> bool:
    """A conflict a viewer would agree with at a glance (the video needs one):
    free_space decided by the gap itself (no object in the way; a blocked corridor is open to
    "there is room beside it"); front_to_back between objects under TALL_M (otherwise the truth
    can rest on a tall object's raised centre while its base is behind); relation never (the
    30-degree cone of "directly to the left" is not what a viewer sees)."""
    trace = res.trace
    if family == "free_space":  # programs 0.4.0: and nothing in or beside the corridor
        dec = next(s for s in trace if s.get("step") == "decision")
        cor = next((s for s in trace if s.get("step") == "corridor"), {})
        return dec["reason"] == "gap" and not cor.get("blockers") and not cor.get("borderline")
    if family == "front_to_back":
        ids = [s["object_id"] for s in trace if "planar_depth_m" in s]
        return all(scene.object(i).dimensions[2] < TALL_M for i in ids)
    return False


def pieces_needed(scene, have: dict[str, int]) -> dict[str, int]:
    need = Counter(o.shape for o in scene.objects)
    return {a: n - have.get(a, 0) for a, n in sorted(need.items()) if n > have.get(a, 0)}


def screen_row(job: tuple[str, str, dict[str, int]]) -> dict[str, Any]:
    sampled, sid, have = job
    scene = read_scene(RunLayout(Path(sampled)).scene_file(sid))
    row = {"scene_id": sid, "objects": len(scene.objects),
           "names": [o.name for o in scene.objects], **screen_scene(scene),
           "new_pieces": pieces_needed(scene, have)}  # fmt: skip
    row["n_new_pieces"] = sum(row["new_pieces"].values())
    return row


def cmd_screen(args: argparse.Namespace) -> None:
    from concurrent.futures import ProcessPoolExecutor

    lay = RunLayout(SAMPLED)
    have = json.loads(SELECTION.read_text())["pieces_to_buy"]
    path = SAMPLED / "screen.json"
    # rows of layouts screened before are kept (a pure function of scene and code)
    done = {r["scene_id"]: r for r in json.loads(path.read_text())} if path.is_file() else {}
    rows = [done[sid] for sid in lay.scene_ids() if sid in done]
    jobs = [(str(SAMPLED), sid, have) for sid in lay.scene_ids() if sid not in done]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:  # same rows, any worker count
        for row in pool.map(screen_row, jobs, chunksize=4):
            rows.append(row)
            print(f"{row['scene_id']}: expected fooled {row['expected_fooled']} "
                  f"(clean {row['expected_clean']}), new pieces {row['n_new_pieces']}",
                  flush=True)  # fmt: skip
    rows.sort(key=lambda r: (-r["expected_clean"], -r["expected_fooled"], r["n_new_pieces"],
                             r["scene_id"]))  # fmt: skip
    (SAMPLED / "screen.json").write_text(json.dumps(rows, indent=1) + "\n")
    print(f"hero screen: {len(rows)} layouts -> {SAMPLED / 'screen.json'}")


# --- digital ----------------------------------------------------------------------------------


PROGRAM_OF = {"free_space": "room_between", "front_to_back": "front_to_back",
              "relation": "relation"}  # fmt: skip


def write_pins(run: Path, pins: dict[str, list[dict]]) -> None:
    """Merge pinned questions into <run>/pinned_questions.json (vtf.validate.pipeline)."""
    path = run / PINNED_FILE
    data = json.loads(path.read_text()) if path.is_file() else {}
    for sid, items in pins.items():
        have = data.setdefault(sid, [])
        have += [p for p in items if p not in have]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")


def small(scene, example: dict) -> bool:
    """A free-space trap whose item is under TALL_M tall: round 1 showed that an item that looks
    too big (a tall bottle) does not fool the models, a small one nearer the camera than the gap
    does."""
    item = example["params"].get("item")
    return item is not None and scene.object(item).dimensions[2] < TALL_M


def small_clean(lay: RunLayout, row: dict) -> bool:
    exs = [e for f in row["families"].values() for e in f["examples"] if e["clean"]]
    return bool(exs) and any(small(read_scene(lay.scene_file(row["scene_id"])), e) for e in exs)


def cmd_digital(args: argparse.Namespace) -> None:
    """Front-spot twins of the top layouts. --clean takes the layouts with a clean conflict and
    pins those questions (asked first on every camera), since the seeded draw rarely asks them."""
    lay, dst = RunLayout(SAMPLED), RunLayout(DIGITAL)
    rows = json.loads((SAMPLED / "screen.json").read_text())
    if args.ids:
        pick = [r for r in rows if r["scene_id"] in args.ids]
    elif args.clean and args.small_item:
        pick = [r for r in rows if small_clean(lay, r) and r["n_new_pieces"] <= args.max_new]
    elif args.clean:
        pick = [r for r in rows if r["expected_clean"] > 0 and r["n_new_pieces"] <= args.max_new]
    else:
        pick = [r for r in rows if r["n_new_pieces"] <= args.max_new]
    pick = pick[: args.top]
    pins: dict[str, list[dict]] = {}
    for r in pick:
        sid = r["scene_id"]
        scene = read_scene(lay.scene_file(sid))
        write_model(dst.scene_file(hero_id(sid)), front_twin(scene, hero_id(sid)))
        if args.clean:
            pins[hero_id(sid)] = [{"program": PROGRAM_OF[fam], "params": e["params"]}
                                  for fam, f in r["families"].items()
                                  for e in f["examples"] if e["clean"]
                                  and (not args.small_item or small(scene, e))]  # fmt: skip
    if pins:
        write_pins(DIGITAL, pins)
    print(f"hero digital: {len(pick)} front-spot twins -> {dst.scenes_dir}: "
          f"{[r['scene_id'] for r in pick]}; pinned {sum(map(len, pins.values()))} questions")


# --- tasks and pick ---------------------------------------------------------------------------


def conflict_rows(run: Path) -> list[dict]:
    return [r for r in read_jsonl(run / "manifest.jsonl") if r.get("shortcut_conflict")]


def cmd_tasks(args: argparse.Namespace) -> None:
    rows = conflict_rows(DIGITAL)
    ids = [r["task_id"] for r in rows]
    (DIGITAL / "conflict_ids.json").write_text(json.dumps({"n": len(ids), "task_ids": ids}) + "\n")
    print(f"hero tasks: {len(ids)} conflict tasks in "
          f"{len({r['scene_id'] for r in rows})} layouts: "
          f"{dict(Counter(r['family'] for r in rows))}")  # fmt: skip


def took_shortcut(task, raw: str) -> bool:
    """The reply is wrong and the scorer accepts it against the task's shortcut answer."""
    if task.shortcut_answer is None or score_task(task, raw).correct:
        return False
    return score_task(task.model_copy(update={"answer": task.shortcut_answer}), raw).correct


def shortcut_table(run: Path, name: str, models: list[str]) -> list[dict]:
    """Every conflict task of `run` with each model's reply and whether it took the shortcut."""
    out = []
    replies = {m: {r["task_id"]: r for r in read_jsonl(run / name / m / "results.jsonl")}
               for m in models}  # fmt: skip
    for row in conflict_rows(run):
        tid = row["task_id"]
        if not all(tid in replies[m] for m in models):
            continue
        task = read_task(run / row["path"])
        rec = {"task_id": tid, "scene_id": row["scene_id"], "camera_id": row["camera_id"],
               "family": row["family"], "question": task.question, "truth": task.answer,
               "shortcut_answer": task.shortcut_answer,
               "program": task.program.model_dump(mode="json"), "models": {}}  # fmt: skip
        for m in models:
            r = replies[m][tid]
            rec["models"][m] = {"parsed": r["parsed"], "correct": r["correct"],
                                "shortcut": took_shortcut(task, r["raw_response"])}  # fmt: skip
        rec["fooled_both"] = all(v["shortcut"] for v in rec["models"].values())
        rec["fooled_any"] = any(v["shortcut"] for v in rec["models"].values())
        out.append(rec)
    return out


def settled_check(run: Path, rec: dict) -> tuple[bool, float | None]:
    """On the settled scene the image shows (not the sampled poses the screen used): is the trap
    clean (clean_conflict), and for free space, how far the clear spot is from the near-tie band
    in metres (spot minus the "yes" line, or the "no" line minus spot): the room hand placement
    has before the answer becomes a near tie."""
    scene = read_scene(RunLayout(run).settled_scene(rec["scene_id"]))
    try:
        res = run_program(rec["program"]["name"], rec["program"]["params"], scene,
                          rec["camera_id"])  # fmt: skip
    except ProgramReject:
        return False, None
    clean = bool(res.shortcut_conflict) and clean_conflict(rec["family"], res, scene)
    fit = next((s for s in res.trace if s.get("step") == "fit"), None)
    if fit is None:
        return clean, None
    spare = (fit["spot_gap_m"] - fit["yes_if_spot_gap_at_least_m"] if res.answer
             else fit["no_if_spot_gap_at_most_m"] - fit["spot_gap_m"])  # fmt: skip
    return clean, round(spare, 4)


def cmd_pick(args: argparse.Namespace) -> None:
    table = shortcut_table(DIGITAL, args.name, args.models)
    for rec in table:
        rec["clean"], rec["spare_m"] = settled_check(DIGITAL, rec)
        # a trap: both models gave the shortcut answer (with --clean-only, on a clean question)
        rec["trap"] = rec["fooled_both"] and (rec["clean"] or not args.clean_only)
    by_scene: dict[str, list[dict]] = {}
    for rec in table:
        by_scene.setdefault(rec["scene_id"], []).append(rec)
    screen = {hero_id(r["scene_id"]): r for r in json.loads((SAMPLED / "screen.json").read_text())}

    def rank(sid: str) -> tuple:
        # free space first: a person can check its answer on the printed grid; then the trap
        # with the most room for hand placement before it becomes a near tie
        recs = by_scene[sid]
        spare = max((r["spare_m"] or 0.0 for r in recs if r["trap"]), default=0.0)
        return (-sum(r["trap"] and r["family"] == "free_space" for r in recs),
                -sum(r["trap"] for r in recs), -spare, -sum(r["fooled_any"] for r in recs),
                screen[sid]["n_new_pieces"], sid)  # fmt: skip

    sel = json.loads(SELECTION.read_text())
    prev = (sel.get("hero") or {}).get("layouts", [])[: args.keep]
    for h in prev:  # kept from an earlier round: they keep their own runs
        h.setdefault("sampled_run", sel["hero"]["sampled_run"])
        h.setdefault("twins_run", sel["hero"]["twins_run"])
    n_new = 3 - len(prev)
    both = sorted((s for s, recs in by_scene.items() if any(r["trap"] for r in recs)),
                  key=rank)  # fmt: skip
    kept = both[:n_new]
    if args.ids:  # an explicit order (logged in DECISIONS.md); each must be a trap
        bad = [s for s in args.ids if s not in both]
        if bad:
            raise SystemExit(f"no trap question on: {bad}")
        kept = list(args.ids)[:n_new]
    fallback = None
    if not kept and not prev:
        one = sorted((s for s, recs in by_scene.items() if any(r["fooled_any"] for r in recs)),
                     key=rank)  # fmt: skip
        kept = one[:1]
        fallback = "no layout fooled both models; kept the best layout that fooled one"
    new_layouts = [
        {"label": f"H{len(prev) + i + 1}", "scene_id": sid,
         "sampled_scene_id": screen[sid]["scene_id"],
         "sampled_run": str(SAMPLED), "twins_run": str(DIGITAL),
         "fooled_both": [r["task_id"] for r in by_scene[sid] if r["trap"]],
         "fooled_any": [r["task_id"] for r in by_scene[sid] if r["fooled_any"]],
         # asked first on every photo of the layout (vtf twin register writes them to the
         # sibling run), so the trap question is on each photo, not left to the seeded draw
         "pinned": [{"program": r["program"]["name"], "params": r["program"]["params"]}
                    for r in by_scene[sid] if r["trap"]],
         "trap_spare_m": [r["spare_m"] for r in by_scene[sid] if r["trap"]]}  # fmt: skip
        for i, sid in enumerate(kept)
    ]
    layouts = prev + new_layouts
    hero = dict(sel.get("hero") or {})
    hero.update({
        "brief": "VTF-08 Phase 1: hero layouts for the front phone spot, shot first",
        "spots": ["front"],
        "layouts": layouts,
        "film": layouts[0]["label"] if layouts else None,
        "fallback": fallback,
    })  # fmt: skip
    if not prev:
        hero.update({"recipe": str(RECIPE), "sampled_run": str(SAMPLED), "twins_run": str(DIGITAL)})
    else:
        hero["repick"] = {"recipe": str(RECIPE), "sampled_run": str(SAMPLED),
                          "twins_run": str(DIGITAL), "kept": [h["label"] for h in prev],
                          "clean_only": args.clean_only}  # fmt: skip

    # layouts are shot one at a time, so a piece two hero layouts need is bought once
    def needs(h: dict) -> dict[str, int]:
        rows = json.loads((Path(h["sampled_run"]) / "screen.json").read_text())
        return next(r for r in rows if r["scene_id"] == h["sampled_scene_id"])["new_pieces"]

    need = [needs(h) for h in layouts]
    hero["new_pieces"] = {a: max(n.get(a, 0) for n in need)
                          for a in sorted({a for n in need for a in n})}  # fmt: skip
    sel["hero"] = hero
    SELECTION.write_text(json.dumps(sel, indent=2) + "\n")
    (DIGITAL / "trap_table.json").write_text(json.dumps(table, indent=1) + "\n")
    if layouts:
        from vtf.twin.layouts import make_layouts

        quantities = dict(sel["pieces_to_buy"])
        for a, n in hero["new_pieces"].items():
            quantities[a] = quantities.get(a, 0) + n
        runs = {h["sampled_scene_id"]: Path(h["sampled_run"]) for h in layouts}
        make_layouts(Path(layouts[0]["sampled_run"]), SELECTION.parent / "hero_layouts.pdf",
                     scene_ids=list(runs), quantities=quantities, runs=runs)  # fmt: skip
    print(json.dumps(hero, indent=1))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("command", choices=["sample", "screen", "digital", "tasks", "pick"])
    p.add_argument("--n", type=int, default=400)
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--top", type=int, default=8)
    p.add_argument("--max-new", type=int, default=3, help="most new pieces a hero layout may need")
    p.add_argument("--ids", nargs="*", default=None)
    p.add_argument("--clean", action="store_true", help="digital: layouts with a clean conflict")
    p.add_argument("--name", default="trap_hero")
    p.add_argument("--models", nargs="+", default=["claude-sonnet-5-5", "claude-opus-5-5"])
    p.add_argument("--start", type=int, default=0, help="sample: first scene index")
    p.add_argument("--workers", type=int, default=1, help="screen: processes")
    p.add_argument("--small-item", action="store_true",
                   help="digital --clean: only traps whose item is under 12 cm tall")
    p.add_argument("--kit", action="store_true", help="the backup re-pick's recipe and runs")
    p.add_argument("--keep", type=int, default=0, help="pick: keep the first N hero layouts")
    p.add_argument("--clean-only", action="store_true", help="pick: only clean trap questions")
    args = p.parse_args(argv)
    if args.kit:
        global RECIPE, SAMPLED, DIGITAL
        RECIPE, SAMPLED, DIGITAL = KIT
    {"sample": cmd_sample, "screen": cmd_screen, "digital": cmd_digital, "tasks": cmd_tasks,
     "pick": cmd_pick}[args.command](args)  # fmt: skip


if __name__ == "__main__":
    sys.exit(main())
