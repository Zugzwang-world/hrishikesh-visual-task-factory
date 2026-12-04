# ruff: noqa: E501  (paths and captions read better unwrapped)
"""Pictures for the submission deck, written once into docs/slides/src/ (brief VTF-13, 4.6).

    uv run --with playwright==1.64.0 python scripts/deck/assets.py            # renders and screens
    uv run python scripts/deck/assets.py --renders                            # renders only (no network)
    uv run --with playwright==1.64.0 python scripts/deck/assets.py --screens  # live screens only

The deck itself (scripts/build_slides.py) reads only committed files; this script makes the
pictures it cannot make without the gitignored runs or the network:

  --renders  from frozen v1 and the real photo, read only (out/ of the main checkout; nothing
             is rendered again): the trap scene's front view with the true object outlined blue
             and the flat-picture object orange (no text: the deck labels it), the same scene from
             the three cameras, its front view through the four camera-quality presets, what the
             factory knows about it (the object-index pass), the real photo and its as-placed twin,
             and one hunt-mode hard case.
  --screens  the live site's Explorer, judges' page and dataset report (Playwright, Chromium).

Every picture is downsampled to the size the deck shows it at (about 200 dpi on the 10-inch
page) and saved as JPEG, so the PDF stays small. No model is called.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "docs/slides/src"
SITE = os.environ.get("VTF_SITE", "https://vtf-task-explorer.vercel.app").rstrip(
    "/"
)  # a local build before a deploy
NUMBERS = ROOT / "web/public/site/numbers.json"
HARD_TASK = os.environ.get(
    "VTF_DECK_HARD_TASK", "tba2157296b651fd3"
)  # out/v1_hard, scene_0048, overhead: truth can, 2D answer cube


def run_dir(rel: str) -> Path:
    """out/ lives in the main checkout; a worktree reaches it through its parent."""
    p = ROOT / rel
    if not p.exists() and ROOT.parent.name == "worktrees":
        p = ROOT.parents[2] / rel
    return p


def save(img: Image.Image, name: str, width: int, quality: int = 84) -> None:
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    SRC.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(SRC / name, quality=quality, optimize=True, progressive=True)
    print(f"{SRC / name}: {img.width}x{img.height}, {(SRC / name).stat().st_size // 1024} KB")


def renders() -> None:
    import cv2

    from vtf.camera.dial import apply_to_beauty
    from vtf.camera.presets import PRESETS
    from vtf.core.io import read_manifest, read_rgb_png
    from vtf.core.layout import RENDER_MANIFEST

    trap = json.loads(NUMBERS.read_text())["B_TRAP"]["value"]  # scene_0103, the gallery trap
    v1 = run_dir("out/v1")
    rdir = v1 / "scenes" / trap["scene"] / "render"
    man = read_manifest(rdir / RENDER_MANIFEST)
    scene = json.loads((rdir / "scene.settled.json").read_text())
    pass_index = {o["id"]: o["pass_index"] for o in scene["objects"]}

    # 1. the trap, outlined: blue the true answer, orange the flat-picture answer
    cam = man.camera(trap["camera"])
    rgb = read_rgb_png(rdir / cam.beauty).copy()
    index = np.array(Image.open(rdir / cam.index))
    for ids, colour in (
        (trap["truth_object_ids"], (42, 120, 214)),
        (trap["shortcut_object_ids"], (235, 104, 52)),
    ):
        mask = np.isin(index, [pass_index[i] for i in ids]).astype(np.uint8)
        mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(rgb, contours, -1, colour, 5, cv2.LINE_AA)
    save(Image.fromarray(rgb), "trap_front.jpg", 1024, 86)

    # 2. what the factory knows: the photo beside its object-index pass (each object its own colour)
    beauty = read_rgb_png(rdir / cam.beauty)
    # every object its own colour, from hues that are neither the deck's blue (the true answer)
    # nor its orange (the flat-picture answer): greens, teals, purples, magentas, yellows
    import colorsys

    hues = [0.13, 0.22, 0.30, 0.38, 0.46, 0.75, 0.82, 0.90, 0.97]
    n_ids = int(index.max()) + 1
    palette = np.array(
        [
            [
                round(255 * c)
                for c in colorsys.hsv_to_rgb(
                    hues[i % len(hues)], 0.55, 0.85 - 0.15 * ((i // len(hues)) % 2)
                )
            ]
            for i in range(n_ids)
        ],
        dtype=np.uint8,
    )
    palette[0] = (34, 38, 46)
    ids, counts = np.unique(index[index > 0], return_counts=True)
    palette[ids[np.argmax(counts)]] = (
        120,
        128,
        140,
    )  # the table top: the largest region, kept quiet
    known = palette[index]
    split = beauty.shape[1] // 2
    both = beauty.copy()
    both[:, split:] = known[:, split:]
    both[:, split - 2 : split + 2] = 255
    save(Image.fromarray(both), "known_front.jpg", 800)

    # 3. the three robot cameras of the same scene
    for cam_id in ("overhead", "front", "gripper"):
        c = man.camera(cam_id)
        save(Image.fromarray(read_rgb_png(rdir / c.beauty)), f"cam_{cam_id}.jpg", 560)

    # 4. the front view through the four camera-quality presets (vtf.camera, seed 0)
    raw = read_rgb_png(rdir / (cam.beauty_raw or cam.beauty))
    k = np.asarray(cam.K)
    detail = (400, 240, 784, 528)  # a detail round the jug, unscaled, so the noise and blur show
    for level, make in PRESETS.items():
        img = Image.fromarray(apply_to_beauty(raw, make(0), k)).crop(detail)
        save(img, f"dial_{level}.jpg", 384, 92)

    # 5. the real photo of layout H1 and its as-placed twin, both cropped to the mat
    photo = Image.open(run_dir("out/twins_real/images/H1_front.png"))
    twin = Image.open(
        run_dir("out/twins_real/sim/scenes/hero_0297_asplaced/render/front/beauty.png")
    )
    save(photo.crop((0, 150, 1024, 735)), "real_photo.jpg", 700)
    save(twin.crop((110, 250, 880, 690)), "real_twin.jpg", 700)

    # 6. one hunt-mode hard case. HARD_TASK: a nearest-to-the-gripper trap of the hunted split that
    #    all three settings asked answered the 2D way, in a scene with no reach zone (a blue or orange
    #    zone ring would read as the deck's colour code); outlined like the trap above and cropped
    #    round the two objects to the slide's frame (1.59 : 1), with their positions in the crop
    #    saved so the deck can label them
    hard = run_dir("out/v1_hard")
    task = json.loads((hard / "tasks" / HARD_TASK / "task.json").read_text())
    hdir = hard / "scenes" / task["scene_id"] / "render"
    hman = read_manifest(hdir / RENDER_MANIFEST)
    hscene = json.loads((hdir / "scene.settled.json").read_text())
    hpass = {o["id"]: o["pass_index"] for o in hscene["objects"]}
    by_name = {o["name"]: o["id"] for o in task["scene_objects"]}
    hcam = hman.camera(task["camera_id"])
    hrgb = read_rgb_png(hdir / hcam.beauty).copy()
    hindex = np.array(Image.open(hdir / hcam.index))
    h, w = hindex.shape
    marks = {
        "task_id": task["task_id"],
        "scene_id": task["scene_id"],
        "camera": task["camera_id"],
        "question": task["question"],
    }
    centres = {}
    for role, name, colour in (
        ("truth", task["answer"], (42, 120, 214)),
        ("shortcut", task["shortcut_answer"], (235, 104, 52)),
    ):
        mask = (hindex == hpass[by_name[name]]).astype(np.uint8)
        ys, xs = np.nonzero(mask)
        centres[role] = (name, float(xs.mean()), float(ys.mean()), float(ys.min()), float(ys.max()))
        mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(hrgb, contours, -1, colour, 5, cv2.LINE_AA)
    tip = next(
        s["image_point"]
        for s in task["gates"]["G1"]["evidence"]["trace"]
        if s.get("step") == "gripper_tip"
    )
    cx = sum(c[1] for c in centres.values()) / 2
    cy = sum(c[2] for c in centres.values()) / 2
    cw = round(0.62 * w)
    ch = round(cw / 1.59)
    x0 = int(min(max(0, cx - cw / 2), w - cw))
    y0 = int(min(max(0, cy - ch / 2), h - ch))
    for role, (name, x, y, top, bottom) in centres.items():
        marks[role] = {"name": name, "uv": [round((x - x0) / cw, 4), round((y - y0) / ch, 4)],
                       "top_v": round((top - y0) / ch, 4), "bottom_v": round((bottom - y0) / ch, 4)}  # fmt: skip
    marks["tip_uv"] = [round((tip[0] - x0) / cw, 4), round((tip[1] - y0) / ch, 4)]
    marks["crop"] = [x0, y0, x0 + cw, y0 + ch]
    save(Image.fromarray(hrgb).crop((x0, y0, x0 + cw, y0 + ch)), "hard_case.jpg", 600, 86)
    (SRC / "hard_case.json").write_text(json.dumps(marks, indent=1) + "\n")
    print(f"{SRC / 'hard_case.json'}: {marks}")


def screens() -> None:
    from playwright.sync_api import sync_playwright

    # (path, crop box on the full page at 1440 wide, or None for the first screen): the Explorer's
    # scene viewer (strip of scenes, camera image, 3D view, question and gates) sits below its intro
    pages = {"screen_explore.jpg": ("/explore/", (0, 555, 1440, 1365)),
             "screen_judges.jpg": ("/judges/", None), "screen_report.jpg": ("/report/", None)}  # fmt: skip
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 810}, device_scale_factor=1)
        for name, (path, box) in pages.items():
            page.goto(SITE + path, wait_until="networkidle", timeout=90_000)
            page.wait_for_timeout(7000)  # the Explorer's 3D scene and the report's charts settle
            shot = SRC / f".{name}.png"
            page.screenshot(path=str(shot), full_page=box is not None)
            img = Image.open(shot)
            save(img.crop(box) if box else img, name, 900, 82)
            shot.unlink()
        browser.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--renders", action="store_true", help="only the pictures from out/ (no network)"
    )
    ap.add_argument("--screens", action="store_true", help="only the live site's screens")
    a = ap.parse_args()
    both = not (a.renders or a.screens)
    if a.renders or both:
        renders()
    if a.screens or both:
        screens()


if __name__ == "__main__":
    sys.exit(main())
