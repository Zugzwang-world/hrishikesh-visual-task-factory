"use client";
// The drawn cursor (lane E): an arrow with a press ring, drawn on the page, that moves and presses
// like a visitor. Used by the guide's acts and by film mode. Moves only on the engine clock.

import { DUR, ease, play, tween } from "../clock";

type Pt = { x: number; y: number };

let root: HTMLDivElement | null = null;
let ring: HTMLDivElement | null = null;
let pos: Pt = { x: -60, y: -60 };
let alpha = 0;
let cancelFade: () => void = () => {};

export function attachCursor(el: HTMLDivElement | null, ringEl: HTMLDivElement | null) {
  root = el;
  ring = ringEl;
  paint();
}

function paint() {
  if (!root) return;
  root.style.transform = `translate(${pos.x.toFixed(1)}px, ${pos.y.toFixed(1)}px)`;
  root.style.opacity = alpha.toFixed(3);
  root.style.display = alpha <= 0.001 ? "none" : "block";
}

export function cursorPos(): Pt {
  return { ...pos };
}

/** Put the cursor somewhere without moving it there. */
export function place(p: Pt) {
  pos = { ...p };
  paint();
}

export function show(opts: { instant?: boolean } = {}) {
  fade(1, opts.instant);
}

export function hide(opts: { instant?: boolean } = {}) {
  fade(0, opts.instant);
}

function fade(to: number, instant?: boolean) {
  cancelFade();
  const from = alpha;
  if (instant || from === to) {
    alpha = to;
    paint();
    return;
  }
  cancelFade = tween({
    dur: DUR.quick,
    ease: ease.out,
    onUpdate: (k) => {
      alpha = from + (to - from) * k;
      paint();
    },
  });
}

/** Move to a point that may itself be moving (an element riding a scroll): re-read every frame. */
export async function moveTo(target: () => Pt, dur?: number): Promise<void> {
  const from = { ...pos };
  const t0 = target();
  const dist = Math.hypot(t0.x - from.x, t0.y - from.y);
  const d = dur ?? Math.round(Math.min(1100, Math.max(520, 420 + dist * 0.45)));
  await play({
    dur: d,
    onUpdate: (k) => {
      const t = target();
      pos = { x: from.x + (t.x - from.x) * k, y: from.y + (t.y - from.y) * k };
      paint();
    },
  });
  pos = target();
  paint();
}

/** The press: a ring opens from the tip and fades. */
export async function pressRing(): Promise<void> {
  const r = ring;
  if (!r) return;
  r.style.display = "block";
  await play({
    dur: 420,
    ease: ease.out,
    onUpdate: (k) => {
      r.style.transform = `translate(-50%, -50%) scale(${(0.35 + 0.65 * k).toFixed(3)})`;
      r.style.opacity = (0.95 * (1 - k)).toFixed(3);
    },
  });
  r.style.display = "none";
}

/** Hold the button down (a drag): the ring stays small and lit until release. */
export function holdRing(on: boolean) {
  const r = ring;
  if (!r) return;
  r.style.display = on ? "block" : "none";
  r.style.transform = "translate(-50%, -50%) scale(0.45)";
  r.style.opacity = on ? "0.9" : "0";
}
