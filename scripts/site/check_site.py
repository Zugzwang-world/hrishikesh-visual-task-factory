# ruff: noqa: E501 -- the embedded JS and the word lists read better unwrapped
"""The site's gate (VTF-12 section 14), against a served production build. Report only.

    cd web && fnm exec --using=26 npm run build && npx serve out -l 3100   # elsewhere
    VTF_SITE=http://localhost:3100 uv run --with playwright==1.64.0 python scripts/site/check_site.py

Checks, each PASS or FAIL in docs/reports/site/gate.json (and a line each on stdout):
 1 clean      no console errors and no failed requests on /, /explore/, /judges/, /film/
 2 journey    at 1440 x 900, the tour from the first stop to the last with the right arrow alone:
              every stop reached, its focus element on screen, its hood opens and closes
 3 old links  /?view=gallery, /?pack=hard&view=gallery, /?pack=real, /?scene=scene_0103&task=4 land
              on /explore/ with the same query; /report/ loads
 4 surface    no technical word on any stop's visible text with the hood closed (word budgets reported)
 5 numbers    no bare figure in the words files or chapter components; every token resolves; every
              numbers.json entry names a source
 6 links      every link on the judges' page answers, with every row's "check it yourself" and
              every way's commands opened (VTF-13), and every link on /film/, in chapter 8 and in
              chapter 9's compact hub; /deck.pdf and the videos and posters the pages play answer
Screens of each stop go to out/site/journey/ (not committed). VTF_GATE_REPORT=<path> writes the
report elsewhere (VTF-13 keeps its evidence in docs/reports/lock/site/).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
SITE = os.environ.get("VTF_SITE", "http://localhost:3100").rstrip("/")
WORDS = ROOT / "web/content/story"
NUMBERS = ROOT / "web/public/site/numbers.json"
SHOTS = ROOT / "out/site/journey"
REPORT = Path(os.environ.get("VTF_GATE_REPORT", ROOT / "docs/reports/site/gate.json")).resolve()
LAUNCH_ARGS = ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]

BANNED = [
    r"\bAPI\b",
    r"\bJSON\b",
    r"\bYAML\b",
    r"\bglTF\b",
    r"\bGLB\b",
    r"\bBlender\b",
    r"\bCycles\b",
    r"\brender pass",
    r"\bray[ -]?cast",
    r"\bmesh(es)?\b",
    r"\bmasks?\b",
    r"\bhash(es)?\b",
    r"\bchecksums?\b",
    r"\bArUco\b",
    r"\bhomograph",
    r"\bbootstrap",
    r"\bconfidence interval",
    r"\bregression\b",
    r"\bodds ratio",
    r"\bbatch(es)?\b",
    r"\bVLM\b",
    r"\bxhigh\b",
    r"\bG[1-8]\b",
    r"\b[a-z]+_[a-z0-9]+(_[a-z0-9]+)*\b",  # snake_case
    r"\bt[0-9a-f]{16}\b",  # task ids
    r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b",  # commit ids
    r"(^|[\s(])(docs|out|web|scripts|spec|packages)/[\w./-]+",  # file paths
    r"\b[\w-]+\.(json|md|py|tsx?|ya?ml|glb|jpg|png)\b",
]
BANNED_RE = re.compile("|".join(BANNED), re.I)
CASE_SENSITIVE = re.compile(r"\b[a-z]+_[a-z0-9]+(_[a-z0-9]+)*\b|\bt[0-9a-f]{16}\b")

OLD_LINKS = [
    "/?view=gallery",
    "/?pack=hard&view=gallery",
    "/?pack=real",
    "/?scene=scene_0103&task=4",
]


def surface_hits(text: str) -> list[str]:
    hits = []
    for m in BANNED_RE.finditer(text):
        w = m.group(0).strip()
        # snake_case and task ids are case-sensitive patterns; the rest are words
        if re.fullmatch(r"[A-Za-z]+_[A-Za-z0-9_]+", w) and not CASE_SENSITIVE.fullmatch(w):
            continue
        hits.append(w)
    return hits


def words_strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from words_strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from words_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


FIGURE_OK = re.compile(
    r"\{\{[A-Z0-9_]+\}\}|\b[23]D\b|\b(Haiku|Sonnet|Opus) \d(\.\d)?\b|\bch\d\b|\bh\d\b"
)
STRUCT_KEYS = re.compile(r"\.(id|focus|shot|hood|control|act|value)$|\.act\.")


def check_numbers() -> dict:
    nums = json.loads(NUMBERS.read_text())
    problems: list[str] = []
    for k, v in nums.items():
        if not v.get("source") or not v.get("key"):
            problems.append(f"numbers.json {k}: no source")
    for f in sorted(WORDS.glob("*.json")):
        for path, s in words_strings(json.loads(f.read_text())):
            if STRUCT_KEYS.search(path):
                continue
            for tok in re.findall(r"\{\{([A-Z0-9_]+)\}\}", s):
                if tok not in nums:
                    problems.append(f"{f.name}{path}: unknown token {tok}")
            bare = re.findall(r"\d", FIGURE_OK.sub("", s))
            if bare:
                problems.append(f"{f.name}{path}: bare figure in {s!r}")
    # chapter components: figures inside JSX text or string literals that read as words
    for f in sorted((ROOT / "web/site/chapters").rglob("*.tsx")):
        src = f.read_text()
        for m in re.finditer(r">([^<>{}()=;&?:\"'`\n]*\d[^<>{}()=;&?:\"'`\n]*)<", src):
            txt = m.group(1).strip()
            if re.search(r"[A-Za-z]{3,}", txt) and not FIGURE_OK.sub("", txt).strip().isdigit():
                if re.search(r"\d", FIGURE_OK.sub("", txt)):
                    problems.append(f"{f.relative_to(ROOT)}: JSX text with a figure: {txt!r}")
        for m in re.finditer(r"[\"'`]([^\"'`\n]*[A-Za-z]{3,}[^\"'`\n]*)[\"'`]", src):
            s = m.group(1)
            if re.search(
                r"\b\d+(\.\d+)?\s?(%|cm|points?|tasks?|scenes?|models?|picks?|of)\b",
                FIGURE_OK.sub("", s),
            ):
                problems.append(f"{f.relative_to(ROOT)}: string with a figure: {s!r}")
    return {"pass": not problems, "problems": problems}


def word_budgets() -> list[str]:
    notes = []
    for f in sorted(WORDS.glob("ch*.json")):
        c = json.loads(f.read_text())
        n = len(c["title"].split())
        if not 2 <= n <= 7:
            notes.append(f"{c['id']} title {n} words")
        n = len(c["line"].split())
        if n > 14:
            notes.append(f"{c['id']} line {n} words")
        for s in c["stops"]:
            k = len(re.findall(r"[.!?](\s|$)", s["say"]))
            if k > 2:
                notes.append(f"{s['id']} say has {k} sentences (guide line: two at most)")
    return notes


async def run() -> dict:
    out: dict = {"site": SITE}
    SHOTS.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=LAUNCH_ARGS)
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        errors: list[str] = []
        failed: list[str] = []
        page.on(
            "console",
            lambda m: errors.append(f"{page.url}: {m.text}") if m.type == "error" else None,
        )
        page.on("pageerror", lambda e: errors.append(f"{page.url}: {e}"))
        # a fetch cancelled by leaving the page (net::ERR_ABORTED) is not a failure
        page.on(
            "requestfailed",
            lambda r: (
                failed.append(f"{r.url} {r.failure}")
                if "ERR_ABORTED" not in str(r.failure)
                else None
            ),
        )
        page.on(
            "response", lambda r: failed.append(f"{r.url} {r.status}") if r.status >= 400 else None
        )

        # 1 clean
        for path in ["/", "/explore/", "/judges/", "/film/"]:
            await page.goto(SITE + path, wait_until="networkidle")
            await page.wait_for_timeout(1500)
        out["clean"] = {
            "pass": not errors and not failed,
            "console_errors": errors[:40],
            "failed_requests": failed[:40],
        }

        # 3 old links
        old = {}
        for link in OLD_LINKS:
            await page.goto(SITE + link, wait_until="domcontentloaded")
            await page.wait_for_timeout(1200)
            want = "/explore/" + link[1:]
            old[link] = {
                "landed": page.url.replace(SITE, ""),
                "ok": page.url.replace(SITE, "").startswith(want),
            }
        r = await page.goto(SITE + "/report/", wait_until="domcontentloaded")
        old["/report/"] = {"status": r.status if r else None, "ok": bool(r and r.status == 200)}
        out["old_links"] = {"pass": all(v["ok"] for v in old.values()), "links": old}

        # 2 journey and 4 surface
        errors.clear()
        failed.clear()
        await page.goto(SITE + "/?guide=1", wait_until="networkidle")
        await page.wait_for_timeout(2500)
        stops = await page.evaluate("() => window.__vtfStops || []")
        seen: list[dict] = []
        surface: dict[str, list[str]] = {}
        last = None
        for _ in range(3 * len(stops) + 6):  # an act takes one press, moving on the next
            st = await page.evaluate(
                "() => { const s = window.__vtfState && window.__vtfState(); return s ? {chapter: s.chapter, stop: s.stop, hood: s.hood} : null }"
            )
            if st is None:
                break
            here = [s for s in stops if s["chapter"] == st["chapter"]]
            sid = here[st["stop"]]["id"] if st["stop"] < len(here) else None
            if sid and sid != last:
                meta = next(s for s in stops if s["id"] == sid)
                # wait until the guide's move has settled (scroll still for 600 ms, at most 8 s)
                await page.evaluate(
                    """() => new Promise(res => { let y = scrollY, still = 0, n = 0;
                       const t = setInterval(() => { n++; if (Math.abs(scrollY - y) < 1) still++; else still = 0; y = scrollY;
                         if (still >= 6 || n > 80) { clearInterval(t); res(); } }, 100); })"""
                )
                on_screen = await page.evaluate(
                    """(f) => { const el = document.querySelector(`[data-focus="${f}"]`); if (!el) return 'missing';
                       const r = el.getBoundingClientRect(); return (r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && r.width > 0) ? 'on' : 'off' }""",
                    meta["focus"],
                )
                text = await page.evaluate("() => document.body.innerText")
                surface[sid] = sorted(set(surface_hits(text)))
                await page.screenshot(path=str(SHOTS / f"{sid}.jpg"), type="jpeg", quality=70)
                hood_ok = None
                if meta.get("hood"):
                    await page.evaluate(
                        "(id) => { const b = document.querySelector('[data-focus=\"chrome.hood\"]'); if (b) b.click(); }",
                        meta["hood"],
                    )
                    await page.wait_for_timeout(700)
                    opened = await page.evaluate(
                        "() => !!(window.__vtfState && window.__vtfState().hood) && !!document.querySelector('.hood, [role=dialog]')"
                    )
                    close = await page.query_selector('[data-focus="hood.close"]')
                    if close:
                        await close.click()
                    await page.wait_for_timeout(700)
                    closed = await page.evaluate(
                        "() => !(window.__vtfState && window.__vtfState().hood)"
                    )
                    hood_ok = bool(opened and closed)
                seen.append(
                    {
                        "stop": sid,
                        "focus": meta["focus"],
                        "focus_on_screen": on_screen,
                        "hood_opens_and_closes": hood_ok,
                    }
                )
                last = sid
                if sid == stops[-1]["id"]:
                    break
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(2600)
        reached = {s["stop"] for s in seen}
        missing = [s["id"] for s in stops if s["id"] not in reached]
        bad_focus = [s for s in seen if s["focus_on_screen"] != "on"]
        bad_hood = [s for s in seen if s["hood_opens_and_closes"] is False]
        out["journey"] = {"pass": bool(stops) and not missing and not bad_focus and not bad_hood, "stops": len(stops), "reached": len(reached),
                          "missing": missing, "focus_problems": bad_focus, "hood_problems": bad_hood, "console_errors": errors[:20]}  # fmt: skip
        hits = {k: v for k, v in surface.items() if v}
        out["surface"] = {
            "pass": bool(surface) and not hits,
            "hits": hits,
            "word_budgets": word_budgets(),
        }

        # 6 links: the judges' page (every row's proof and, opened, every "check it yourself"
        # and every way's commands), the film page, chapter 8 and chapter 9's compact hub;
        # plus /deck.pdf and the media the pages play (video and poster addresses)
        links: dict[str, int | str] = {}
        grab = """(scope) => { const q = (s) => Array.from(document.querySelectorAll(s));
            return [...q(scope + ' a[href]').map(a => a.href),
                    ...q(scope + ' video[src], ' + scope + ' video source[src]').map(v => v.src),
                    ...q(scope + ' video[poster]').map(v => v.poster)].filter(Boolean) }"""
        found: list[str] = [SITE + "/deck.pdf"]
        for path, scope in [
            ("/judges/", "main"),
            ("/film/", "main"),
            ("/", '[data-chapter="8"]'),
            ("/", '[data-chapter="9"]'),
        ]:
            await page.goto(SITE + path, wait_until="networkidle")
            if path == "/judges/":
                for b in await page.query_selector_all(".jg-check-btn"):
                    await b.click()
                found += await page.evaluate(grab, scope)
                for i in range(len(await page.query_selector_all(".jg-way-more"))):
                    await (await page.query_selector_all(".jg-way-more"))[i].click()
                    found += await page.evaluate(grab, scope)
            found += await page.evaluate(grab, scope)
        for h in found:
            if h.startswith("mailto:") or h in links:
                continue
            links[h] = status(h)
        dead = {k: v for k, v in links.items() if not (isinstance(v, int) and v < 400)}
        need = [SITE + "/deck.pdf", SITE + "/film/"]
        missing_need = [u for u in need if u not in links]
        out["links"] = {
            "pass": bool(links) and not dead and not missing_need,
            "checked": len(links),
            "dead": dead,
            "must_be_linked_or_checked": need,
            "missing": missing_need,
            "urls": {k: links[k] for k in sorted(links)},
        }
        await browser.close()
    out["numbers"] = check_numbers()
    return out


def status(url: str, tries: int = 4) -> int | str:
    """GET the address; GitHub's rate limit (429) and a busy server (503) are retried slowly."""
    req = urllib.request.Request(
        url, method="GET", headers={"User-Agent": "Mozilla/5.0 (site check)"}
    )
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and k < tries - 1:
                time.sleep(5 * (k + 1))
                continue
            return e.code
        except Exception as e:  # noqa: BLE001
            return f"error: {e}"
    return "error: retries exhausted"


def main() -> None:
    out = asyncio.run(run())
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    names = ["clean", "journey", "old_links", "surface", "numbers", "links"]
    for i, k in enumerate(names, 1):
        print(f"{i} {k}: {'PASS' if out[k]['pass'] else 'FAIL'}")
    print(f"report: {REPORT.relative_to(ROOT)}")
    sys.exit(0 if all(out[k]["pass"] for k in names) else 1)


if __name__ == "__main__":
    main()
