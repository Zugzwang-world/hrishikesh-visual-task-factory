"use client";
// One stop, one thing (lane E). A scrim over the story with a cut-out around the focus element
// (and the control the guide will press), so the rest recedes; and the zoom, which scales the
// stop's own block toward the focus element. Everything moves on the engine clock: the cut-out
// follows its element every frame, so it rides the scroll and the zoom.

import { DUR, ease, onFrame, tween } from "../clock";

const PAD = 14;
/** how far the rest recedes (the scrim's alpha at full focus) */
const DIM = 0.62;

let scrimEl: HTMLDivElement | null = null;
let target: HTMLElement | null = null;
let extras: HTMLElement[] = [];
let level = 0; // 0..1, the scrim's strength
let stopTrack: (() => void) | null = null;
let cancelLevel: () => void = () => {};

let zoomEl: HTMLElement | null = null;
let zoomNow = 1;
let cancelZoom: () => void = () => {};

/** The bottom band the guide's caption (or the film's subtitles) covers, in px. */
let bottomReserve = 0;
export function setBottomReserve(px: number) {
  bottomReserve = px;
}
/** The strip at the right edge the chapter rail keeps for itself, in px. */
let rightReserve = 0;
export function setRightReserve(px: number) {
  rightReserve = px;
}

export function safeArea(): { top: number; bottom: number; left: number; right: number } {
  const css = getComputedStyle(document.documentElement);
  const chrome = parseFloat(css.getPropertyValue("--chrome-h")) || 56;
  const film = parseFloat(css.getPropertyValue("--film-safe")) || 0;
  return {
    top: chrome + 12,
    bottom: window.innerHeight - Math.max(film, bottomReserve) - 12,
    left: 12,
    right: window.innerWidth - Math.max(12, rightReserve),
  };
}

export function attachScrim(el: HTMLDivElement | null) {
  scrimEl = el;
  paint();
}

type Rect = { x: number; y: number; w: number; h: number };

/** the rect last painted, a rect held still while the view moves, and a morph between two */
let shown: Rect | null = null;
let frozen: Rect | null = null;
let morphFrom: Rect | null = null;
let morphK = 1;
let cancelMorph: () => void = () => {};

/** The focus element (and the control the guide will press), padded, in viewport px; or null. */
export function focusRect(): Rect | null {
  return liveRect();
}

function liveRect(): Rect | null {
  const els = [target, ...extras].filter((e): e is HTMLElement => !!e && e.isConnected);
  if (!els.length) return null;
  let x0 = Infinity,
    y0 = Infinity,
    x1 = -Infinity,
    y1 = -Infinity;
  for (const e of els) {
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    x0 = Math.min(x0, r.left);
    y0 = Math.min(y0, r.top);
    x1 = Math.max(x1, r.right);
    y1 = Math.max(y1, r.bottom);
  }
  if (!isFinite(x0)) return null;
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  x0 = Math.max(-PAD, x0 - PAD);
  y0 = Math.max(-PAD, y0 - PAD);
  x1 = Math.min(vw + PAD, x1 + PAD);
  y1 = Math.min(vh + PAD, y1 + PAD);
  return { x: x0, y: y0, w: Math.max(0, x1 - x0), h: Math.max(0, y1 - y0) };
}

function holeRect(): Rect | null {
  const live = liveRect();
  if (!live) return frozen;
  if (morphFrom && morphK < 1) {
    const a = morphFrom;
    const k = morphK;
    return { x: a.x + (live.x - a.x) * k, y: a.y + (live.y - a.y) * k, w: a.w + (live.w - a.w) * k, h: a.h + (live.h - a.h) * k };
  }
  return live;
}

/** Hold the cut-out still where it is while the view moves to the next stop. */
export function freeze() {
  frozen = shown;
  target = null;
  extras = [];
  paint();
}

function paint() {
  const el = scrimEl;
  if (!el) return;
  const r = holeRect();
  shown = r;
  if (!r || level <= 0.001) {
    el.style.display = "none";
    return;
  }
  el.style.display = "block";
  el.style.transform = `translate(${r.x.toFixed(1)}px, ${r.y.toFixed(1)}px)`;
  el.style.width = `${r.w.toFixed(1)}px`;
  el.style.height = `${r.h.toFixed(1)}px`;
  el.style.boxShadow = `0 0 0 200vmax rgba(8, 10, 14, ${(DIM * level).toFixed(3)})`;
  el.style.outlineColor = `rgba(127, 209, 204, ${(0.55 * level).toFixed(3)})`;
}

function track() {
  if (!stopTrack) stopTrack = onFrame(paint);
}

/** Put the focus on an element (null: no cut-out, no scrim). */
export function focusOn(el: HTMLElement | null, opts: { instant?: boolean; also?: HTMLElement | null } = {}) {
  const prev = shown;
  if (!el) frozen = prev;
  target = el;
  extras = opts.also ? [opts.also] : [];
  track();
  cancelMorph();
  if (el && prev && level > 0.01 && !opts.instant) {
    // the cut-out travels from where it was to the new element, rather than blinking
    morphFrom = prev;
    morphK = 0;
    cancelMorph = tween({
      dur: DUR.quick + 160,
      onUpdate: (k) => {
        morphK = k;
      },
      onDone: () => {
        morphFrom = null;
        morphK = 1;
      },
    });
  } else {
    morphFrom = null;
    morphK = 1;
  }
  if (el) frozen = null;
  cancelLevel();
  const from = level;
  const to = el ? 1 : 0;
  if (opts.instant || from === to) {
    level = to;
    paint();
    return;
  }
  cancelLevel = tween({
    dur: DUR.quick,
    ease: ease.out,
    onUpdate: (k) => {
      level = from + (to - from) * k;
    },
  });
}

/** Add (or clear) a second element inside the cut-out: the control the guide is about to press. */
export function alsoShow(el: HTMLElement | null) {
  extras = el ? [el] : [];
  paint();
}

/** After a stop's act: the cut-out widens, on the clock, to everything the stop's block shows. */
export function liftTo(els: HTMLElement[], opts: { instant?: boolean } = {}) {
  const prev = shown;
  extras = els.slice();
  cancelMorph();
  if (prev && level > 0.01 && !opts.instant) {
    morphFrom = prev;
    morphK = 0;
    cancelMorph = tween({
      dur: DUR.move,
      onUpdate: (k) => {
        morphK = k;
      },
      onDone: () => {
        morphFrom = null;
        morphK = 1;
      },
    });
  }
  paint();
}

/** A stop block's visible content: its children that take up space. */
export function contentOf(block: HTMLElement | null): HTMLElement[] {
  if (!block) return [];
  return Array.from(block.children).filter((c): c is HTMLElement => {
    if (!(c instanceof HTMLElement)) return false;
    const r = c.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  });
}

/** The union of some elements' rects, in viewport px (no padding). */
export function unionRect(els: (HTMLElement | null | undefined)[]): Rect | null {
  let x0 = Infinity,
    y0 = Infinity,
    x1 = -Infinity,
    y1 = -Infinity;
  for (const e of els) {
    if (!e || !e.isConnected) continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    x0 = Math.min(x0, r.left);
    y0 = Math.min(y0, r.top);
    x1 = Math.max(x1, r.right);
    y1 = Math.max(y1, r.bottom);
  }
  return isFinite(x0) ? { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } : null;
}

/** The zoom now on a block (1 when none). */
export function zoomOf(block: HTMLElement | null): number {
  return block && block === zoomEl ? zoomNow : 1;
}

/** Lift the scrim and the zoom (the guide is off). */
export function clearFocus(opts: { instant?: boolean } = {}) {
  focusOn(null, opts);
  void unzoom({ instant: opts.instant });
  if (stopTrack && opts.instant) {
    stopTrack();
    stopTrack = null;
  }
}

/** the furthest the guide shrinks a focus element that is taller than the room it has */
const MIN_FIT = 0.7;

/**
 * The zoom that fits: never larger than asked, and the zoomed element stays inside the safe area
 * (under the chrome, above the caption or the film's subtitles). An element too big for that room
 * is scaled down to fit (to 0.7 at most), so the caption never has to cover it.
 */
export function fitZoom(el: HTMLElement, want: number): number {
  const a = safeArea();
  const r = el.getBoundingClientRect();
  const inZoom = zoomEl && el !== zoomEl && zoomEl.contains(el) ? zoomNow : 1;
  const w = r.width / inZoom;
  const h = r.height / inZoom;
  if (w < 1 || h < 1) return 1;
  const fit = Math.min((a.bottom - a.top) / h, (a.right - a.left) / w);
  if (fit < 1) return Math.max(MIN_FIT, Math.round(fit * 1000) / 1000);
  if (!want || want <= 1) return 1;
  return Math.max(1, Math.min(want, fit));
}

/** Scale the stop's block toward the focus element's centre, on the clock. */
export async function zoomTo(block: HTMLElement | null, focus: HTMLElement | null, z: number, opts: { instant?: boolean } = {}) {
  if (zoomEl && zoomEl !== block) await unzoom({ instant: true });
  if (!block || !focus || Math.abs(z - 1) < 0.001) {
    await unzoom(opts);
    return;
  }
  cancelZoom();
  // the origin, measured with the block unscaled
  const saved = block.style.transform;
  block.style.transform = "none";
  const br = block.getBoundingClientRect();
  const fr = focus.getBoundingClientRect();
  block.style.transform = saved;
  const ox = fr.left + fr.width / 2 - br.left;
  const oy = fr.top + fr.height / 2 - br.top;
  block.style.transformOrigin = `${ox.toFixed(1)}px ${oy.toFixed(1)}px`;
  block.style.willChange = "transform";
  zoomEl = block;
  const from = zoomNow;
  const set = (v: number) => {
    zoomNow = v;
    block.style.transform = `scale(${v.toFixed(4)})`;
  };
  if (opts.instant) {
    set(z);
    return;
  }
  await runZoom(DUR.move, (k) => set(from + (z - from) * k));
}

/** A zoom tween that a later zoom can cancel; cancelling resolves it. */
function runZoom(dur: number, onUpdate: (k: number) => void): Promise<void> {
  return new Promise<void>((resolve) => {
    const stop = tween({ dur, onUpdate, onDone: resolve });
    cancelZoom = () => {
      stop();
      resolve();
    };
  });
}

/** Back to scale 1, then drop the transform. */
export async function unzoom(opts: { instant?: boolean; dur?: number } = {}) {
  const el = zoomEl;
  if (!el) return;
  cancelZoom();
  const from = zoomNow;
  const done = () => {
    el.style.transform = "";
    el.style.transformOrigin = "";
    el.style.willChange = "";
    if (zoomEl === el) {
      zoomEl = null;
      zoomNow = 1;
    }
  };
  if (opts.instant || from === 1) {
    done();
    return;
  }
  let cancelled = false;
  await new Promise<void>((resolve) => {
    const stop = tween({
      dur: opts.dur ?? DUR.quick,
      onUpdate: (k) => {
        zoomNow = from + (1 - from) * k;
        el.style.transform = `scale(${zoomNow.toFixed(4)})`;
      },
      onDone: resolve,
    });
    cancelZoom = () => {
      cancelled = true;
      stop();
      resolve();
    };
  });
  if (!cancelled) done();
}
