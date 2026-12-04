# ruff: noqa: E501 -- docstrings and the ffmpeg and request lines read better unwrapped
"""The tour film, remade by one command (brief VTF-12, section 10).

    uv run python scripts/film/make_film.py                      # everything: site data, voice, narration,
                                                                 # timeline, build, record, assemble
    uv run python scripts/film/make_film.py --stage voices       # the three auditions and the choice (cached)
    uv run python scripts/film/make_film.py --stage narrate       # one clip per film line (cached by text)
    uv run python scripts/film/make_film.py --stage timeline      # web/public/site/film/timeline.json
    uv run python scripts/film/make_film.py --stage record [--ch 3] [--url http://localhost:3106]
    uv run python scripts/film/make_film.py --stage assemble

Stages:
  voices    Speak the opening line with George, Brian and Daniel (premade, English, calm and clear) on
            eleven_v4; measure pace (words a minute over the speech span) and peak; choose the voice nearest
            150 to 160 words a minute with no clipping. out/film/auditions/, out/film/voice.json.
  narrate   One clip per `say` line of every film stop, in the chosen voice, cached under out/film/narration/
            by a hash of the spoken text, voice, model and settings. Subtitles keep digits; the voice reads
            the stop's `voice` field when there is one, else the line with %, cm and decimals spelled out.
  timeline  Each stop: lead 0.6 s, its clip, its hold. Length rule 2:30 to 3:00 (never over): over, holds
            shrink and then cut 1, 2, 3 lines drop; under, the six moving-picture stops hold longer.
  build     scripts/site_data.py, then `npm run build` in web/ (static export to web/out).
  record    Serves web/out on port 3106 and records each chapter of /?film=1&ch=N in parallel (three at once)
            with Playwright 1.64.0 on a paused page clock stepped 1/30 s a frame (record.py), then joins them.
  assemble  Narration at each stop's start + lead, a quiet music bed ducked under speech (if the account's
            music works), ochre subtitles burned in, loudness pass; captions.srt; a still per chapter;
            the contact sheet and the checks (out/film/checks.json).

Every ElevenLabs call is in out/film/ledger.jsonl (eleven.py). Paths: out/ is the main checkout's.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import audio  # noqa: E402
import eleven  # noqa: E402
import story  # noqa: E402

FILM = eleven.FILM
AUD = FILM / "auditions"
NAR = FILM / "narration"
VOICE_JSON = FILM / "voice.json"
HERE = story.HERE
MAIN = eleven.main_root()
TIMELINE = HERE / "web" / "public" / "site" / "film" / "timeline.json"
OPENING = "A robot looks at a table through its camera and asks an AI model what it sees. Then it acts on the answer."
CANDIDATES = [
    ("George", "JBFqnCBsd6RMkjVDRZzb"),
    ("Brian", "nPczCjzI2devNBz1zQrb"),
    ("Daniel", "onwK4e9ZLuTAKqWW03F9"),
]
SETTINGS: dict = {}  # the model's defaults; part of every cache key
PACE = (150.0, 160.0)
LEAD = 0.6
MIN_HOLD = 0.4
CLOSE_HOLD = 2.0  # the closing line's hold never goes below this
MARGIN = 3.0  # seconds kept under 3:00 for the join
FPS = 30
LENGTH = (150.0, 180.0)
TARGET_SHORT = 152.0  # aim a little inside 2:30 when lengthening
MOVING = ["ch1.pullback", "ch3.make", "ch4.gates", "ch6.hunt", "ch7.refuse", "ch2.cost"]


def log(msg: str) -> None:
    print(f"[film] {msg}", flush=True)


def ckey(text: str, voice: str, model: str, settings: dict | None = None) -> str:
    blob = json.dumps({"text": text, "voice": voice, "model": model, "settings": settings or SETTINGS,
                       "format": eleven.FORMAT}, sort_keys=True)  # fmt: skip
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def words(text: str) -> int:
    return len([w for w in text.replace("-", " ").split() if any(c.isalnum() for c in w)])


# ---------------------------------------------------------------- voices


def _speak_with_fallback(text: str, out: Path, voice: str, kind: str) -> str:
    """Speak on eleven_v4; if the model itself is refused (not quota), fall back once. Returns the model used."""
    for model in (eleven.MODEL, eleven.FALLBACK_MODEL):
        key = ckey(text, voice, model)
        try:
            eleven.speak(
                text, out, voice, key=key, kind=kind, model=model, settings=SETTINGS or None
            )
            return model
        except eleven.QuotaStop:
            raise
        except RuntimeError as e:
            if model == eleven.MODEL and ("model" in str(e).lower()) and "HTTP 4" in str(e):
                log(
                    f"{eleven.MODEL} refused ({str(e)[:160]}); falling back to {eleven.FALLBACK_MODEL}"
                )
                continue
            raise
    raise RuntimeError("unreachable")


def stage_voices(opening: str) -> dict:
    AUD.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, vid in CANDIDATES:
        out = AUD / f"{name.lower()}.mp3"
        meta = AUD / f"{name.lower()}.json"
        prev = json.loads(meta.read_text()) if meta.is_file() else {}
        if not (out.is_file() and prev.get("text") == opening):
            done, _ = eleven.paid_used("audition")
            if done >= len(CANDIDATES) and out.is_file():
                log(f"{name}: audition cap reached (three calls); measuring the kept sample")
            elif done >= len(CANDIDATES):
                raise SystemExit("audition cap reached (three calls) and a sample is missing")
            else:
                model = _speak_with_fallback(opening, out, vid, "audition")
                prev = {"text": opening, "model": model}
                meta.write_text(json.dumps(prev))
        opening = prev.get("text", opening)
        first, last = audio.speech_span(out)
        span = last - first
        total = audio.duration(out)
        wpm = words(opening) / span * 60 if span > 0 else 0
        peak = audio.peak_db(out)
        clipped = peak >= -0.1
        dist = 0.0 if PACE[0] <= wpm <= PACE[1] else min(abs(wpm - PACE[0]), abs(wpm - PACE[1]))
        rows.append({"name": name, "voice_id": vid, "model": prev.get("model", eleven.MODEL), "file": str(out),
                     "duration_s": round(total, 3), "speech_s": round(span, 3), "words": words(opening),
                     "wpm": round(wpm, 1), "peak_dbfs": peak, "clipped": clipped, "distance_wpm": round(dist, 1)})  # fmt: skip
        log(f"{name}: {span:.2f} s of speech, {wpm:.0f} wpm, peak {peak} dBFS")
    ok = [r for r in rows if not r["clipped"]] or rows
    best = min(ok, key=lambda r: (r["distance_wpm"], r["peak_dbfs"]))
    # Tried once on this line: voice_settings.speed 0.87 on eleven_v4 gave 179.7 wpm against 177.7 at the
    # default, so v4 ignores it; the voice ships at its own pace with the model's default settings.
    choice = {"chosen": best["name"], "voice_id": best["voice_id"], "model": best["model"], "settings": SETTINGS,
              "rule": "nearest 150 to 160 words a minute over the speech span (silence trimmed at -45 dB), "
                      "no clipping (peak below -0.1 dBFS); nobody has listened",
              "speed_test": {"setting": {"speed": 0.87}, "wpm": 179.7, "result": "ignored by eleven_v4; not used"},
              "line": opening, "auditions": rows}  # fmt: skip
    VOICE_JSON.write_text(json.dumps(choice, indent=1))
    log(f"voice: {best['name']} ({best['wpm']} wpm, peak {best['peak_dbfs']} dBFS) -> {VOICE_JSON}")
    return choice


def voice_choice() -> dict:
    if not VOICE_JSON.is_file():
        raise SystemExit("no out/film/voice.json: run --stage voices first")
    return json.loads(VOICE_JSON.read_text())


# ---------------------------------------------------------------- narration


def clip_path(stop: story.Stop, choice: dict) -> Path:
    return (
        NAR
        / f"{stop.id}.{ckey(stop.voice, choice['voice_id'], choice['model'], choice.get('settings'))}.mp3"
    )


def stage_narrate(stops: list[story.Stop]) -> list[dict]:
    choice = voice_choice()
    NAR.mkdir(parents=True, exist_ok=True)
    script_chars = sum(len(s.voice) for s in stops)
    cap = 2 * script_chars
    made = []
    for s in stops:
        p = clip_path(s, choice)
        if p.is_file() and p.stat().st_size > 0:
            continue
        aud = AUD / f"{choice['chosen'].lower()}.mp3"
        if not choice.get("settings") and s.voice == choice.get("line") and aud.is_file():
            shutil.copyfile(
                aud, p
            )  # the audition is this very clip: same text, voice, model, settings
            log(f"{s.id}: reused the audition")
            continue
        _, used = eleven.paid_used("narration")
        if used + len(s.voice) > cap:
            log(
                f"narration cap reached ({used} of {cap} characters, two passes): {s.id} not spoken"
            )
            continue
        key = ckey(s.voice, choice["voice_id"], choice["model"], choice.get("settings"))
        try:
            eleven.speak(s.voice, p, choice["voice_id"], key=key, kind="narration", model=choice["model"],
                         settings=choice.get("settings") or None)  # fmt: skip
        except eleven.QuotaStop as e:
            log(f"quota refused ({str(e)[:120]}): no more calls; shipping what exists")
            break
        made.append(s.id)
        log(f"spoke {s.id}: {audio.duration(p):.2f} s")
    _, used = eleven.paid_used("narration")
    log(
        f"narration: {len(made)} new clips; {used} of {cap} characters used (two passes of {script_chars})"
    )
    return [
        {"id": s.id, "clip": str(clip_path(s, choice)), "exists": clip_path(s, choice).is_file()}
        for s in stops
    ]


# ---------------------------------------------------------------- timeline


def _layout(stops: list[story.Stop], holds: dict[str, float], speak: dict[str, float]) -> float:
    return sum(LEAD + speak[s.id] + holds[s.id] for s in stops)


def stage_timeline(stops: list[story.Stop]) -> dict:
    choice = voice_choice()
    speak, files = {}, {}
    for s in stops:
        p = clip_path(s, choice)
        if p.is_file():
            speak[s.id] = round(audio.duration(p), 3)
            files[s.id] = p.name
        else:  # not spoken (cap or quota): time it at the chosen pace so the picture still plays
            wpm = (
                next((a["wpm"] for a in choice["auditions"] if a["name"] == choice["chosen"]), 155)
                or 155
            )
            speak[s.id] = round(words(s.voice) / wpm * 60 + 0.3, 3)
            files[s.id] = ""
    orig = {s.id: s.hold for s in stops}
    holds = dict(orig)
    kept = list(stops)
    notes = []
    total = _layout(kept, holds, speak)
    if total > LENGTH[1]:
        # The last line keeps a closing hold; every other hold may go down to MIN_HOLD.
        last = stops[-1].id
        low = {k: min(v, CLOSE_HOLD if k == last else MIN_HOLD) for k, v in orig.items()}
        aim = LENGTH[1] - MARGIN
        # 1. shorten holds first; 2. only if the shortest holds still run over, drop cut 1, 2, 3 in turn.
        for c in (1, 2, 3):
            if _layout(kept, low, speak) <= aim:
                break
            drop = [s for s in kept if s.cut == c]
            kept = [s for s in kept if s.cut != c]
            notes += [f"dropped {s.id} (cut {c})" for s in drop]
        # Then give the holds back, in proportion, up to the length (never past their words-file value).
        tmin, tmax = _layout(kept, low, speak), _layout(kept, orig, speak)
        f = 1.0 if tmax <= aim else max(0.0, (aim - tmin) / (tmax - tmin)) if tmax > tmin else 0.0
        holds = {k: round(low[k] + (orig[k] - low[k]) * f, 3) for k in orig}
        if f < 1.0:
            notes.append(
                f"holds shortened to {f:.0%} of their words-file length above {MIN_HOLD} s"
            )
    total = _layout(kept, holds, speak)
    if total < LENGTH[0]:
        movers = [s for s in kept if s.id in MOVING] or kept
        add = (TARGET_SHORT - total) / len(movers)
        for s in movers:
            holds[s.id] = round(holds[s.id] + add, 3)
        notes.append(f"holds on {', '.join(s.id for s in movers)} lengthened by {add:.2f} s each")
    t = 0.0
    out_stops, chapters = [], []
    for s in kept:
        # Every stop lasts a whole number of frames, so slices, audio and the page clock meet on frames.
        frames = round((LEAD + speak[s.id] + holds[s.id]) * FPS)
        dur = round(frames / FPS, 4)
        holds[s.id] = round(dur - LEAD - speak[s.id], 4)
        out_stops.append({"id": s.id, "chapter": s.chapter, "start": round(t, 3), "lead": LEAD, "speak": speak[s.id],
                          "hold": holds[s.id], "dur": dur, "say": s.say, "audio": files[s.id]})  # fmt: skip
        t = round(t + dur, 4)
    for n in sorted({s["chapter"] for s in out_stops}):
        mine = [s for s in out_stops if s["chapter"] == n]
        chapters.append(
            {"n": n, "start": mine[0]["start"], "dur": round(sum(s["dur"] for s in mine), 3)}
        )
    tl = {"fps": 30, "width": 1920, "height": 1080, "total": round(t, 3), "chapters": chapters, "stops": out_stops,
          "voice": choice["chosen"], "notes": notes}  # fmt: skip
    TIMELINE.parent.mkdir(parents=True, exist_ok=True)
    TIMELINE.write_text(json.dumps(tl, indent=1))
    (FILM / "timeline.json").write_text(json.dumps(tl, indent=1))
    log(f"timeline: {t:.1f} s, {len(out_stops)} stops, {len(chapters)} chapters -> {TIMELINE}")
    for n in notes:
        log("  " + n)
    return tl


# ---------------------------------------------------------------- build, record, assemble


def stage_site_data() -> None:
    """The numbers the words carry (and the site's media), before anything is spoken."""
    if (HERE / "scripts" / "site_data.py").is_file():
        subprocess.run(["uv", "run", "python", "scripts/site_data.py"], cwd=HERE, check=True)
    else:
        log("scripts/site_data.py not here: numbers.json as it is")


def stage_build() -> None:
    """The static production build; it copies public/site/film/timeline.json, so it runs after the timeline."""
    env = dict(os.environ)
    npm = (
        ["fnm", "exec", "--using=26", "npm", "run", "build"]
        if shutil.which("fnm")
        else ["npm", "run", "build"]
    )
    subprocess.run(npm, cwd=HERE / "web", check=True, env=env)


def stage_record(ch: list[int] | None, url: str | None, jobs: int, mode: str = "film") -> None:
    cmd = ["uv", "run", "--with", "playwright==1.64.0", "python", str(Path(__file__).parent / "record_film.py"),
           "--jobs", str(jobs), "--mode", mode]  # fmt: skip
    if ch is not None:
        cmd += ["--ch", ",".join(map(str, ch))]
    if url:
        cmd += ["--url", url]
    (FILM / "fallback.json").unlink(missing_ok=True)
    r = subprocess.run(cmd, cwd=HERE)
    if r.returncode == 0 or mode != "film":
        if r.returncode:
            raise SystemExit("recording failed")
        return
    # A chapter whose film mode broke is recorded with the scroll fallback, that chapter only.
    rec = json.loads((FILM / "record.json").read_text()) if (FILM / "record.json").is_file() else {}
    tl = json.loads(TIMELINE.read_text())
    import record_film

    want = ch if ch is not None else [c["n"] for c in tl["chapters"]]
    frames = record_film.chapter_frames(tl)
    bad = [n for n in want if record_film.slice_frames(n) != frames[n][1]]
    if not bad:
        raise SystemExit("recording failed")
    log(f"film mode failed on {bad}: those chapters only, with the scroll fallback")
    fb = [*cmd[: cmd.index("--mode")], "--mode", "scroll", "--ch", ",".join(map(str, bad))]
    fb += ["--url", url] if url else []
    subprocess.run(fb, cwd=HERE, check=True)
    (FILM / "fallback.json").write_text(
        json.dumps({"scroll_fallback_chapters": bad, "film_mode": rec}, indent=1)
    )
    still_bad = [
        n for n in [c["n"] for c in tl["chapters"]] if record_film.slice_frames(n) != frames[n][1]
    ]
    if still_bad:
        raise SystemExit(f"no slice for {still_bad}")
    log(f"joined: {record_film.join(tl)}")


def stage_assemble(music: bool) -> None:
    import assemble

    assemble.run(music=music)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stage", default="all",
                    choices=["voices", "narrate", "timeline", "build", "record", "assemble", "all"])  # fmt: skip
    ap.add_argument(
        "--story", type=Path, help="a words folder with ch0..ch9.json (default web/content/story)"
    )
    ap.add_argument(
        "--numbers", type=Path, help="numbers.json (default web/public/site/numbers.json)"
    )
    ap.add_argument("--ch", help="chapters to record, e.g. 3 or 0,1,2 (default all)")
    ap.add_argument("--url", help="record from this origin instead of serving web/out")
    ap.add_argument("--jobs", type=int, default=3, help="recorder processes at once (at most 3)")
    ap.add_argument(
        "--mode",
        choices=["film", "scroll"],
        default="film",
        help="scroll: the fallback picture, the story scrolled",
    )
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    a = ap.parse_args()
    chs = [int(x) for x in a.ch.split(",")] if a.ch else None
    if a.stage == "build" or (a.stage == "all" and not a.skip_build):
        stage_site_data()
    # The voice is chosen once; `--stage voices` re-measures the kept auditions (no new calls).
    if a.stage == "voices" or (a.stage == "all" and not VOICE_JSON.is_file()):
        try:
            _, stops = story.load(a.story, a.numbers)
            opening = next((s.voice for s in stops if s.id == "ch0.arrive"), OPENING)
        except SystemExit:
            opening = OPENING
        stage_voices(opening)
    if a.stage in ("narrate", "timeline", "all"):
        _, stops = story.load(a.story, a.numbers)
        if a.stage in ("narrate", "all"):
            stage_narrate(stops)
        stage_timeline(stops)
    if a.stage == "build" or (a.stage == "all" and not a.skip_build):
        stage_build()
    if a.stage in ("record", "all"):
        stage_record(chs, a.url, min(3, a.jobs), a.mode)
    if a.stage in ("assemble", "all"):
        stage_assemble(music=not a.no_music)


if __name__ == "__main__":
    main()
