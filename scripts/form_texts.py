# ruff: noqa: E501  (form copy is prose)
"""The submission form's fields, filled from the tokens, written into docs/submission.md (VTF-13, 4.4).

    uv run python scripts/form_texts.py            # fill and write the fields block in docs/submission.md
    uv run python scripts/form_texts.py --check    # exit 1 if a field is over its limit, a token or
                                                   # placeholder is left, the deck is missing or too
                                                   # heavy, or submission.md is not current

The form (read on the dashboard, 4 Dec 2026): Challenges (two options), Prototype Brief (1,024
characters), Technology Stack being used (1,024 characters), GitHub Public Repository Link, Demo
Video Link, and the solution deck (a PDF of at most 5 MB). The form may count characters
differently from Python, so the two text fields are held to 1,000 characters of plain ASCII.

Every number comes from web/public/site/numbers.json (scripts/site_data.py), whose entries name the
file and key they were read from. The Docker clause appears only once docs/reports/docker.json
records a green check (scripts/site/numbers_lock.py adds DOCKER_* only then). Team and links come
from docs/submission_inputs.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUMBERS = ROOT / "web/public/site/numbers.json"
INPUTS = ROOT / "docs/submission_inputs.json"
SUBMISSION = ROOT / "docs/submission.md"
DECK = ROOT / "docs/slides/vtf_deck.pdf"
START, END = "<!--form:start-->", "<!--form:end-->"
TEXT_CAP = 1000  # our cap for the two 1,024-character fields
FORM_LIMIT = 1024
DECK_LIMIT_MB, DECK_TARGET_MB = 5.0, 4.5
REPO = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory"
SITE = "https://vtf-task-explorer.vercel.app"
DEADLINE = "6 December 2026, 23:55 IST (the form's own closing time)"
TOKEN = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

BRIEF = (
    "A robot picks what to grasp by asking a vision model what it sees, so a spatial mistake becomes a wrong grasp. "
    "Visual Task Factory is an automated pipeline that builds photoreal 3D robot-workcell scenes, photographs them from "
    "{{CAMERAS_WORD}} robot cameras, and writes {{FAMILIES}} kinds of spatial question whose answers are computed from the scene itself. "
    "No AI writes or checks an answer: {{GATES_ON_TASKS}} model-free checks guard the tasks, including a second computation "
    "from the image's own pixels and counterfactual twins whose answer must flip. "
    "Frozen dataset: {{SHIPPED}} tasks. "
    "Finding: every Claude model we tested loses about {{GAP_ABOUT}} points when the flat picture misleads, more thinking "
    "does not help, and that is {{WRONG_GRASP_RANGE}} wrong grasps per 100 picks. "
    "Hunt mode finds {{HUNT_YIELD}} times more such traps on demand, with our prediction committed first. "
    "{{REBUILD}} "
    "Guided tour, live Explorer and a judges' checklist: " + SITE
)
REBUILD_DOCKER = (
    "One command or one Docker run rebuilds it; GitHub reruns it with identical tasks and answers."
)
REBUILD_PLAIN = "One command rebuilds it; GitHub reruns it with identical tasks and answers."

STACK = (
    "Python 3.12, uv, pydantic, NumPy, OpenCV (including ArUco markers for photo registration), "
    "Blender 5.3 (Cycles rendering and rigid-body physics), Poly Haven CC0 3D assets, "
    "{{DOCKER_STACK}}"
    "pytest and Hypothesis (tests and mutation testing), "
    "the Anthropic Claude API (Message Batches), Next.js, React and three.js (react-three-fiber) on Vercel, "
    "Hugging Face Datasets, ffmpeg and Playwright for the demo media; built with Claude Code. "
    "Models evaluated: Claude Haiku 5.5, Claude Sonnet 5.5, and Claude Opus 5.5 at effort high and xhigh."
)
STACK_DOCKER = "Docker (a pinned linux/amd64 image with Blender 5.3.0), GitHub Actions (CI, the rerun and the Docker run), "
STACK_PLAIN = "GitHub Actions (CI and the rerun), "
WORDS = {
    "1": "one",
    "2": "two",
    "3": "three",
    "4": "four",
    "5": "five",
    "6": "six",
    "7": "seven",
    "8": "eight",
    "9": "nine",
}


def tokens() -> dict[str, str]:
    nums = json.loads(NUMBERS.read_text()) if NUMBERS.is_file() else {}
    t = {k: v["text"] for k, v in nums.items() if isinstance(v, dict) and v.get("text")}
    if "CAMERAS" in t:
        t["CAMERAS_WORD"] = WORDS.get(t["CAMERAS"], t["CAMERAS"])
    green = "DOCKER_CHECK_URL" in t  # numbers_lock.py adds DOCKER_* only for a green run
    t["REBUILD"] = REBUILD_DOCKER if green else REBUILD_PLAIN
    t["DOCKER_STACK"] = STACK_DOCKER if green else STACK_PLAIN
    return t


def fill(text: str, t: dict[str, str]) -> str:
    for _ in range(2):  # REBUILD may itself hold tokens
        text = TOKEN.sub(lambda m: t.get(m.group(1), m.group(0)), text)
    return text


def inputs() -> dict[str, str | None]:
    return json.loads(INPUTS.read_text()) if INPUTS.is_file() else {}


def fields() -> list[dict]:
    t, i = tokens(), inputs()
    deck = DECK.relative_to(ROOT).as_posix()
    size = f"{DECK.stat().st_size / 1e6:.2f} MB" if DECK.is_file() else "{{DECK_MISSING}}"
    return [
        {"name": "Challenges", "limit": None, "text": "Visual Task Factory"},
        {"name": "Prototype Brief", "limit": FORM_LIMIT, "cap": TEXT_CAP, "text": fill(BRIEF, t)},
        {
            "name": "Technology Stack being used",
            "limit": FORM_LIMIT,
            "cap": TEXT_CAP,
            "text": fill(STACK, t),
        },
        {"name": "GitHub Public Repository Link", "limit": None, "text": REPO},
        {"name": "Demo Video Link", "limit": None, "text": i.get("video_url") or "{{VIDEO_URL}}"},
        {
            "name": "Upload your solution deck",
            "limit": None,
            "text": f"{deck} ({size}; the form takes a PDF of at most 5 MB)",
        },
    ]


def block(fs: list[dict]) -> str:
    i = inputs()
    out = [
        START,
        "",
        "## The form, field by field",
        "",
        "Copy each field's text from the box under its name. Generated by `uv run python scripts/form_texts.py` from the tokens; "
        "`--check` fails when a field is over its limit or a placeholder is left.",
        "",
        f"- **Team:** {i.get('team_name') or '{{TEAM_NAME}}'}. **Team leader:** {i.get('team_leader') or '{{TEAM_LEADER}}'}.",
        f"- **Closes:** {DEADLINE}.",
        "",
    ]
    for f in fs:
        n = len(f["text"])
        lim = (
            f" ({n:,} characters; the form allows {f['limit']:,}, we hold it to {f['cap']:,})"
            if f.get("limit")
            else ""
        )
        out += [f"### {f['name']}{lim}", "", "```text", f["text"], "```", ""]
    out.append(END)
    return "\n".join(out)


def problems(fs: list[dict]) -> list[str]:
    bad = []
    for f in fs:
        left = TOKEN.findall(f["text"])
        if left:
            bad.append(f"{f['name']}: unresolved {', '.join(sorted(set(left)))}")
        if f.get("cap") and len(f["text"]) > f["cap"]:
            bad.append(f"{f['name']}: {len(f['text'])} characters, over our cap of {f['cap']}")
        if f.get("cap") and not f["text"].isascii():
            bad.append(
                f"{f['name']}: not plain ASCII ({sorted({c for c in f['text'] if not c.isascii()})})"
            )
    if not DECK.is_file():
        bad.append(f"deck: {DECK.relative_to(ROOT)} missing")
    else:
        mb = DECK.stat().st_size / 1e6
        if mb > DECK_TARGET_MB:
            bad.append(
                f"deck: {mb:.2f} MB, over our {DECK_TARGET_MB} MB target (the form's limit is {DECK_LIMIT_MB} MB)"
            )
    i = inputs()
    for k in ("team_name", "team_leader", "video_url"):
        if not i.get(k):
            bad.append(f"docs/submission_inputs.json: {k} missing")
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    fs = fields()
    new = block(fs)
    text = SUBMISSION.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit(f"{SUBMISSION}: no {START} ... {END} block")
    pre, rest = text.split(START, 1)
    post = rest.split(END, 1)[1]
    updated = pre + new + post
    for f in fs:
        lim = f" {len(f['text']):,}/{f['cap']:,}" if f.get("cap") else ""
        print(f"{f['name']}:{lim}")
    bad = problems(fs)
    if a.check:
        if updated != text:
            bad.append("docs/submission.md is not current: run scripts/form_texts.py")
    elif updated != text:
        SUBMISSION.write_text(updated, encoding="utf-8")
        print(f"wrote {SUBMISSION.relative_to(ROOT)}")
    for b in bad:
        print(f"  problem: {b}")
    if a.check and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
