# ruff: noqa: E501 -- the ffmpeg filter strings read better unwrapped
"""Assemble the film: picture + narration (+ a ducked music bed) + burned-in ochre subtitles.

Inputs: out/film/picture.mp4 (record_film.py), the timeline (web/public/site/film/timeline.json), the
narration clips (out/film/narration/), out/film/music.mp3 (one call, if the account's music works).
Outputs: out/film/vtf_tour.mp4, out/film/vtf_tour_voice_only.mp4, out/film/captions.srt,
docs/media/site/ch0.jpg .. ch9.jpg (mid-chapter frames of the recording), docs/reports/site/film_contact.jpg
(one frame every two seconds) and out/film/checks.json (length, blank frames, audio present and level).

Captions follow scripts/video_kit.py's write_ass/write_srt (same ASS header, same SRT timing format), with
this film's style: ochre #E0A526, near-black outline, at most two lines of 42 characters, bottom centre
inside the 180 px the page keeps clear. Loudness: the loudnorm pass of scripts/make_video.sh (-16 LUFS,
-1.5 dBTP). If burning the subtitles fails, the film ships without them and captions.srt goes beside it.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import audio
import eleven
from eleven import FILM

HERE = Path(__file__).resolve().parents[2]
TIMELINE = HERE / "web" / "public" / "site" / "film" / "timeline.json"
NAR = FILM / "narration"
MUSIC = FILM / "music.mp3"
STILLS = HERE / "docs" / "media" / "site"
CONTACT = HERE / "docs" / "reports" / "site" / "film_contact.jpg"
LINE = 42
OCHRE = "&H0026A5E0"  # #E0A526 as ASS &HAABBGGRR
OUTLINE = "&H00141414"
MUSIC_PROMPT = ("Quiet, minimal ambient instrumental bed for a calm technical product film: soft warm synth pads, "
                "a gentle slow pulse, no drums, no melody hooks, no vocals, steady and unobtrusive, 80 bpm.")  # fmt: skip


def log(msg: str) -> None:
    print(f"[assemble] {msg}", flush=True)


# ---------------------------------------------------------------- captions


def wrap(text: str, width: int = LINE) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


def card(text: str) -> list[str] | None:
    """One caption card: one line if it fits, else two balanced lines of at most 42; None if it can't fit."""
    if len(text) <= LINE:
        return [text]
    words = text.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) <= LINE and len(b) <= LINE:
            score = abs(len(a) - len(b)) - (6 if a.endswith((",", ":", ";")) else 0)
            if best is None or score < best[0]:
                best = (score, [a, b])
    return best[1] if best else None


def split_even(words: list[str], n: int) -> list[str]:
    """Words into n runs of about equal length, cut where a comma falls when one is near."""
    text_len = len(" ".join(words))
    runs, cur, target = [], [], text_len / n
    for w in words:
        cur.append(w)
        done = len(" ".join(cur))
        if len(runs) < n - 1 and (
            done >= target * 0.98 or (w.endswith(",") and done >= target * 0.7)
        ):
            runs.append(" ".join(cur))
            cur = []
    if cur:
        runs.append(" ".join(cur))
    return runs


def chunks(say: str) -> list[list[str]]:
    """The line as caption cards of at most two lines of 42 characters: a card per sentence where it fits,
    a long sentence split into even cards (no one-word orphans), two short sentences sharing a card."""
    sentences = [p.strip() for p in re.split(r"(?<=[.?!])\s+", say) if p.strip()]
    cards: list[list[str]] = []
    for s in sentences:
        n = 1
        while True:
            runs = split_even(s.split(), n)
            got = [card(r) for r in runs]
            if all(got):
                break
            n += 1
        for c in got:
            if (
                cards
                and len(cards[-1]) == 1
                and len(c) == 1
                and len(cards[-1][0]) + len(c[0]) <= 2 * LINE - 10
                and n == 1
            ):
                cards[-1] = [cards[-1][0], c[0]]
            else:
                cards.append(c)
    return cards


def events(tl: dict) -> list[tuple[float, float, list[str]]]:
    ev = []
    for s in tl["stops"]:
        a = s["start"] + s["lead"]
        span = max(0.8, s["speak"])
        cards = chunks(s["say"])
        total = sum(len(" ".join(c)) for c in cards) or 1
        t = a
        for i, c in enumerate(cards):
            d = span * len(" ".join(c)) / total
            end = t + d if i < len(cards) - 1 else a + span + min(0.6, s["hold"])
            ev.append((round(t, 3), round(end, 3), c))
            t += d
    return ev


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(ev, path: Path) -> None:
    rows = [
        f"{i}\n{srt_time(a)} --> {srt_time(b)}\n" + "\n".join(lines) + "\n"
        for i, (a, b, lines) in enumerate(ev, 1)
    ]
    path.write_text("\n".join(rows), encoding="utf-8")


def write_ass(ev, path: Path) -> None:
    def ts(t: float) -> str:
        cs = round(t * 100)
        return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,Avenir Next Demi Bold,50,{OCHRE},{OCHRE},{OUTLINE},&H96000000,0,0,0,0,100,100,0,0,1,3.6,1.2,2,200,200,46,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )  # fmt: skip
    brk = "\\N"  # an ASS hard line break
    body = "".join(
        f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{brk.join(lines)}\n" for a, b, lines in ev
    )
    path.write_text(head + body, encoding="utf-8")


# ---------------------------------------------------------------- audio


def narration_track(tl: dict, out: Path) -> Path:
    clips = [
        (s, NAR / s["audio"])
        for s in tl["stops"]
        if s.get("audio") and (NAR / s["audio"]).is_file()
    ]
    total = tl["total"]
    ins, fl = [], []
    for i, (s, p) in enumerate(clips):
        ins += ["-i", str(p)]
        ms = round((s["start"] + s["lead"]) * 1000)
        fl.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(clips)))
    fl.append(
        f"{mix}amix=inputs={len(clips)}:normalize=0:dropout_transition=0,apad,atrim=0:{total:.3f}[out]"
    )
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[out]",
                    "-c:a", "pcm_s16le", str(out)], check=True)  # fmt: skip
    return out


def get_music(total: float) -> Path | None:
    if MUSIC.is_file() and MUSIC.stat().st_size > 10000:
        return MUSIC
    done, _ = eleven.paid_used("music")
    tried = [r for r in eleven.ledger_rows() if r.get("kind") == "music"]
    if done >= 1 or tried:
        log(
            "music: the one call is spent"
            + ("" if done else f" and failed ({tried[-1].get('status')}); voice only")
        )
        return MUSIC if MUSIC.is_file() else None
    try:
        eleven.music(MUSIC_PROMPT, total + 3, MUSIC, key="music-bed-v1")
        log(f"music: {audio.duration(MUSIC):.1f} s bed made")
        return MUSIC
    except Exception as e:  # quota, plan or endpoint: voice only
        log(f"music: not available ({str(e)[:200]}); voice only")
        return None


def mix(narr: Path, music: Path | None, total: float, out: Path) -> Path:
    if music is None:
        fl = f"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,atrim=0:{total:.3f}[out]"
        ins = ["-i", str(narr)]
    else:
        # The bed sits about 22 dB under the voice and ducks a further ~10 dB while the voice speaks.
        fl = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},volume=-22dB,"
              f"afade=t=in:d=2,afade=t=out:st={max(0.0, total - 3):.3f}:d=3[m];"
              "[0:a]asplit=2[v][key];"
              "[m][key]sidechaincompress=threshold=0.015:ratio=6:attack=60:release=600:makeup=1[duck];"
              f"[v][duck]amix=inputs=2:normalize=0:dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,atrim=0:{total:.3f}[out]")  # fmt: skip
        ins = ["-i", str(narr), "-i", str(music)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fl, "-map", "[out]",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)], check=True)  # fmt: skip
    return out


# ---------------------------------------------------------------- picture, checks


def burn(picture: Path, ass: Path, out: Path) -> bool:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-vf", f"ass={ass}",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-an", str(out)],
                       capture_output=True, text=True)  # fmt: skip
    if r.returncode:
        log(f"burning subtitles failed: {r.stderr[-400:]}")
    return r.returncode == 0


def mux(video: Path, aud: Path, out: Path, total: float) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(aud), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "copy", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)], check=True)  # fmt: skip


def blank_frames(video: Path) -> list[float]:
    """Times (sampled once a second, before the subtitles) with no edges at all: an empty frame. A frame
    with any text, line or object has edges; a flat colour or a smooth gradient has none."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf",
                          "fps=1,scale=480:-2,edgedetect=low=0.08:high=0.2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                          "-f", "null", "-"], capture_output=True, text=True).stderr  # fmt: skip
    out, cur_t = [], None
    for line in err.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            cur_t = float(m.group(1))
        m = re.search(r"signalstats.YAVG=([\d.]+)", line)
        if m and cur_t is not None and float(m.group(1)) < 0.02:
            out.append(round(cur_t, 1))
    return out


def busy_band(video: Path, ev) -> list[float]:
    """Seconds (sampled once a second, before the subtitles) where the subtitle box (x 200 to 1720,
    y 905 to 1075) holds strong edges, text or panels, while a caption is on screen. The 3D table
    reaching into the band reads about 0.5 to 0.9 here; a panel or text reads several times that."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf",
                          "fps=1,crop=1520:170:200:905,edgedetect=low=0.08:high=0.2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                          "-f", "null", "-"], capture_output=True, text=True).stderr  # fmt: skip
    out, cur_t = [], None
    for line in err.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            cur_t = float(m.group(1))
        m = re.search(r"signalstats.YAVG=([\d.]+)", line)
        if (
            m
            and cur_t is not None
            and float(m.group(1)) > 1.5
            and any(a <= cur_t <= b for a, b, _ in ev)
        ):
            out.append(round(cur_t, 1))
    return out


def contact_sheet(video: Path, out: Path, total: float) -> None:
    n = int(total // 2) + 1
    cols = 10
    rows = (n + cols - 1) // cols
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    f"fps=1/2,scale=320:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6,tile={cols}x{rows}:padding=4:color=white",
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)  # fmt: skip


def stills(tl: dict) -> list[str]:
    made = []
    STILLS.mkdir(parents=True, exist_ok=True)
    for c in tl["chapters"]:
        src = next(
            (
                p
                for p in (FILM / "stills" / f"ch{c['n']}.png", FILM / "stills" / f"ch{c['n']}.jpeg")
                if p.is_file()
            ),
            None,
        )
        if src is None:  # from the joined picture instead
            src = FILM / "picture.mp4"
            t = c["start"] + c["dur"] / 2
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                f"{t:.3f}",
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-q:v",
                "2",
            ]
        else:
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-q:v", "2"]
        out = STILLS / f"ch{c['n']}.jpg"
        subprocess.run([*cmd, "-vf", "scale=1920:1080", str(out)], check=True)
        made.append(str(out))
    return made


def run(music: bool = True) -> dict:
    tl = json.loads(TIMELINE.read_text())
    total = tl["total"]
    picture = FILM / "picture.mp4"
    if not picture.is_file():
        raise SystemExit("no out/film/picture.mp4: run --stage record first")
    ev = events(tl)
    ass, srt = FILM / "captions.ass", FILM / "captions.srt"
    write_ass(ev, ass)
    write_srt(ev, srt)
    longest = max((len(x) for _, _, ls in ev for x in ls), default=0)
    log(
        f"captions: {len(ev)} cards, longest line {longest} characters, at most {max(len(ls) for _, _, ls in ev)} lines"
    )
    subbed = FILM / "picture_subs.mp4"
    burned = burn(picture, ass, subbed)
    video = subbed if burned else picture
    narr = narration_track(tl, FILM / "narration_track.wav")
    bed = get_music(total) if music else None
    a_voice = mix(narr, None, total, FILM / "mix_voice.m4a")
    tour_v = FILM / "vtf_tour_voice_only.mp4"
    mux(video, a_voice, tour_v, total)
    tour = FILM / "vtf_tour.mp4"
    if bed is not None:
        mux(video, mix(narr, bed, total, FILM / "mix_music.m4a"), tour, total)
    else:
        mux(video, a_voice, tour, total)
    made = stills(tl)
    contact_sheet(tour, CONTACT, total)
    length = audio.duration(tour)
    checks = {
        "length_s": round(length, 2), "length_ok": 150 <= length <= 180.0,
        "subtitles_burned": burned, "caption_cards": len(ev), "longest_caption_line": longest,
        "music": bed is not None, "blank_seconds_at": (blank := blank_frames(picture)), "blank_seconds": len(blank),
        "subtitle_band_busy_at": busy_band(picture, ev),
        "scroll_fallback": json.loads((FILM / "fallback.json").read_text())["scroll_fallback_chapters"] if (FILM / "fallback.json").is_file() else [],
        "dropped_by_length_rule": [n for n in tl.get("notes", []) if n.startswith("dropped")],
        "loudness_tour": audio.loudness(tour), "loudness_voice_only": audio.loudness(tour_v),
        "audio_stream": bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(tour)], capture_output=True, text=True).stdout.strip()),
        "stills": made, "contact_sheet": str(CONTACT), "listened": False,
    }  # fmt: skip
    (FILM / "checks.json").write_text(json.dumps(checks, indent=1))
    log(json.dumps(checks))
    return checks
