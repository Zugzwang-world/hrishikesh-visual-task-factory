# ruff: noqa: E501 -- the embedded JS reads better unwrapped
"""Judge-path check of the live Explorer, GitHub repo and HF dataset at laptop and phone sizes
(NOW.md, VTF-08 Phase 2 step 7). Report only: it changes nothing.

    uv run --with playwright==1.64.0 python scripts/explorer_check.py out/explorer_check
    VTF_EXPLORER=http://localhost:3123/explore uv run --with playwright==1.64.0 \
        python scripts/explorer_check.py out/explorer_local --explorer-only   # a local build

At 1440 x 900 and 390 x 844 (touch): the first screen and its verified panel, the conflict
gallery, the scene_0103 trap card, a drag on the 3D view (one-finger touch on the phone), the
three cameras and the gate evidence, each as a screenshot in <out>/<size>/; then the GitHub repo
and the Hugging Face dataset. <out>/report.json has load times, console errors, failed requests,
text under 12 px, horizontal overflow, leftover placeholders and dead links. GitHub rate-limits a
burst of link checks (429, 503): re-check those slowly before calling a link dead. A WebGL canvas
reads back blank, so judge the 3D drag by the before and after screenshots, not changed_*.
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

from playwright.async_api import Page, async_playwright

EXPLORER = os.environ.get("VTF_EXPLORER", "https://vtf-task-explorer.vercel.app/explore").rstrip("/")
GITHUB = "https://github.com/Zugzwang-world/hrishikesh-visual-task-factory"
HF = "https://huggingface.co/datasets/Hrishi1802/hrishikesh-visual-task-factory"
SIZES = {
    "laptop": {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1},
    "phone": {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3,
              "is_mobile": True, "has_touch": True,
              "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) "
              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"},
}
LAUNCH_ARGS = ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]

LAYOUT_JS = """() => {
  const vw = innerWidth;
  const over = [];
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (r.right > vw + 1 && cs.position !== 'fixed') {
      // only report elements whose own overflow is not clipped by a scrolling ancestor
      let p = el.parentElement, clipped = false;
      while (p) { const s = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(s.overflowX)) { clipped = true; break; } p = p.parentElement; }
      if (!clipped) over.push((el.className && el.className.baseVal === undefined ? el.className : el.tagName) + ' right=' + Math.round(r.right));
    }
  }
  const small = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const seen = new Set();
  while ((n = walker.nextNode())) {
    const t = n.textContent.trim(); if (!t) continue;
    const el = n.parentElement; if (seen.has(el)) continue; seen.add(el);
    const r = el.getBoundingClientRect(); if (r.width === 0) continue;
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs < 12) small.push(fs + 'px: ' + t.slice(0, 50));
  }
  const truncated = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if ((cs.textOverflow === 'ellipsis' || cs.overflow === 'hidden') && el.scrollWidth > el.clientWidth + 2 && el.textContent.trim() && el.children.length === 0)
      truncated.push(el.textContent.trim().slice(0, 60));
  }
  return {docWidth: document.documentElement.scrollWidth, vw, overflow: over.slice(0, 15),
          smallText: small.slice(0, 25), smallTextCount: small.length, truncated: truncated.slice(0, 20)};
}"""


async def settle(page: Page, ms: int = 1200) -> None:
    try:
        await page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:  # noqa: BLE001
        pass
    await page.wait_for_timeout(ms)


def hook(page: Page, log: dict) -> None:
    page.on("console", lambda m: log["console"].append(f"{m.type}: {m.text[:300]}")
            if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: log["pageerrors"].append(str(e)[:300]))
    page.on("requestfailed", lambda r: log["failed"].append(f"{r.url[:160]} {r.failure}"))
    page.on("response", lambda r: log["http_errors"].append(f"{r.status} {r.url[:160]}")
            if r.status >= 400 else None)


async def shot(page: Page, d: Path, name: str, full: bool = False) -> str:
    p = d / f"{name}.png"
    try:
        await page.screenshot(path=str(p), full_page=full, scale="css" if full else "device")
    except Exception as exc:  # noqa: BLE001 - a very tall page can exceed the capture limit
        return f"screenshot failed: {str(exc)[:120]}"
    return str(p)


async def canvas_hash(page: Page) -> str:
    return await page.evaluate("""() => { const c = document.querySelector('.pane-3d canvas');
      if (!c) return 'none'; try { return c.toDataURL('image/png').length + ':' + c.toDataURL('image/png').slice(-80); } catch (e) { return 'err ' + e; } }""")


async def touch_drag(page: Page, x0, y0, x1, y1, steps=20) -> None:
    cdp = await page.context.new_cdp_session(page)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        x = x0 + (x1 - x0) * i / steps
        y = y0 + (y1 - y0) * i / steps
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
        await page.wait_for_timeout(16)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


async def explorer(browser, size: str, out: Path) -> dict:
    d = out / size
    d.mkdir(parents=True, exist_ok=True)
    ctx = await browser.new_context(**SIZES[size])
    page = await ctx.new_page()
    log = {"console": [], "pageerrors": [], "failed": [], "http_errors": [], "steps": {}}
    hook(page, log)
    S = log["steps"]

    # 1. first screen and the verified panel
    t0 = time.perf_counter()
    await page.goto(f"{EXPLORER}/", wait_until="domcontentloaded")
    t_dcl = time.perf_counter() - t0
    await settle(page)
    t_idle = time.perf_counter() - t0
    S["1_first_screen"] = {"dcl_s": round(t_dcl, 2), "idle_s": round(t_idle, 2),
                           "shot": await shot(page, d, "1_first_screen"),
                           "full": await shot(page, d, "1_first_screen_full", True),
                           "layout": await page.evaluate(LAYOUT_JS)}
    ver = page.locator("details.verify")
    if await ver.count():
        await ver.scroll_into_view_if_needed()
        await page.wait_for_timeout(300)
        S["1_first_screen"]["verify_text"] = (await ver.inner_text())[:1500]
        S["1_first_screen"]["verify_shot"] = await shot(page, d, "1_verify_panel")
    S["1_first_screen"]["chips"] = (await page.locator(".model-chips").inner_text())[:600] \
        if await page.locator(".model-chips").count() else None
    S["1_first_screen"]["body_text_head"] = (await page.locator("body").inner_text())[:3000]

    # 2. the conflict gallery
    t0 = time.perf_counter()
    await page.goto(f"{EXPLORER}/?view=gallery", wait_until="domcontentloaded")
    await settle(page, 2000)
    S["2_gallery"] = {"idle_s": round(time.perf_counter() - t0, 2),
                      "shot": await shot(page, d, "2_gallery_top"),
                      "layout": await page.evaluate(LAYOUT_JS)}
    gal = page.locator(".gallery")
    if await gal.count():
        await page.evaluate("scrollTo(0, document.querySelector('.gallery').getBoundingClientRect().top + scrollY - 10)")
        await page.wait_for_timeout(600)
        S["2_gallery"]["gallery_shot"] = await shot(page, d, "2_gallery_cards")
        S["2_gallery"]["full"] = await shot(page, d, "2_gallery_full", True)
        S["2_gallery"]["text_head"] = (await gal.inner_text())[:2500]
        S["2_gallery"]["broken_images"] = await page.evaluate(
            "[...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.src).slice(0, 10)")

    # 3. the trap card (scene_0103, front camera)
    card = page.locator('button.g-open[aria-label*="scene_0103,"]')
    S["3_trap"] = {"cards_found": await card.count()}
    if await card.count():
        await card.first.scroll_into_view_if_needed()
        S["3_trap"]["card_label"] = await card.first.get_attribute("aria-label")
        t0 = time.perf_counter()
        if size == "phone":
            await card.first.tap()
        else:
            await card.first.click()
        try:
            await page.wait_for_selector(".pane-3d canvas", timeout=20000)
            S["3_trap"]["canvas_s"] = round(time.perf_counter() - t0, 2)
        except Exception as exc:  # noqa: BLE001
            S["3_trap"]["canvas_error"] = str(exc)[:200]
        await settle(page, 3500)
        S["3_trap"]["url"] = page.url
        S["3_trap"]["shot_top"] = await shot(page, d, "3_trap_opened")
        S["3_trap"]["full"] = await shot(page, d, "3_trap_full", True)
        S["3_trap"]["layout"] = await page.evaluate(LAYOUT_JS)
        tb = page.locator(".toolbar")
        if await tb.count():
            await page.evaluate("scrollTo(0, document.querySelector('.toolbar').getBoundingClientRect().top + scrollY - 8)")
            await page.wait_for_timeout(500)
            S["3_trap"]["shot_views"] = await shot(page, d, "3_trap_image_and_3d")
        for sel, nm in ((".question", "question"), (".models", "models"), (".answers", "answers")):
            loc = page.locator(sel)
            if await loc.count():
                S["3_trap"][nm] = (await loc.first.inner_text())[:1200]
                await loc.first.scroll_into_view_if_needed()
                await page.wait_for_timeout(300)
                S["3_trap"][f"shot_{nm}"] = await shot(page, d, f"3_trap_{nm}")

        # 4. rotate the 3D view
        cv = page.locator(".pane-3d canvas")
        if await cv.count():
            await cv.first.scroll_into_view_if_needed()
            await page.wait_for_timeout(500)
            box = await cv.first.bounding_box()
            before = await canvas_hash(page)
            await shot(page, d, "4_3d_before")
            sx, sy = box["x"] + box["width"] * 0.3, box["y"] + box["height"] * 0.6
            dx = box["height"] * 120 / 360
            if size == "phone":
                await touch_drag(page, sx, sy, sx + dx, sy)
                await page.wait_for_timeout(1200)
                mid = await canvas_hash(page)
                # one more finger drag downwards to tilt, and check the page did not scroll instead
                y_before = await page.evaluate("scrollY")
                await touch_drag(page, sx + dx, sy, sx + dx, sy + box["height"] * 0.2)
                await page.wait_for_timeout(1200)
                S["4_rotate"] = {"page_scrolled_by_drag": (await page.evaluate("scrollY")) - y_before}
            else:
                await page.mouse.move(sx, sy)
                await page.mouse.down()
                for i in range(1, 31):
                    await page.mouse.move(sx + dx * i / 30, sy)
                    await page.wait_for_timeout(16)
                await page.mouse.up()
                await page.wait_for_timeout(1200)
                mid = await canvas_hash(page)
                S["4_rotate"] = {}
            after = await canvas_hash(page)
            S["4_rotate"].update({"canvas_box": box, "changed_after_first_drag": before != mid,
                                  "changed_overall": before != after,
                                  "shot": await shot(page, d, "4_3d_after_rotate")})
            # the 3D pane alone, enlarged
            await page.screenshot(path=str(d / "4_3d_pane.png"), clip=await cv.first.bounding_box())

        # 5. the three cameras
        S["5_cameras"] = {}
        tabs = page.locator('.seg[role="tablist"] button')
        n = await tabs.count()
        S["5_cameras"]["tabs"] = [await tabs.nth(i).inner_text() for i in range(n)]
        for i in range(n):
            name = (await tabs.nth(i).inner_text()).strip().lower().replace(" ", "_")
            await tabs.nth(i).scroll_into_view_if_needed()
            if size == "phone":
                await tabs.nth(i).tap()
            else:
                await tabs.nth(i).click()
            await page.wait_for_timeout(1500)
            S["5_cameras"][name] = {"shot": await shot(page, d, f"5_camera_{name}"),
                                    "question": (await page.locator(".question").first.inner_text())[:300]
                                    if await page.locator(".question").count() else None}
        # back to front for the gate evidence of the trap task
        if n:
            front = page.locator('.seg[role="tablist"] button', has_text="Front")
            if await front.count():
                await front.first.click()
                await page.wait_for_timeout(1200)

        # 6. gate evidence
        gates = page.locator("ul.gates")
        if await gates.count():
            await gates.first.scroll_into_view_if_needed()
            await page.wait_for_timeout(400)
            S["6_gates"] = {"text": (await gates.first.inner_text())[:2500],
                            "shot": await shot(page, d, "6_gates")}
            det = page.locator("details.gate-details summary")
            if await det.count():
                await det.first.click()
                await page.wait_for_timeout(400)
                S["6_gates"]["shot_open"] = await shot(page, d, "6_gates_evidence_open")
        S["final_url"] = page.url
        S["final_layout"] = await page.evaluate(LAYOUT_JS)
    await ctx.close()
    return log


async def site(browser, size: str, url: str, name: str, out: Path) -> dict:
    d = out / size
    d.mkdir(parents=True, exist_ok=True)
    ctx = await browser.new_context(**SIZES[size])
    page = await ctx.new_page()
    log = {"console": [], "pageerrors": [], "failed": [], "http_errors": []}
    hook(page, log)
    t0 = time.perf_counter()
    resp = await page.goto(url, wait_until="domcontentloaded")
    await settle(page, 2500)
    log["status"] = resp.status if resp else None
    log["idle_s"] = round(time.perf_counter() - t0, 2)
    log["shot"] = await shot(page, d, f"{name}_top")
    log["full"] = await shot(page, d, f"{name}_full", True)
    log["layout"] = await page.evaluate(LAYOUT_JS)
    text = await page.locator("body").inner_text()
    log["placeholders"] = [t for t in ("{{", "Placeholder", "placeholder", "TODO", "to be added", "still being done", "Still to come")
                           if t in text]
    log["text_len"] = len(text)
    log["broken_images"] = await page.evaluate(
        "[...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.src).map(i => i.src).slice(0, 15)")
    # links in the README / dataset card
    links = await page.evaluate("""() => { const a = document.querySelector('article, .markdown-body, .prose, main');
      return a ? [...new Set([...a.querySelectorAll('a[href]')].map(x => x.href))] : []; }""")
    log["n_links"] = len(links)
    bad = []
    for href in links:
        if not href.startswith("http") or "#" in href.split("/")[-1][:1]:
            continue
        try:
            r = await ctx.request.get(href, timeout=20000, max_redirects=5)
            if r.status >= 400:
                bad.append(f"{r.status} {href}")
        except Exception as exc:  # noqa: BLE001
            bad.append(f"ERR {href} {str(exc)[:80]}")
    log["dead_links"] = bad
    log["text_snippet"] = text[:1500]
    await ctx.close()
    return log


async def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    report = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
        for size in SIZES:
            report[f"explorer_{size}"] = await explorer(browser, size, out)
            if "--explorer-only" not in sys.argv:
                report[f"github_{size}"] = await site(browser, size, GITHUB, "github", out)
                report[f"hf_{size}"] = await site(browser, size, HF, "hf", out)
        await browser.close()
    (out / "report.json").write_text(json.dumps(report, indent=1, default=str))
    print("wrote", out / "report.json")


if __name__ == "__main__":
    asyncio.run(main())
