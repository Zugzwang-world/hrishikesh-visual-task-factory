"""The docker workflow's job summary, in markdown (plain Python, no dependencies).

    python3 scripts/docker/ci_summary.py check >> "$GITHUB_STEP_SUMMARY"
    python3 scripts/docker/ci_summary.py full  >> "$GITHUB_STEP_SUMMARY"

Reads docker_build.json and docker_<mode>_time.json (written by the workflow), the judge's
summary (out/docker/<mode>/judge/summary.json) and the last lines of <mode>.log.
"""

import json
import os
import sys
from pathlib import Path

TAIL = 15


def load(path: str | Path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def minutes(s) -> str:
    return "n/a" if s is None else f"{s / 60:.1f} min"


def tail(path: str, n: int = TAIL) -> list[str]:
    try:
        return Path(path).read_text(errors="replace").splitlines()[-n:]
    except OSError:
        return ["(no log)"]


def main(mode: str) -> None:
    build = load("docker_build.json") or {}
    timing = load(f"docker_{mode}_time.json") or {}
    s = load(f"out/docker/{mode}/judge/summary.json")
    sha = os.environ.get("GITHUB_SHA", "")[:7]
    verdict = "no summary" if s is None else ("PASS" if s.get("pass") else "FAIL")
    print(f"## Docker `{mode}` on GitHub's Linux machine: {verdict}\n")
    size = build.get("image_bytes")
    print(
        f"Commit `{sha}`. `docker build -t vtf .` took {minutes(build.get('build_seconds'))}; "
        f"image {size / 1e9:.2f} GB."
        if size
        else f"Commit `{sha}`."
    )
    print(
        f"`docker run --rm --network none vtf {mode}` took {minutes(timing.get('run_seconds'))} "
        "(networking off, no key).\n"
    )
    if s:
        m = s.get("made") or {}
        if m:
            fams = ", ".join(f"{f} {c}" for f, c in (m.get("families") or {}).items())
            print(
                f"- Made: {m.get('scenes')} scene(s), {m.get('images')} images, "
                f"{m.get('tasks')} tasks (+{m.get('twin_tasks')} twin tasks), "
                f"{m.get('rejected')} candidate questions rejected. By family: {fams}"
            )
            gates = []
            for g, r in (m.get("gates") or {}).items():
                gates.append(f"{g} {r.get('pass')}/{r.get('run')}")
            print(f"- Gates (passed/run): {', '.join(gates)}")
        mx = s.get("matrix") or {}
        if mx.get("present"):
            print(
                f"- Matrix: {mx.get('tasks')} tasks, nop {mx.get('nop')}, oracle "
                f"{mx.get('oracle')}: {'PASS' if mx.get('pass') else 'FAIL'}"
            )
        vr = s.get("verify") or {}
        if vr:
            print(
                f"- Verify: {', '.join(vr.get('sampled') or [])}: truth "
                f"{'ALL MATCH' if vr.get('truth_ok') else 'DIFFERENT'}"
            )
        cmp = s.get("comparison") or {}
        if cmp.get("rows"):
            print("\n### Against the Mac reference\n")
            print("| Truth | Matching items |")
            print("| --- | --- |")
            for k, r in cmp["rows"].items():
                print(
                    f"| {k} | {r['match']} of {r['of']}"
                    + ("" if r["differing"] == 0 else f" ({r['differing']} differ)")
                    + " |"
                )
        print("\n### Steps\n")
        for k, v in (s.get("seconds") or {}).items():
            print(f"- {k}: {minutes(v)}")
        print("\n### Checks\n")
        for k, ok in (s.get("checks") or {}).items():
            print(f"- {'ok' if ok else 'FAIL'}: {k}")
    print(f"\n### Last {TAIL} lines of the log\n")
    print("```")
    print("\n".join(tail(f"{mode}.log")))
    print("```")
    if mode == "check":
        for extra in ("tests", "mutation", "truth"):
            print(f"\n### `vtf {extra}`: last lines\n")
            print("```")
            print("\n".join(tail(f"{extra}.log", 6)))
            print("```")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "check")
