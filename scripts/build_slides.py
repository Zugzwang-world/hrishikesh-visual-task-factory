# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.64.0", "pillow>=10", "pypdf>=5", "qrcode>=8"]
# ///
# ruff: noqa: E501  (slide copy is prose)
"""The submission deck, on the organizers' template, as one PDF (brief VTF-13, section 4.6).

    uv run scripts/build_slides.py                 # rebuild docs/slides/vtf_deck.pdf and docs/slides/notes.md
    uv run scripts/build_slides.py --check-links   # the same, then ask every address in the PDF
    uv run scripts/build_slides.py --without-docker   # only if the Docker run is not green: drops its claims

How it is built: every slide is laid out in HTML on the template's own frame and images, then
headless Chromium (Playwright) prints the PDF, so the text stays text, the fonts are embedded and
every address is a link. From docs/slides/template/innodata_template.pptx (a zip) it takes the
title card, the content frame (the black header with both logos; the gradient bar at the foot is
the template's own shape, redrawn) and the thank-you card. Each content slide carries the
template's own prompt as its small heading, in the template's order. The template font, League
Spartan, and Geist Mono for commands are static instances under docs/slides/fonts/ (OFL).

Every number is a token: {{KEY}} is read from web/public/site/numbers.json (built by
scripts/site_data.py, every entry naming its source file), or from scripts/demo_numbers.py where
numbers.json lacks it. A token that does not exist yet is printed as an orange {{KEY}} on the
slide and listed at the end of the build; a rebuild after the numbers exist leaves none.

Pictures come from docs/slides/src/ (scripts/deck/assets.py) and docs/media/; each is resized to
the size it is shown at. Writes, besides the PDF and the notes, out/deck/: the HTML, a PNG per
page, contact.png (every page on one sheet) and checks.json (sections in order, the size, the
text-size floors, overflow, fonts, the links, the tokens left). No model is called.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import demo_numbers  # noqa: E402

OUT = ROOT / "docs/slides/vtf_deck.pdf"
NOTES = ROOT / "docs/slides/notes.md"
TEMPLATE = ROOT / "docs/slides/template/innodata_template.pptx"
FONTS = ROOT / "docs/slides/fonts"
SRC = ROOT / "docs/slides/src"
MEDIA = ROOT / "docs/media"
NUMBERS = ROOT / "web/public/site/numbers.json"
BUILD = ROOT / "out/deck"
WORK = BUILD / "build"

SITE = "https://vtf-task-explorer.vercel.app"
REPO = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory"
BLOB = REPO + "/blob/main/"
HF = "https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory"
TEAM, LEADER, PROBLEM = "Zugzwang", "Hrishikesh Hundekari", "Visual Task Factory"
# the Coordinator adds these to numbers.json after tonight's runs (brief VTF-13, lane C)
COORDINATOR_KEYS = ["DOCKER_CHECK_MIN", "DOCKER_FULL_MIN", "DOCKER_IMAGE_GB", "DOCKER_CHECK_URL", "DOCKER_FULL_URL",
                    "MATRIX_SETS", "MATRIX_TASKS", "MUT_MADE", "MUT_CAUGHT", "MUT_SURVIVORS", "TESTS_PASSED"]  # fmt: skip

# the template's sections, in its order, with its own prompts (docs/slides/template, slides 2 to 10)
SECTIONS = [
    "Brief about the Idea",
    "Opportunity",
    "List of features offered by the solution",
    "Process flow diagram or Use-case diagram",
    "Wireframes/Mock diagrams of the proposed solution (optional)",
    "Architecture diagram of the proposed solution",
    "Technologies to be used in the solution",
    "Estimated implementation cost (optional)",
    "Add as per the requirements of the hackathon",
]
OPP_DIFF = "Opportunity: How different is it from any of the other existing ideas?"
OPP_USP = "Opportunity: How will it be able to solve the problem? USP of the proposed solution"
REQ = SECTIONS[8]

# colours: blue is the true answer and orange the flat-picture answer, nothing else; data marks
# that are neither are slate, grey or ink, and what is strong or done is green
TRUTH, SHORT, INK, SLATE, PALE, GOOD = "#2A78D6", "#EB6834", "#0F1016", "#4A5466", "#C3CAD4", "#2E7D4F"

# the guide's criteria, in its words
C_IMPL, C_VALID, C_TASK = "Implementation & Repeatability", "Validity & Validation Evidence", "Task Quality & Novelty"
C_T2_PROBLEM, C_T2_FIND = "Track 2: visual problem & impact", "Track 2: findings"

FAMILY_ORDER = ["count", "count_attribute", "nearest_to_gripper", "distance", "front_to_back", "relation", "support",
                "containment", "occlusion", "reachability", "free_space", "gripper_view"]  # vtf.core.program.FAMILIES  # fmt: skip


# --------------------------------------------------------------------------- numbers and text


class Tokens:
    def __init__(self) -> None:
        self.n: dict[str, dict[str, Any]] = json.loads(NUMBERS.read_text())
        self.d = {k: v for k, v in demo_numbers.numbers().items() if v is not None}
        self.missing: set[str] = set()

    def has(self, key: str) -> bool:
        return key in self.n or key in self.d

    def text(self, key: str) -> str | None:
        if key in self.n:
            return str(self.n[key]["text"])
        if key in self.d:
            return str(self.d[key])
        self.missing.add(key)
        return None

    def value(self, key: str) -> Any:
        if key not in self.n:
            self.missing.add(key)
            return None
        return self.n[key]["value"]


TOK = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def ph(key: str) -> str:
    return f'<span class="ph">{{{{{key}}}}}</span>'


def make_t(tk: Tokens):
    """T('text with {{KEY}}, **bold**, ^^true answer^^ and ~~flat-picture answer~~') -> HTML."""

    def t(s: str) -> str:
        s = html.escape(s, quote=False)

        def sub(m: re.Match) -> str:
            v = tk.text(m.group(1))
            if v is None:
                return ph(m.group(1))
            v = html.escape(v, quote=False)
            return f'<span class="nw">{v}</span>' if len(v) <= 16 and " " in v else v  # keep "25 to 27" on one line

        s = TOK.sub(sub, s)
        s = re.sub(r"(\d(?:</span>)?) (cm|min|GB|points|seconds|minutes)\b", "\\1&nbsp;\\2", s)  # a number keeps its unit
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"\^\^(.+?)\^\^", r'<span class="truth">\1</span>', s)
        s = re.sub(r"~~(.+?)~~", r'<span class="short">\1</span>', s)
        return s

    return t


def plain(tk: Tokens, s: str) -> str:
    """Notes text: tokens filled, markup dropped; a missing token stays {{KEY}}."""
    s = TOK.sub(lambda m: tk.text(m.group(1)) or m.group(0), s)
    return re.sub(r"\*\*|\^\^|~~", "", s)


def a(url: str, label: str, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return f'<a href="{html.escape(url)}"{c}>{label}</a>'


def blob(path: str, label: str | None = None, cls: str = "") -> str:
    return a(BLOB + path, html.escape(label or path), cls)


# --------------------------------------------------------------------------- pictures


def prep(src: Path, name: str, width_px: int, crop: tuple[int, int, int, int] | None = None, quality: int = 80) -> str:
    """Resize a picture to twice its width on the page (about 190 dpi) and save it as JPEG."""
    img = Image.open(src)
    if crop:
        img = img.crop(crop)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.split()[-1])
        img = bg
    target = 2 * width_px
    if img.width > target:
        img = img.resize((target, round(img.height * target / img.width)), Image.LANCZOS)
    out = WORK / name
    img.convert("RGB").save(out, quality=quality, optimize=True, progressive=False)
    return name


def template_images() -> dict[str, str]:
    """The template's three images: title card, content frame (header strip only), thank-you card."""
    with zipfile.ZipFile(TEMPLATE) as z:
        def rel_image(slide: int) -> bytes:
            rels = z.read(f"ppt/slides/_rels/slide{slide}.xml.rels").decode()
            target = re.search(r'Target="\.\./media/([^"]+)"', rels).group(1)
            return z.read(f"ppt/media/{target}")

        title, frame, thanks = rel_image(1), rel_image(2), rel_image(11)
    out = {}
    for key, blob_, crop, w, q in (("title", title, None, 960, 82), ("thanks", thanks, None, 960, 82),
                                   ("header", frame, (0, 0, 2048, 125), 960, 90)):  # fmt: skip
        tmp = WORK / f"_{key}.png"
        tmp.write_bytes(blob_)
        out[key] = prep(tmp, f"tpl_{key}.jpg", w, crop, q)
        tmp.unlink()
    return out


# --------------------------------------------------------------------------- charts (SVG, 1:1 with the page)


def svg_open(w: int, h: int, cls: str = "") -> str:
    return f'<svg class="{cls}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'


ARROW_DEFS = """<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,0 L10,5 L0,10 z" fill="#555B66"/></marker>
<marker id="ahk" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0,0 L10,5 L0,10 z" fill="#0F1016"/></marker></defs>"""


def chart_gap(tk: Tokens) -> str:
    rows = tk.value("DECK_GAP_CI") or []
    gaps = {g["setting"]: g["gap"] for g in tk.value("GAP_BY_MODEL") or []}  # the file's own gap, not a subtraction
    w, h, x0, y0, y1 = 500, 282, 46, 26, 236
    ph_ = y1 - y0
    out = [svg_open(w, h, "chart")]
    for v in (0, 25, 50, 75, 100):
        y = y1 - ph_ * v / 100
        out.append(f'<line x1="{x0}" x2="{w - 4}" y1="{y:.1f}" y2="{y:.1f}" stroke="#E3E7ED" stroke-width="1"/>')
        out.append(f'<text x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end" class="ax" data-small="1">{v}%</text>')
    gw = (w - x0 - 10) / max(1, len(rows))
    bw = 40
    for i, r in enumerate(rows):
        cx = x0 + gw * i + gw / 2
        for j, (key, colour) in enumerate((("agree", "#2A78D6"), ("conflict", "#EB6834"))):
            v, ci = r[key], r[f"{key}_ci95"]
            x = cx - bw - 3 + j * (bw + 6)
            y = y1 - ph_ * v / 100
            out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{y1 - y:.1f}" fill="{colour}" rx="2"/>')
            lo, hi = (y1 - ph_ * c / 100 for c in ci)
            out.append(f'<line x1="{x + bw / 2:.1f}" x2="{x + bw / 2:.1f}" y1="{lo:.1f}" y2="{hi:.1f}" stroke="#0F1016" stroke-width="1.3"/>')
            out.append(f'<text x="{x + bw / 2:.1f}" y="{y1 - 8:.1f}" text-anchor="middle" class="val in">{v}%</text>')
        top = y1 - ph_ * max(r["agree_ci95"][1], r["conflict_ci95"][1]) / 100
        out.append(f'<text x="{cx:.1f}" y="{top - 10:.1f}" text-anchor="middle" class="gap">−{gaps.get(r["setting"], "?")}</text>')
        label = r["label"].replace(", thinking harder", "")
        out.append(f'<text x="{cx:.1f}" y="{y1 + 20}" text-anchor="middle" class="lab">{html.escape(label)}</text>')
        if "thinking harder" in r["label"]:
            out.append(f'<text x="{cx:.1f}" y="{y1 + 38}" text-anchor="middle" class="lab">thinking harder</text>')
    out.append("</svg>")
    return "".join(out)


def chart_families(tk: Tokens, names: dict[str, str]) -> str:
    acc = tk.value("DECK_ACC_BY_FAMILY") or {}
    key = "claude-opus-5-5"
    rows = sorted(((names[f], acc[f][key], f) for f in acc), key=lambda r: -r[1])
    strong = {f for _, _, f in rows[:2]}
    robot = {"nearest_to_gripper", "distance", "occlusion"}
    w, row_h, lx, bx, bmax = 540, 25, 196, 204, 268
    h = int(row_h * len(rows)) + 26
    out = [svg_open(w, h, "chart")]
    for v in (0, 50, 100):
        x = bx + bmax * v / 100
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="0" y2="{h - 22}" stroke="#E3E7ED" stroke-width="1"/>')
        out.append(f'<text x="{x:.1f}" y="{h - 6}" text-anchor="middle" class="ax" data-small="1">{v}%</text>')
    for i, (name, v, fam) in enumerate(rows):
        y = i * row_h + 4
        colour = GOOD if fam in strong else INK if fam in robot else PALE
        weight = ' font-weight="600"' if fam in strong | robot else ""
        out.append(f'<text x="{lx}" y="{y + 15}" text-anchor="end" class="lab"{weight}>{html.escape(name)}</text>')
        out.append(f'<rect x="{bx}" y="{y + 2}" width="{bmax * v / 100:.1f}" height="{row_h - 9}" fill="{colour}" rx="2"/>')
        out.append(f'<text x="{bx + bmax * v / 100 + 6:.1f}" y="{y + 15}" class="val"{weight}>{v}%</text>')
    out.append("</svg>")
    return "".join(out)


def chart_yield(tk: Tokens) -> str:
    rows = [("Random scenes (v1)", tk.value("YIELD_V1"), PALE, "YIELD_V1"),
            ("Hunted scenes", tk.value("YIELD_HARD"), SLATE, "YIELD_HARD")]  # fmt: skip
    w, lx, bx, bmax, top = 420, 150, 160, 205, 5.0
    out = [svg_open(w, 112, "chart")]
    for i, (label, v, colour, key) in enumerate(rows):
        y = i * 56
        out.append(f'<text x="{lx}" y="{y + 28}" text-anchor="end" class="lab">{label}</text>')
        out.append(f'<rect x="{bx}" y="{y + 6}" width="{bmax * (v or 0) / top:.1f}" height="34" fill="{colour}" rx="3"/>')
        out.append(f'<text x="{bx + bmax * (v or 0) / top + 8:.1f}" y="{y + 31}" class="gap">{html.escape(tk.text(key) or "")}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_prediction(tk: Tokens) -> str:
    """Per setting: the predicted interval (grey band) and prediction (tall slate tick), the observed
    accuracy (ink dot, ringed white so a tick under it still shows), and both values written out."""
    rows = tk.value("HUNT_PREDICTION") or []
    w, lx, ax0, ax1, lo, hi = 430, 92, 102, 282, 0, 70
    top, rh = 30, 40
    h = top + rh * len(rows) + 22
    cp, co = 330, 398  # the two value columns

    def X(v: float) -> float:
        return ax0 + (ax1 - ax0) * (v - lo) / (hi - lo)

    out = [svg_open(w, h, "chart")]
    out.append(f'<text x="{cp}" y="14" text-anchor="middle" class="ax" data-small="1">predicted</text>')
    out.append(f'<text x="{co}" y="14" text-anchor="middle" class="ax" data-small="1">observed</text>')
    for v in (0, 20, 40, 60):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{top - 8}" y2="{h - 22}" stroke="#E3E7ED"/>')
        out.append(f'<text x="{X(v):.1f}" y="{h - 6}" text-anchor="middle" class="ax" data-small="1">{v}%</text>')
    for i, r in enumerate(rows):
        y = top + i * rh + 12
        out.append(f'<text x="{lx}" y="{y + 5}" text-anchor="end" class="lab">{html.escape(r["label"])}</text>')
        c0, c1 = r["predicted_ci95"]
        out.append(f'<rect x="{X(c0):.1f}" y="{y - 8}" width="{X(c1) - X(c0):.1f}" height="16" fill="#D5DAE1" rx="3"/>')
        out.append(f'<line x1="{X(r["predicted"]):.1f}" x2="{X(r["predicted"]):.1f}" y1="{y - 14}" y2="{y + 14}" stroke="{SLATE}" stroke-width="3"/>')
        out.append(f'<circle cx="{X(r["observed"]):.1f}" cy="{y}" r="5" fill="{INK}" stroke="#fff" stroke-width="1.5"/>')
        out.append(f'<text x="{cp}" y="{y + 6}" text-anchor="middle" class="val">{r["predicted"]}%</text>')
        out.append(f'<text x="{co}" y="{y + 6}" text-anchor="middle" class="val" font-weight="600">{r["observed"]}%</text>')
    out.append("</svg>")
    return "".join(out)


def chart_costs(tk: Tokens) -> str:
    sweep = tk.value("DECK_SWEEP_COST") or {}
    rows = [(f"v1, {v['label']}", v["usd"]) for v in sweep.values()]
    rows += [("Twins, every setting", tk.value("DECK_TWIN_COST")), ("Hunted split, three settings", tk.value("DECK_HUNT_COST"))]
    top = max([v or 0 for _, v in rows] + [1])
    w, lx, bx, bmax, rh = 470, 214, 222, 176, 30
    out = [svg_open(w, rh * len(rows) + 4, "chart")]
    for i, (label, v) in enumerate(rows):
        y = i * rh
        out.append(f'<text x="{lx}" y="{y + 19}" text-anchor="end" class="lab">{html.escape(label)}</text>')
        out.append(f'<rect x="{bx}" y="{y + 5}" width="{max(2, bmax * (v or 0) / top):.1f}" height="19" fill="{SLATE}" rx="2"/>')
        out.append(f'<text x="{bx + max(2, bmax * (v or 0) / top) + 7:.1f}" y="{y + 19}" class="val">${(v or 0):.2f}</text>')
    out.append("</svg>")
    return "".join(out)


def qr_svg(url: str, size: int) -> str:
    import qrcode

    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
    q.add_data(url)
    q.make(fit=True)
    m = q.get_matrix()
    n = len(m)
    d = "".join(f"M{x},{y}h1v1h-1z" for y, row in enumerate(m) for x, on in enumerate(row) if on)
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {n} {n}" shape-rendering="crispEdges" '
            f'xmlns="http://www.w3.org/2000/svg"><path d="{d}" fill="#0F1016"/></svg>')  # fmt: skip


# --------------------------------------------------------------------------- the deck


class Deck:
    def __init__(self, tk: Tokens, docker: bool) -> None:
        self.tk = tk
        self.t = make_t(tk)
        self.docker = docker
        self.pages: list[str] = []
        self.meta: list[dict[str, Any]] = []  # per page: section index, kicker, title, notes
        story = ROOT / "web/content/story"
        self.kinds = dict(zip(FAMILY_ORDER, json.loads((story / "ch3.json").read_text())["controls"]["ch3.kind"]["names"], strict=True))
        self.checks = json.loads((story / "ch4.json").read_text())["controls"]["ch4.check"]["checks"]
        self.img: dict[str, str] = {}

    # ---- frames

    def content(self, section: int, kicker: str, tag: str, title: str, body: str, source: str = "", notes: str = "") -> None:
        n = len(self.pages) + 1
        t = self.t
        self.pages.append(f"""
<section class="page content" id="p{n}">
  <img class="hdr" src="{self.img['header']}" alt="">
  <div class="frame">
    <div class="top"><span class="kick" data-small="1">{html.escape(kicker)}</span><span class="tag" data-small="1">{html.escape(tag)}</span></div>
    <h2 class="title">{t(title)}</h2>
    <div class="body">{body}</div>
    <div class="foot" data-small="1"><span class="src">{source}</span><span class="pno">{n}</span></div>
  </div>
  <div class="bar"></div>
</section>""")
        self.meta.append({"page": n, "section": section, "kicker": kicker, "tag": tag, "title": plain(self.tk, title), "notes": notes})

    def funnel(self) -> str:
        """v1's funnel. The twins join from the side (they are added, never kept back), so it never
        reads as the funnel growing; the last step says what the balance dropped."""
        tk, t = self.tk, self.t
        top = tk.value("CANDIDATES") or 1

        def pct(key: str) -> float:
            return 100 * (tk.value(key) or 0) / top

        def row(bar: str, label: str, cls: str = "") -> str:
            return f'<div class="frow {cls}"><div class="fbar">{bar}</div><div class="flab">{label}</div></div>'

        def fill(key: str, colour: str) -> str:
            return f'<span class="fb" style="width:{max(pct(key), 22):.1f}%;background:{colour}">{t("{{" + key + "}}")}</span>'

        return '<div class="fun">' + "".join([
            row(fill("CANDIDATES", SLATE), "candidate questions"),
            row(fill("REACHED_GATES", SLATE), "reached the checks"),
            row(fill("PASSED_GATES", SLATE), "passed the checks"),
            row(f'<span class="fghost" style="width:{pct("PASSED_GATES"):.1f}%"></span><span class="fplus" style="width:{pct("TWIN_TASKS"):.1f}%"></span>',
                t("**+{{TWIN_TASKS}} twin tasks** added: one object moved, and the answer changed"), "twin"),
            row(fill("SHIPPED", INK), t("shipped, after {{HOOD_G5_DROPPED}} were dropped to balance the answers")),
        ]) + "</div>"  # fmt: skip

    # ---- slides

    def build(self) -> str:
        self.img.update(template_images())
        for name, w in (("trap_front.jpg", 440), ("known_front.jpg", 280), ("hard_case.jpg", 280), ("real_photo.jpg", 350),
                        ("real_twin.jpg", 350), ("cam_overhead.jpg", 172), ("cam_front.jpg", 172), ("cam_gripper.jpg", 172),
                        ("dial_clean.jpg", 126), ("dial_mild.jpg", 126), ("dial_harsh.jpg", 126), ("dial_cctv.jpg", 126),
                        ("screen_explore.jpg", 276), ("screen_judges.jpg", 276), ("screen_report.jpg", 276)):  # fmt: skip
            self.img[name] = prep(SRC / name, name, w)
        self.img["ch1.jpg"] = prep(MEDIA / "site/ch1.jpg", "ch1.jpg", 276)
        for fn in (self.title_card, self.trap, self.numbers, self.differ, self.usp, self.proven, self.variation,
                   self.hunt, self.real, self.flow, self.screens, self.architecture, self.technologies, self.cost,
                   self.evaluation, self.strengths, self.repeatable, self.guide, self.thanks):  # fmt: skip
            fn()
        return self.html()

    def title_card(self) -> None:
        t = self.t
        self.pages.append(f"""
<section class="page card" id="p1">
  <img class="full" src="{self.img['title']}" alt="Innodata AI Hackathon">
  <div class="field" style="top:345px">Team Name : <b>{TEAM}</b></div>
  <div class="field" style="top:395px">Team Leader Name : <b>{LEADER}</b></div>
  <div class="field" style="top:445px">Problem Statement : <b>{PROBLEM}</b></div>
  <div class="tc-right">
    <div class="tc-name">Visual Task Factory</div>
    <div class="tc-line">{t("Fresh 3D robot-workcell scenes, the spatial questions a robot must get right, and answers proven from the scene itself, with no AI in the checking.")}</div>
    <div class="tc-url">{a(SITE, "vtf-task-explorer.vercel.app")}</div>
  </div>
  <div class="bar"></div>
</section>""")
        self.meta.append({"page": 1, "section": 0, "kicker": "Title card", "tag": "", "title": f"Team Name : {TEAM}; Team Leader Name : {LEADER}; Problem Statement : {PROBLEM}",
                          "notes": "We are Zugzwang, and this is Visual Task Factory. It makes fresh 3D robot-workcell tests whose answers are proven from the scene itself, and everything I show is live at vtf-task-explorer.vercel.app."})  # fmt: skip

    def trap(self) -> None:
        t, tk = self.t, self.tk
        trap = tk.value("B_TRAP") or {}
        W, H = 440, 330
        tip = trap.get("tip_uv", [0.42, 0.31])
        marks = {m["role"]: m for m in trap.get("marks", [])}
        jug, box = marks.get("truth", {"uv": [0.58, 0.5]})["uv"], marks.get("shortcut", {"uv": [0.36, 0.42]})["uv"]
        overlay = (f'{svg_open(W, H, "ov")}'
                   f'<line x1="{tip[0] * W:.1f}" y1="{tip[1] * H:.1f}" x2="{jug[0] * W:.1f}" y2="{jug[1] * H:.1f}" stroke="#2A78D6" stroke-width="2.5" stroke-dasharray="6 4"/>'
                   f'<line x1="{tip[0] * W:.1f}" y1="{tip[1] * H:.1f}" x2="{box[0] * W:.1f}" y2="{box[1] * H:.1f}" stroke="#EB6834" stroke-width="2.5" stroke-dasharray="6 4"/>'
                   f'<circle cx="{tip[0] * W:.1f}" cy="{tip[1] * H:.1f}" r="7" fill="#fff" stroke="#0F1016" stroke-width="2.5"/></svg>')  # fmt: skip
        body = f"""
<div class="trap">
  <div class="pic" style="width:{W}px;height:{H}px">
    <img src="{self.img['trap_front.jpg']}" width="{W}" height="{H}" alt="The trap: the box looks nearest the gripper in the picture; the jug is nearest in 3D">
    {overlay}
    <div class="ask">Robot asks: “{t("{{B_TRAP}}")}”</div>
    <div class="pill tip" data-small="1" style="left:{tip[0] * W + 14:.0f}px;top:{tip[1] * H - 30:.0f}px">gripper tip</div>
    <div class="pill truthbg" style="right:8px;top:{jug[1] * H + 56:.0f}px">jug · {t("{{B_TRAP_TRUTH_CM}}")} cm in 3D · the truth</div>
    <div class="pill shortbg" style="left:8px;top:{box[1] * H + 44:.0f}px">box · {t("{{B_TRAP_SHORTCUT_CM}}")} cm · looks nearest</div>
  </div>
  <div class="side">
    <p class="lead">{t("All {{B_TRAP_TOOK_SHORTCUT}} Claude settings we tested answered ~~box~~.")}</p>
    <p class="lead2">{t("In the flat picture the box looks nearest. In 3D the ^^jug^^ is nearer: {{B_TRAP_TRUTH_CM}} cm from the gripper's tip, against {{B_TRAP_SHORTCUT_CM}} cm for the box.")}</p>
    <p class="lead2">A robot that trusts the picture grasps the wrong object.</p>
  </div>
</div>"""
        self.content(1, SECTIONS[0], C_T2_PROBLEM, "A robot acts on what a vision model sees, and the model is wrong in a predictable way",
                     body,
                     f"Frozen dataset v1, task {html.escape(trap.get('task_id', ''))}, front camera. Blue: the true answer. Orange: the flat-picture answer. Explore it: " + a(SITE + "/explore/?view=gallery", "the conflict gallery"),
                     "A robot asks which object is nearest its gripper; in the picture the box looks nearest, but in 3D the jug is, {{B_TRAP_TRUTH_CM}} cm against {{B_TRAP_SHORTCUT_CM}} cm. All {{B_TRAP_SETTINGS}} Claude settings we tested said box, and a robot that trusts them grasps the wrong object.")  # fmt: skip

    def numbers(self) -> None:
        t = self.t
        tiles = [
            ("", "{{SHIPPED}}", "tasks in frozen dataset v1, each answer computed from its 3D scene and proven by model-free checks", SLATE),
            ("about", "{{GAP_ABOUT}} points", "lost by every Claude model we tested when the flat picture misleads", SHORT),
            ("", "{{WRONG_GRASP_RANGE}}", "wrong grasps in every hundred picks, for a robot sent to pick the object nearest its gripper, acting on those answers", SHORT),
            ("", "{{HUNT_YIELD}}×", "as many traps per scene when the factory hunts for them, with the result predicted first", INK),
        ]  # fmt: skip
        cells = "".join(f'<div class="tile" style="border-color:{c}"><div class="big">{f"<span class=pre>{p}</span> " if p else ""}{t(n)}</div><div class="what">{t(w)}</div></div>' for p, n, w, c in tiles)
        body = f'<div class="tiles">{cells}</div><p class="note">Every number on these slides is read from the repository’s own files.</p>'
        self.content(1, SECTIONS[0], C_T2_FIND, "We built a factory of fresh 3D tests with proven answers", body,
                     blob("docs/reports/v1/findings.md") + " · " + blob("docs/reports/improvements/robot_cost.md") + " · " + blob("docs/reports/improvements/hunt.md"),
                     "We didn't find one trick question; we built a factory that makes them, {{SHIPPED}} tasks in the frozen dataset. Every Claude model we tested loses about {{GAP_ABOUT}} points when the flat picture misleads; for a robot sent to pick the object nearest its gripper, that is {{WRONG_GRASP_RANGE}} wrong grasps in every hundred picks. And the factory can hunt for {{HUNT_YIELD}} times as many such traps.")  # fmt: skip

    def differ(self) -> None:
        t = self.t
        rows = [
            ("Image", "Charts, documents and diagrams", "A 3D world we fully know, seen by {{CAMERAS}} robot cameras"),
            ("Truth", "Depth, distance, hiding and reach can’t be measured", "All exact, computed from the physics-settled scene"),
            ("Checking", "By metadata, or by another model", "Proven twice without AI: from the scene and from the pixels"),
            ("Variation", "Swap a colour or a word", "Clutter, stacks, containers, hiding, camera quality, viewpoint"),
            ("Realism", "Synthetic only", "Real objects on a printed mat, photographed, with exact answers"),
        ]  # fmt: skip
        trs = "".join(f"<tr><th>{h}</th><td>{t(x)}</td><td>{t(y)}</td></tr>" for h, x, y in rows)
        body = f"""<table class="cmp"><thead><tr><th></th><th>Most entries (2D)</th><th>This factory (3D robot workcell)</th></tr></thead><tbody>{trs}</tbody></table>
<p class="note">Prior art, plainly: CLEVR rendered 3D toy shapes with program answers. We aim the idea at robots: real objects, robot cameras, robot questions, real photos.</p>"""
        self.content(2, OPP_DIFF, C_TASK, "One dimension further than 2D entries", body,
                     blob("docs/TECHNICAL_EXPLANATION.md") + " · " + blob("docs/DEMO_STORY.md", "DEMO_STORY.md (the comparison)") + " · " + blob("spec/families.md", "families.md (how each answer is computed)"),
                     "Most entries generate flat images like charts and documents, where depth, distance and hiding can't be measured. We generate a 3D world we fully know, so every spatial answer is exact and checked twice without AI.")  # fmt: skip

    def usp(self) -> None:
        t = self.t
        cols = [
            ("known_front.jpg", "Exact truth, no AI in the answer path", "Every answer is computed from the scene file; the picture is drawn from the same file."),
            ("hard_case.jpg", "Failures on demand, predicted first", "It hunts for scenes that fool the flat picture: {{HUNT_YIELD}}× the traps, accuracy predicted before the first render."),
            ("real_photo.jpg", "Real photos with exact answers", "Real objects on a printed mat, photographed, and the scene rebuilt where they stand."),
        ]  # fmt: skip
        # the hunted case's two outlines, labelled the way slide 2 labels the trap (docs/slides/src/hard_case.json)
        hc = json.loads((SRC / "hard_case.json").read_text())
        W, H = 280, 176
        tr, sh, tip = hc["truth"], hc["shortcut"], hc["tip_uv"]
        labels = (f'{svg_open(W, H, "ov")}<circle cx="{tip[0] * W:.1f}" cy="{tip[1] * H:.1f}" r="5" fill="#fff" stroke="{INK}" stroke-width="2"/></svg>'
                  f'<div class="pill sm shortbg" data-small="1" style="right:{W - sh["uv"][0] * W - 6:.0f}px;top:{sh["top_v"] * H - 28:.0f}px">{html.escape(sh["name"])} · looks nearest</div>'
                  f'<div class="pill sm truthbg" data-small="1" style="left:{tr["uv"][0] * W - 10:.0f}px;top:{tr["bottom_v"] * H + 6:.0f}px">{html.escape(tr["name"])} · the truth</div>')  # fmt: skip
        cells = "".join(f'<div class="col3"><div class="pic">{f"<img src=\"{self.img[i]}\" alt=\"\">"}{labels if i == "hard_case.jpg" else ""}</div><h3>{t(h)}</h3><p>{t(p)}</p></div>' for i, h, p in cols)
        body = f'<div class="cols3">{cells}</div><p class="usp">The USP: a test no model can have memorised, with an answer key nobody has to trust.</p>'
        self.content(2, OPP_USP, C_TASK, "Three things only a 3D factory can do", body,
                     "Left: what the camera sees, and what the factory knows (every object’s outline). Middle: a hunted trap that all three settings asked got wrong (" + html.escape(hc["task_id"]) + ", overhead camera). Right: the real photo.",
                     "Three things only a 3D factory can do: exact truth with no AI in the answer path, failures on demand with the result predicted first, and real photos with exact answers. That makes a test no model can have memorised, with an answer key nobody has to trust.")  # fmt: skip

    def proven(self) -> None:
        t = self.t
        # the site's seven checks, made exact for a slide read alone: G1 to G4 and G7 run on every
        # task, G5 across the dataset (answer balance; a no-image baseline only measures), G6 on a sample
        items = list(self.checks)
        assert len(items) == 7, items
        items[4] = "Answers are balanced so guessing fails; a no-image baseline stays below chance."
        items[5] = items[5].rstrip(".") + " (on a sample)."
        checks = "".join(f"<li>{html.escape(c)}</li>" for c in items)
        body = f"""<div class="proven">
  <div class="left"><p class="cap">From candidate questions to shipped tasks; every drop logged with its reason</p>{self.funnel()}</div>
  <div class="right">
    <p class="cap">The checks, none of them an AI</p><ol class="checks">{checks}</ol>
    <div class="res"><b>Validation matrix.</b> {t("Answering nothing scores nothing and the answer key scores full marks, on every kind of question in all {{MATRIX_SETS}} sets ({{MATRIX_TASKS}} tasks): v1, the hunted split, the real photo, its render, the quickstart.")}</div>
    <div class="res"><b>Mutation testing.</b> {t("Broken answers, tasks and programs: {{MUT_ANSWERS_CAUGHT}} of {{MUT_ANSWERS_MADE}}, {{MUT_TASKS_CAUGHT}} of {{MUT_TASKS_MADE}}, {{MUT_PROGRAMS_CAUGHT}} of {{MUT_PROGRAMS_MADE}} caught; every survivor named.")}</div>
  </div>
</div>"""
        self.content(3, SECTIONS[2], C_VALID, "Every answer is proven twice, with no AI in the checking", body,
                     blob("docs/VALIDATION.md") + " · " + blob("docs/reports/validation_matrix.md") + " · " + blob("docs/reports/mutation.md"),
                     "Of {{CANDIDATES}} candidate questions, {{SHIPPED}} shipped, and every drop is logged with its reason; each answer is computed from the scene and again from the picture's own pixels. We also tested the tests: the validation matrix, and {{MUT_MADE}} deliberately broken answers, tasks and programs, of which {{MUT_CAUGHT}} were caught.")  # fmt: skip

    def variation(self) -> None:
        t, i = self.t, self.img
        cams = "".join(f'<figure><img src="{i[f"cam_{c}.jpg"]}" alt=""><figcaption>{lab}</figcaption></figure>' for c, lab in (("overhead", "Overhead"), ("front", "Front"), ("gripper", "Gripper")))
        dials = "".join(f'<figure><img src="{i[f"dial_{c}.jpg"]}" alt=""><figcaption>{lab}</figcaption></figure>' for c, lab in (("clean", "Clean"), ("mild", "Mild"), ("harsh", "Harsh"), ("cctv", "Security camera")))
        kinds = "".join(f"<li>{html.escape(self.kinds[f])}</li>" for f in FAMILY_ORDER)
        body = f"""<div class="var">
  <div class="left"><p class="cap">{t("One scene, {{CAMERAS}} robot cameras")}</p><div class="row3">{cams}</div>
    <p class="cap">{t("The same view, {{DECK_CAMERA_QUALITY_N}} camera qualities")}</p><div class="row4">{dials}</div></div>
  <div class="right"><p class="cap">{t("{{FAMILIES}} kinds of question")}</p><ul class="kinds">{kinds}</ul>
    <p class="body2">{t("Dials: {{DECK_OBJECTS_RANGE}} of {{DECK_ASSETS}} everyday objects, stacks, containers, look-alikes, {{DECK_LIGHTING_N}} lighting setups. They move the models: hidden evidence costs {{HIDDEN_COST}} points, a harsh camera {{HARSH_COST}}.")}</p></div>
</div>"""
        self.content(3, SECTIONS[2], C_TASK, "Variation in what is tested, not in the colours", body,
                     blob("recipes/v1.yaml") + " · " + blob("spec/families.md") + " · " + blob("docs/reports/v1/findings.md", "findings.md (breaking points)"),
                     "The variation changes what is tested: {{FAMILIES}} kinds of question, {{CAMERAS}} robot cameras, clutter, hiding, lighting and camera quality. And the dials matter: hidden evidence costs the models {{HIDDEN_COST}} points, and a harsh camera {{HARSH_COST}}.")  # fmt: skip

    def hunt(self) -> None:
        t = self.t
        body = f"""<div class="flowline"><span class="n">{t("{{HUNT_CANDIDATES}}")}</span> candidate scenes, screened by geometry alone <span class="arr">{svg_arrow()}</span> <span class="n">{t("{{HUNT_KEPT}}")}</span> kept, the richest in traps <span class="arr">{svg_arrow()}</span> <span class="n">{t("{{HUNT_SHIPPED}}")}</span> tasks shipped</div>
<div class="hunt">
  <div class="left">
    <p class="cap">Trap tasks per rendered scene</p>{chart_yield(self.tk)}
    <p class="body2">{t("No model’s answer is read to choose a scene. On the nearest-to-the-gripper traps alone, the models are right only {{HUNT_NTG_RANGE}} of the time.")}</p>
  </div>
  <div class="right">
    <p class="cap">Accuracy on the hunted traps, all kinds <span class="key k1"></span>predicted interval</p>
    {chart_prediction(self.tk)}
    <p class="body2">{t("The hunted split was asked of {{HUNT_SETTINGS}} of the {{V1_SETTINGS}} Claude settings. Prediction committed at {{PREDICTION_COMMITTED}} on {{HUNT_DATE}}, {{HOOD_PREDICTION_LEAD_S}} seconds before the first render batch; each setting landed inside it.")}</p>
  </div>
</div>"""
        self.content(3, SECTIONS[2], C_TASK, "It hunts for failures, and we predicted the result first", body,
                     blob("docs/reports/improvements/hunt.md") + " · prediction: " + blob("docs/reports/improvements/hunt_prediction.json", "hunt_prediction.json") + " (commit " + html.escape(self.tk.text("HOOD_PREDICTION_COMMIT") or "") + ")",
                     "Hunt mode screened {{HUNT_CANDIDATES}} candidate scenes by geometry alone and kept the {{HUNT_KEPT}} richest in traps, {{HUNT_YIELD}} times as many per scene as random. We committed our prediction of each model's accuracy before the first render, and each of the {{HUNT_SETTINGS}} settings we asked landed inside it.")  # fmt: skip

    def real(self) -> None:
        t, i = self.t, self.img
        body = f"""<div class="real">
  <div class="left"><div class="pair">
    <figure><img src="{i['real_photo.jpg']}" alt=""><figcaption>The phone photo</figcaption></figure>
    <figure><img src="{i['real_twin.jpg']}" alt=""><figcaption>Its 3D copy, rebuilt as placed</figcaption></figure></div>
    <p class="body2">Real objects on a printed mat. Its markers place the camera; each object is measured where it really stands, so the photo has exact answers.</p></div>
  <div class="right">
    <div class="big">{t("{{REAL_PHOTO_RIGHT}}")}</div><p class="what">{t("answers right on the photo, across the Claude settings we tested ({{REAL_RENDER_RIGHT}} on its renders)")}</p>
    <div class="refused"><b>The refused question.</b> {t("The real tape is {{REAL_TAPE}} cm and the gap {{REAL_GAP}} cm: {{REAL_SPARE}} cm to spare, short of the {{REAL_YES_NEEDS}} cm a clear yes needs, so the factory refuses the question.")}</div>
  </div>
</div>"""
        self.content(3, SECTIONS[2], C_TASK, "It holds on a real table, and says so when it can’t be sure", body,
                     blob("docs/twins/real_h1.md") + " · in the Explorer: " + a(SITE + "/explore/?pack=real", "the real photo"),
                     "We put real objects on a printed mat, photographed them and rebuilt the scene where they really stood, so the photo has exact answers; the Claude settings we tested got {{REAL_PHOTO_RIGHT}} answers right on it. Where the real tape left too little room to be sure, the factory refused to ask, which is the point.")  # fmt: skip

    def flow(self) -> None:
        t = self.t
        steps = [
            ("Recipe and seed", "What a scene may hold, and one number that fixes every draw"),
            ("Scene file", "Every object’s shape, size and position: the truth"),
            ("Settle and photograph", "Physics drops the objects; Blender renders {{CAMERAS}} cameras"),
            ("Question and answer", "A program asks it and computes the answer from the scene file"),
            ("The checks", "Recomputed from pixels, visible, one clear answer, same every time"),
            ("Task package", "Image, question, answer and evidence; its ID is a content hash"),
            ("Model answers", "Claude answers from the image; a typed checker scores it"),
            ("Finding", "Accuracy with intervals, robot cost, the Explorer and the dataset"),
        ]  # fmt: skip
        boxes = "".join(f'<div class="step{" hot" if k in (1, 4) else ""}"><span class="sn">{k + 1}</span><h3>{h}</h3><p>{t(p)}</p></div>' for k, (h, p) in enumerate(steps))
        bw, gx, bh, gy = (884 - 3 * 30) / 4, 30, 122, 46
        arrows = []
        for r in range(2):
            for c in range(3):
                x = c * (bw + gx) + bw + 4
                y = r * (bh + gy) + bh / 2
                arrows.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + gx - 8:.1f}" y2="{y:.1f}" stroke="#555B66" stroke-width="2" marker-end="url(#ah)"/>')
        x4, x5 = 3 * (bw + gx) + bw / 2, bw / 2
        ym = bh + gy / 2
        arrows.append(f'<path d="M{x4:.1f},{bh + 4} V{ym:.1f} H{x5:.1f} V{bh + gy - 4}" fill="none" stroke="#555B66" stroke-width="2" marker-end="url(#ah)"/>')
        svg = f'{svg_open(884, int(2 * bh + gy), "ov")}{ARROW_DEFS}{"".join(arrows)}</svg>'
        body = f'<div class="flow">{boxes}{svg}</div><p class="note">{t("One example: the jug and the box of slide 2 went through every step. Each of the {{SHIPPED}} shipped tasks went through every step up to its package, and {{TASKS_PER_MODEL}} of them were put to every model.")}</p>'
        self.content(4, SECTIONS[3], C_IMPL, "One task’s life, from seed to finding", body,
                     blob("docs/ARCHITECTURE.md") + " · " + blob("docs/WALKTHROUGH.md"),
                     "Each task starts as a recipe and a seed, becomes a scene file, is settled and photographed, gets a question whose answer is computed from that file, and must pass the checks on its picture and answer. Then the models answer it ({{TASKS_PER_MODEL}} of the v1 tasks, the same for every model), a typed checker scores them, and that becomes the finding.")  # fmt: skip

    def screens(self) -> None:
        i = self.img
        shots = [("ch1.jpg", "The guided tour", SITE, "vtf-task-explorer.vercel.app"),
                 ("screen_explore.jpg", "The Explorer", SITE + "/explore/", "…/explore/: {{EXPLORER_TASKS}} tasks from {{EXPLORER_SCENES}} scenes, in 3D"),
                 ("screen_judges.jpg", "For judges", SITE + "/judges/", "…/judges/: every ask, with its proof"),
                 ("screen_report.jpg", "The dataset report", SITE + "/report/", "…/report/: the dataset in numbers")]  # fmt: skip
        cells = "".join(f'<figure>{a(u, f"<img src=\"{i[s]}\" alt=\"\">")}<figcaption>{h}</figcaption></figure>' for s, h, u, _ in shots)
        links = "".join(f"<li>{a(u, self.t(lab))}</li>" for _, _, u, lab in shots)
        links += f"<li>{a(HF, self.t('Hugging Face: all {{SHIPPED}} tasks'))}</li>"
        body = f"""<div class="screens"><div class="grid">{cells}</div>
<div class="side"><p class="lead2">All live now, with no login.</p><ul class="plain links">{links}</ul>
<p class="body2">In the Explorer, turn any scene in 3D, switch cameras, and see every model’s answer beside the truth.</p></div></div>"""
        self.content(5, SECTIONS[4], C_IMPL, "Not a mock-up: it is live", body,
                     "Screens taken from the live site. The dataset: " + a(HF, "huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory"),
                     "This is not a mock-up: the guided tour, the Explorer, the judges' page and the dataset report are all live. In the Explorer you can turn any scene in 3D and see every model's answer beside the truth.")  # fmt: skip

    def architecture(self) -> None:
        t = self.t

        def box(x, y, w, h, head, sub, count="", hot=False):
            cls = "abox hot" if hot else "abox"
            c = f'<div class="cnt" data-small="1">{t(count)}</div>' if count else ""
            return f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><h3>{head}</h3><p data-small="1">{t(sub)}</p>{c}</div>'

        # three rows: the truth and the two routes out of it, the programs, then the outputs
        ya, yb, yc, h = 0, 118, 236, 90
        boxes = [
            box(0, ya, 112, h, "Recipe, seed", "recipes/*.yaml"),
            box(136, ya, 124, h, "Sampler", "seeded; vtf.scene", "{{V1_GENERATED}} scenes; {{V1_SCENES}} in v1"),
            box(284, ya, 142, h, "Scene file", "scene.json: every object, pose, camera. The truth", hot=True),
            box(452, ya, 198, h, "Blender 5.3, own process", "settle; image, object index, depth and masks per camera", "{{HOOD_SCENES_VALIDATED}} scenes validated"),
            box(452, yb, 198, h, "Typed programs (G1)", "{{FAMILIES}} families; G1: the answer is the program’s output on the scene file", "{{CANDIDATES}} candidate questions"),
            box(712, ya, 172, h, "Gates G2, G3, G4, G7", "model-free: pixels agree, visible, one clear answer, same every time", "{{PASSED_GATES}} pass"),
            box(712, yc, 172, h, "Task package", "plus G6 twins, then G5 balance; ID a content hash", "{{SHIPPED}} tasks"),
            box(452, yc, 198, h, "Eval harness", "adapters, reply cache, typed scorer", "{{V1_SETTINGS}} settings × {{TASKS_PER_MODEL}} tasks"),
            box(136, yc, 290, h, "Findings · Explorer · dataset", "report with intervals, risk cards, the 3D Explorer, Hugging Face"),
        ]  # fmt: skip
        L = '<line x1="{0}" y1="{1}" x2="{2}" y2="{3}" stroke="{4}" stroke-width="2" marker-end="url(#{5})"/>'
        g, b = ("#555B66", "ah"), (INK, "ahk")
        lines = [
            L.format(113, 45, 132, 45, *g),
            L.format(261, 45, 280, 45, *g),
            L.format(427, 45, 448, 45, *b),
            f'<path d="M355,{ya + h + 1} V{yb + 45} H448" fill="none" stroke="{INK}" stroke-width="2" marker-end="url(#ahk)"/>',
            L.format(651, 45, 708, 45, *g),
            f'<path d="M651,{yb + 45} H684 V72 H708" fill="none" stroke="#555B66" stroke-width="2" marker-end="url(#ah)"/>',
            L.format(798, ya + h + 1, 798, yc - 4, *g),
            L.format(711, yc + 45, 654, yc + 45, *g),
            L.format(451, yc + 45, 430, yc + 45, *g),
        ]  # fmt: skip
        svg = f'{svg_open(884, yc + h, "ov")}{ARROW_DEFS}{"".join(lines)}<text x="806" y="{yb + 50}" class="pass" data-small="1">pass</text></svg>'
        body = f'<div class="arch">{svg}{"".join(boxes)}</div>'
        self.content(6, SECTIONS[5], C_IMPL, "The scene file is the truth: image and answer both come from it", body,
                     "G8 checks real photos against their layout. The core never imports Blender; they talk through files. Every draw is seeded. " + blob("docs/ARCHITECTURE.md"),
                     "The scene file is the truth: Blender draws it, programs ask and answer from it, and the gates compare the two without any model. The core never imports Blender and every draw is seeded, so a task ID is a content hash.")  # fmt: skip

    def technologies(self) -> None:
        rows = [
            ("Scenes and images", "Blender 5.3 (Cycles, rigid-body physics), Poly Haven CC0 models", "Photoreal and physically settled; no AI image generator anywhere"),
            ("Truth and checks", "Python 3.12, pydantic, NumPy, OpenCV (ArUco markers)", "Typed contracts; answers by program; a second computation from pixels; photo registration"),
            ("Runs anywhere", "uv (locked)" + (", Docker" if self.docker else "") + ", GitHub Actions", "One command; a clean machine rebuilds the same tasks"),
            ("Tests", "pytest, Hypothesis, mutation testing", "The checks are checked too"),
            ("Evaluation", "Anthropic Claude API with Message Batches; a typed scorer", "Batched at half price; every reply cached by task ID"),
            ("Site and data", "Next.js, React, three.js on Vercel; Hugging Face Datasets", "A sample of tasks in 3D in the Explorer; all {{SHIPPED}} tasks public on Hugging Face, CC0"),
        ]  # fmt: skip
        trs = "".join(f"<tr><th>{h}</th><td>{x}</td><td>{self.t(y)}</td></tr>" for h, x, y in rows)
        body = f"""<table class="tech"><thead><tr><th>Layer</th><th>Technology</th><th>Why</th></tr></thead><tbody>{trs}</tbody></table>
<p class="note"><b>Models evaluated:</b> Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 (effort high, and Opus also at xhigh). <b>Built with</b> Claude Code.</p>"""
        self.content(7, SECTIONS[6], C_IMPL, "What it is built with, and why", body,
                     blob("docs/TECHNICAL_EXPLANATION.md") + " · " + blob("docs/EVAL_PROTOCOL.md"),
                     "Blender for photoreal, physics-settled scenes; Python with typed contracts for the truth and the checks; " + ("uv, Docker and GitHub Actions" if self.docker else "uv and GitHub Actions") + " so it runs anywhere. We evaluated Claude Haiku, Sonnet and Opus 5.5, and built it with Claude Code.")  # fmt: skip

    def cost(self) -> None:
        t = self.t
        docker = f'<li>{t("The Docker check runs in {{DOCKER_CHECK_MIN}} minutes on a free GitHub machine.")}</li>' if self.docker else ""
        body = f"""<div class="cost">
  <div class="left"><p class="cap">To generate tasks</p><div class="big">No API key</div>
    <ul class="plain"><li>{t("One laptop (an Apple M4 Mac): fresh clone to verified tasks in {{DECK_QUICKSTART_TIME}}.")}</li>
    <li>{t("GitHub’s free machines rerun it in about {{DECK_RERUN_MIN}} minutes on {{DECK_RERUN_CORES}} CPU cores.")}</li>{docker}</ul></div>
  <div class="right"><p class="cap">To evaluate: model calls, from the repository’s records</p>{chart_costs(self.tk)}
    <p class="body2">{t("v1: each setting answered the same {{TASKS_PER_MODEL}} tasks, {{DECK_SWEEP_TOTAL}} in all, batched at half price except most of Sonnet’s, sent at the standard price.")}</p>
    <p class="body2">{t("The hunted split, batched, per task: Opus 5.5 {{DECK_PER_TASK_OPUS}}, Haiku 5.5 {{DECK_PER_TASK_HAIKU}}; its {{HUNT_SHIPPED}} tasks cost {{DECK_HUNT_COST}} for all three settings.")}</p></div>
</div>"""
        self.content(8, SECTIONS[7], C_IMPL, "Free to generate, cheap to evaluate", body,
                     blob("docs/EVAL_PROTOCOL.md", "EVAL_PROTOCOL.md (costs)") + " · " + blob("docs/reports/v1/findings.json", "findings.json (twin_flip.cost)") + " · " + blob("docs/reports/improvements/hunt.json", "hunt.json (answers.plan)") + " · " + blob("docs/reports/quickstart_check.md", "quickstart_check.md"),
                     "Generating tasks needs no API key: one laptop goes from a fresh clone to verified tasks in {{DECK_QUICKSTART_TIME}}. Evaluating is cheap: the whole v1 sweep of four settings cost {{DECK_SWEEP_TOTAL}}.")  # fmt: skip

    def evaluation(self) -> None:
        t = self.t
        body = f"""<div class="eval">
  <div class="left"><p class="cap"><span class="key kb"></span>the picture agrees with the truth <span class="key ko"></span>the picture misleads</p>{chart_gap(self.tk)}</div>
  <div class="right">
    <p class="lead2">{t("**Thinking harder doesn’t close it.** Opus at its highest effort moves the gap by {{XHIGH_GAP_POINTS}} points ({{XHIGH_GAP_CI}}).")}</p>
    <p class="lead2">{t("**For a robot** sent to pick the object nearest its gripper, acting on these answers: {{WRONG_GRASP_RANGE}} wrong grasps in every hundred picks, and {{WRONG_GRASP_TRAPS_RANGE}} in every hundred on the traps.")}</p>
    <p class="lead2">{t("**It is the picture.** Counting the four settings together, {{DECK_TRAP_TO_IMAGE}} of those wrong grasps on the traps go to the object nearest in the picture; chance would give about {{DECK_TRAP_CHANCE}}.")}</p>
  </div>
</div>"""
        self.content(9, REQ + " · Model evaluation", C_T2_FIND, "Every Claude model we tested loses about {{GAP_ABOUT}} points when the flat picture misleads", body,
                     t("Same {{TASKS_PER_MODEL}} tasks per setting, {{CONFLICT_TASKS}} where the picture misleads; bootstrap intervals over scenes. ") + blob("docs/reports/v1/findings.md", "findings.md") + " · " + blob("docs/reports/improvements/robot_cost.md", "robot_cost.md"),
                     "On the same {{TASKS_PER_MODEL}} tasks, every Claude model we tested is about {{GAP_ABOUT}} points less accurate when the flat picture misleads, and thinking harder moves the gap by {{XHIGH_GAP_POINTS}} points. For a robot sent to pick the object nearest its gripper, that is {{WRONG_GRASP_RANGE}} wrong grasps in every hundred picks.")  # fmt: skip

    def strengths(self) -> None:
        t = self.t
        body = f"""<div class="sw">
  <div class="left"><p class="cap">Opus 5.5: right answers by kind of question</p>{chart_families(self.tk, self.kinds)}</div>
  <div class="right">
    <p class="lead2"><b class="good">Strong:</b> {t("which is in front {{DECK_OPUS_FRONT_TO_BACK}}, counting {{DECK_OPUS_COUNT}}.")}</p>
    <p class="lead2">{t("**Weak where a robot needs it:** nearest to the gripper {{DECK_OPUS_NEAREST_TO_GRIPPER}}, distance {{DECK_OPUS_DISTANCE}}, hidden objects {{DECK_OPUS_OCCLUSION}}.")}</p>
    <p class="lead2">{t("**They don’t track the scene:** move one object and ask again, and both answers are right only {{TWIN_BOTH_SPAN}} of the time. A person shown the same pictures, who never saw the answers, did better: {{AUDIT_HUMAN}} against {{AUDIT_MODELS_SPAN}}.")}</p>
    <p class="limits">Limits, said once: Claude models only; one real photo; one person’s audit.</p>
  </div>
</div>"""
        self.content(9, REQ + " · Strengths and weaknesses", C_T2_FIND, "Strong on what is in front, weak where a robot needs it most", body,
                     blob("docs/reports/v1/findings.md") + " · " + blob("docs/reports/v1/human_vs_models.md") + " · " + blob("docs/reports/v1/risk_cards.md"),
                     "The models are strong on which object is in front and on counting, and weakest on what a robot needs most: nearest to the gripper, distance and hidden objects. Our limits, plainly: we tested Claude models only, on one real photo, with one person's audit, done without seeing the answers.")  # fmt: skip

    def repeatable(self) -> None:
        t, tk = self.t, self.tk
        rows = tk.value("RERUN_ROWS") or []
        trs = "".join(f'<tr><td>{html.escape(r["truth"].replace(" (decoded pixels)", ""))}</td><td class="{"ok" if r["status"] == "match" else "diff"}">{r["status"]}</td><td>{r["n"]} of {r["of"]}</td></tr>' for r in rows)
        dock_cmd = '<div class="cm" data-small="1"># with Docker and nothing else</div><div>docker build -t vtf .</div><div>docker run --rm vtf</div>' if self.docker else ""
        docker_runs = ""
        if self.docker:
            def run(key: str, label: str) -> str:
                url = tk.text(key)
                return a(url, label) if url else ph(key)

            if tk.text("DOCKER_CHECK_URL") and tk.text("DOCKER_CHECK_URL") == tk.text("DOCKER_FULL_URL"):  # one run did both
                docker_runs = (f'<li>{t("Docker: the check in {{DOCKER_CHECK_MIN}} min with networking off, the full run in {{DOCKER_FULL_MIN}} min, image {{DOCKER_IMAGE_GB}} GB")} '
                               f'({run("DOCKER_CHECK_URL", "both in one GitHub run")}).</li>')  # fmt: skip
            else:
                docker_runs = (f'<li>{t("Docker: the check in {{DOCKER_CHECK_MIN}} min with networking off")} ({run("DOCKER_CHECK_URL", "its run")}), '
                               f'{t("the full run in {{DOCKER_FULL_MIN}} min")} ({run("DOCKER_FULL_URL", "its run")}); {t("image {{DOCKER_IMAGE_GB}} GB.")}</li>')  # fmt: skip
        body = f"""<div class="rep">
  <div class="left"><div class="term"><div class="cm" data-small="1"># on a Mac or Linux, with uv and Blender</div><div>uv run vtf quickstart</div>{dock_cmd}</div>
    <ul class="plain"><li>{t("Our Mac: fresh clone to verified tasks in {{DECK_QUICKSTART_TIME}}.")}</li>
    <li>{t("GitHub’s machine: about {{DECK_RERUN_MIN}} min, no key")} ({a(tk.text("DECK_RERUN_URL") or REPO, "the run")}).</li>{docker_runs}
    <li>{t("Tests: {{TESTS_PASSED}} pass in the Docker image, with Blender and the assets; CI on every push runs the {{CI_TESTS_PASSED}} that need neither, skipping {{CI_TESTS_SKIPPED}}.")}</li></ul></div>
  <div class="right"><p class="cap">GitHub’s Linux machine against our Mac, same command</p>
    <table class="match"><tbody>{trs}</tbody></table>
    <p class="body2">Answers come from the scene file, so pixel-level differences in masks and depth never change one.</p></div>
</div>"""
        title = "One command, on our Mac, on GitHub’s machine, or in your Docker" if self.docker else "One command, on our Mac or on GitHub’s machine"
        self.content(9, REQ + " · Runnable source code", C_IMPL, title, body,
                     blob("docs/reports/improvements/rerun.md") + (" · " + blob("docs/reports/docker.md") if self.docker else "") + " · " + a(REPO + "#readme", "README quickstart"),
                     "One command runs the whole factory on a laptop" + (", GitHub's machines rerun it with identical tasks and answers, and two Docker commands run it on any machine." if self.docker else ", and GitHub's machines rerun it with identical tasks and answers.") + " Scene files, settled scenes, task IDs and answers match exactly between our Mac and GitHub.")  # fmt: skip

    def guide(self) -> None:
        tick = '<svg width="18" height="18" viewBox="0 0 18 18"><circle cx="9" cy="9" r="9" fill="#2E7D4F"/><path d="M4.6,9.4 L7.6,12.3 L13.4,5.9" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        deliver = [
            ("Runnable source code", a(REPO + "#readme", "the repository and its README")),
            ("Sample outputs", a(SITE + "/explore/", "the Explorer") + " · " + a(HF, "the dataset")),
            ("Validation evidence", blob("docs/VALIDATION_EVIDENCE.md", "VALIDATION_EVIDENCE.md")),
            ("Technical explanation", blob("docs/TECHNICAL_EXPLANATION.md", "TECHNICAL_EXPLANATION.md")),
            ("Walkthrough demo", a(SITE + "/film/", "the film") + " · " + a(SITE, "the guided tour")),
        ]  # fmt: skip
        crit = [
            (C_IMPL, (blob("docs/reports/docker.md", "Docker run") + " · " if self.docker else "") + blob("docs/reports/improvements/rerun.md", "rerun on GitHub")),
            (C_VALID, blob("docs/reports/validation_matrix.md", "validation matrix") + " · " + blob("docs/reports/mutation.md", "mutation testing")),
            (C_TASK, blob("docs/reports/v1/findings.md", "findings") + " · " + a(SITE + "/explore/?view=gallery", "conflict gallery")),
        ]  # fmt: skip
        track2 = ("Track 2: image family, problem, pipeline, outputs, strengths and weaknesses",
                  a(SITE + "/judges/", "each on the judges’ page"))  # fmt: skip
        li = "".join(f'<li>{tick}<span><b>{h}</b><br>{v}</span></li>' for h, v in deliver)
        lc = "".join(f'<li>{tick}<span><b>{h}</b><br>{v}</span></li>' for h, v in [*crit, track2])
        body = f"""<div class="guide">
  <div class="c1"><p class="cap">The five things to submit</p><ul class="ticks">{li}</ul></div>
  <div class="c2"><p class="cap">How you judge</p><ul class="ticks">{lc}</ul></div>
  <div class="c3">{a(SITE + "/judges/", qr_svg(SITE + "/judges/", 150))}<p class="qrcap" data-small="1">{a(SITE + "/judges/", "vtf-task-explorer.vercel.app/judges/")}</p><p class="body2">Each row: our answer, its proof, and how to check it yourself.</p></div>
</div>"""
        self.content(9, REQ + " · The guide, ticked", "All three criteria", "Everything your guide asks for, in one place", body,
                     "Repository: " + a(REPO, "github.com/Zugzwang-world/hrishikesh-visual-task-factory"),
                     "Every deliverable and criterion in your guide is ticked here, each with its link. Scan the code for the judges' page, where each row has its proof and a way to check it yourself.")  # fmt: skip

    def thanks(self) -> None:
        n = len(self.pages) + 1
        self.pages.append(f'<section class="page card" id="p{n}"><img class="full" src="{self.img["thanks"]}" alt="Thank you"></section>')
        self.meta.append({"page": n, "section": 10, "kicker": "Thank you", "tag": "", "title": "Thank you",
                          "notes": "Thank you. Everything is at vtf-task-explorer.vercel.app, and one command rebuilds it."})  # fmt: skip

    # ---- the document

    def html(self) -> str:
        faces = "".join(
            f'@font-face{{font-family:"{fam}";font-weight:{w};font-style:normal;src:url("{(FONTS / f).as_uri()}") format("truetype");}}'
            for fam, w, f in (("League Spartan", 400, "LeagueSpartan-Regular.ttf"), ("League Spartan", 500, "LeagueSpartan-Medium.ttf"),
                              ("League Spartan", 600, "LeagueSpartan-SemiBold.ttf"), ("League Spartan", 700, "LeagueSpartan-Bold.ttf"),
                              ("Geist Mono", 400, "GeistMono-Regular.ttf")))  # fmt: skip
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Visual Task Factory · Zugzwang</title>
<style>{faces}{CSS}</style></head><body>{"".join(self.pages)}</body></html>"""


def svg_arrow() -> str:
    return '<svg width="22" height="12" viewBox="0 0 22 12"><path d="M0,6 H17 M12,1 L18,6 L12,11" fill="none" stroke="#555B66" stroke-width="2"/></svg>'


CSS = """
@page { size: 10in 5.625in; margin: 0; }
:root { --ink:#0F1016; --grey:#555B66; --mute:#8A919C; --line:#D9DEE5; --light:#F2F4F7; --blue:#176EB8; --orange:#DC8335;
        --truth:#2A78D6; --short:#EB6834; --ph:#D93B00; --slate:#4A5466; --good:#2E7D4F; --pale:#C3CAD4; }
* { box-sizing: border-box; }
html, body { margin:0; padding:0; background:#fff; }
body { font-family:"League Spartan"; font-weight:400; color:var(--ink); -webkit-print-color-adjust:exact; print-color-adjust:exact; }
a { color:var(--blue); text-decoration:none; }
b { font-weight:600; }
b.good { color:var(--good); }
.page { position:relative; width:960px; height:540px; overflow:hidden; break-after:page; page-break-after:always; background:#fff; }
.page:last-child { break-after:auto; page-break-after:auto; }
.full { position:absolute; left:0; top:0; width:960px; height:540px; }
.hdr { position:absolute; left:0; top:0; width:960px; height:58.6px; }
.bar { position:absolute; left:-1px; top:526.5px; width:962px; height:13.5px; background:linear-gradient(45deg,#176EB8,#DC8335); }
.frame { position:absolute; left:38px; right:38px; top:67px; bottom:20px; display:flex; flex-direction:column; }
.top { display:flex; justify-content:space-between; align-items:center; gap:16px; min-height:20px; }
.kick { font-weight:600; font-size:14.67px; color:var(--blue); line-height:1.1; }
.tag { flex:none; font-weight:600; font-size:12px; color:var(--grey); border:1px solid var(--line); background:var(--light); border-radius:10px; padding:3px 9px 1px; line-height:1.2; white-space:nowrap; }
.title { font-weight:500; font-size:31px; line-height:1.06; margin:6px 0 0; letter-spacing:-0.2px; text-wrap:balance; }
p, li, .res, .refused, .what, .flab, .abox p, .abox .cnt, .step p, td, .foot .src { text-wrap:pretty; }
.body { flex:1; position:relative; margin-top:12px; min-height:0; }
.foot { display:flex; justify-content:space-between; align-items:flex-end; gap:20px; font-size:12px; color:var(--grey); line-height:1.25; margin-top:4px; }
.foot .pno { color:var(--mute); }
.ph { color:var(--ph); font-weight:600; white-space:nowrap; }
.nw { white-space:nowrap; }
.truth { color:var(--truth); font-weight:600; }
.short { color:var(--short); font-weight:600; }
.cap { font-weight:600; font-size:16px; color:var(--grey); margin:0 0 8px; line-height:1.2; }
.note { font-size:17px; color:var(--grey); margin:14px 0 0; line-height:1.3; }
.body2 { font-size:16px; line-height:1.3; margin:10px 0 0; color:var(--ink); }
.lead { font-size:25px; font-weight:500; line-height:1.15; margin:0 0 14px; }
.lead2 { font-size:18px; line-height:1.3; margin:0 0 12px; }
.big { font-weight:600; font-size:54px; line-height:1; letter-spacing:-1px; }
.what { font-size:17px; line-height:1.3; margin:6px 0 0; color:var(--ink); }
ul.plain { list-style:none; padding:0; margin:12px 0 0; }
ul.plain li { font-size:16px; line-height:1.3; margin:0 0 8px; padding-left:14px; position:relative; }
ul.plain li::before { content:"•"; position:absolute; left:0; color:var(--slate); }
.key { display:inline-block; width:12px; height:12px; border-radius:2px; margin:0 5px -1px 8px; }
.key.kb { background:var(--truth); margin-left:0; } .key.ko { background:var(--short); }
.key.k1 { background:#D5DAE1; }
svg.chart text { font-family:"League Spartan"; fill:var(--ink); }
svg.chart .ax { font-size:12.5px; fill:var(--grey); }
svg.chart .lab { font-size:16px; }
svg.chart .val { font-size:16px; }
svg.chart .val.in { fill:#fff; font-weight:600; }
svg.chart .gap { font-size:17px; font-weight:600; }
svg.chart .fn { font-size:17px; font-weight:600; fill:#fff; }
svg.ov { position:absolute; left:0; top:0; pointer-events:none; }

/* title card */
.card .field { position:absolute; left:45px; font-weight:500; font-size:24px; color:#202729; line-height:1.2; }
.card .field b { font-weight:600; color:var(--ink); }
.tc-right { position:absolute; right:40px; top:330px; width:380px; text-align:right; }
.tc-name { font-weight:600; font-size:24px; line-height:1.1; }
.tc-line { font-size:16px; line-height:1.3; color:var(--grey); margin-top:8px; }
.tc-url { font-size:18px; font-weight:600; margin-top:10px; }

/* 2: the trap */
.trap { display:flex; gap:26px; height:100%; }
.trap .pic { position:relative; flex:none; border-radius:6px; overflow:hidden; }
.trap .pic img { display:block; }
.trap .ask { position:absolute; left:0; right:0; top:0; background:rgba(15,16,22,.86); color:#fff; font-weight:500; font-size:17px; padding:8px 12px 6px; }
.pill { position:absolute; font-size:16px; font-weight:600; color:#fff; border-radius:6px; padding:4px 9px 2px; white-space:nowrap; }
.pill.truthbg { background:var(--truth); } .pill.shortbg { background:var(--short); }
.pill.tip { background:#fff; color:var(--ink); border:1.5px solid var(--ink); font-size:14px; padding:2px 7px 0; }
.trap .side { flex:1; padding-top:6px; }

/* 3: numbers */
.tiles { display:grid; grid-template-columns:1fr 1fr; gap:16px 22px; margin-top:4px; }
.tile { border-left:6px solid var(--slate); background:var(--light); border-radius:4px; padding:14px 18px 14px; }
.tile .big { font-size:50px; }
.tile .big .pre { font-size:26px; font-weight:500; letter-spacing:0; }
.tile .what { font-size:17px; }

/* 4: comparison */
table { border-collapse:collapse; width:100%; }
table.cmp th, table.cmp td { text-align:left; vertical-align:middle; padding:7px 12px 5px; font-size:17px; line-height:1.25; border-bottom:1px solid var(--line); }
table.cmp thead th { font-weight:600; font-size:16px; color:#fff; background:var(--ink); border:none; }
table.cmp tbody th { font-weight:600; width:118px; color:var(--ink); }
table.cmp tbody td:nth-child(2) { color:var(--grey); width:330px; }
table.cmp tbody td:nth-child(3) { background:#EEF0F3; font-weight:500; }

/* 5: three things */
.cols3 { display:grid; grid-template-columns:repeat(3,1fr); gap:22px; }
.col3 img { width:100%; height:176px; object-fit:cover; border-radius:5px; display:block; }
.col3 h3 { font-weight:600; font-size:19px; margin:10px 0 4px; line-height:1.15; min-height:2.3em; }
.col3 .pic { position:relative; width:100%; height:176px; border-radius:5px; overflow:hidden; }
.col3 .pic img { border-radius:0; }
.pill.sm { font-size:13.5px; padding:3px 7px 1px; border-radius:5px; }
.col3 p { font-size:16px; line-height:1.3; margin:0; color:var(--ink); }
.usp { font-weight:600; font-size:20px; margin:12px 0 0; color:var(--ink); }

/* 6: proven */
.proven { display:flex; gap:24px; height:100%; }
.proven .left { flex:none; width:384px; }
.proven .right { flex:1; }
.fun { display:flex; flex-direction:column; gap:9px; }
.frow { display:flex; align-items:center; gap:12px; min-height:40px; }
.fbar { flex:none; width:170px; height:40px; position:relative; display:flex; }
.fb { display:flex; align-items:center; height:40px; padding-left:10px; border-radius:3px; color:#fff; font-weight:600; font-size:17px; white-space:nowrap; }
.fghost { height:40px; border:1.5px dashed var(--pale); border-right:none; border-radius:3px 0 0 3px; }
.fplus { height:40px; min-width:10px; background:var(--slate); border-radius:0 3px 3px 0; }
.flab { font-size:16px; line-height:1.22; }
.frow.twin .flab { color:var(--ink); }
ol.checks { margin:0 0 6px; padding-left:22px; }
ol.checks li { font-size:16px; line-height:1.2; margin:0 0 1px; }
.res { font-size:16px; line-height:1.28; background:var(--light); border-left:4px solid var(--slate); padding:5px 10px 3px; margin-top:6px; border-radius:3px; }

/* 7: variation */
.var { display:flex; gap:26px; }
.var .left { flex:none; width:500px; }
.var .right { flex:1; }
.row3, .row4 { display:flex; gap:12px; margin-bottom:10px; }
.var figure { margin:0; }
.row3 img { width:158px; height:118px; object-fit:cover; border-radius:4px; display:block; }
.row4 img { width:116px; height:87px; object-fit:cover; border-radius:4px; display:block; }
.var figcaption { font-size:16px; margin-top:3px; color:var(--grey); }
ul.kinds { list-style:none; padding:0; margin:0; display:grid; grid-template-columns:1fr 1fr; gap:5px 8px; }
ul.kinds li { font-size:16px; line-height:1.1; background:var(--light); border-radius:4px; padding:6px 7px 4px; white-space:nowrap; }

/* 8: hunt */
.hunt { display:flex; gap:28px; }
.hunt .left { flex:none; width:420px; }
.hunt .right { flex:1; }
.flowline { font-size:17px; margin:0 0 16px; display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
.flowline .n { font-weight:600; font-size:26px; }
.flowline .arr { display:inline-flex; margin:0 2px; }

/* 9: real */
.real { display:flex; gap:26px; }
.real .left { flex:none; width:592px; }
.real .right { flex:1; }
.pair { display:flex; gap:12px; }
.pair figure { margin:0; }
.pair img { width:290px; height:200px; object-fit:cover; border-radius:5px; display:block; }
.pair figcaption { font-size:16px; color:var(--grey); margin-top:3px; }
.real .big { font-size:52px; }
.refused { margin-top:16px; font-size:16px; line-height:1.3; background:var(--light); border-left:4px solid var(--slate); padding:8px 12px 6px; border-radius:3px; }

/* 10: flow */
.flow { position:relative; display:grid; grid-template-columns:repeat(4,1fr); column-gap:30px; row-gap:46px; }
.step { position:relative; height:122px; background:var(--light); border-radius:6px; padding:10px 12px 8px; border-top:4px solid var(--slate); }
.step.hot { background:#E6E9EE; }
.step .sn { position:absolute; right:10px; top:6px; font-weight:600; font-size:16px; color:var(--slate); }
.step h3 { font-weight:600; font-size:18px; margin:0 0 4px; line-height:1.1; padding-right:16px; }
.step p { font-size:16px; line-height:1.22; margin:0; }

/* 11: screens */
.screens { display:flex; gap:24px; }
.screens .grid { flex:none; display:grid; grid-template-columns:276px 276px; gap:8px 14px; }
.screens figure { margin:0; }
.screens img { width:276px; height:148px; object-fit:cover; object-position:top; border-radius:4px; border:1px solid var(--line); display:block; }
.screens figcaption { font-size:16px; font-weight:600; margin-top:3px; line-height:1.2; white-space:nowrap; }
ul.links li { font-size:16px; margin-bottom:6px; }
.screens .side { flex:1; padding-top:4px; }

/* 12: architecture */
.arch { position:relative; width:884px; height:326px; }
svg.ov text.pass { font-family:"League Spartan"; font-size:13px; fill:#555B66; }
.abox { position:absolute; background:var(--light); border:1px solid var(--line); border-radius:6px; padding:7px 9px 5px; }
.abox.hot { background:#E6E9EE; border:2px solid var(--ink); }
.abox h3 { font-weight:600; font-size:16px; margin:0; line-height:1.1; }
.abox p { font-size:13px; margin:2px 0 0; line-height:1.15; color:var(--grey); }
.abox .cnt { font-size:12.5px; font-weight:600; color:var(--blue); margin-top:3px; line-height:1.15; }

/* 13: technologies */
table.tech th, table.tech td { text-align:left; vertical-align:top; padding:6px 10px 4px; font-size:16px; line-height:1.22; border-bottom:1px solid var(--line); }
table.tech thead th { color:#fff; background:var(--ink); font-weight:600; border:none; }
table.tech tbody th { font-weight:600; width:160px; }
table.tech tbody td:nth-child(2) { width:350px; }
table.tech tbody td:nth-child(3) { color:var(--grey); }

/* 14: cost */
.cost { display:flex; gap:30px; }
.cost .left { flex:none; width:350px; background:var(--light); border-radius:6px; padding:14px 18px; }
.cost .left .big { font-size:46px; color:var(--ink); }
.cost .right { flex:1; }

/* 15, 16: findings */
.eval, .sw { display:flex; gap:28px; }
.eval .left { flex:none; width:500px; }
.sw .left { flex:none; width:540px; }
.eval .right, .sw .right { flex:1; padding-top:4px; }
.sw .lead2, .eval .lead2 { font-size:17px; }
.limits { font-size:16px; font-weight:600; line-height:1.3; color:var(--grey); border-top:1px solid var(--line); padding-top:10px; margin:10px 0 0; }

/* 17: repeatable */
.rep { display:flex; gap:28px; }
.rep .left { flex:none; width:430px; }
.rep .right { flex:1; }
.term { background:#14171F; color:#E6E9EF; border-radius:6px; padding:12px 16px 10px; font-family:"Geist Mono"; font-size:16px; line-height:1.45; }
.term .cm { color:#8A93A3; font-size:13px; }
table.match td { font-size:16px; padding:7px 8px 5px; border-bottom:1px solid var(--line); }
table.match td.ok { color:var(--good); font-weight:600; }
table.match td.diff { color:var(--ink); font-weight:600; }

/* 18: the guide */
.guide { display:flex; gap:22px; }
.guide .c1 { flex:none; width:320px; } .guide .c2 { flex:none; width:290px; } .guide .c3 { flex:1; text-align:center; }
ul.ticks { list-style:none; padding:0; margin:0; }
ul.ticks li { display:flex; gap:9px; align-items:flex-start; font-size:16px; line-height:1.22; margin:0 0 9px; }
ul.ticks li svg { flex:none; margin-top:1px; }
.qrcap { font-size:12.5px; font-weight:600; margin:6px 0 0; line-height:1.25; white-space:nowrap; }
"""


# --------------------------------------------------------------------------- print and check


def render(doc: str, pdf: Path) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright

    page_file = WORK / "deck.html"
    page_file.write_text(doc, encoding="utf-8")
    pages_dir = BUILD / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    for old in pages_dir.glob("page_*.png"):
        old.unlink()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=2)
        page.goto(page_file.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        fonts = page.evaluate("[...document.fonts].map(f => [f.family, f.weight, f.status])")
        checks = page.evaluate(CHECK_JS)
        for i, el in enumerate(page.query_selector_all("section.page"), 1):
            el.screenshot(path=str(pages_dir / f"page_{i:02d}.png"))
        page.emulate_media(media="print")
        page.pdf(path=str(pdf), width="10in", height="5.625in", print_background=True, prefer_css_page_size=True,
                 margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}, tagged=True, outline=True)  # fmt: skip
        browser.close()
    pin_dates(pdf)
    checks["fonts_loaded"] = [f for f in fonts if f[2] == "loaded"]
    checks["fonts_failed"] = [f for f in fonts if f[2] != "loaded"]
    return checks


def pin_dates(pdf: Path) -> None:
    """Chromium stamps the print time; stamp the time of the last commit of the deck's inputs instead,
    so the same inputs give the same bytes (the dates are the only part that changed between builds)."""
    import subprocess
    from datetime import UTC, datetime

    inputs = ["scripts/build_slides.py", "web/public/site/numbers.json", "docs/slides/src", "docs/slides/fonts",
              "docs/slides/template", "web/content/story"]  # fmt: skip
    try:
        iso = subprocess.run(["git", "log", "-1", "--format=%cI", "--", *inputs], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.strip()  # fmt: skip
        when = datetime.fromisoformat(iso).astimezone(UTC)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return
    stamp = when.strftime("D:%Y%m%d%H%M%S+00'00'").encode()

    def sub(m: re.Match) -> bytes:
        new = b"/" + m.group(1) + b" (" + stamp + b")"
        return new if len(new) == len(m.group(0)) else m.group(0)  # same length: the xref offsets stay valid

    pdf.write_bytes(re.sub(rb"/(CreationDate|ModDate) \(D:\d{14}[^)]*\)", sub, pdf.read_bytes()))


CHECK_JS = """() => {
  const out = {text: [], overflow: []};
  const pages = [...document.querySelectorAll('section.page')];
  pages.forEach((pg, i) => {
    const pr = pg.getBoundingClientRect();
    const w = document.createTreeWalker(pg, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim()) continue;
      const el = n.parentElement;
      let px = parseFloat(getComputedStyle(el).fontSize);
      const svg = el.closest('svg');
      if (svg && svg.viewBox && svg.viewBox.baseVal && svg.viewBox.baseVal.width) px *= svg.getBoundingClientRect().width / svg.viewBox.baseVal.width;
      out.text.push({page: i + 1, pt: Math.round(px * 0.75 * 100) / 100, small: !!el.closest('[data-small]'), text: n.textContent.trim().slice(0, 50)});
    }
    pg.querySelectorAll('*').forEach(el => {
      if (el.closest('.full')) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      if (r.left < pr.left - 1 || r.right > pr.right + 1 || r.top < pr.top - 1 || r.bottom > pr.bottom + 1)
        if (!el.classList.contains('bar')) out.overflow.push({page: i + 1, el: el.tagName + '.' + (el.getAttribute('class') || ''), why: 'outside the page'});
    });
    const body = pg.querySelector('.body'), foot = pg.querySelector('.foot');
    if (body) {
      const br = body.getBoundingClientRect();
      body.querySelectorAll('*').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width && r.height && r.bottom > br.bottom + 1) out.overflow.push({page: i + 1, el: el.tagName + '.' + (el.getAttribute('class') || ''), why: `below the body by ${Math.round(r.bottom - br.bottom)}px`});
        if (r.width && r.height && r.right > br.right + 1) out.overflow.push({page: i + 1, el: el.tagName + '.' + (el.getAttribute('class') || ''), why: `right of the body by ${Math.round(r.right - br.right)}px`});
      });
    }
    if (foot) { const fr = foot.getBoundingClientRect(); if (fr.bottom - pr.top > 526) out.overflow.push({page: i + 1, el: 'foot', why: `foot reaches ${Math.round(fr.bottom - pr.top)}px (bar at 526.5)`}); }
  });
  return out;
}"""


def contact_sheet(n: int) -> Path:
    pages = [Image.open(BUILD / "pages" / f"page_{i:02d}.png").convert("RGB") for i in range(1, n + 1)]
    cols, tw, th, pad = 4, 480, 270, 12
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (200, 204, 210))
    for i, p in enumerate(pages):
        sheet.paste(p.resize((tw, th), Image.LANCZOS), (pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad)))
    out = BUILD / "contact.png"
    sheet.save(out, optimize=True)
    return out


def pdf_facts(pdf: Path) -> dict[str, Any]:
    from pypdf import PdfReader

    r = PdfReader(str(pdf))
    text = [p.extract_text() or "" for p in r.pages]
    links, fonts = [], {}
    for i, p in enumerate(r.pages, 1):
        for an in p.get("/Annots") or []:
            o = an.get_object()
            uri = (o.get("/A") or {}).get("/URI")
            if uri:
                links.append((i, str(uri)))
        res = p.get("/Resources") or {}
        for _, f in ((res.get("/Font") or {}).items()):
            f = f.get_object()
            desc = f.get("/FontDescriptor")
            if desc is None and "/DescendantFonts" in f:
                desc = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
            desc = desc.get_object() if desc is not None else {}
            fonts[str(f.get("/BaseFont"))] = any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3"))
    return {"pages": len(r.pages), "text": text, "links": links, "fonts": fonts}


def check_links(links: list[tuple[int, str]]) -> dict[str, list]:
    ok, bad, pending = [], [], []
    seen: dict[str, int] = {}
    for _, url in links:
        if url in seen:
            continue
        code = 0
        for method in ("HEAD", "GET"):
            try:
                req = urllib.request.Request(url, method=method, headers={"User-Agent": "vtf-deck-check/1.0"})
                with urllib.request.urlopen(req, timeout=25) as resp:
                    code = resp.status
            except urllib.error.HTTPError as e:
                code = e.code
            except OSError:
                code = -1
            if code and code < 400:
                break
        seen[url] = code
        if code and 0 < code < 400:
            ok.append([url, code])
        elif url.startswith(BLOB) or url == SITE + "/film/":
            pending.append([url, code])  # documents and pages other lanes add tonight
        else:
            bad.append([url, code])
    return {"ok": ok, "pending_other_lanes": pending, "failed": bad}


def write_notes(deck: Deck) -> None:
    lines = ["# Speaker notes for the deck",
             "",
             "What the founder says on each slide, two sentences each. Generated by `uv run scripts/build_slides.py` "
             "with docs/slides/vtf_deck.pdf, from the same numbers; do not edit by hand.",
             ""]  # fmt: skip
    for m in deck.meta:
        if m["section"] in (0, 10):
            lines += [f"## {m['page']}. {m['kicker']}", ""]
        else:
            lines += [f"## {m['page']}. {m['title']}", "", f"*{m['kicker']}*", ""]
        lines += [plain(deck.tk, m["notes"]), ""]
    NOTES.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check-links", action="store_true", help="also ask every address in the PDF (needs the network)")
    ap.add_argument("--without-docker", action="store_true", help="drop the Docker claims (only if its run is not green)")
    args = ap.parse_args()
    return build(check_links_too=args.check_links, docker=not args.without_docker)


def build(n: Any = None, check_links_too: bool = False, docker: bool = True) -> int:
    """Rebuild the PDF and the notes; print the checks. `n` is accepted for scripts/refresh_numbers.py
    (the deck reads numbers.json itself). VTF_DECK_WITHOUT_DOCKER=1 has the effect of --without-docker."""
    docker = docker and os.environ.get("VTF_DECK_WITHOUT_DOCKER") != "1"
    WORK.mkdir(parents=True, exist_ok=True)
    tk = Tokens()
    deck = Deck(tk, docker)
    doc = deck.build()
    write_notes(deck)
    for m in deck.meta:  # notes may name tokens the slides do not
        plain(tk, m["notes"])
    checks = render(doc, OUT)
    sheet = contact_sheet(len(deck.pages))
    facts = pdf_facts(OUT)
    size = OUT.stat().st_size
    sections = [m["section"] for m in deck.meta]
    order_ok = sections == sorted(sections) and set(range(1, 10)) <= set(sections)
    body_min = min((x["pt"] for x in checks["text"] if not x["small"]), default=0)
    small_min = min((x["pt"] for x in checks["text"] if x["small"]), default=0)
    too_small = [x for x in checks["text"] if (not x["small"] and x["pt"] < 12) or x["pt"] < 9]
    left = sorted(tk.missing)
    in_pdf = sorted({k for page in facts["text"] for k in TOK.findall(page)})
    report: dict[str, Any] = {
        "pdf": str(OUT.relative_to(ROOT)), "bytes": size, "mb": round(size / 1e6, 2), "pages": facts["pages"],
        "sections_in_order": order_ok,
        "kickers": [f"{m['page']:>2} {m['kicker']} | {m['title']}" for m in deck.meta],
        "text_floor_pt": {"body": body_min, "labels_and_sources": small_min, "rule": "body >= 12 pt; labels, tags and source lines >= 9 pt"},
        "too_small": too_small, "overflow": checks["overflow"],
        "fonts_embedded": facts["fonts"], "fonts_failed_to_load": checks["fonts_failed"],
        "links": sorted({u for _, u in facts["links"]}),
        "tokens_unresolved": left, "tokens_in_pdf_text": in_pdf,
        "contact_sheet": str(sheet.relative_to(ROOT)),
    }  # fmt: skip
    if check_links_too:
        report["link_check"] = check_links(facts["links"])
    (BUILD / "checks.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {facts['pages']} pages, {size / 1e6:.2f} MB; notes: {NOTES.relative_to(ROOT)}; contact sheet: {sheet.relative_to(ROOT)}")
    print(f"sections in the template's order: {'yes' if order_ok else 'NO'}")
    print(f"smallest text: body {body_min} pt, labels and sources {small_min} pt" + (f"; UNDER THE FLOOR: {len(too_small)}" if too_small else ""))
    print(f"fonts embedded: {all(facts['fonts'].values())} ({', '.join(sorted(facts['fonts']))})")
    if checks["overflow"]:
        print(f"OVERFLOW: {json.dumps(checks['overflow'][:12])}")
    if "link_check" in report:
        lc = report["link_check"]
        print(f"links: {len(lc['ok'])} answer, {len(lc['pending_other_lanes'])} not there yet (other lanes' files), {len(lc['failed'])} failed {lc['failed']}")
    print(f"tokens unresolved: {', '.join(left) if left else 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
