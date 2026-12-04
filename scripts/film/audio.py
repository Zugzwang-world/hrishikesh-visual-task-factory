# ruff: noqa: E501 -- docstrings and the ffmpeg and request lines read better unwrapped
"""Measure audio without ears: duration, speech span, peak and loudness, all from ffmpeg."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout  # fmt: skip
    return float(json.loads(out)["format"]["duration"])


def _ffmpeg_stats(path: Path, af: str) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", af, "-f", "null", "-"],
                          capture_output=True, text=True).stderr  # fmt: skip


def speech_span(path: Path, floor_db: float = -45.0, min_gap: float = 0.08) -> tuple[float, float]:
    """(first sound, last sound) in seconds: leading and trailing silence excluded."""
    err = _ffmpeg_stats(path, f"silencedetect=noise={floor_db}dB:d={min_gap}")
    total = duration(path)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    first = ends[0] if starts and starts[0] <= 0.02 and ends else 0.0
    last = total
    if starts and (len(starts) > len(ends) or (ends and ends[-1] >= total - 0.02)):
        last = starts[-1]
    return first, max(last, first)


def peak_db(path: Path) -> float:
    err = _ffmpeg_stats(path, "volumedetect")
    m = re.search(r"max_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else 0.0


def loudness(path: Path) -> dict:
    """Integrated loudness (LUFS), true peak (dBTP) and loudness range, from ffmpeg's loudnorm analysis."""
    err = _ffmpeg_stats(path, "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        return {}
    j = json.loads(m.group(0))
    return {
        "lufs": float(j["input_i"]),
        "true_peak": float(j["input_tp"]),
        "lra": float(j["input_lra"]),
    }


def mean_db(path: Path) -> float:
    err = _ffmpeg_stats(path, "volumedetect")
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else -99.0
