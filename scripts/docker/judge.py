"""The judge's check: one command, one PASS or FAIL. The Docker image runs this.

    docker build -t vtf .
    docker run --rm vtf                          check (the default)
    docker run --rm -v "$PWD/out:/vtf/out" vtf   the same, keeping every file in ./out/docker/
    docker run --rm vtf full                     the README quickstart and verify, as rerun.yml
    docker run --rm vtf tests                    the test suite
    docker run --rm vtf truth                    v1's shipped answers, recomputed (network)
    docker run --rm vtf mutation                 the mutation suite, on a check run
    docker run --rm vtf help                     this text

Modes
  check     `vtf quickstart --n 1 --seed 1 --device cpu` into a fresh folder: one scene, three
            cameras, every gate the quickstart runs (G1, G2, G3, G4, G6 twins, G7), the fake
            oracle; then the validation matrix (scripts/proof/matrix.py: nop must score 0 and the
            oracle 1 on every family), `vtf verify --sample 1` (rebuild from the seed, re-render,
            compare), and an item-by-item comparison with the Mac reference
            (scripts/docker/compare_reference.py). About 13 minutes on 4 CPU cores.
  full      `vtf quickstart --device cpu` (7 scenes, 21 images) and `vtf verify --sample 2`, as
            .github/workflows/rerun.yml runs them, then the matrix and the comparison with the
            Mac reference over all five hashes. About 50 minutes on 4 CPU cores.
  tests     the test suite (pytest), with Blender and the CC0 assets in place.
  truth     needs the network: downloads frozen v1's task and settled-scene files from Hugging
            Face and the code that made v1 from GitHub, and recomputes every shipped scene hash,
            task ID and answer (scripts/docker/truth.py). Minutes.
  mutation  scripts/proof/mutation.py on a check run (--run DIR, else the latest under
            out/docker/, else a fresh one-scene quickstart); exit 2 if the image has none.

Options: --out DIR (default out/docker/<mode>-<UTC time>; it must be new or empty), --n K
(check only: scenes, default 1), --run DIR (mutation only: the run folder to mutate copies of).

Each mode writes into its --out folder: run/ is the quickstart's run folder (scene files,
renders, tasks/, manifest.jsonl, rejected.jsonl, report/); judge/ holds each step's log, the
matrix, the comparison and summary.json.

check and full end with one summary: what was made, every gate's pass count, the matrix, verify,
the comparison with the Mac, the time of each step, and PASS or FAIL on the last line (exit 0 or
1); judge/summary.json holds the same as JSON. Neither needs a key or the
network: the assets are in the image, ANTHROPIC_API_KEY is removed from the environment, and the
installed commands run directly (no uv).

On Apple Silicon the image runs emulated (linux/amd64), several times slower. Outside Docker, on
Ubuntu 24.04 (x86-64) after `bash scripts/docker/setup_linux.sh`: `scripts/docker/entrypoint.sh`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import compare_reference  # noqa: E402

BIN = Path(sys.executable).parent
CHECK_SCENES = 1
FULL_SCENES = 7
SEED = 1
MATRIX = REPO_ROOT / "scripts" / "proof" / "matrix.py"
MUTATION = REPO_ROOT / "scripts" / "proof" / "mutation.py"
QUICKSTART_GATES = ("G1", "G2", "G3", "G4", "G6", "G7")
NOT_IN_QUICKSTART = {
    "G5": "vision necessity: a blind model's answers, so it needs model calls",
    "G8": "physical twin: registers a real photo, so it needs the photos",
}


def stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def child_env(offline: bool = True) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)  # no key: the quickstart then runs the fake oracle only
    env["PYTHONUNBUFFERED"] = "1"
    if offline:
        env.update(UV_OFFLINE="1", HF_HUB_OFFLINE="1")
    return env


def run_step(name: str, cmd: list[str], log_dir: Path, offline: bool = True) -> dict[str, Any]:
    """Run a command, stream its output and keep it in <log_dir>/<name>.log."""
    log_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== {name}: {' '.join(str(c) for c in cmd)}", flush=True)
    t0 = time.monotonic()
    with open(log_dir / f"{name}.log", "w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [str(c) for c in cmd],
            cwd=REPO_ROOT,
            env=child_env(offline),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            log.write(line)
        code = proc.wait()
    seconds = round(time.monotonic() - t0, 1)
    print(f"=== {name}: exit {code} in {fmt_seconds(seconds)}", flush=True)
    return {"exit": code, "seconds": seconds}


def fmt_seconds(s: float | None) -> str:
    if s is None:
        return "n/a"
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.1f} min"


def read_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def blender_version() -> str:
    exe = os.environ.get("VTF_BLENDER") or shutil.which("blender")
    if not exe:
        return "not found"
    try:
        out = subprocess.run(
            [exe, "-b", "--factory-startup", "--version"],
            capture_output=True,
            text=True,
            timeout=120,
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return "did not start"
    return next((ln.strip() for ln in out.splitlines() if ln.startswith("Blender")), "unknown")


def versions() -> dict[str, str]:
    from vtf.programs import PROGRAMS_VERSION
    from vtf.validate.pipeline import VALIDATE_VERSION

    return {
        "commit": os.environ.get("VTF_COMMIT", "unknown"),
        "programs": PROGRAMS_VERSION,
        "validate": VALIDATE_VERSION,
        "blender": blender_version(),
        "python": sys.version.split()[0],
    }


def made(run: Path) -> dict[str, Any]:
    """Counts from the run's own files: quickstart.json, validate_report.json, manifest.jsonl."""
    from vtf.core.io import read_jsonl, read_task

    qs = read_json(run / "quickstart.json") or {}
    vr = read_json(run / "validate_report.json") or {}
    rows = list(read_jsonl(run / "manifest.jsonl")) if (run / "manifest.jsonl").exists() else []
    twins = {r["task_id"] for r in rows if "_twin_" in r["scene_id"]}
    fams = Counter(r["family"] for r in rows if r["task_id"] not in twins)
    failed_gates = []
    for r in rows:
        task = read_task(run / r["path"])
        bad = [g for g, res in task.gates.items() if not res.passed]
        if bad:
            failed_gates.append(f"{r['task_id']}: {','.join(bad)}")
    gates = {}
    for g, s in (vr.get("gates") or {}).items():
        gates[g] = {k: s.get(k) for k in ("run", "pass", "pass_rate")}
        if g == "G6":
            gates[g].update(sampled=s.get("sampled"), statuses=s.get("statuses"))
    return {
        "scenes": qs.get("scenes"),
        "images": qs.get("images"),
        "tasks": qs.get("tasks"),
        "twin_tasks": qs.get("twin_tasks"),
        "tasks_in_manifest": qs.get("tasks_in_manifest"),
        "rejected": qs.get("rejected"),
        "candidates": vr.get("candidates"),
        "families": dict(sorted(fams.items())),
        "gates": gates,
        "tasks_failing_a_gate": failed_gates,
        "eval": qs.get("eval") or {},
        "quickstart_seconds": qs.get("seconds") or {},
    }


def matrix_step(run: Path, name: str, jdir: Path, steps: dict) -> dict[str, Any]:
    if not MATRIX.exists():
        print("\n=== matrix: scripts/proof/matrix.py is not in this image; skipped")
        return {"present": False}
    steps["matrix"] = run_step(
        "matrix",
        [
            BIN / "python",
            MATRIX,
            f"{name}={run}",
            "--json",
            jdir / "matrix.json",
            "--markdown",
            jdir / "matrix.md",
        ],
        jdir,
    )
    m = read_json(jdir / "matrix.json") or {}
    s = (m.get("sets") or {}).get(name, {})
    fams = {
        f: {"n": r["n"], "nop": r["nop"]["score"], "oracle": r["oracle"]["score"]}
        for f, r in (s.get("families") or {}).items()
    }
    return {
        "present": True,
        "exit": steps["matrix"]["exit"],
        "pass": bool(m.get("pass")) and steps["matrix"]["exit"] == 0,
        "tasks": s.get("tasks"),
        "nop": (s.get("nop") or {}).get("score"),
        "oracle": (s.get("oracle") or {}).get("score"),
        "families": fams,
    }


def verify_summary(run: Path) -> dict[str, Any]:
    r = read_json(run / "verify" / "verify_report.json") or {}
    per = {}
    for sid, s in (r.get("scenes") or {}).items():
        per[sid] = {
            "truth_ok": s.get("truth_ok"),
            "cameras": len(s.get("cameras") or {}),
            "tasks": s.get("n_tasks"),
            "render_seconds": s.get("render_seconds"),
        }
    return {
        "sampled": r.get("sampled"),
        "truth_ok": r.get("truth_ok"),
        "images_ok": r.get("images_ok"),
        "beauty_ssim_min": r.get("beauty_ssim_min"),
        "images": r.get("images"),
        "scenes": per,
    }


def produce(mode: str, out: Path, n: int, verify_sample: int) -> int:
    """check and full: quickstart, matrix, verify, comparison, summary. The quickstart's run
    folder is <out>/run (read only for everything after the quickstart and verify); the judge's
    logs, matrix, comparison and summary go to <out>/judge."""
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty: a fresh folder keeps the times honest. Use another --out.")
        return 2
    run, jdir = out / "run", out / "judge"
    t_all = time.monotonic()
    steps: dict[str, dict] = {}
    info = versions()
    print(f"VTF judge's {mode}: {n} scene(s), seed {SEED}, CPU, no key, into {run}")
    print(
        f"  code {info['commit'][:12]}, programs {info['programs']}, validate "
        f"{info['validate']}, {info['blender']}, Python {info['python']}"
    )
    vtf = BIN / "vtf"
    qs_cmd = [vtf, "quickstart", "--seed", SEED, "--device", "cpu", "--out", run]
    if mode == "check":
        qs_cmd[2:2] = ["--n", n]
    steps["quickstart"] = run_step("quickstart", qs_cmd, jdir)
    ok_qs = steps["quickstart"]["exit"] == 0 and (run / "quickstart.json").exists()

    summary: dict[str, Any] = {
        "mode": mode,
        "run": str(run),
        "judge": str(jdir),
        "scenes_requested": n,
        "seed": SEED,
        "device": "cpu",
        "versions": info,
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    checks: dict[str, bool] = {"quickstart finished": ok_qs}
    if ok_qs:
        summary["made"] = made(run)
        oracle = summary["made"]["eval"].get("fake-oracle", {})
        checks["fake oracle scores 100%"] = oracle.get("accuracy") == 1.0
        checks["every packaged task passed every gate"] = not summary["made"][
            "tasks_failing_a_gate"
        ]
        summary["matrix"] = matrix_step(run, f"docker_{mode}", jdir, steps)
        if summary["matrix"]["present"]:
            checks["matrix: nop 0 and oracle 1 on every family"] = summary["matrix"]["pass"]
        t0 = time.monotonic()
        try:
            cmp = compare_reference.compare_run(run)
            (jdir / "compare.json").write_text(json.dumps(cmp, indent=2) + "\n")
            print("\n=== compare with the Mac reference")
            print("\n".join(compare_reference.lines(cmp)))
        except Exception as exc:  # the summary must still print
            cmp = {"error": f"{type(exc).__name__}: {exc}", "pass": False}
            print(f"\n=== compare failed: {cmp['error']}")
        steps["compare"] = {
            "exit": 0 if cmp.get("pass") else 1,
            "seconds": round(time.monotonic() - t0, 1),
        }
        summary["comparison"] = cmp
        checks["Mac reference: scene files, settled scenes, task IDs, answers match"] = bool(
            cmp.get("pass")
        )
        if mode == "full":
            steps["rerun_compare"] = run_step(
                "rerun_compare",
                [BIN / "python", REPO_ROOT / "scripts" / "rerun_compare.py", run],
                jdir,
            )
        steps["verify"] = run_step(
            "verify",
            [vtf, "verify", run, "--sample", verify_sample, "--device", "cpu"],
            jdir,
        )
        summary["verify"] = verify_summary(run)
        checks["verify: truth ALL MATCH"] = (
            steps["verify"]["exit"] == 0 and summary["verify"]["truth_ok"] is True
        )
    steps["total"] = {"seconds": round(time.monotonic() - t_all, 1)}
    summary["seconds"] = {k: v["seconds"] for k, v in steps.items()}
    summary["minutes"] = round(steps["total"]["seconds"] / 60, 1)
    summary["checks"] = checks
    summary["pass"] = all(checks.values())
    summary["finished"] = datetime.now(UTC).isoformat(timespec="seconds")
    jdir.mkdir(parents=True, exist_ok=True)
    (jdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print_summary(summary, jdir / "summary.json")
    return 0 if summary["pass"] else 1


def print_summary(s: dict[str, Any], path: Path) -> None:
    out = ["", "=" * 78, f"VTF judge's {s['mode']}: summary", "=" * 78]
    v = s["versions"]
    out.append(f"Run       {s['run']} (seed {s['seed']}, CPU, no API key, no network needed)")
    out.append(
        f"Code      {v['commit'][:12]}, programs {v['programs']}, validate {v['validate']}, "
        f"{v['blender']}"
    )
    m = s.get("made")
    if m:
        fams = ", ".join(f"{f} {c}" for f, c in m["families"].items())
        out.append(
            f"Made      {m['scenes']} scene(s), {m['images']} images, {m['tasks']} tasks in "
            f"{len(m['families'])} families (+{m['twin_tasks']} twin tasks); "
            f"{m['rejected']} candidate questions rejected with reasons"
        )
        out.append(f"          by family: {fams}")
        gl = [
            f"{g} {m['gates'][g]['pass']}/{m['gates'][g]['run']}"
            for g in QUICKSTART_GATES
            if g != "G6" and g in m["gates"]
        ]
        out.append("Gates     " + ", ".join(gl) + " questions passed")
        r = m["gates"].get("G6")
        if r:
            st = ", ".join(
                f"{k.replace('_', ' ')} {c}"
                for k, c in sorted((r.get("statuses") or {}).items())
                if k != "not_sampled"
            )
            out.append(
                f"          G6 {r['pass']}/{r['run']} valid twins changed the answer "
                f"({r.get('sampled')} tasks sampled: {st})"
            )
        out.append(
            "          every packaged task passed every gate: "
            + ("yes" if not m["tasks_failing_a_gate"] else f"NO ({len(m['tasks_failing_a_gate'])})")
        )
        out.append(
            "          not in the quickstart: "
            + "; ".join(f"{g} {why}" for g, why in NOT_IN_QUICKSTART.items())
        )
        ev = "; ".join(f"{k} {e['accuracy']:.0%} of {e['n']}" for k, e in m["eval"].items())
        out.append(f"Eval      {ev}")
    mx = s.get("matrix")
    if mx and mx.get("present") and mx.get("nop") is None:
        out.append(f"Matrix    scripts/proof/matrix.py failed (exit {mx.get('exit')}); see its log")
    elif mx and mx.get("present"):
        out.append(
            f"Matrix    {mx['tasks']} tasks: nop {mx['nop']:.0%}, oracle {mx['oracle']:.0%} "
            f"-> {'PASS' if mx['pass'] else 'FAIL'} (nop must be 0, oracle 1, per family)"
        )
        for f, r in mx["families"].items():
            out.append(
                f"          {f:<20} n {r['n']:>3}   nop {r['nop']:.0%}   oracle {r['oracle']:.0%}"
            )
    elif mx is not None:
        out.append("Matrix    scripts/proof/matrix.py is not in this image")
    vr = s.get("verify")
    if vr:
        for sid, r in (vr.get("scenes") or {}).items():
            how = (
                f"G6 twin of {sid.split('_twin_')[0]}, rebuilt from that scene's settled file "
                "and the twin rule"
                if "_twin_" in sid
                else "rebuilt from its seed"
            )
            out.append(
                f"Verify    {sid} ({how}), re-rendered: {r['cameras']} camera(s), "
                f"{r['tasks']} task(s): truth {'ALL MATCH' if r['truth_ok'] else 'DIFFERENT'}"
            )
        if vr.get("beauty_ssim_min") is not None:
            out.append(
                f"          images: min beauty SSIM {vr['beauty_ssim_min']:.6f} over "
                f"{vr['images']} image(s)"
            )
    cmp = s.get("comparison")
    if cmp and "rows" in cmp:
        out += compare_reference.lines(cmp)
    elif cmp:
        out.append(f"Compare   failed: {cmp.get('error')}")
    sec = s["seconds"]
    out.append(
        "Times     "
        + ", ".join(f"{k} {fmt_seconds(v)}" for k, v in sec.items() if k != "total")
        + f"; total {fmt_seconds(sec['total'])}"
    )
    for name, ok in s["checks"].items():
        out.append(f"  [{'ok' if ok else 'FAIL'}] {name}")
    out.append(f"Summary   {path}")
    out.append("PASS" if s["pass"] else "FAIL")
    print("\n".join(out), flush=True)


def latest_check_run() -> Path | None:
    runs = list((REPO_ROOT / "out" / "docker").glob("check*/run/quickstart.json"))
    runs.sort(key=lambda p: p.stat().st_mtime)
    return runs[-1].parent if runs else None


def mutation(run: Path | None, out: Path) -> int:
    if not MUTATION.exists():
        print(
            "mutation: scripts/proof/mutation.py is not in this image (the mutation suite has "
            "not landed in this commit), so there is nothing to run."
        )
        return 2
    jdir = out / "judge"
    if run is None:
        run = latest_check_run()
    if run is None:
        run = out / "run"
        res = run_step(
            "quickstart",
            [
                BIN / "vtf",
                "quickstart",
                "--n",
                CHECK_SCENES,
                "--seed",
                SEED,
                "--device",
                "cpu",
                "--out",
                run,
            ],
            jdir,
        )
        if res["exit"] != 0:
            print("FAIL")
            return 1
    res = run_step(
        "mutation", [BIN / "python", MUTATION, "--run", run, "--json", jdir / "mutation.json"], jdir
    )
    print("PASS" if res["exit"] == 0 else "FAIL")
    return 0 if res["exit"] == 0 else 1


def tests(out: Path) -> int:
    jdir = out / "judge"
    res = run_step(
        "tests", [BIN / "python", "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider"], jdir
    )
    summary = {
        "mode": "tests",
        "exit": res["exit"],
        "seconds": res["seconds"],
        "pass": res["exit"] == 0,
        "versions": versions(),
    }
    (jdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"tests: {fmt_seconds(res['seconds'])}, summary {jdir / 'summary.json'}")
    print("PASS" if summary["pass"] else "FAIL")
    return 0 if summary["pass"] else 1


def main(argv: list[str]) -> int:
    os.chdir(REPO_ROOT)
    args = list(argv)
    mode = args.pop(0) if args and not args[0].startswith("-") else "check"
    opts: dict[str, str] = {}
    while args:
        key = args.pop(0)
        if key in ("--out", "--n", "--run") and args:
            opts[key] = args.pop(0)
        elif key in ("-h", "--help"):
            mode = "help"
        else:
            print(f"unknown option {key}\n")
            mode = "help"
    if mode in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    out = Path(opts.get("--out") or f"out/docker/{mode}-{stamp()}")
    if mode == "check":
        return produce("check", out, int(opts.get("--n", CHECK_SCENES)), verify_sample=1)
    if mode == "full":
        return produce("full", out, FULL_SCENES, verify_sample=2)
    if mode == "tests":
        return tests(out)
    if mode == "truth":
        from truth import truth

        return truth(out)
    if mode == "mutation":
        return mutation(Path(opts["--run"]) if "--run" in opts else None, out)
    print(f"unknown mode {mode!r}\n")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
