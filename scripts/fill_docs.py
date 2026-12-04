"""Fill every number span in the Markdown documents from the site's tokens (VTF-13).

    uv run python scripts/fill_docs.py           # rewrite the spans in place
    uv run python scripts/fill_docs.py --check   # exit 1 if a span is stale or its token is missing

A span is `<!--n:KEY-->text<!--/n-->`: invisible when rendered, so the reader sees only the text.
A link whose address is a token is `<!--n:KEY|label-->[label](address)<!--/n-->`.
KEY is a token of web/public/site/numbers.json (scripts/site_data.py builds it from the report
files, and every entry names its file and key), so a number in a document is the same number the
site, the deck and the form show. A token that does not exist yet renders as {{KEY}}, and --check
fails until it does. Scans README.md and every Markdown file under docs/, except docs/briefs/
and docs/thinking-partner/ (they quote the syntax).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUMBERS = ROOT / "web/public/site/numbers.json"
SPAN = re.compile(r"<!--n:([A-Z0-9_]+)(?:\|([^>]*?))?-->(.*?)<!--/n-->", re.S)


def files() -> list[Path]:
    skip = ("docs/briefs/", "docs/thinking-partner/")
    docs = [
        p
        for p in sorted((ROOT / "docs").rglob("*.md"))
        if not p.relative_to(ROOT).as_posix().startswith(skip)
    ]
    return [ROOT / "README.md", *docs]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    nums = json.loads(NUMBERS.read_text())
    texts = {k: v["text"] for k, v in nums.items() if isinstance(v, dict) and v.get("text")}
    stale, missing, total = [], set(), 0
    for p in files():
        text = p.read_text(encoding="utf-8")
        if "<!--n:" not in text:
            continue

        def sub(m: re.Match) -> str:
            key, label = m.group(1), m.group(2)
            if key not in texts:
                missing.add(key)
            value = texts.get(key, "{{" + key + "}}")
            if label:  # a link whose address is the token
                return f"<!--n:{key}|{label}-->[{label}]({value})<!--/n-->"
            return f"<!--n:{key}-->{value}<!--/n-->"

        new, count = SPAN.subn(sub, text)
        total += count
        if new != text:
            stale.append(str(p.relative_to(ROOT)))
            if not a.check:
                p.write_text(new, encoding="utf-8")
    verb = "stale" if a.check else "updated"
    print(f"fill_docs: {total} spans; {verb}: {', '.join(stale) or 'none'}")
    if missing:
        print(f"fill_docs: tokens not in numbers.json yet: {', '.join(sorted(missing))}")
    if a.check and (stale or missing):
        sys.exit(1)


if __name__ == "__main__":
    main()
