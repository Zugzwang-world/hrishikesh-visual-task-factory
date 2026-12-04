# ruff: noqa: E501 -- the command lines in the docstring read better unwrapped
"""Make the judges' page reel: a short, silent replay of a real run, from its real GitHub log.

    gh run view RUN_ID --log > out/site/reel/run.log        # the public run's log, with timestamps
    uv run --with playwright==1.64.0 python scripts/site/reel.py out/site/reel/run.log \
        --name rerun --step "Quickstart (CPU, no API key)" --step "Verify (re-sample and re-render 2 scenes on the CPU)" \
        --command "uv run vtf quickstart --device cpu" --run-url https://github.com/<repo>/actions/runs/RUN_ID \
        --what "The quickstart and verify, rerun on GitHub's machine" --machine "GitHub's ubuntu-26.04 runner, 4 CPU cores" \
        --seconds 40 [--show]

How it is made, the way docs/video/segments/seg05_quickstart_terminal.mp4 was:

1. scripts/site/runlog.py reads the log: every output line of the chosen steps with GitHub's own
   timestamp (the steps' command and environment blocks are dropped; colours are kept).
2. The lines become a cast (pty_cast.py's format): each line at its real time since the first
   chosen step started, with each step's name as a dim header, the way GitHub's page shows it.
   The cast is saved in out/site/reel/<name>_cast.json.
3. scripts/record_screens/record.py's terminal() replays the cast in docs/video/pages/terminal.html
   frame by frame (1920 x 1080, 30 fps, H.264, no audio, +faststart), sped up by the smallest whole
   factor that leaves the last line on screen for the final 3 seconds. The badge shows the factor
   and a clock the real elapsed time; the window's title says it is a replay, of what and when.
4. The last frame becomes the poster. The video and the poster go to
   web/public/site/media/reel/<name>.mp4 and .jpg (site media, gitignored); what was made, from
   which log, at what speed, goes to docs/reports/lock/site/reel.json (committed), which
   scripts/site/numbers_judges.py turns into the page's REEL_* tokens. --show makes this reel the
   one the judges' page shows.

Nothing in the output is rewritten: lines are replayed whole, at their own times, only faster.
Needs ffmpeg and the network (terminal.html loads xterm.js from a CDN).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/site"))
sys.path.insert(0, str(ROOT / "scripts/record_screens"))
import runlog  # noqa: E402

MEDIA = ROOT / "web/public/site/media/reel"
CASTS = ROOT / "out/site/reel"
META = ROOT / "docs/reports/lock/site/reel.json"
COLS, ROWS = 118, 30


def cast_from_log(log: Path, steps: list[str], command: str) -> dict:
    lines = runlog.pick(runlog.read(log), steps)
    if not lines:
        raise SystemExit(f"{log}: no output lines in {steps or 'the log'}")
    # the run starts when the first chosen step starts (its command block, which is not replayed)
    every = runlog.pick(runlog.read(log, keep_groups=True), steps)
    t0 = min(ln.t for ln in every)
    events: list[list] = []
    step = None
    for ln in lines:
        at = round((ln.t - t0).total_seconds(), 3)
        if steps and ln.step != step:
            step = ln.step
            events.append([at, f"\x1b[2m── {step} ──\x1b[0m\r\n"])
        events.append([at, ln.text + "\r\n"])
    end = (lines[-1].t - t0).total_seconds()
    return {
        "version": 1,
        "cols": COLS,
        "rows": ROWS,
        "command": command,
        "started": t0.isoformat().replace("+00:00", "Z"),
        "duration": round(end + 0.5, 3),
        "exit_code": 0,
        "events": events,
        "from_log": str(log),
    }


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


async def record(cast_path: Path, out: Path, seconds: float, title: str) -> int:
    import record as rec  # scripts/record_screens/record.py (needs playwright)
    from playwright.async_api import async_playwright

    cast = json.loads(cast_path.read_text())
    last = cast["events"][-1][0] if cast["events"] else cast["duration"]
    end_at = max(last, cast["duration"])
    tail = 3.0
    speed = max(1, math.ceil(end_at / (seconds - tail - rec.TYPE_END)))  # as terminal() picks it
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=rec.LAUNCH_ARGS)
        await rec.terminal(browser, cast_path, out, seconds, title, tail=tail)
        await browser.close()
    return speed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("log", type=Path, help="gh run view RUN --log output (or a raw job log)")
    ap.add_argument("--name", required=True, help="file name: reel/<name>.mp4")
    ap.add_argument("--step", action="append", default=[], help="steps to replay (default: all)")
    ap.add_argument("--command", required=True, help="the command typed at the start")
    ap.add_argument("--run-url", required=True, help="the public run whose log this is")
    ap.add_argument("--what", required=True, help="what ran, in a few plain words")
    ap.add_argument("--machine", default=None, help="the machine, as the page says it")
    ap.add_argument("--seconds", type=float, default=40.0, help="the reel's length")
    ap.add_argument("--show", action="store_true", help="the judges' page shows this reel")
    a = ap.parse_args()

    CASTS.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(parents=True, exist_ok=True)
    cast = cast_from_log(a.log, a.step, a.command)
    cast_path = CASTS / f"{a.name}_cast.json"
    cast_path.write_text(json.dumps(cast) + "\n")
    image = runlog.runner_image(a.log)
    machine = a.machine or (f"GitHub's {image} runner" if image else "GitHub's runner")
    day = datetime.fromisoformat(cast["started"].replace("Z", "+00:00"))
    date = f"{day.day} {day:%b %Y}"
    title = f"Replay of a real run · {machine} · {date}"
    mp4, jpg = MEDIA / f"{a.name}.mp4", MEDIA / f"{a.name}.jpg"
    speed = asyncio.run(record(cast_path, mp4, a.seconds, title))
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-sseof", "-0.2", "-i", str(mp4), "-frames:v", "1",
         "-vf", "scale=1280:-2", "-q:v", "4", str(jpg)],
        check=True,
    )  # fmt: skip
    meta = json.loads(META.read_text()) if META.is_file() else {"reels": {}}
    meta["reels"][a.name] = {
        "what": a.what,
        "run_url": a.run_url,
        "machine": machine,
        "date": date,
        "started": cast["started"],
        "real_seconds": round(cast["duration"]),
        "speed": speed,
        "video_seconds": a.seconds,
        "lines": sum(1 for e in cast["events"] if not e[1].startswith("\x1b[2m── ")),
        "steps": a.step,
        "command": a.command,
        "file": f"/site/media/reel/{a.name}.mp4",
        "poster": f"/site/media/reel/{a.name}.jpg",
        "bytes": mp4.stat().st_size,
        "sha256": sha256(mp4),
        "log_sha256": sha256(a.log),
        "made": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "how": "scripts/site/reel.py: the log's own timestamps, replayed in "
        "docs/video/pages/terminal.html by scripts/record_screens/record.py's terminal(), "
        "sped up by the factor shown; silent",
    }
    if a.show or "show" not in meta:
        meta["show"] = a.name
    META.parent.mkdir(parents=True, exist_ok=True)
    META.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    r = meta["reels"][a.name]
    print(
        f"{mp4.relative_to(ROOT)}: {r['bytes'] / 1e6:.1f} MB, {r['real_seconds']} s of real run "
        f"at x{speed} in {a.seconds:.0f} s; poster {jpg.name}; {META.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
