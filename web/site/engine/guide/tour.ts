"use client";
// The tour (lane E): stop to stop, next and back, and doing a stop's act for the visitor.
// Each stop: the chapter resets when the tour enters it, the view moves there (goTo), the focus
// element comes forward and the rest recedes, and the stop's block zooms toward it.

import type { Act, Stop } from "../types";
import { CHAPTERS } from "../words";
import { getControl, getState, goTo, hasAction, press, resetChapter, setState, touched } from "../store";
import { DUR, play, scrollToY, wait } from "../clock";
import {
  alsoShow,
  clearFocus,
  contentOf,
  fitZoom,
  focusOn,
  freeze,
  liftTo,
  safeArea,
  unionRect,
  unzoom,
  zoomOf,
  zoomTo,
} from "./spotlight";
import * as cursor from "./cursor";
import { getUI, setUI } from "./gstore";
import { placeCaption } from "./place";

export type Pos = { chapter: number; stop: number };

/** Every stop of the guide, in order (stops not in the film are still in the guide). */
export const ALL: Pos[] = CHAPTERS.flatMap((c) => c.stops.map((_, i) => ({ chapter: c.n, stop: i })));

export function indexOf(p: Pos): number {
  return ALL.findIndex((q) => q.chapter === p.chapter && q.stop === p.stop);
}

export function stopAt(p: Pos): Stop | undefined {
  return CHAPTERS[p.chapter]?.stops[p.stop];
}

const q = (sel: string) => document.querySelector<HTMLElement>(sel);
const esc = (s: string) => (typeof CSS !== "undefined" && CSS.escape ? CSS.escape(s) : s.replace(/"/g, '\\"'));

export function focusEl(s: Stop): HTMLElement | null {
  return (s.focus && q(`[data-focus="${esc(s.focus)}"]`)) || q(`[data-stop="${esc(s.id)}"]`);
}
export function blockEl(s: Stop): HTMLElement | null {
  return q(`[data-stop="${esc(s.id)}"]`);
}

/**
 * The element the guide presses for an act, as a visitor would: the control's own button
 * (`[data-press]` inside it), else the option for the value (`[data-value]` inside it, or
 * `data-focus="<control>.<value>"`), else an element with that focus id that is itself a button,
 * link or input, else the first element with that focus id.
 */
export function actEl(a: Act): HTMLElement | null {
  const c = esc(a.control);
  const pressEl = q(`[data-focus="${c}"] [data-press]`);
  if (pressEl) return pressEl;
  if (a.value !== undefined && a.value !== null) {
    const v = esc(String(a.value));
    const opt = q(`[data-focus="${c}"] [data-value="${v}"]`) || q(`[data-focus="${c}.${v}"]`);
    if (opt) return opt;
  }
  const all = Array.from(document.querySelectorAll<HTMLElement>(`[data-focus="${c}"]`));
  return all.find((e) => /^(BUTTON|A|INPUT|SELECT|TEXTAREA)$/.test(e.tagName)) ?? all[0] ?? null;
}

// ---- persistence: the guide survives a refresh ---------------------------------------------

const KEY = "vtf.guide";
export function save(p: Partial<{ on: boolean; chapter: number; stop: number }>) {
  if (getState().film) return;
  try {
    const cur = JSON.parse(sessionStorage.getItem(KEY) || "{}");
    sessionStorage.setItem(KEY, JSON.stringify({ ...cur, ...p }));
  } catch {
    /* storage may be blocked; the hash still works */
  }
}
export function load(): { on?: boolean; chapter?: number; stop?: number } {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}

/** "#ch3", "#ch3.1" (stop index from 0) or "#ch3.make" (stop name). */
export function parseHash(h: string): Pos | null {
  const m = /^#ch(\d)(?:\.([\w-]+))?$/.exec(h);
  if (!m) return null;
  const chapter = Number(m[1]);
  const c = CHAPTERS[chapter];
  if (!c) return null;
  let stop = 0;
  if (m[2] !== undefined) {
    if (/^\d+$/.test(m[2])) stop = Math.min(c.stops.length - 1, Number(m[2]));
    else {
      const i = c.stops.findIndex((s) => s.id === `ch${chapter}.${m[2]}`);
      stop = i >= 0 ? i : 0;
    }
  }
  return { chapter, stop };
}

// ---- moving between stops --------------------------------------------------------------------

let lastChapter = -1;
let seq = 0;

export function forgetChapter() {
  lastChapter = -1;
}

/** Make the focus element sit inside the safe area (under the chrome, above the caption). */
async function settleView(el: HTMLElement, z: number, instant?: boolean) {
  const r = el.getBoundingClientRect();
  const h = r.height * z;
  const cy = r.top + r.height / 2;
  await settleRect(cy - h / 2, cy + h / 2, instant);
}

function visibleShare(el: HTMLElement): number {
  const r = el.getBoundingClientRect();
  if (r.height <= 0) return 1;
  const a = safeArea();
  const seen = Math.max(0, Math.min(r.bottom, a.bottom) - Math.max(r.top, a.top));
  return seen / Math.min(r.height, a.bottom - a.top);
}

function isLarge(el: HTMLElement): boolean {
  const r = el.getBoundingClientRect();
  return r.width * r.height >= 0.4 * window.innerWidth * window.innerHeight;
}

/**
 * The visitor changed a control by hand: the view does not jump. If what it produced now runs
 * below the free room, the page eases just far enough to show it (never past the stop's top).
 */
export async function keepInView(s: Stop | undefined) {
  if (!s || moving) return;
  const my = seq;
  await wait(DUR.beat);
  if (my !== seq || moving) return;
  const c = unionRect(contentOf(blockEl(s)));
  if (!c) return;
  const a = safeArea();
  const over = c.y + c.h - a.bottom;
  if (over <= 2) return;
  const dy = Math.min(over, Math.max(0, c.y - a.top));
  if (dy < 2) return;
  await scrollToY(window.scrollY + dy, DUR.move);
}

/** the furthest the guide shrinks a stop so that all of it shows above the caption */
const MIN_FIT = 0.7;
/** this stop's whole content fits in view (so its act's result is in view too) */
let fitsWhole = false;

/**
 * How far to zoom at a stop, and the span (viewport px, once zoomed) the view must show.
 * The stop's whole content (focus included) is kept in view above the caption when it can be:
 * it zooms in toward the focus only as far as everything still fits, and a stop taller than the
 * room is scaled down to fit (to 0.7 at most). A stop too big even then falls back to the focus
 * element alone.
 */
function planZoom(el: HTMLElement, block: HTMLElement | null, want: number): { z: number; top: number; bottom: number; whole: boolean } {
  const a = safeArea();
  const f = el.getBoundingClientRect();
  const oy = f.top + f.height / 2;
  const c = unionRect([el, ...contentOf(block)]);
  if (c && c.h > 0 && c.w > 0) {
    const fit = Math.min((a.bottom - a.top) / c.h, (a.right - a.left) / c.w);
    if (fit >= MIN_FIT) {
      const z = Math.round(Math.min(Math.max(1, want), fit) * 1000) / 1000;
      return { z, top: oy + z * (c.y - oy), bottom: oy + z * (c.y + c.h - oy), whole: true };
    }
  }
  const z = fitZoom(el, want);
  return { z, top: oy - (f.height * z) / 2, bottom: oy + (f.height * z) / 2, whole: false };
}

/** Scroll so a span (viewport px) sits inside the safe area: centred if it fits, else its top. */
async function settleRect(top: number, bottom: number, instant?: boolean) {
  const a = safeArea();
  const h = bottom - top;
  const cy = (top + bottom) / 2;
  if (top >= a.top && bottom <= a.bottom) return;
  const room = a.bottom - a.top;
  const want = h <= room ? (a.top + a.bottom) / 2 : a.top + h / 2;
  const dy = cy - want;
  if (Math.abs(dy) < 2) return;
  const y = Math.max(0, window.scrollY + dy);
  if (instant) window.scrollTo(0, y);
  else await scrollToY(y, DUR.quick + 120);
}

/**
 * Go to a stop: reset its chapter if the tour is entering it, move the view, focus and zoom.
 * `reset`: true always resets, false never, undefined resets when the chapter changes.
 */
export async function enterStop(p: Pos, opts: { instant?: boolean; reset?: boolean } = {}): Promise<void> {
  const s = stopAt(p);
  if (!s) return;
  const my = ++seq;
  moving = true;
  revealed = null;
  const entering = p.chapter !== lastChapter;
  if (opts.reset === true || (opts.reset === undefined && entering)) resetChapter(p.chapter);
  lastChapter = p.chapter;
  setState({ focus: s.focus });
  save({ chapter: p.chapter, stop: p.stop });
  // the cut-out holds still and the previous stop's zoom eases back while the view moves
  freeze();
  void unzoom({ instant: opts.instant });
  await goTo(p.chapter, p.stop, { instant: opts.instant });
  if (my !== seq) return;
  const el = focusEl(s);
  const block = blockEl(s);
  // A stop whose focus is a whole block over the 3D stage (the arrival, the close): no cut-out
  // box through the scene and no zoom; the dim simply lifts.
  if (el && s.shot && (s.shot === "arrival" || isLarge(el))) {
    fitsWhole = true;
    focusOn(null, { instant: opts.instant });
    // the view stays where the story put it (a picture there may sit exactly over the 3D
    // scene) unless the focus is mostly out of view
    if (visibleShare(el) < 0.6) await settleView(el, 1, opts.instant);
    if (my !== seq) return;
    placeForStop(null, null, block, 1);
    await zoomTo(block, el, 1, { instant: opts.instant });
    if (my === seq) moving = false;
    return;
  }
  const plan = el ? planZoom(el, block, s.zoom ?? 1) : null;
  const z = plan ? plan.z : 1;
  fitsWhole = !!plan?.whole;
  if (plan) await settleRect(plan.top, plan.bottom, opts.instant);
  if (my !== seq) return;
  const act = s.act && actEl(s.act);
  focusOn(el, { instant: opts.instant, also: act && block?.contains(act) ? act : null });
  // The caption's place for this whole stop, chosen before the zoom starts: clear of the focus
  // as it will be once zoomed, and as clear as it can be of everything else the stop shows.
  placeForStop(el, act && block?.contains(act) ? act : null, block, z);
  await zoomTo(block, el, z, { instant: opts.instant });
  if (my === seq) moving = false;
}

function placeForStop(el: HTMLElement | null, act: HTMLElement | null, block: HTMLElement | null, z: number) {
  const f = unionRect([el, act]);
  if (!f) {
    placeCaption(null, unionRect(contentOf(block)));
    return;
  }
  const ox = f.x + f.w / 2;
  const oy = f.y + f.h / 2;
  const scale = (r: { x: number; y: number; w: number; h: number } | null) =>
    r && { x: ox + z * (r.x - ox), y: oy + z * (r.y - oy), w: r.w * z, h: r.h * z };
  const natural = unionRect(contentOf(block));
  const zoomed = scale(natural);
  // the content as zoomed now, and as it is after the act (when a zoom-in eases back)
  const content =
    natural && zoomed
      ? (() => {
          const x0 = Math.min(natural.x, zoomed.x);
          const y0 = Math.min(natural.y, zoomed.y);
          const x1 = Math.max(natural.x + natural.w, zoomed.x + zoomed.w);
          const y1 = Math.max(natural.y + natural.h, zoomed.y + zoomed.h);
          return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
        })()
      : natural;
  placeCaption(scale(f), content);
}

let revealed: string | null = null;

/**
 * After a stop's act: the dim lifts on everything the stop's block shows, and a zoom-in eases
 * back so what the act produced is in view. `still`: the visitor did it by hand, so nothing
 * moves under their pointer (the dim still lifts).
 */
export function reveal(s: Stop | undefined, opts: { still?: boolean } = {}) {
  if (!s || revealed === s.id) return;
  const block = blockEl(s);
  if (!block) return;
  revealed = s.id;
  // On a stop over the 3D scene the result is in the scene itself: the dim lifts completely,
  // with no box cut through the scene. Elsewhere the cut-out widens to the whole stop.
  if (s.shot) focusOn(null);
  else liftTo(contentOf(block));
  if (!opts.still && !fitsWhole && zoomOf(block) > 1.001) void unzoom({ dur: DUR.move });
}

/** The tour is moving the view (scroll-end placement waits for it). */
let moving = false;
export function isMoving(): boolean {
  return moving;
}

export function current(): Pos {
  const s = getState();
  return { chapter: s.chapter, stop: s.stop };
}

let skip: (() => void) | null = null;

/** Wait, unless the visitor presses next again. */
function beat(ms: number): Promise<void> {
  return new Promise<void>((resolve) => {
    let done = false;
    const end = () => {
      if (done) return;
      done = true;
      skip = null;
      resolve();
    };
    skip = end;
    void wait(ms).then(end);
  });
}

/** Does the act's press need a visible doing? (the visitor hasn't done it, and it can be done) */
export function actPending(s: Stop | undefined): boolean {
  if (!s?.act) return false;
  if (touched(s.act.control)) return false;
  return hasAction(s.act.control) || !!actEl(s.act);
}

/**
 * The cursor moves to the act's control and presses it, as a visitor would. A value between 0 and
 * 1 on a control that already holds a number is a drag: the cursor carries it across.
 */
export async function performAct(
  a: Act,
  opts: { from?: { x: number; y: number }; film?: boolean; afterPress?: () => void } = {},
): Promise<void> {
  const el = actEl(a);
  if (!el && !hasAction(a.control)) return;
  // what follows the press (the dim lifting on the whole stop) comes a beat after it, without
  // waiting for the picture the press starts to finish
  const pressed = () => {
    if (opts.afterPress) void wait(500).then(opts.afterPress);
  };
  if (el) alsoShow(el);
  const cur = getControl<unknown>(a.control);
  const v = a.value;
  const drag = el && typeof v === "number" && v > 0 && v < 1 && typeof cur === "number" && cur >= 0 && cur <= 1;
  const at = (k: number) => () => {
    const r = el!.getBoundingClientRect();
    return { x: r.left + r.width * k, y: r.top + r.height / 2 };
  };
  const centre = () => {
    if (!el) return cursor.cursorPos();
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  };
  if (opts.from) cursor.place(opts.from);
  cursor.show();
  if (el) {
    // the control must be on screen before the cursor goes to it
    const r = el.getBoundingClientRect();
    const sa = safeArea();
    if (r.bottom > sa.bottom || r.top < sa.top) await settleView(el, 1);
  }
  if (drag) {
    await cursor.moveTo(at(cur as number), opts.film ? 700 : undefined);
    cursor.holdRing(true);
    const from = cur as number;
    const to = v as number;
    await play({
      dur: DUR.move,
      onUpdate: (k) => {
        const x = from + (to - from) * k;
        cursor.place(at(x)());
        void press(a.control, Number(x.toFixed(4)));
      },
    });
    cursor.holdRing(false);
    const p = press(a.control, v);
    pressed();
    await p;
  } else {
    await cursor.moveTo(centre, opts.film ? 700 : undefined);
    void cursor.pressRing();
    const p = hasAction(a.control) ? press(a.control, v) : Promise.resolve(el?.click());
    pressed();
    await Promise.race([p, wait(opts.film ? 0 : 3500)]);
  }
}

/** Next: if the visitor hasn't done this stop's thing, the guide does it, then moves on. */
export async function next(): Promise<void> {
  if (getUI().busy) {
    skip?.();
    return;
  }
  const p = current();
  const i = indexOf(p);
  const s = stopAt(p);
  setUI({ busy: true });
  try {
    if (s?.act && actPending(s)) {
      const btn = q('[data-focus="guide.next"]');
      const r = btn?.getBoundingClientRect();
      const here = seq;
      await performAct(s.act, {
        from: r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : undefined,
        afterPress: () => {
          if (here === seq) reveal(s);
        },
      });
      await beat(DUR.beat + 900);
      cursor.hide();
    }
    const n = ALL[i + 1];
    if (n && getState().guide) await enterStop(n);
  } finally {
    setUI({ busy: false });
  }
}

export async function back(): Promise<void> {
  if (getUI().busy) return;
  const i = indexOf(current());
  const b = ALL[i - 1];
  if (!b) return;
  cursor.hide();
  setUI({ busy: true });
  try {
    await enterStop(b);
  } finally {
    setUI({ busy: false });
  }
}

export async function jump(chapter: number): Promise<void> {
  cursor.hide();
  skip?.();
  setUI({ busy: true });
  try {
    await enterStop({ chapter, stop: 0 }, { reset: true });
  } finally {
    setUI({ busy: false });
  }
}

/** The guide is off: lift everything; the story stays where it is. */
export function leave() {
  seq++;
  moving = false;
  skip?.();
  clearFocus();
  cursor.hide();
  alsoShow(null);
  forgetChapter();
  setState({ focus: null });
  setUI({ busy: false });
  save({ on: false });
}
