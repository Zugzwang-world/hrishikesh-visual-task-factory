# ruff: noqa: E501 -- the ffmpeg and JS lines read better unwrapped
"""Record the tour in film mode, chapter by chapter, on the page's own paused clock.

    uv run --with playwright==1.64.0 python scripts/film/record_film.py              # every chapter, 3 at once
    uv run --with playwright==1.64.0 python scripts/film/record_film.py --ch 3        # one slice
    uv run --with playwright==1.64.0 python scripts/film/record_film.py --test / --seconds 10

The method is scripts/record_screens/record.py's: Playwright 1.64.0 drives its own Chromium build 1248,
headless with GPU WebGL (ANGLE on Metal). The page's clock is installed before the page loads and paused;
while the page loads, the clock is stepped in small amounts until window.__vtfFilm.ready, then every
frame advances it by exactly 1/30 s and is captured at 1920 x 1080 with CDP Page.captureScreenshot
(Playwright's own screenshot waits on a requestAnimationFrame that never fires while the clock is paused)
and piped straight into ffmpeg (H.264, CRF 18, yuv420p, BT.709, 30 fps). The page draws its own cursor
in film mode, so none is added here.

Each chapter N is /?film=1&ch=N, recorded for exactly its frames in timeline.json (frames are counted
from the film's start, so the slices join without drift); at most three recorder processes run at once
(trap 7). The slices are joined without re-encoding into out/film/picture.mp4. web/out (the static
production build) is served here on port 3106 unless --url names another origin.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import functools
import http.server
import json
import math
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleven import FILM  # noqa: E402

FPS = 30
W, H = 1920, 1080
PORT = 3106
LAUNCH_ARGS = ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]
SLICES = FILM / "slices"
TIMELINE = ROOT / "web" / "public" / "site" / "film" / "timeline.json"
ENCODE = [
    "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
    "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-movflags", "+faststart",
]  # fmt: skip


# ---------------------------------------------------------------- static server for web/out


class _Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a) -> None:  # quiet
        pass

    def send_head(self):
        # Next's static export writes /explore as explore.html: serve clean URLs like a static host.
        path = self.translate_path(self.path)
        p = Path(path)
        if not p.exists() and Path(path.rstrip("/") + ".html").is_file():
            self.path = self.path.split("?")[0].rstrip("/") + ".html"
        return super().send_head()


def serve(directory: Path, port: int) -> http.server.ThreadingHTTPServer:
    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port), functools.partial(_Handler, directory=str(directory))
    )
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


# ---------------------------------------------------------------- one slice


class Encoder:
    def __init__(self, path: Path, fmt: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        codec = "png" if fmt == "png" else "mjpeg"
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", codec, "-i", "-",
               *ENCODE, "-r", str(FPS), str(path)]  # fmt: skip
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        self.path, self.n = path, 0

    def write(self, img: bytes) -> None:
        self.proc.stdin.write(img)
        self.n += 1

    def close(self) -> None:
        self.proc.stdin.close()
        if self.proc.wait() != 0:
            raise SystemExit(f"ffmpeg failed for {self.path}")


def ease_cos(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


class Scroller:
    """The fallback picture (brief section 10): the story scrolled stop by stop on the stepped clock,
    each stop's block moved to the top third as its line starts. Used only when film mode is missing."""

    def __init__(self, stops: list[dict], t0: float):
        self.stops = [(s["start"] - t0, s["id"], s["chapter"]) for s in stops]
        self.ys: list[float] = []
        self.y = 0.0

    async def setup(self, page) -> None:
        self.ys = []
        for _, sid, ch in self.stops:
            y = await page.evaluate(
                """([sid, ch]) => { const el = document.querySelector(`[data-stop="${sid}"]`) ||
                     document.querySelector(`[data-chapter="${ch}"]`); if (!el) return null;
                     const r = el.getBoundingClientRect(); return Math.max(0, r.top + scrollY - innerHeight * 0.22); }""",
                [sid, ch],
            )
            self.ys.append(self.ys[-1] if y is None and self.ys else (y or 0.0))
        if self.ys:  # start on the chapter's head
            head = await page.evaluate(
                f"(() => {{ const el = document.querySelector('[data-chapter=\"{self.stops[0][2]}\"]'); return el ? el.getBoundingClientRect().top + scrollY - 40 : 0; }})()"
            )
            self.y = max(0.0, head)
            await page.evaluate(f"scrollTo(0, {self.y:.1f})")

    async def at(self, page, t: float) -> None:
        y = self.y
        for (ts, _, _), ty in zip(self.stops, self.ys, strict=False):
            ts = ts if ts > 0 else 1.2  # the chapter head first, then its first stop
            if t >= ts:
                y = y + (ty - y) * ease_cos((t - ts) / 0.9)
        await page.evaluate(f"scrollTo(0, {y:.1f})")


async def advance(page, ms: int, target: float, errors: list[str]) -> None:
    """Run the page clock forward by ms. A page timer that throws makes Playwright's run_for reject part
    way (a browser would only log it): note the error and run on to the same target time."""
    try:
        await page.clock.run_for(ms)
        return
    except Exception as e:  # noqa: BLE001 -- any page error inside a timer
        errors.append(("timer: " + str(e).split("\n")[0])[:300])
    # The clock stopped at the throwing timer; run on to the frame's own time.
    for _ in range(8):
        left = target - await page.evaluate("Date.now()")
        if left <= 0:
            break
        try:
            await page.clock.run_for(int(left))
            break
        except Exception as e:  # noqa: BLE001
            errors.append(("timer: " + str(e).split("\n")[0])[:300])


async def record_slice(url: str, out: Path, frames: int, *, film: bool, fmt: str, ready_timeout: float = 90.0,
                       stills: dict[int, Path] | None = None, scroller: Scroller | None = None) -> dict:  # fmt: skip
    from playwright.async_api import async_playwright

    t_start = time.time()
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=LAUNCH_ARGS)
        ctx = await browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
        page = await ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)[:300]))
        await page.clock.install()
        await page.clock.pause_at(int(time.time() * 1000))
        await page.goto(url, wait_until="domcontentloaded")
        # Load on a stepped clock: timers and frames run only as we step, the network in real time.
        deadline = time.time() + ready_timeout
        ready = False
        while time.time() < deadline:
            await advance(
                page, 10, await page.evaluate("Date.now()") + 10, errors
            )  # the film starts within 10 ms of ready
            if film:
                ready = await page.evaluate("!!(window.__vtfFilm && window.__vtfFilm.ready)")
            else:
                ready = (
                    await page.evaluate("document.readyState === 'complete'")
                    and time.time() - t_start > 6
                )
            if ready:
                break
            await asyncio.sleep(0.02)
        if not ready:
            await browser.close()
            raise SystemExit(
                f"{url}: not ready after {ready_timeout:.0f} s (window.__vtfFilm.ready); page errors: {errors[:3]}"
            )
        t_ready = time.time()
        film_t = "window.__vtfFilm && window.__vtfFilm.time ? window.__vtfFilm.time() : null"
        t_film0 = await page.evaluate(film_t) if film else None
        if scroller:
            await scroller.setup(page)
            await page.clock.run_for(100)
        cdp = await ctx.new_cdp_session(page)
        enc = Encoder(out, fmt)
        shot = {
            "format": fmt,
            "fromSurface": True,
            "clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1},
        }
        if fmt == "jpeg":
            shot["quality"] = 95
        acc, ended_at = 0.0, None
        base, done_ms = await page.evaluate("Date.now()"), 0
        for k in range(frames):
            if k:
                acc += 1000 / FPS
                ms = int(acc)
                acc -= ms
                done_ms += ms
                await advance(page, ms, base + done_ms, errors)
            if scroller:
                await scroller.at(page, k / FPS)
            # The clip is in document coordinates: follow the scroll position (as record.py does).
            sx, sy = await page.evaluate("[scrollX, scrollY]")
            shot["clip"] = dict(shot["clip"], x=sx, y=sy)
            r = await cdp.send("Page.captureScreenshot", shot)
            img = base64.b64decode(r["data"])
            enc.write(img)
            if stills and k in stills:
                stills[k].parent.mkdir(parents=True, exist_ok=True)
                stills[k].write_bytes(img)
            if film and ended_at is None and k % 15 == 0:
                if await page.evaluate("!!(window.__vtfFilm && window.__vtfFilm.ended)"):
                    ended_at = k
        t_film_end = await page.evaluate(film_t) if film else None
        page_err = (
            await page.evaluate("window.__vtfFilm && window.__vtfFilm.error || null")
            if film
            else None
        )
        enc.close()
        t_end = time.time()
        await browser.close()
    per = (t_end - t_ready) / max(frames, 1)
    return {"url": url, "out": str(out), "frames": frames, "seconds": round(frames / FPS, 3), "load_s": round(t_ready - t_start, 2),
            "record_s": round(t_end - t_ready, 2), "per_frame_s": round(per, 4), "ended_frame": ended_at,
            "film_time_first": t_film0, "film_time_last": t_film_end, "film_error": page_err, "page_error_count": len(errors), "page_errors": sorted(set(errors))[:5]}  # fmt: skip


# ---------------------------------------------------------------- chapters


def chapter_frames(tl: dict) -> dict[int, tuple[int, int]]:
    """Chapter n -> (first frame, frame count), counted from the film's start so slices join exactly."""
    out = {}
    for c in tl["chapters"]:
        a = round(c["start"] * FPS)
        b = round((c["start"] + c["dur"]) * FPS)
        out[c["n"]] = (a, b - a)
    return out


def slice_frames(n: int) -> int:
    p = SLICES / f"ch{n}.mp4"
    if not p.is_file():
        return -1
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)  # fmt: skip
    try:
        return int(r.stdout.strip())
    except ValueError:
        return -1


def join(tl: dict) -> Path:
    lst = SLICES / "concat.txt"
    lst.write_text("".join(f"file '{SLICES / f'ch{c["n"]}.mp4'}'\n" for c in tl["chapters"]))
    out = FILM / "picture.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)  # fmt: skip
    return out


def worker(args) -> None:
    """One chapter (or the test), in its own process; prints one JSON line."""
    if args.test is not None:
        out = FILM / "test_record.mp4"
        res = asyncio.run(record_slice(args.origin + args.test, out, int(args.seconds * FPS), film=False, fmt=args.fmt,
                                       stills={0: FILM / "test_first.png", int(args.seconds * FPS) - 1: FILM / "test_last.png"}))  # fmt: skip
    else:
        tl = json.loads(TIMELINE.read_text())
        n = args.ch_one
        _, count = chapter_frames(tl)[n]
        mid = count // 2
        stills = {mid: FILM / "stills" / f"ch{n}.{args.fmt}"}
        if args.mode == "scroll":
            c = next(c for c in tl["chapters"] if c["n"] == n)
            sc = Scroller([s for s in tl["stops"] if s["chapter"] == n], c["start"])
            res = asyncio.run(record_slice(f"{args.origin}/", SLICES / f"ch{n}.mp4", count, film=False, fmt=args.fmt,
                                           stills=stills, scroller=sc))  # fmt: skip
        else:
            res = asyncio.run(record_slice(f"{args.origin}/?film=1&ch={n}", SLICES / f"ch{n}.mp4", count, film=True,
                                           fmt=args.fmt, stills=stills))  # fmt: skip
        res["chapter"] = n
    print("RESULT " + json.dumps(res), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ch", help="chapters, e.g. 3 or 0,1,2 (default: all in timeline.json)")
    ap.add_argument("--ch-one", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--origin", help=argparse.SUPPRESS)
    ap.add_argument("--url", help="record from this origin instead of serving web/out")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--fmt", choices=["png", "jpeg"], default="png")
    ap.add_argument(
        "--test", help="record this path for --seconds without film mode (a timing test)"
    )
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--mode", choices=["film", "scroll"], default="film",
                    help="film: /?film=1&ch=N plays itself; scroll: the fallback, the story scrolled stop by stop")  # fmt: skip
    ap.add_argument("--no-join", action="store_true")
    a = ap.parse_args()
    if a.origin:
        worker(a)
        return
    httpd = None
    origin = (a.url or "").rstrip("/")
    if not origin:
        webout = ROOT / "web" / "out"
        if not (webout / "index.html").is_file():
            raise SystemExit("no web/out/index.html: run `npm run build` in web/ first")
        if (
            TIMELINE.is_file() and a.test is None
        ):  # the build copied public/ when it ran: serve today's timeline
            served = webout / "site" / "film" / "timeline.json"
            served.parent.mkdir(parents=True, exist_ok=True)
            served.write_bytes(TIMELINE.read_bytes())
        httpd = serve(webout, PORT)
        origin = f"http://127.0.0.1:{PORT}"
    me = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--origin",
        origin,
        "--fmt",
        a.fmt,
        "--mode",
        a.mode,
    ]
    results = []
    try:
        if a.test is not None:
            r = subprocess.run(
                [*me, "--test", a.test, "--seconds", str(a.seconds)], capture_output=True, text=True
            )
            sys.stderr.write(r.stderr[-2000:])
            results = [
                json.loads(line[7:]) for line in r.stdout.splitlines() if line.startswith("RESULT ")
            ]
        else:
            tl = json.loads(TIMELINE.read_text())
            chs = [int(x) for x in a.ch.split(",")] if a.ch else [c["n"] for c in tl["chapters"]]
            # Longest chapters first, so three workers finish close together.
            frames = chapter_frames(tl)
            queue = sorted(chs, key=lambda n: -frames[n][1])
            running: list[tuple[int, subprocess.Popen, Path]] = []
            failed: list[int] = []
            t0 = time.time()
            SLICES.mkdir(parents=True, exist_ok=True)
            try:
                while queue or running:
                    while queue and len(running) < max(1, min(3, a.jobs)):
                        n = queue.pop(0)
                        logf = SLICES / f"ch{n}.log"
                        (SLICES / f"ch{n}.mp4").unlink(missing_ok=True)  # never join a stale slice
                        (FILM / "stills" / f"ch{n}.{a.fmt}").unlink(missing_ok=True)
                        with open(logf, "w") as lf:  # the child keeps its own handle
                            proc = subprocess.Popen(
                                [*me, "--ch-one", str(n)],
                                stdout=lf,
                                stderr=subprocess.STDOUT,
                                text=True,
                            )
                        running.append((n, proc, logf))
                        print(f"[record] ch{n}: {frames[n][1]} frames started", flush=True)
                    for n, proc, logf in list(running):
                        if proc.poll() is None:
                            continue
                        running.remove((n, proc, logf))
                        text = logf.read_text()
                        rs = [
                            json.loads(line[7:])
                            for line in text.splitlines()
                            if line.startswith("RESULT ")
                        ]
                        if proc.returncode or not rs:
                            failed.append(n)
                            print(
                                f"[record] ch{n} FAILED (exit {proc.returncode}); see {logf}\n{text[-1500:]}",
                                flush=True,
                            )
                            continue
                        results += rs
                        r0 = rs[0]
                        print(f"[record] ch{n}: done in {r0['record_s']} s ({r0['per_frame_s']} s a frame), film time "
                              f"{r0['film_time_first']} to {r0['film_time_last']}, page errors {r0['page_error_count']}", flush=True)  # fmt: skip
                    time.sleep(0.5)
            finally:
                for _, proc, _ in running:  # never leave a recorder behind
                    proc.kill()
            print(
                f"[record] {len(chs) - len(failed)} of {len(chs)} chapters in {time.time() - t0:.0f} s",
                flush=True,
            )
            if failed:
                raise SystemExit(
                    f"[record] failed: {', '.join(f'ch{n}' for n in failed)} (rerun with --ch)"
                )
            if not a.no_join:
                missing = [
                    c["n"] for c in tl["chapters"] if slice_frames(c["n"]) != frames[c["n"]][1]
                ]
                if missing:
                    print(f"[record] not joined: no slice yet for {missing}", flush=True)
                else:
                    print(f"[record] joined: {join(tl)}", flush=True)
    finally:
        if httpd:
            httpd.shutdown()
    log = FILM / ("test_record.json" if a.test is not None else "record.json")
    prev = json.loads(log.read_text()) if log.is_file() and a.test is None else {}
    for r in results:
        prev[str(r.get("chapter", "test"))] = r
    log.write_text(json.dumps(prev, indent=1))
    for r in results:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
