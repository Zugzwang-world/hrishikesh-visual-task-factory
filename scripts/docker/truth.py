"""The `truth` mode: recompute every shipped answer of frozen v1 from the published files.

    docker run --rm vtf truth                     # needs the network (Hugging Face and GitHub)
    scripts/docker/entrypoint.sh truth            # the same outside Docker

It is the one mode that needs the network, to fetch what it checks; nothing else is sent anywhere.

1. From the Hugging Face dataset (Hrishi1802/hrishikesh-visual-task-factory, its current revision,
   named in the output) it downloads only manifest.jsonl, FROZEN.json and, for each of the 3,181
   tasks, its task.json and its scene's settled scene (261 scenes and 484 G6 twin scenes). No
   image is needed: every answer is computed from the scene file.
2. manifest.jsonl's SHA-256 must equal the one frozen in this repository
   (docs/reports/v1/FROZEN.json), so the files checked are the frozen ones.
3. It fetches the code that made v1 from GitHub as a source archive: commit c3e8ae2 (programs
   0.2.2, validate 0.2.1; FROZEN.json's code_commit). v1 is frozen: programs 0.3.0 and 0.4.0
   apply to new runs only (docs/thinking-partner/DECISIONS.md, "Frozen v1").
4. With that code, for every task: the settled scene's hash is the task's scene_hash; the task ID
   recomputes from the scene hash, camera, template, question, program, answer and versions
   (vtf.package.writer.make_task_id); and the task's program, run on the settled scene, returns
   the shipped answer. PASS only if all three hold for every task.
5. With today's code (this image's programs) the answers are recomputed again and reported, not
   judged: today's free-space rule (programs 0.4.0, audit bug 1) answers some of v1's free-space
   questions differently, as DECISIONS.md records.

Internal subcommands (each runs under whichever `vtf` is first on the Python path):
    python scripts/docker/truth.py recompute DIR --json PATH [--workers N]
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
HF_REPO = "Hrishi1802/hrishikesh-visual-task-factory"
HF_API = f"https://huggingface.co/api/datasets/{HF_REPO}"
GH_REPO = "Zugzwang-world/hrishikesh-visual-task-factory"
V1_COMMIT = "c3e8ae234f5a8c0c67a244ded2830ec54cc5f713"
FROZEN = REPO_ROOT / "docs" / "reports" / "v1" / "FROZEN.json"
AGENT = "vtf-truth-check/1.0"


def _get(url: str, retries: int = 6) -> bytes:
    """GET with retries; on HTTP 429 it waits as long as the server asks (at most 5 minutes)."""
    err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            err = exc
            wait = 1 + 2 * attempt
            if exc.code == 429:
                try:
                    wait = min(300, int(exc.headers.get("Retry-After", 60)))
                except ValueError:
                    wait = 60
            time.sleep(wait)
        except Exception as exc:  # retried, then raised
            err = exc
            time.sleep(1 + 2 * attempt)
    raise RuntimeError(f"could not fetch {url}: {err}")


def settled_path(scene_id: str) -> str:
    top = "twins" if "_twin_" in scene_id else "scenes"
    return f"{top}/{scene_id}/render/scene.settled.json"


SPARSE = [
    "/manifest.jsonl",
    "/FROZEN.json",
    "/tasks/*/task.json",
    "/scenes/*/render/scene.settled.json",
    "/twins/*/render/scene.settled.json",
]


def _git_fetch(dest: Path, log) -> str | None:
    """A shallow, blob-filtered, sparse clone of the dataset's git repository: a handful of
    requests instead of one per file (anonymous Hugging Face downloads are rate limited).
    Returns the revision, or None if git is missing or the clone fails."""
    if not shutil.which("git"):
        return None
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    url = f"https://huggingface.co/datasets/{HF_REPO}"
    try:
        for cmd in (
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--no-checkout",
                "--quiet",
                url,
                str(dest),
            ],
            ["git", "-C", str(dest), "sparse-checkout", "set", "--no-cone", *SPARSE],
            ["git", "-C", str(dest), "checkout", "--quiet"],
        ):
            subprocess.run(cmd, env=env, check=True, timeout=1800)
        rev = subprocess.run(
            ["git", "-C", str(dest), "rev-parse", "HEAD"],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (subprocess.SubprocessError, OSError) as exc:
        log(f"truth: git clone did not work ({type(exc).__name__}); downloading file by file")
        shutil.rmtree(dest, ignore_errors=True)
        return None
    return rev


def fetch_dataset(dest: Path, log=print) -> dict[str, Any]:
    """The manifest, FROZEN.json, every task.json and every settled scene (no image)."""
    t0 = time.monotonic()
    rev = _git_fetch(dest, log)
    how = "git (shallow, sparse)"
    if rev is None:
        info = json.loads(_get(HF_API))
        rev = info.get("sha") or "main"
        how = "file by file"
    base = f"https://huggingface.co/datasets/{HF_REPO}/resolve/{rev}/"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("manifest.jsonl", "FROZEN.json"):
        if not (dest / name).exists():
            (dest / name).write_bytes(_get(base + name))
    frozen = json.loads(FROZEN.read_text())["sha256"]["manifest.jsonl"]
    got = hashlib.sha256((dest / "manifest.jsonl").read_bytes()).hexdigest()
    rows = [json.loads(x) for x in (dest / "manifest.jsonl").read_text().splitlines() if x]
    paths = sorted({r["path"] for r in rows} | {settled_path(r["scene_id"]) for r in rows})

    def missing(p: str) -> bool:  # absent, or a git-lfs pointer instead of the file
        f = dest / p
        return not f.exists() or f.read_bytes()[:40].startswith(b"version https://git-lfs")

    todo = [p for p in paths if missing(p)]
    log(
        f"truth: dataset {HF_REPO} at revision {rev[:12]} ({how}): {len(rows)} tasks, "
        f"{len(paths)} task and settled-scene files; {len(todo)} more to download one by one"
    )

    def one(p: str) -> None:
        f = dest / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(_get(base + p))

    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, _ in enumerate(pool.map(one, todo), 1):
            if i % 500 == 0:
                log(f"  {i}/{len(todo)} files")
    return {
        "revision": rev,
        "fetched_by": how,
        "tasks": len(rows),
        "files": len(paths),
        "manifest_sha256": got,
        "manifest_matches_frozen": got == frozen,
        "download_seconds": round(time.monotonic() - t0, 1),
    }


def fetch_v1_code(dest: Path) -> Path:
    """The source archive of the commit that made v1; returns its packages/vtf/src."""
    url = f"https://codeload.github.com/{GH_REPO}/tar.gz/{V1_COMMIT}"
    data = _get(url)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        keep = [
            m
            for m in tar.getmembers()
            if "/packages/vtf/src/" in m.name or m.name.endswith("/assets/manifest.yaml")
        ]
        tar.extractall(dest, members=keep, filter="data")
    roots = [p for p in dest.iterdir() if p.is_dir()]
    if len(roots) != 1:
        raise RuntimeError(f"unexpected archive layout in {dest}")
    return roots[0] / "packages" / "vtf" / "src"


# --------------------------------------------------------------------------------------------
# recompute: runs under whichever vtf is on the path (v1's or today's)


def _scene_group(args: tuple[str, str, list[str]]) -> list[dict[str, Any]]:
    from vtf.core.hashing import sha256_json, short_id
    from vtf.core.io import read_scene, read_task
    from vtf.programs import run_program

    root, scene_id, task_paths = args
    settled = read_scene(Path(root) / settled_path(scene_id))
    scene_hash = sha256_json(settled)
    out = []
    for tp in task_paths:
        t = read_task(Path(root) / tp)
        tid = short_id(
            "t",
            sha256_json(
                {
                    "scene_hash": t.scene_hash,
                    "camera_id": t.camera_id,
                    "template_id": t.template_id,
                    "question": t.question,
                    "program": t.program.model_dump(mode="json"),
                    "answer": t.answer,
                    "versions": t.versions.model_dump(mode="json"),
                }
            ),
        )
        rec = {
            "task_id": t.task_id,
            "family": t.family,
            "scene_hash_ok": t.scene_hash == scene_hash,
            "task_id_ok": tid == t.task_id,
        }
        try:
            res = run_program(t.program.name, t.program.params, settled, t.camera_id)
            rec["answer_ok"] = sha256_json(res.answer) == sha256_json(t.answer)
            if not rec["answer_ok"]:
                rec["detail"] = f"{t.answer!r} -> {res.answer!r}"[:160]
        except Exception as exc:  # a program that now refuses the question
            rec["answer_ok"] = False
            rec["detail"] = f"{type(exc).__name__}: {exc}"[:160]
        out.append(rec)
    return out


def recompute(root: Path, workers: int) -> dict[str, Any]:
    import multiprocessing as mp

    from vtf.programs import PROGRAMS_VERSION

    rows = [json.loads(x) for x in (root / "manifest.jsonl").read_text().splitlines() if x]
    groups: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        groups[r["scene_id"]].append(r["path"])
    jobs = [(str(root), s, p) for s, p in sorted(groups.items())]
    t0 = time.monotonic()
    with mp.get_context("spawn").Pool(workers, maxtasksperchild=20) as pool:
        recs = [x for chunk in pool.imap_unordered(_scene_group, jobs) for x in chunk]
    fams: dict[str, Counter] = defaultdict(Counter)
    for r in recs:
        f = fams[r["family"]]
        f["tasks"] += 1
        for k in ("scene_hash_ok", "task_id_ok", "answer_ok"):
            f[k] += int(r[k])
    total = Counter()
    for c in fams.values():
        total.update(c)
    return {
        "programs": PROGRAMS_VERSION,
        "vtf": str(Path(sys.modules["vtf"].__file__).parent),
        "tasks": len(recs),
        "scene_hash_ok": total["scene_hash_ok"],
        "task_id_ok": total["task_id_ok"],
        "answer_ok": total["answer_ok"],
        "families": {f: dict(c) for f, c in sorted(fams.items())},
        "differing": [
            r for r in recs if not (r["answer_ok"] and r["task_id_ok"] and r["scene_hash_ok"])
        ][:200],
        "seconds": round(time.monotonic() - t0, 1),
    }


# --------------------------------------------------------------------------------------------
# the mode


def truth(out: Path, workers: int | None = None, log=print) -> int:
    """Download, recompute with v1's code and with today's, print the summary; exit 0 or 1."""
    workers = workers or max(1, min(4, os.cpu_count() or 1))
    out.mkdir(parents=True, exist_ok=True)
    jdir = out / "judge"
    jdir.mkdir(exist_ok=True)
    t_all = time.monotonic()
    log(
        "truth: this mode needs the network: it downloads v1's scene and task files from "
        "Hugging Face and the code that made v1 from GitHub"
    )
    data = out / "v1"
    ds = fetch_dataset(data, log)
    if not ds["manifest_matches_frozen"]:
        log(f"truth: manifest.jsonl {ds['manifest_sha256'][:16]} is not the frozen one")
    t = time.monotonic()
    v1_src = fetch_v1_code(out / "v1_code")
    log(f"truth: v1's code (commit {V1_COMMIT[:7]}) in {v1_src} ({time.monotonic() - t:.0f} s)")

    results = {}
    me = Path(__file__).resolve()
    cache = os.environ.get("VTF_ASSET_CACHE") or str(REPO_ROOT / "assets" / "cache")
    for label, pypath in (("v1_code", str(v1_src)), ("today", None)):
        env = dict(os.environ, VTF_ASSET_CACHE=cache, PYTHONUNBUFFERED="1")
        if pypath:
            env["PYTHONPATH"] = pypath
        else:
            env.pop("PYTHONPATH", None)
        dest = jdir / f"recompute_{label}.json"
        log(
            f"truth: recomputing {ds['tasks']} answers with {label.replace('_', ' ')}'s "
            f"programs ({workers} processes)"
        )
        subprocess.run(
            [
                sys.executable,
                str(me),
                "recompute",
                str(data),
                "--json",
                str(dest),
                "--workers",
                str(workers),
            ],
            env=env,
            check=True,
            cwd=REPO_ROOT,
        )
        results[label] = json.loads(dest.read_text())

    v1, today = results["v1_code"], results["today"]
    n = ds["tasks"]
    checks = {
        "manifest.jsonl is the frozen one (FROZEN.json)": ds["manifest_matches_frozen"],
        "every settled scene hashes to its tasks' scene_hash": v1["scene_hash_ok"] == n,
        "every task ID recomputes from its contents": v1["task_id_ok"] == n,
        "every answer recomputes with the programs that made v1": v1["answer_ok"] == n,
    }
    today_diff = Counter(r["family"] for r in today["differing"] if not r["answer_ok"])
    summary = {
        "mode": "truth",
        "dataset": {"repo": HF_REPO, **ds},
        "v1_commit": V1_COMMIT,
        "v1_code": {
            k: v1[k]
            for k in ("programs", "tasks", "scene_hash_ok", "task_id_ok", "answer_ok", "seconds")
        },
        "today": {k: today[k] for k in ("programs", "tasks", "answer_ok", "seconds")},
        "today_differs_by_family": dict(today_diff),
        "checks": checks,
        "pass": all(checks.values()),
        "minutes": round((time.monotonic() - t_all) / 60, 1),
    }
    (jdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = [
        "",
        "=" * 78,
        "VTF truth: frozen v1, every shipped answer recomputed from the published scene files",
        "=" * 78,
        f"Dataset   {HF_REPO} at {ds['revision'][:12]}: {n} tasks, {ds['files']} files "
        f"(manifest SHA-256 {ds['manifest_sha256'][:16]}, frozen: "
        f"{'yes' if ds['manifest_matches_frozen'] else 'NO'})",
        f"v1 code   commit {V1_COMMIT[:7]}, programs {v1['programs']}: scene hashes "
        f"{v1['scene_hash_ok']}/{n}, task IDs {v1['task_id_ok']}/{n}, answers "
        f"{v1['answer_ok']}/{n}",
        f"Today     programs {today['programs']}: answers {today['answer_ok']}/{n} the same"
        + (
            "; different: "
            + ", ".join(f"{f} {c}" for f, c in sorted(today_diff.items()))
            + " (programs 0.4.0's free-space rule; v1 is frozen, DECISIONS.md)"
            if today_diff
            else ""
        ),
        f"Time      {summary['minutes']} min (download {ds['download_seconds']:.0f} s)",
    ]
    lines += [f"  [{'ok' if ok else 'FAIL'}] {k}" for k, ok in checks.items()]
    lines += [f"Summary   {jdir / 'summary.json'}", "PASS" if summary["pass"] else "FAIL"]
    log("\n".join(lines))
    shutil.rmtree(out / "v1_code", ignore_errors=True)
    return 0 if summary["pass"] else 1


def main(argv: list[str]) -> int:
    import argparse

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recompute")
    r.add_argument("root", type=Path)
    r.add_argument("--json", type=Path, required=True)
    r.add_argument("--workers", type=int, default=1)
    t = sub.add_parser("run")
    t.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    if args.cmd == "recompute":
        res = recompute(args.root, args.workers)
        args.json.write_text(json.dumps(res, indent=2) + "\n")
        print(
            f"  programs {res['programs']}: {res['answer_ok']}/{res['tasks']} answers, "
            f"{res['task_id_ok']} task IDs, {res['scene_hash_ok']} scene hashes "
            f"in {res['seconds']:.0f} s"
        )
        return 0
    return truth(args.out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
