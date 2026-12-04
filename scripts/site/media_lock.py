# ruff: noqa: E501  (ffmpeg arguments and paths read better unwrapped)
"""The judges' page media (VTF-13): the film's web copy, its poster, and the deck at /deck.pdf.

    uv run python scripts/site/media_lock.py        # or through scripts/site_data.py

film/vtf_tour_web.mp4  out/film/vtf_tour.mp4 re-encoded for size only: the same frames, the same
                       length, the same narration and burned-in subtitles; H.264 (CRF below,
                       1920 x 1080 kept, so the site's small text stays sharp), AAC mono for the
                       voice-only track, +faststart so it plays while it loads. Never written
                       over the source: the source's SHA-256 is checked against the one VTF-13
                       recorded, before and after, and any difference stops the build.
film/vtf_tour_web.jpg  the poster: one frame of the film (the arrival title).
/deck.pdf              docs/slides/vtf_deck.pdf, copied to web/public/deck.pdf, so the deck has a
                       fixed address on the site (https://vtf-task-explorer.vercel.app/deck.pdf).

What was made is recorded in docs/reports/lock/site/film_web.json (committed): the source's hash
and size, the web copy's size, length and settings. scripts/site/numbers_judges.py reads it. The
encode is skipped when the copy already exists for the same source and settings. Needs ffmpeg.
Never runs scripts/film/make_film.py (it would call ElevenLabs and rebuild the film).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILM = ROOT / "out/film/vtf_tour.mp4"
FILM_SHA256 = "b5964de7643401a9906fc7cf15443f10a61febf84ef1cfad9a1a911d0066b958"  # RUN.md, preflight
DECK = ROOT / "docs/slides/vtf_deck.pdf"
DECK_OUT = ROOT / "web/public/deck.pdf"
RECORD = ROOT / "docs/reports/lock/site/film_web.json"
CRF = 29
POSTER_AT = 4.0
ENCODE = [
    "-map", "0:v:0", "-map", "0:a:0",
    "-c:v", "libx264", "-preset", "slow", "-crf", str(CRF), "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:a", "aac", "-b:a", "64k", "-ac", "1",
    "-movflags", "+faststart", "-map_metadata", "-1",
]  # fmt: skip


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe(p: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", str(p)],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return {"seconds": round(float(d["format"]["duration"]), 3), "width": v["width"], "height": v["height"]}


def film(media: Path) -> None:
    if not FILM.is_file():
        print(f"media_lock: {FILM.relative_to(ROOT)} not here (it lives in the main checkout); film skipped")
        return
    before = sha256(FILM)
    if before != FILM_SHA256:
        raise SystemExit(f"media_lock: {FILM} is not the recorded film ({before}); stopping")
    out = media / "film"
    out.mkdir(parents=True, exist_ok=True)
    mp4, jpg = out / "vtf_tour_web.mp4", out / "vtf_tour_web.jpg"
    settings = " ".join(ENCODE)
    rec = json.loads(RECORD.read_text()) if RECORD.is_file() else {}
    fresh = (
        mp4.is_file()
        and jpg.is_file()
        and rec.get("source", {}).get("sha256") == before
        and rec.get("web", {}).get("settings") == settings
        and rec.get("web", {}).get("sha256") == sha256(mp4)
    )
    if not fresh:
        tmp = out / "vtf_tour_web.part.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(FILM), *ENCODE, str(tmp)], check=True)
        tmp.replace(mp4)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", str(POSTER_AT), "-i", str(FILM), "-frames:v", "1",
             "-vf", "scale=1280:-2", "-q:v", "3", str(jpg)],
            check=True,
        )  # fmt: skip
    after = sha256(FILM)
    if after != FILM_SHA256:
        raise SystemExit(f"media_lock: the source film changed during the encode ({after})")
    src, web = probe(FILM), probe(mp4)
    record = {
        "what": "the film's web copy for /film/: re-encoded for size only (scripts/site/media_lock.py)",
        "source": {
            "path": str(FILM.relative_to(ROOT)),
            "sha256": before,
            "bytes": FILM.stat().st_size,
            **src,
        },
        "web": {
            "path": "web/public/site/media/film/vtf_tour_web.mp4",
            "url": "/site/media/film/vtf_tour_web.mp4",
            "poster": "/site/media/film/vtf_tour_web.jpg",
            "poster_at_s": POSTER_AT,
            "sha256": sha256(mp4),
            "bytes": mp4.stat().st_size,
            "mb": round(mp4.stat().st_size / 1e6, 1),
            **web,
            "settings": settings,
        },
        "source_unchanged": after == before == FILM_SHA256,
    }
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(json.dumps(record, indent=1) + "\n")
    print(
        f"media_lock: film web copy {record['web']['mb']} MB ({web['width']}x{web['height']}, "
        f"{web['seconds']} s) from {record['source']['bytes'] / 1e6:.1f} MB; source unchanged"
    )


def deck() -> None:
    if not DECK.is_file():
        print(f"media_lock: {DECK.relative_to(ROOT)} missing; /deck.pdf skipped")
        return
    shutil.copyfile(DECK, DECK_OUT)
    print(f"media_lock: /deck.pdf <- {DECK.relative_to(ROOT)} ({DECK.stat().st_size / 1e6:.1f} MB)")


def build(media: Path) -> None:
    film(media)
    deck()


if __name__ == "__main__":
    build(ROOT / "web/public/site/media")
