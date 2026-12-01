"""`vtf hunt`: sample many candidate scenes from a recipe, screen them without Blender for
2D-shortcut traps, and keep the richest ones as a normal run folder.

1. sample: candidate i gets the seed derive_seed(run_seed, i), as `vtf generate` gives scene i;
   seeds whose objects do not fit (LayoutError) are skipped;
2. screen: on every camera of every fitted candidate, every question the proposer offers in the
   spatial families (FAMILIES[f].spatial) is run through the programs on the exact mesh ray cast
   of the scene file (poses as sampled, before the settle, so this is an estimate). A question
   passes when the program accepts it and its evidence is visible (G3 thresholds); it is a trap
   when shortcut_conflict is true. Traps are also checked against G4's margins on the ray cast,
   and only those are pinned. Candidates are screened in parallel processes;
3. score: per camera at most MAX_PER_FAMILY traps of a family and MAX_PER_CAMERA traps in all
   (so each camera keeps at least two questions from the usual seeded draw), summed over the
   scene's cameras;
4. keep: the top scenes by score, then pins balanced so that no family holds more than
   MAX_FAMILY_SHARE of all pinned traps; kept scenes are numbered in score order (scene_0000 is
   the best), so a render that stops early has the best ones;
5. write: scenes/<scene_id>/scene.json (re-sampled under its final id, so gate G7 regenerates it
   byte for byte), run.json (each scene's seed, plus a `hunt` block), pinned_questions.json
   (scene -> [{camera, program, params}], asked first on that camera), hunt_screen.jsonl (one row
   per candidate) and hunt_summary.json.

The choice uses scene geometry only, never a model's answer. Everything is a pure function of
the recipe, the run seed, the number of candidates screened, --keep and the code: a run stopped
by --stop-at covers a prefix of candidate indices, and `--candidates <covered>` without the
deadline writes the same folder. Timings go to stdout only, so the folder stays reproducible.
"""

import json
import os
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from vtf.core.io import model_json, read_model, write_model
from vtf.core.layout import RunLayout, scene_id_for
from vtf.core.program import FAMILIES, PROGRAM_FAMILY, ProgramReject
from vtf.core.rng import derive_seed, make_rng
from vtf.core.scene import QuestionMix, RunInfo, SceneSpec

HUNT_VERSION = "0.1.0"
SPATIAL = tuple(f for f, spec in FAMILIES.items() if spec.spatial)
MAX_PER_FAMILY = 2  # per camera: compile_questions visits a family at most twice
MAX_PER_CAMERA = 3  # per camera: with max_per_camera 5, two questions stay with the seeded draw
KEEP_DRAWN = 2  # questions per camera left to the seeded draw
MAX_FAMILY_SHARE = 0.35  # of all pinned traps in the kept scenes
SCREEN_FILE = "hunt_screen.jsonl"
SUMMARY_FILE = "hunt_summary.json"
PINNED_FILE = "pinned_questions.json"  # = vtf.validate.pipeline.PINNED_FILE
CANDIDATE_ID = "candidate"  # scene_id while screening; kept scenes are re-sampled under theirs


def _echo(msg: str) -> None:
    print(msg, flush=True)  # a detached run's log shows progress as it comes


def parse_stop_at(text: str) -> float:
    """'YYYY-MM-DD HH:MM' (or with :SS), local time -> epoch seconds."""
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).timestamp()
        except ValueError:
            pass
    raise SystemExit(f"vtf hunt: --stop-at {text!r} is not 'YYYY-MM-DD HH:MM' (local time)")


# ---------------------------------------------------------------------------------------------
# screen (runs in worker processes)

_RECIPES: dict[str, Any] = {}


def _recipe(path: str):
    from vtf.scene.recipe import load_recipe

    if path not in _RECIPES:
        _RECIPES[path] = load_recipe(Path(path))
    return _RECIPES[path]


def _g4_ok(program: str, params: dict, result, scene: SceneSpec, camera_id: str, view) -> bool:
    """G4 (no near ties) on the ray cast instead of the rendered passes."""
    from vtf.validate.gates.g4_no_near_ties import check_g4

    q = SimpleNamespace(result=result, family=PROGRAM_FAMILY[program], camera_id=camera_id,
                        program=SimpleNamespace(name=program, params=params))  # fmt: skip
    return check_g4(q, scene, scene.camera(camera_id).rig, view).passed  # type: ignore[arg-type]


def screen_camera(scene: SceneSpec, camera_id: str) -> dict[str, Any]:
    """Every spatial question this camera's proposer offers: how many pass, and the traps."""
    from vtf.programs.compile import _Proposer
    from vtf.programs.library import run_program
    from vtf.programs.view import hidden_evidence

    cam = scene.camera(camera_id)
    mix = scene.questions
    prop = _Proposer(scene, camera_id, make_rng(0))
    fams: dict[str, Any] = {}
    for fam in SPATIAL:
        if cam.rig not in FAMILIES[fam].rigs or (mix.families is not None
                                                 and fam not in mix.families):  # fmt: skip
            continue
        passing, traps = 0, []
        for prog, params, _slots in prop.queue(fam):
            try:
                res = run_program(prog, params, scene, camera_id)
            except ProgramReject:
                continue
            if hidden_evidence(prop.view, res.evidence_object_ids, fam, params):
                continue
            passing += 1
            if res.shortcut_conflict:
                traps.append({
                    "program": prog, "params": params, "answer": res.answer,
                    "shortcut": res.shortcut_answer,
                    "margin_px": None if res.margin_px is None else round(res.margin_px, 2),
                    "g4": _g4_ok(prog, params, res, scene, camera_id, prop.view),
                })  # fmt: skip
        fams[fam] = {"passing": passing, "traps": traps}
    return {"rig": cam.rig, "families": fams}


def screen_candidate(recipe_path: str, run_seed: int, index: int) -> dict[str, Any]:
    """One candidate: sample it (skip if it does not fit) and screen every camera."""
    from vtf.scene.generate import sample_any
    from vtf.scene.sampler import LayoutError

    seed = derive_seed(run_seed, index)
    row: dict[str, Any] = {"candidate": index, "seed": seed}
    try:
        scene = sample_any(_recipe(recipe_path), CANDIDATE_ID, seed)
    except LayoutError:
        return {**row, "fitted": False}
    settled = scene.model_copy(update={"meta": scene.meta.model_copy(update={"settled": True})})
    cams = {c.id: screen_camera(settled, c.id) for c in settled.cameras}
    return {**row, "fitted": True, "objects": len(scene.objects), "cameras": cams}


def _screen_chunk(recipe_path: str, run_seed: int, indices: list[int]) -> list[dict]:
    rows = []
    for i in indices:
        rows.append(screen_candidate(recipe_path, run_seed, i))
        _drop_mesh_caches()
    return rows


def _drop_mesh_caches() -> None:
    """Empty the ray caster's per-asset mesh caches after each candidate. Every object gets its
    own sampled scale, so across candidates the caches almost never hit, and full (128 meshes
    with their intersectors) they hold about 4 GB per process. Results do not depend on them."""
    from vtf.core.assets import _asset_local_mesh
    from vtf.core.raycast import _mesh_intersector

    _mesh_intersector.cache_clear()
    _asset_local_mesh.cache_clear()


def screen(
    recipe_path: str,
    run_seed: int,
    candidates: int,
    workers: int,
    deadline: float | None = None,
    chunk: int = 2,
    echo: Callable[[str], Any] = _echo,
) -> list[dict]:
    """Screen candidates 0..candidates-1; returns the longest finished prefix, in index order.

    With a deadline (epoch seconds) no new work starts after it, and the rows after the first
    unfinished index are dropped, so the result never depends on timing beyond its length."""
    rows: dict[int, dict] = {}
    t0 = time.time()
    chunks = [list(range(i, min(i + chunk, candidates))) for i in range(0, candidates, chunk)]
    stopped = False

    def prefix() -> int:
        k = 0
        while k in rows:
            k += 1
        return k

    def progress() -> None:
        done = len(rows)
        fitted = sum(r["fitted"] for r in rows.values())
        trapped = sum(score_row(r) > 0 for r in rows.values())
        rate = done / max(time.time() - t0, 1e-9) * 60
        echo(f"hunt screen: {done}/{candidates} candidates, {fitted} fitted, {trapped} with a "
             f"trap ({rate:.1f} per minute, {workers} workers)")  # fmt: skip

    if workers <= 1:
        for c in chunks:
            if deadline is not None and time.time() >= deadline:
                stopped = True
                break
            for r in _screen_chunk(recipe_path, run_seed, c):
                rows[r["candidate"]] = r
            if len(rows) % 50 < len(c):
                progress()
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pending = set()
            queue = iter(chunks)
            last = 0
            while True:
                while len(pending) < workers * 2 and not stopped:
                    if deadline is not None and time.time() >= deadline:
                        stopped = True
                        break
                    c = next(queue, None)
                    if c is None:
                        break
                    pending.add(pool.submit(_screen_chunk, recipe_path, run_seed, c))
                if not pending:
                    break
                timeout = None if deadline is None else max(deadline - time.time(), 0.5)
                done, pending = wait(pending, timeout=timeout, return_when=FIRST_COMPLETED)
                for fut in done:
                    for r in fut.result():
                        rows[r["candidate"]] = r
                if deadline is not None and time.time() >= deadline and not stopped:
                    stopped = True
                if stopped:
                    for fut in pending:
                        fut.cancel()
                    # finish what is running (a few seconds), so the prefix is as long as it can be
                    for fut in wait(pending).done:
                        if not fut.cancelled():
                            for r in fut.result():
                                rows[r["candidate"]] = r
                    pending = set()
                    break
                if len(rows) - last >= 50:
                    last = len(rows)
                    progress()
    covered = prefix()
    progress()
    if stopped:
        echo(f"hunt screen: stopped at the deadline; covered candidates 0..{covered - 1} "
             f"({covered} of {candidates})")  # fmt: skip
    return [rows[i] for i in range(covered)]


# ---------------------------------------------------------------------------------------------
# score and keep


def _traps(cam: dict) -> dict[str, list[dict]]:
    """Pinnable traps (G4 holds on the ray cast) per family, larger pixel margin first."""
    out = {}
    for fam, f in cam["families"].items():
        ok = [t for t in f["traps"] if t["g4"]]
        ok.sort(key=lambda t: -(t["margin_px"] if t["margin_px"] is not None else 1e9))
        if ok:
            out[fam] = ok
    return out


def camera_cap(per_camera_limit: int = 5) -> int:
    return max(0, min(MAX_PER_CAMERA, per_camera_limit - KEEP_DRAWN))


def score_row(row: dict, cap: int = MAX_PER_CAMERA) -> int:
    if not row.get("fitted"):
        return 0
    total = 0
    for cam in row["cameras"].values():
        total += min(cap, sum(min(MAX_PER_FAMILY, len(t)) for t in _traps(cam).values()))
    return total


def rank_key(row: dict, cap: int = MAX_PER_CAMERA) -> tuple:
    """Score first; ties go to more trap families, then more pinnable traps, then the lower
    candidate index (the capped score saturates quickly: most cameras hold three traps)."""
    traps = [_traps(c) for c in row["cameras"].values()]
    fams = {f for t in traps for f in t}
    n = sum(len(v) for t in traps for v in t.values())
    return (-score_row(row, cap), -len(fams), -n, row["candidate"])


def _assign(scenes: list[dict], cap: int) -> list[dict[str, list[tuple[str, dict]]]]:
    """Pins per scene and camera: per camera at most `cap` traps and MAX_PER_FAMILY of a family,
    each time from the family with the fewest pins so far (ties in FAMILIES order)."""
    counts: Counter = Counter()
    out = []
    for row in scenes:
        pins: dict[str, list[tuple[str, dict]]] = {}
        for cam_id, cam in row["cameras"].items():
            avail = _traps(cam)
            taken: Counter = Counter()
            chosen: list[tuple[str, dict]] = []
            while len(chosen) < cap:
                open_ = [f for f in SPATIAL
                         if taken[f] < min(MAX_PER_FAMILY, len(avail.get(f, [])))]
                if not open_:
                    break
                fam = min(open_, key=lambda f: (counts[f], SPATIAL.index(f)))
                chosen.append((fam, avail[fam][taken[fam]]))
                taken[fam] += 1
                counts[fam] += 1
            if chosen:
                pins[cam_id] = chosen
        out.append(pins)
    return out


def _balance(scenes: list[dict], pins: list[dict], cap: int, share: float) -> None:
    """Until no family holds more than `share` of all pins: take one pin of the largest family
    from the lowest-ranked scene that has one, and put a trap of another family that stays under
    the share on that camera instead when there is one."""
    while True:
        counts = Counter(f for p in pins for cam in p.values() for f, _ in cam)
        total = sum(counts.values())
        if not total:
            return
        fam = max(SPATIAL, key=lambda f: (counts[f], -SPATIAL.index(f)))
        if counts[fam] <= share * total:
            return
        for k in range(len(pins) - 1, -1, -1):
            cams = [c for c, cam in pins[k].items() if any(f == fam for f, _ in cam)]
            if cams:
                break
        cam_id = cams[-1]
        chosen = pins[k][cam_id]
        drop = max(i for i, (f, _) in enumerate(chosen) if f == fam)
        chosen.pop(drop)
        avail = _traps(scenes[k]["cameras"][cam_id])
        used = {json.dumps(t, sort_keys=True) for _, t in chosen}
        taken = Counter(f for f, _ in chosen)
        for g in sorted(SPATIAL, key=lambda f: (counts[f], SPATIAL.index(f))):
            if g == fam or taken[g] >= MAX_PER_FAMILY or counts[g] + 1 > share * total:
                continue
            spare = [t for t in avail.get(g, []) if json.dumps(t, sort_keys=True) not in used]
            if spare:
                chosen.append((g, spare[0]))
                break
        if not chosen:
            del pins[k][cam_id]


def share_bound(rows: list[dict], share: float = MAX_FAMILY_SHARE) -> float:
    """MAX_FAMILY_SHARE, or 1/k when only k families have a pinnable trap at all (a recipe with
    one camera or few families could not meet the share otherwise)."""
    fams = {f for r in rows if r.get("fitted") for c in r["cameras"].values() for f in _traps(c)}
    return max(share, 1.0 / len(fams)) if fams else share


def select(rows: list[dict], keep: int, cap: int = MAX_PER_CAMERA,
           share: float | None = None) -> list[tuple[dict, dict]]:  # fmt: skip
    """The kept scenes, best first, each with its pins {camera_id: [(family, trap)]}.

    Candidates are ranked by rank_key. The top `keep` get balanced
    pins; a scene left without a pin is dropped and the next candidate comes in, until `keep`
    scenes hold pins or the candidates run out. The kept scenes are then ordered by their pins
    (ties: rank)."""
    share = share_bound(rows) if share is None else share
    ranked = sorted((r for r in rows if score_row(r, cap) > 0),
                    key=lambda r: rank_key(r, cap))  # fmt: skip
    chosen: list[dict] = []
    nxt = 0
    while True:
        while len(chosen) < keep and nxt < len(ranked):
            chosen.append(ranked[nxt])
            nxt += 1
        pins = _assign(chosen, cap)
        _balance(chosen, pins, cap, share)
        empty = [i for i, p in enumerate(pins) if not p]
        if not empty or nxt >= len(ranked):
            break
        chosen = [r for i, r in enumerate(chosen) if i not in set(empty)]
    kept = [(r, p) for r, p in zip(chosen, pins, strict=True) if p]
    rank = {r["candidate"]: i for i, r in enumerate(ranked)}

    def n_pins(p: dict) -> int:
        return sum(len(v) for v in p.values())

    kept.sort(key=lambda rp: (-n_pins(rp[1]), rank[rp[0]["candidate"]]))
    return kept


# ---------------------------------------------------------------------------------------------
# write


def _screen_line(row: dict) -> dict:
    """The screen table row: counts per camera and family, and every trap."""
    if not row["fitted"]:
        return row
    cams = {}
    for cam_id, cam in row["cameras"].items():
        cams[cam_id] = {
            "rig": cam["rig"],
            "families": {f: {"passing": v["passing"], "traps": len(v["traps"]),
                             "pinnable": sum(t["g4"] for t in v["traps"])}
                         for f, v in cam["families"].items()},
            "traps": [{"family": f, **t} for f, v in cam["families"].items() for t in v["traps"]],
        }  # fmt: skip
    return {**{k: v for k, v in row.items() if k != "cameras"}, "score": score_row(row),
            "cameras": cams}  # fmt: skip


def _dump(data: Any) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"


def hunt(
    recipe: Path,
    seed: int = 1,
    candidates: int = 2000,
    keep: int = 120,
    out: Path = Path("out/hunt"),
    workers: int | None = None,
    stop_at: str | None = None,
    min_candidates: int = 1,
    fetch: bool = True,
    echo: Callable[[str], Any] = _echo,
) -> dict:
    """Screen `candidates` candidates of `recipe` and write the top `keep` as a run folder."""
    from vtf.quickstart import REPO_ROOT, fetch_assets, required_assets
    from vtf.scene.generate import generator_version, sample_any
    from vtf.scene.recipe import load_recipe

    recipe = Path(recipe)  # kept as given in run.json (relative: G7 resolves it from the repo)
    path = recipe if recipe.is_absolute() or recipe.exists() else REPO_ROOT / recipe
    rec = load_recipe(path)
    if fetch:
        fetch_assets(*required_assets(path), echo)
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    deadline = parse_stop_at(stop_at) if stop_at else None
    lay = RunLayout(out)
    if lay.run_file.exists():
        info = read_model(lay.run_file, RunInfo)
        if info.hunt is None:
            raise SystemExit(f"vtf hunt: {out} holds a run not written by vtf hunt; use another "
                             "--out")  # fmt: skip
    echo(f"vtf hunt: screening {candidates} candidates of {recipe} (seed {seed}) on {workers} "
         f"processes" + (f", stopping at {stop_at}" if stop_at else "") + f" -> {out}")

    t0 = time.time()
    rows = screen(str(path), seed, candidates, workers, deadline, echo=echo)
    seconds = time.time() - t0
    covered = len(rows)
    if covered < min_candidates:
        raise SystemExit(f"vtf hunt: only {covered} candidates screened (minimum "
                         f"{min_candidates}); nothing written")  # fmt: skip
    echo(f"hunt screen: {covered} candidates in {seconds:.0f} s, "
         f"{covered / max(seconds, 1e-9) * 60:.1f} per minute")  # fmt: skip

    mix = getattr(rec, "questions", None) or QuestionMix()  # a v0 recipe: the scene default
    cap = camera_cap(mix.max_per_camera)
    kept = select(rows, keep, cap)
    seeds: dict[str, int] = {}
    pinned: dict[str, list[dict]] = {}
    table = []
    for j, (row, pins) in enumerate(kept):
        sid = scene_id_for(j)
        seeds[sid] = row["seed"]
        pinned[sid] = [{"camera": cam_id, "program": t["program"], "params": t["params"]}
                       for cam_id, items in pins.items() for _, t in items]  # fmt: skip
        table.append({
            "scene_id": sid, "candidate": row["candidate"], "seed": row["seed"],
            "objects": row["objects"], "score": score_row(row, cap),
            "pinned": len(pinned[sid]),
            "by_family": dict(sorted(Counter(f for v in pins.values() for f, _ in v).items())),
            "by_camera": {c: len(v) for c, v in pins.items()},
        })  # fmt: skip

    by_family = Counter(f for p in kept for v in p[1].values() for f, _ in v)
    by_camera = Counter(c for p in kept for c, v in p[1].items() for _ in v)
    summary = {
        "hunt_version": HUNT_VERSION,
        "recipe": str(recipe),
        "recipe_hash": rec.recipe_hash,
        "run_seed": seed,
        "rules": {"families": list(SPATIAL), "max_per_family_per_camera": MAX_PER_FAMILY,
                  "max_per_camera": cap, "max_family_share": share_bound(rows),
                  "pinned_when": "program accepts, evidence visible (G3), shortcut_conflict, "
                                 "G4 margins hold on the ray cast of the sampled poses",
                  "chosen_by": "scene geometry only; no model answer is read"},
        "candidates": covered,
        "fitted": sum(r["fitted"] for r in rows),
        "with_trap": sum(any(f["traps"] for c in r["cameras"].values()
                             for f in c["families"].values()) for r in rows if r["fitted"]),
        "with_pinnable_trap": sum(score_row(r, cap) > 0 for r in rows),
        "kept": len(kept),
        "keep": keep,
        "traps_pinned": sum(by_family.values()),
        "pinned_by_family": dict(sorted(by_family.items())),
        "pinned_by_camera": dict(sorted(by_camera.items())),
        "largest_family_share": round(max(by_family.values()) / sum(by_family.values()), 4)
        if by_family else None,
        "scenes": table,
    }  # fmt: skip
    hunt_block = {"hunt_version": HUNT_VERSION, "candidates": covered, "keep": keep,
                  "candidate_index": {t["scene_id"]: t["candidate"] for t in table}}  # fmt: skip
    info = RunInfo(recipe=str(recipe), recipe_hash=rec.recipe_hash, run_seed=seed, n=len(seeds),
                   generator_version=generator_version(rec), scenes=seeds, hunt=hunt_block)
    if lay.run_file.exists() and model_json(read_model(lay.run_file, RunInfo)) != model_json(info):
        raise SystemExit(f"vtf hunt: {out} holds a different hunt; use another --out")

    for sid, s in seeds.items():
        write_model(lay.scene_file(sid), sample_any(rec, sid, s))
    write_model(lay.run_file, info)
    (lay.root / PINNED_FILE).write_text(_dump(pinned))
    (lay.root / SCREEN_FILE).write_text(
        "".join(json.dumps(_screen_line(r), sort_keys=True, allow_nan=False) + "\n" for r in rows)
    )
    (lay.root / SUMMARY_FILE).write_text(_dump(summary))
    print_table(summary, echo)
    echo(f"  wrote {out}/run.json, scenes/, {PINNED_FILE}, {SCREEN_FILE}, {SUMMARY_FILE}")
    echo(f"  next: uv run vtf render {out} --no-gltf; uv run vtf validate {out}")
    return summary


ABBR = {"nearest_to_gripper": "near", "front_to_back": "f2b", "relation": "rel",
        "occlusion": "occ", "reachability": "reach", "free_space": "free"}  # fmt: skip


def print_table(summary: dict, echo: Callable[[str], Any] = _echo) -> None:
    fams = list(SPATIAL)
    echo("")
    echo(f"vtf hunt: {summary['candidates']} candidates, {summary['fitted']} fitted, "
         f"{summary['with_trap']} with a trap ({summary['with_pinnable_trap']} pinnable), "
         f"{summary['kept']} kept, {summary['traps_pinned']} traps pinned")  # fmt: skip
    head = f"  {'scene':<11}{'cand':>6}{'objs':>5}{'score':>6}{'pins':>5}  " + "".join(
        f"{ABBR.get(f, f[:5]):>6}" for f in fams) + "  cameras"
    echo(head)
    for t in summary["scenes"]:
        cams = " ".join(f"{c}:{n}" for c, n in t["by_camera"].items())
        echo(f"  {t['scene_id']:<11}{t['candidate']:>6}{t['objects']:>5}{t['score']:>6}"
             f"{t['pinned']:>5}  " + "".join(f"{t['by_family'].get(f, 0):>6}" for f in fams)
             + f"  {cams}")  # fmt: skip
    total = summary["traps_pinned"] or 1
    echo("  pinned by family: " + ", ".join(
        f"{f} {n} ({n / total:.0%})" for f, n in summary["pinned_by_family"].items()))
    echo("  pinned by camera: " + ", ".join(
        f"{c} {n}" for c, n in summary["pinned_by_camera"].items()))
