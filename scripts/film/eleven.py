# ruff: noqa: E501 -- docstrings and the ffmpeg and request lines read better unwrapped
"""ElevenLabs caller for the film: text to speech, the voice list and music, with a ledger and a cap.

Adapted from the kit's caller (hrishikesh-kit modules/elevenlabs/files/scripts/tts.py, verified there
on 26 Nov 2026): POST /v1/text-to-speech/{voice_id} with header xi-api-key, JSON body text and
model_id, query output_format; GET /v1/models; GET /v2/voices; GET /v1/user/subscription.
Music: POST /v1/music (prompt, music_length_ms 3000..600000, force_instrumental, model_id music_v2_5;
paid plans only), from the API reference read 4 Dec 2026. GET /v1/models needs the models_read
permission, which this key lacks, so eleven_v4 is proven by the first audition call itself
(a rejected request is not billed); FALLBACK_MODEL is used, and logged, only if v4 is refused.

Every call, free or paid, is one JSON line in out/film/ledger.jsonl: time, endpoint, voice, chars,
cache key, status. Paid calls are capped by kind: three auditions, two full passes of the script
(counted in characters against the script's own length) and one music track. A refusal for quota
stops every further paid call (out/film/QUOTA_STOP is written). The key is never printed.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

API = "https://api.elevenlabs.io"
UA = "vtf-film/1"
MODEL = "eleven_v4"
FALLBACK_MODEL = "eleven_multilingual_v2"
FORMAT = "mp3_44100_128"


def main_root() -> Path:
    """The main checkout (worktrees share its out/)."""
    try:
        common = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, check=True, cwd=Path(__file__).parent,
        ).stdout.strip()  # fmt: skip
        return Path(common).parent
    except Exception:
        return Path(__file__).resolve().parents[2]


FILM = main_root() / "out" / "film"
LEDGER = FILM / "ledger.jsonl"
QUOTA_STOP = FILM / "QUOTA_STOP"


class QuotaStop(RuntimeError):
    pass


def _env_file(path: Path, name: str) -> str | None:
    if not path.is_file():
        return None
    for line in path.read_text().splitlines():
        m = re.match(rf"^(?:export\s+)?{re.escape(name)}=(.*)$", line.strip())
        if m:
            return m.group(1).strip().strip("'\"") or None
    return None


def api_key() -> str:
    name = "ELEVENLABS_API_KEY"
    here = Path(__file__).resolve().parents[2]
    for src in (os.environ.get(name), _env_file(here / ".env", name), _env_file(main_root() / ".env", name),
                _env_file(Path.home() / ".config/kit/keys.env", name)):  # fmt: skip
        if src:
            return src
    raise SystemExit(
        "ELEVENLABS_API_KEY missing: run ~/code/hrishikesh-kit/machine/key-pull ELEVENLABS_API_KEY"
    )


def record(
    endpoint: str,
    status: str,
    voice: str = "",
    chars: int = 0,
    key: str = "",
    kind: str = "",
    **extra,
) -> None:
    row = {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "endpoint": endpoint,
           "voice": voice, "chars": chars, "cache_key": key, "status": status, "kind": kind, **extra}  # fmt: skip
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(row) + "\n")


def ledger_rows() -> list[dict]:
    if not LEDGER.is_file():
        return []
    rows = []
    for line in LEDGER.read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def paid_used(kind: str) -> tuple[int, int]:
    """(successful calls, characters) of one paid kind."""
    rows = [r for r in ledger_rows() if r.get("kind") == kind and r.get("status") == "ok"]
    return len(rows), sum(int(r.get("chars") or 0) for r in rows)


def _req(method: str, path: str, body: dict | None = None, timeout: int = 180):
    req = urllib.request.Request(API + path, method=method, headers={
        "xi-api-key": api_key(), "User-Agent": UA, "Accept": "application/json, audio/mpeg",
        **({"Content-Type": "application/json"} if body is not None else {})})  # fmt: skip
    return urllib.request.urlopen(
        req, data=json.dumps(body).encode() if body is not None else None, timeout=timeout
    )


def get_json(path: str) -> dict | list:
    try:
        with _req("GET", path) as r:
            out = json.loads(r.read())
        record("GET " + path.split("?")[0], "ok")
        return out
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300]
        record("GET " + path.split("?")[0], f"HTTP {e.code}", error=msg)
        raise RuntimeError(f"elevenlabs GET {path} HTTP {e.code}: {msg}") from None


def _quota(msg: str, code: int) -> bool:
    m = msg.lower()
    return code in (401, 402, 429) and any(
        w in m for w in ("quota", "credit", "limit", "payment", "subscription")
    )


def _post_audio(endpoint: str, path: str, body: dict, *, voice: str, chars: int, key: str, kind: str,
                out: Path, timeout: int = 300) -> Path:  # fmt: skip
    if QUOTA_STOP.exists():
        raise QuotaStop(QUOTA_STOP.read_text().strip())
    try:
        with _req("POST", path, body, timeout=timeout) as r:
            audio = r.read()
            cost = r.headers.get("character-cost") or r.headers.get("x-character-count")
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:400]
        record(endpoint, f"HTTP {e.code}", voice, chars, key, kind, error=msg)
        if _quota(msg, e.code) and kind == "music":
            # Music has its own price: a refusal there means voice only, not the end of narration.
            raise QuotaStop(msg) from None
        if _quota(msg, e.code):
            QUOTA_STOP.write_text(
                f"{datetime.now().isoformat(timespec='seconds')} HTTP {e.code}: {msg}\n"
            )
            raise QuotaStop(msg) from None
        raise RuntimeError(f"elevenlabs {endpoint} HTTP {e.code}: {msg}") from None
    except Exception as e:
        record(endpoint, f"ERR {type(e).__name__}", voice, chars, key, kind)
        raise RuntimeError(f"elevenlabs {endpoint} {type(e).__name__}: {e}") from None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(audio)
    record(
        endpoint,
        "ok",
        voice,
        chars,
        key,
        kind,
        bytes=len(audio),
        **({"credits": cost} if cost else {}),
    )
    return out


def speak(text: str, out: Path, voice: str, *, key: str, kind: str, model: str = MODEL,
          settings: dict | None = None) -> Path:  # fmt: skip
    body: dict = {"text": text, "model_id": model}
    if settings:
        body["voice_settings"] = settings
    path = f"/v1/text-to-speech/{urllib.parse.quote(voice)}?output_format={FORMAT}"
    return _post_audio(
        "POST /v1/text-to-speech",
        path,
        body,
        voice=voice,
        chars=len(text),
        key=key,
        kind=kind,
        out=out,
    )


def music(prompt: str, seconds: float, out: Path, *, key: str) -> Path:
    ms = max(3000, min(600000, int(seconds * 1000)))
    body = {
        "prompt": prompt,
        "music_length_ms": ms,
        "force_instrumental": True,
        "model_id": "music_v2_5",
    }
    path = f"/v1/music?output_format={FORMAT}"
    return _post_audio("POST /v1/music", path, body, voice="", chars=len(prompt), key=key, kind="music", out=out,
                       timeout=600)  # fmt: skip
