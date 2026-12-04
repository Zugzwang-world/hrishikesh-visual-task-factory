"""Every link in the README and the judge-facing documents answers (VTF-13, the lock gate).

    uv run python scripts/check_doc_links.py [--json docs/reports/lock/links.json]

Reads README.md and docs/*.md, docs/reports/*.md, docs/reports/lock/*.md and docs/slides/notes.md:
Markdown links and bare https addresses. A relative link must name a file or folder in the repo
(an #anchor is not checked); an http(s) link must answer 2xx or 3xx to GET. Links to GitHub blob
pages of this repository are checked as files in the working tree, so a file committed here but not
yet pushed still counts. Exits 1 if any link fails.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOB = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/blob/main/"
TREE = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/tree/main/"
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BARE = re.compile(r"(?<![(<\[])(https://[^\s)<>`'\"\]]+)")
SKIP = ("mailto:", "#")


def files() -> list[Path]:
    out = [ROOT / "README.md"]
    for pattern in (
        "docs/*.md",
        "docs/reports/*.md",
        "docs/reports/lock/*.md",
        "docs/slides/notes.md",
    ):
        out += sorted(ROOT.glob(pattern))
    return out


def links(path: Path) -> set[str]:
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    found = set(MD_LINK.findall(text)) | set(BARE.findall(text))
    return {u.rstrip(".,;:") for u in found if not u.startswith(SKIP)}


def check_url(url: str) -> str | None:
    for prefix in (BLOB, TREE):
        if url.startswith(prefix):
            rel = url[len(prefix) :].split("#")[0]
            return None if (ROOT / rel).exists() else "not in the working tree"
    req = urllib.request.Request(url, headers={"User-Agent": "vtf-link-check"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return None if r.status < 400 else f"HTTP {r.status}"
    except urllib.error.HTTPError as exc:
        return f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001 -- report any failure
        return type(exc).__name__


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    local, remote = [], {}
    for f in files():
        for u in links(f):
            if u.startswith("http"):
                remote.setdefault(u, []).append(str(f.relative_to(ROOT)))
            else:
                target = (f.parent / u.split("#")[0]).resolve()
                if u.split("#")[0] and not target.exists():
                    local.append((str(f.relative_to(ROOT)), u))
    with cf.ThreadPoolExecutor(8) as pool:
        results = dict(zip(remote, pool.map(check_url, remote), strict=True))
    bad = {u: r for u, r in results.items() if r}
    print(
        f"links: {len(remote)} addresses, {len(bad)} failing; {len(local)} relative links missing"
    )
    for u, r in sorted(bad.items()):
        print(f"  {r}: {u}  (in {', '.join(sorted(set(remote[u])))})")
    for f, u in local:
        print(f"  missing: {u}  (in {f})")
    if a.json:
        a.json.write_text(
            json.dumps(
                {"addresses": len(remote), "failing": bad, "relative_missing": local}, indent=1
            )
            + "\n"
        )
    if bad or local:
        sys.exit(1)


if __name__ == "__main__":
    main()
