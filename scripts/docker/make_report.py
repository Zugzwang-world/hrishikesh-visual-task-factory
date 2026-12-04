"""Write docs/reports/docker.json from the docker workflow's artifacts (numbers only from files).

    uv run python scripts/docker/make_report.py --check-run RUN_ID --full-run RUN_ID

Downloads the docker-check and docker-full artifacts of those GitHub runs (gh run download) into
out/docker/ci/<run id>/, reads the judge's summary.json, the build and run times the workflow
wrote, and the logs, and writes docs/reports/docker.json: every number the documents, the deck
and the site quote (check.minutes, check.scenes, check.tasks, full.minutes, image_size_gb,
runs.check_url, runs.full_url, comparison.*, check.tail, ...). Either run may be left out.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
GH_REPO = "Zugzwang-world/hrishikesh-visual-task-factory"
OUT = REPO_ROOT / "docs" / "reports" / "docker.json"
TAIL = 15
ROWS = ("scene_files", "settled_scenes", "task_ids", "answers", "masks_depth")


def fetch(run_id: str, name: str) -> Path:
    dest = REPO_ROOT / "out" / "docker" / "ci" / run_id / name
    if not dest.exists():
        dest.mkdir(parents=True)
        subprocess.run(
            ["gh", "run", "download", run_id, "-R", GH_REPO, "-n", name, "-D", str(dest)],
            check=True,
        )
    return dest


def load(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def run_meta(run_id: str) -> dict[str, Any]:
    out = subprocess.run(
        [
            "gh",
            "run",
            "view",
            run_id,
            "-R",
            GH_REPO,
            "--json",
            "url,headSha,conclusion,createdAt,updatedAt,jobs",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    d = json.loads(out)
    jobs = {
        j["name"]: {"conclusion": j["conclusion"], "url": j.get("url")} for j in d.get("jobs", [])
    }
    return {
        "url": d["url"],
        "commit": d["headSha"],
        "conclusion": d["conclusion"],
        "started": d["createdAt"],
        "jobs": jobs,
    }


def tail(path: Path, n: int = TAIL) -> list[str]:
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return []
    return lines[-n:]


def comparison(cmp: dict[str, Any]) -> dict[str, Any]:
    rows = cmp.get("rows") or {}
    out: dict[str, Any] = {}
    for k in ROWS:
        r = rows.get(k)
        if not r:
            continue
        out[k] = (
            f"match ({r['match']} of {r['of']})"
            if r["differing"] == 0
            else f"differ ({r['differing']} of {r['of']})"
        )
        out[f"{k}_match"] = r["match"]
        out[f"{k}_of"] = r["of"]
    t = rows.get("task_ids") or {}
    if t:
        out["gated_tasks_match"] = t["gated"]["match"]
        out["twin_decisions_match"] = t["twin_decisions"]["match"]
        out["twin_decisions_of"] = t["twin_decisions"]["of"]
        out["twins_sampled_only_here"] = t["sampled_only_here"]
        out["twins_sampled_only_on_mac"] = t["sampled_only_in_reference"]
    if "aggregate" in cmp:
        out["five_hashes"] = {k: ("match" if v else "differ") for k, v in cmp["aggregate"].items()}
    out["pass"] = bool(cmp.get("pass"))
    return out


def mode_block(art: Path, mode: str) -> dict[str, Any]:
    s = load(art / "out" / "docker" / mode / "judge" / "summary.json") or {}
    build = load(art / "docker_build.json") or {}
    timing = load(art / f"docker_{mode}_time.json") or {}
    m = s.get("made") or {}
    gates = {
        g: {"pass": r.get("pass"), "run": r.get("run")} for g, r in (m.get("gates") or {}).items()
    }
    g6 = (m.get("gates") or {}).get("G6") or {}
    if g6:
        gates["G6"].update(sampled=g6.get("sampled"), statuses=g6.get("statuses"))
    v = s.get("verify") or {}
    mx = s.get("matrix") or {}
    run_s = timing.get("run_seconds")
    sec = s.get("seconds") or {}
    return {
        "pass": s.get("pass"),
        "minutes": None if run_s is None else round(run_s / 60, 1),
        "judge_minutes": s.get("minutes"),
        "step_minutes": {k: round(x / 60, 1) for k, x in sec.items()},
        "build_minutes": None
        if build.get("build_seconds") is None
        else round(build["build_seconds"] / 60, 1),
        "image_bytes": build.get("image_bytes"),
        "network": "none",
        "scenes": m.get("scenes"),
        "images": m.get("images"),
        "tasks": m.get("tasks"),
        "twin_tasks": m.get("twin_tasks"),
        "tasks_in_manifest": m.get("tasks_in_manifest"),
        "rejected": m.get("rejected"),
        "candidates": m.get("candidates"),
        "families": len(m.get("families") or {}),
        "tasks_by_family": m.get("families"),
        "gates": gates,
        "every_task_passed_every_gate": not m.get("tasks_failing_a_gate"),
        "fake_oracle": (m.get("eval") or {}).get("fake-oracle"),
        "matrix": {k: mx.get(k) for k in ("pass", "tasks", "nop", "oracle", "families")},
        "verify": {
            "sampled": v.get("sampled"),
            "truth": "ALL MATCH" if v.get("truth_ok") else "DIFFERENT",
            "beauty_ssim_min": v.get("beauty_ssim_min"),
        },
        "comparison": comparison(s.get("comparison") or {}),
        "versions": s.get("versions"),
        "checks": s.get("checks"),
        "tail": tail(art / f"{mode}.log"),
    }


def truth_block(art: Path) -> dict[str, Any]:
    s = load(art / "out" / "docker" / "truth" / "judge" / "summary.json") or {}
    timing = load(art / "docker_truth_time.json") or {}
    run_s = timing.get("run_seconds")
    ds = s.get("dataset") or {}
    v1 = s.get("v1_code") or {}
    today = s.get("today") or {}
    return {
        "pass": s.get("pass"),
        "network": "needed (Hugging Face and GitHub)",
        "minutes": None if run_s is None else round(run_s / 60, 1),
        "dataset_revision": ds.get("revision"),
        "tasks": ds.get("tasks"),
        "files": ds.get("files"),
        "manifest_matches_frozen": ds.get("manifest_matches_frozen"),
        "v1_commit": s.get("v1_commit"),
        "v1_programs": v1.get("programs"),
        "v1_scene_hashes_ok": v1.get("scene_hash_ok"),
        "v1_task_ids_ok": v1.get("task_id_ok"),
        "v1_answers_ok": v1.get("answer_ok"),
        "today_programs": today.get("programs"),
        "today_answers_same": today.get("answer_ok"),
        "today_differs_by_family": s.get("today_differs_by_family"),
        "tail": tail(art / "truth.log", 12),
    }


def tests_block(art: Path) -> dict[str, Any]:
    log = art / "tests.log"
    timing = load(art / "docker_tests_time.json") or {}
    text = "\n".join(tail(log, 40))
    found = re.findall(r"(\d+) (passed|skipped|failed|errors?|deselected)", text)
    counts = {k: int(n) for n, k in found}
    s = load(art / "out" / "docker" / "tests" / "judge" / "summary.json") or {}
    run_s = timing.get("run_seconds")
    return {
        "pass": s.get("pass"),
        "minutes": None if run_s is None else round(run_s / 60, 1),
        **counts,
        "tail": tail(log, 3),
    }


def pixel_detail(art: Path, mode: str) -> dict[str, Any]:
    """Per pass, how the run's index, depth and amodal pixels differ from the Mac's (out/quick_ref
    must be on this machine; scripts/docker/pixel_diff.py)."""
    run = art / "out" / "docker" / mode / "run"
    ref = REPO_ROOT / "out" / "quick_ref"
    if not ref.exists() or not (run / "scenes").exists():
        return {"available": False}
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import pixel_diff

    d = pixel_diff.run_diff(run, ref)
    d.pop("per_camera", None)
    return {"available": True, **d, "lines": pixel_diff.describe(d)}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check-run")
    p.add_argument("--full-run")
    p.add_argument(
        "--also-green", nargs="*", default=[], help="Earlier green runs: kept as links and times."
    )
    p.add_argument("--out", type=Path, default=OUT)
    args = p.parse_args(argv)
    doc: dict[str, Any] = load(args.out) or {}
    doc["what"] = (
        "Docker: the judge's check and the full quickstart, built and run on GitHub's machines "
        "(.github/workflows/docker.yml); written by scripts/docker/make_report.py from the runs' "
        "artifacts. See docs/reports/docker.md."
    )
    doc.setdefault("runs", {})
    doc["commands"] = {
        "build": "docker build -t vtf .",
        "check": "docker run --rm vtf",
        "check_keep_results": 'docker run --rm -v "$PWD/out:/vtf/out" vtf',
        "full": "docker run --rm vtf full",
        "tests": "docker run --rm vtf tests",
        "truth": "docker run --rm vtf truth",
        "mutation": "docker run --rm vtf mutation",
        "help": "docker run --rm vtf help",
        "plain_ubuntu": "bash scripts/docker/setup_linux.sh && scripts/docker/entrypoint.sh check",
    }
    if args.check_run:
        meta = run_meta(args.check_run)
        art = fetch(args.check_run, "docker-check")
        doc["runs"]["check_url"] = meta["url"]
        doc["runs"]["check_job_url"] = meta["jobs"].get("check", {}).get("url")
        doc["runs"]["check_commit"] = meta["commit"]
        doc["runs"]["check_date"] = meta["started"][:10]
        doc["check"] = mode_block(art, "check")
        job = meta["jobs"].get("check", {}).get("conclusion")
        doc["check"]["green"] = bool(doc["check"]["pass"]) and job == "success"
        doc["check"]["masks_depth_detail"] = pixel_detail(art, "check")
        doc["tests"] = tests_block(art)
        doc["mutation_in_image"] = {"tail": tail(art / "mutation.log", 5)}
        doc["truth"] = truth_block(art)
    if args.full_run:
        meta = run_meta(args.full_run)
        art = fetch(args.full_run, "docker-full")
        doc["runs"]["full_url"] = meta["url"]
        doc["runs"]["full_job_url"] = meta["jobs"].get("full", {}).get("url")
        doc["runs"]["full_commit"] = meta["commit"]
        doc["runs"]["full_date"] = meta["started"][:10]
        doc["full"] = mode_block(art, "full")
        job = meta["jobs"].get("full", {}).get("conclusion")
        doc["full"]["green"] = bool(doc["full"]["pass"]) and job == "success"
        doc["full"]["masks_depth_detail"] = pixel_detail(art, "full")
        doc["comparison"] = doc["full"]["comparison"]
        doc["comparison"]["masks_depth_detail"] = doc["full"]["masks_depth_detail"].get("lines")
    if args.also_green:
        doc["runs"]["also_green"] = []
        for rid in args.also_green:
            meta = run_meta(rid)
            row: dict[str, Any] = {"url": meta["url"], "commit": meta["commit"]}
            for mode, name in (("check", "docker-check"), ("full", "docker-full")):
                if meta["jobs"].get(mode, {}).get("conclusion") == "success":
                    art = fetch(rid, name)
                    t = load(art / f"docker_{mode}_time.json") or {}
                    b = load(art / "docker_build.json") or {}
                    if t.get("run_seconds") is not None:
                        row[f"{mode}_minutes"] = round(t["run_seconds"] / 60, 1)
                    if b.get("build_seconds") is not None:
                        row[f"{mode}_build_minutes"] = round(b["build_seconds"] / 60, 1)
            doc["runs"]["also_green"].append(row)
    blocks = [doc[k] for k in ("check", "full") if k in doc]
    sizes = [b["image_bytes"] for b in blocks if b.get("image_bytes")]
    builds = [b["build_minutes"] for b in blocks if b.get("build_minutes") is not None]
    if sizes:
        doc["image_bytes"] = max(sizes)
        doc["image_size_gb"] = round(max(sizes) / 1e9, 2)
    if builds:
        doc["build_minutes"] = max(builds)
    doc["machine"] = "GitHub-hosted ubuntu-latest, 4 CPU cores, no GPU"
    args.out.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
