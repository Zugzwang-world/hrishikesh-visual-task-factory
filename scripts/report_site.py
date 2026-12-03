"""Put the v1 dataset report on the Explorer site, at /report/ (deployed from disk with the packs).

    uv run python scripts/report_site.py        # -> web/public/report/ (gitignored)

docs/reports/v1/index.html is one self-contained page except for two chart images and two links
to markdown files. The copy loads the images from /report/media/ (absolute, so /report and
/report/ both work) and sends the markdown links to the files on GitHub. The source report is
not changed.
"""

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/reports/v1/index.html"
OUT = ROOT / "web/public/report"
BLOB = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory/blob/main/"


def main() -> None:
    html = SRC.read_text(encoding="utf-8")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "media").mkdir(parents=True)

    def image(m: re.Match) -> str:
        src = (SRC.parent / m.group(1)).resolve()
        shutil.copyfile(src, OUT / "media" / src.name)
        return f'src="/report/media/{src.name}"'

    def link(m: re.Match) -> str:
        path = (SRC.parent / m.group(1)).resolve().relative_to(ROOT)
        return f'href="{BLOB}{path.as_posix()}"'

    html = re.sub(r'src="((?:\.\./)+media/[^"]+)"', image, html)
    html = re.sub(r'href="([^":#]+\.(?:md|json))"', link, html)
    left = re.findall(r'(?:src|href)="(?!https?:|data:|#|/report/)([^"]+)"', html)
    if left:
        raise SystemExit(f"relative links left in the report: {left}")
    (OUT / "index.html").write_text(html, encoding="utf-8")
    n = len(list((OUT / "media").iterdir()))
    print(f"report: {OUT / 'index.html'} ({len(html):,} bytes) and {n} images")


if __name__ == "__main__":
    main()
