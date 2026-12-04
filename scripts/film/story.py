# ruff: noqa: E501 -- docstrings and the ffmpeg and request lines read better unwrapped
"""The film's script: the chapter words files, their tokens resolved, film stops only."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from eleven import main_root

HERE = Path(__file__).resolve().parents[2]  # this checkout (a worktree or the main one)
TOKEN = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")


@dataclass
class Stop:
    id: str
    chapter: int
    say: str  # the subtitle: digits, tokens resolved
    voice: str  # what the voice reads
    hold: float
    cut: int | None
    raw: dict = field(default_factory=dict)


def story_dir() -> Path:
    for d in (HERE / "web" / "content" / "story", main_root() / "web" / "content" / "story"):
        if (d / "ch0.json").is_file():
            return d
    raise SystemExit(
        "no web/content/story/ch0.json yet: pass --story DIR (a fixture with the same shape)"
    )


def numbers_file() -> Path | None:
    for p in (
        HERE / "web" / "public" / "site" / "numbers.json",
        main_root() / "web" / "public" / "site" / "numbers.json",
    ):
        if p.is_file():
            return p
    return None


def load_numbers(path: Path | None) -> dict[str, str]:
    if path is None or not path.is_file():
        return {}
    raw = json.loads(path.read_text())
    out = {}
    for k, v in raw.items():
        if isinstance(v, dict):
            out[k] = str(v.get("text", v.get("value", "")))
        elif v is not None:
            out[k] = str(v)
    return out


def resolve(text: str, nums: dict[str, str]) -> str:
    missing = [t for t in TOKEN.findall(text) if t not in nums]
    if missing:
        raise SystemExit(f"tokens with no value in numbers.json: {', '.join(sorted(set(missing)))}")
    return TOKEN.sub(lambda m: nums[m.group(1)], text)


# Spelled for the voice only; the subtitle keeps the digits and symbols.
_VOICE_SUBS = [
    (re.compile(r"(\d)\s*%"), r"\1 percent"),
    (re.compile(r"(\d)\s*cm\b"), r"\1 centimetres"),
    (re.compile(r"[−–](\d)"), r"minus \1"),
    (re.compile(r"×\s*"), "times "),
    (re.compile(r"\b3D\b"), "3-D"),
    (re.compile(r"\b(\d+)\.(\d)\b"), r"\1 point \2"),
]


def for_voice(text: str) -> str:
    for pat, rep in _VOICE_SUBS:
        text = pat.sub(rep, text)
    return text


def load(story: Path | None = None, numbers: Path | None = None) -> tuple[list[dict], list[Stop]]:
    """(chapters as read, film stops in order)."""
    d = story or story_dir()
    nums = load_numbers(
        numbers or (d / "numbers.json" if (d / "numbers.json").is_file() else numbers_file())
    )
    chapters = []
    for n in range(10):
        p = d / f"ch{n}.json"
        if p.is_file():
            chapters.append(json.loads(p.read_text()))
    stops: list[Stop] = []
    for ch in chapters:
        n = int(ch.get("n", str(ch.get("id", "ch0"))[2:] or 0))
        for s in ch.get("stops", []):
            if not s.get("film", True) or not (s.get("say") or "").strip():
                continue
            say = resolve(s["say"].strip(), nums)
            voice = resolve(s["voice"].strip(), nums) if s.get("voice") else for_voice(say)
            stops.append(
                Stop(s["id"], n, say, voice, float(s.get("hold", 1.0) or 0), s.get("cut"), s)
            )
    return chapters, stops
