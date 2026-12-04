# ruff: noqa: E501  (source keys read better unwrapped)
"""VTF-13 lane D (the judges' page, the film page): the numbers and quoted lines they show.

Every entry is {"value", "text", "source", "key"}, read from a committed file. A file that does not
exist yet adds no entry, so whatever needs it stays hidden (or its token stays visible):

  web/public/site/film/timeline.json   FILM_LENGTH            the film's length
  docs/reports/lock/site/film_web.json FILM_WEB_*             the film's web copy (media_lock.py)
  docs/submission_inputs.json          FILM_YOUTUBE_URL       only once the founder adds one
  docs/slides/vtf_deck.pdf             SITE_DECK_MB           the deck at /deck.pdf
  docs/reports/lock/site/tails.json    TAIL_*                 last lines of a real run (runlog.py)
  docs/reports/lock/site/reel.json     REEL_*                 the replay reel shown (reel.py)
  docs/reports/docker.json             SITE_DOCKER_*          only for a green run, as numbers_lock.py
  docs/reports/mutation.md             SITE_MUT_FAULTS        real faults found in shipped code

The DOCKER_* tokens themselves are numbers_lock.py's (the Coordinator's); these add only what the
site shows beside them: the build time, the machine, the date and the comparison rows.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
TIMELINE = "web/public/site/film/timeline.json"
FILM_WEB = "docs/reports/lock/site/film_web.json"
INPUTS = "docs/submission_inputs.json"
DECK = "docs/slides/vtf_deck.pdf"
TAILS = "docs/reports/lock/site/tails.json"
REEL = "docs/reports/lock/site/reel.json"
DOCKER = "docs/reports/docker.json"
REFERENCE = "docs/reports/improvements/rerun_reference.json"
MUTATION_MD = "docs/reports/mutation.md"
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
ROWS = [  # docker.json comparison keys, in the rerun table's order and words
    ("scene_files", "Scene files"),
    ("settled_scenes", "Settled scenes"),
    ("masks_depth", "Masks and depth (decoded pixels)"),
    ("task_ids", "Task IDs"),
    ("answers", "Answers"),
]


def load(rel: str) -> Any:
    p = ROOT / rel
    return json.loads(p.read_text()) if p.is_file() else None


def e(value: Any, text: str | None, source: str, key: str) -> dict[str, Any]:
    return {"value": value, "text": text if text is not None else str(value), "source": source, "key": key}


def dig(d: Any, path: str) -> Any:
    for part in path.split("."):
        if not isinstance(d, dict) or part not in d:
            return None
        d = d[part]
    return d


def mins_secs(s: float) -> str:
    m, sec = divmod(round(s), 60)
    return f"{m} min {sec} s" if m else f"{sec} s"


def day(iso: str) -> str:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} {d:%b %Y}"


def film() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    tl = load(TIMELINE)
    if tl and tl.get("total"):
        n["FILM_LENGTH"] = e(round(tl["total"]), mins_secs(tl["total"]), TIMELINE, "total (seconds)")
    fw = load(FILM_WEB)
    if fw and dig(fw, "web.url"):
        n["FILM_WEB_SRC"] = e(fw["web"]["url"], fw["web"]["url"], FILM_WEB, "web.url")
        n["FILM_WEB_POSTER"] = e(fw["web"]["poster"], fw["web"]["poster"], FILM_WEB, "web.poster")
        n["FILM_WEB_MB"] = e(fw["web"]["mb"], f"{fw['web']['mb']} MB", FILM_WEB, "web.mb")
        n["FILM_SOURCE_MB"] = e(round(fw["source"]["bytes"] / 1e6, 1), f"{fw['source']['bytes'] / 1e6:.1f} MB", FILM_WEB, "source.bytes")
    si = load(INPUTS) or {}
    # film_youtube_url first; else the form's video link, when it is a YouTube one (the same film)
    for k in ("film_youtube_url", "video_url"):
        yt = si.get(k)
        if isinstance(yt, str) and yt.startswith("http") and (k == "film_youtube_url" or "youtu" in yt):
            n["FILM_YOUTUBE_URL"] = e(yt, yt, INPUTS, k)
            break
    p = ROOT / DECK
    if p.is_file():
        mb = p.stat().st_size / 1e6
        n["SITE_DECK_MB"] = e(round(mb, 1), f"{mb:.1f} MB", DECK, "file size")
    return n


def tails() -> dict[str, dict[str, Any]]:
    n: dict[str, dict[str, Any]] = {}
    t = load(TAILS) or {}
    for k, v in t.items():
        lines = v.get("lines") or []
        if lines:
            n[f"TAIL_{k.upper()}"] = e(lines, "\n".join(lines), TAILS, f"{k}.lines")
    q = t.get("quickstart")
    if q:
        n["TAIL_RUN_URL"] = e(q["run_url"], q["run_url"], TAILS, "quickstart.run_url")
        n["TAIL_RUN_DATE"] = e(q["last_line_at"][:10], day(q["last_line_at"]), TAILS, "quickstart.last_line_at")
        if q.get("machine"):
            n["TAIL_RUN_MACHINE"] = e(q["machine"], q["machine"], TAILS, "quickstart.machine")
    return n


def reel() -> dict[str, dict[str, Any]]:
    m = load(REEL) or {}
    name = m.get("show")
    r = (m.get("reels") or {}).get(name)
    if not r:
        return {}
    k = f"reels.{name}"
    return {
        "REEL_SRC": e(r["file"], r["file"], REEL, f"{k}.file"),
        "REEL_POSTER": e(r["poster"], r["poster"], REEL, f"{k}.poster"),
        "REEL_WHAT": e(r["what"], r["what"], REEL, f"{k}.what"),
        "REEL_URL": e(r["run_url"], r["run_url"], REEL, f"{k}.run_url"),
        "REEL_MACHINE": e(r["machine"], r["machine"], REEL, f"{k}.machine"),
        "REEL_DATE": e(r["started"][:10], r["date"], REEL, f"{k}.date"),
        "REEL_SPEED": e(r["speed"], f"{r['speed']}", REEL, f"{k}.speed"),
        "REEL_REAL": e(r["real_seconds"], f"{round(r['real_seconds'] / 60)} min", REEL, f"{k}.real_seconds (minutes)"),
        "REEL_SECONDS": e(r["video_seconds"], f"{round(r['video_seconds'])} s", REEL, f"{k}.video_seconds"),
    }


def docker() -> dict[str, dict[str, Any]]:
    d = load(DOCKER)
    n: dict[str, dict[str, Any]] = {}
    if not d or not dig(d, "check.green"):
        return n  # a claim never runs ahead of its proof
    if d.get("build_minutes") is not None:
        n["SITE_DOCKER_BUILD_MIN"] = e(d["build_minutes"], f"{round(d['build_minutes'])}", DOCKER, "build_minutes")
    if d.get("machine"):
        n["SITE_DOCKER_MACHINE"] = e(d["machine"], d["machine"], DOCKER, "machine")
    if dig(d, "runs.check_date"):
        n["SITE_DOCKER_DATE"] = e(d["runs"]["check_date"], day(d["runs"]["check_date"]), DOCKER, "runs.check_date")
    mode = "full" if dig(d, "full.green") else "check"
    cmp = dig(d, f"{mode}.comparison") or {}
    five = cmp.get("five_hashes") or {}
    ref = (load(REFERENCE) or {}).get("counts") or {}
    rows = []
    if five and ref:
        # the full run's five hashes against the same Mac reference the GitHub rerun was compared
        # with (scripts/rerun_compare.py), so its counts are the reference's, as in the rerun table
        for key, truth in ROWS:
            if key in five and key in ref:
                rows.append({"truth": truth, "status": five[key], "n": ref[key], "of": ref[key]})
        key_path = f"{mode}.comparison.five_hashes (counts: {REFERENCE} counts)"
    else:
        for key, truth in ROWS:
            if f"{key}_of" in cmp:
                n_ok, of = cmp[f"{key}_match"], cmp[f"{key}_of"]
                rows.append({"truth": truth, "status": "match" if n_ok == of else "differ", "n": n_ok if n_ok == of else of - n_ok, "of": of})
        key_path = f"{mode}.comparison.<row>_match, <row>_of"
    if rows:
        n["SITE_DOCKER_ROWS"] = e(rows, "", DOCKER, key_path)
        n["SITE_DOCKER_MODE"] = e(mode, mode, DOCKER, f"{mode}.green")
    return n


def mutation() -> dict[str, dict[str, Any]]:
    """How many real faults in shipped code the mutation report states, in its own words."""
    p = ROOT / MUTATION_MD
    if not p.is_file():
        return {}
    m = re.search(r"Mutation testing found (\w+) faults? in shipped code", p.read_text())
    if not m:
        return {}
    word = m.group(1)
    value = WORDS.get(word.lower(), int(word) if word.isdigit() else None)
    return {"SITE_MUT_FAULTS": e(value, word, MUTATION_MD, "'Mutation testing found … faults in shipped code'")}


def entries() -> dict[str, dict[str, Any]]:
    return {**film(), **tails(), **reel(), **docker(), **mutation()}
