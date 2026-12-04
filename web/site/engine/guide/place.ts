"use client";
// Where the guide's caption sits (lane E): bottom centre unless that covers the focus element;
// then the top, then a bottom corner; if every place covers some of it, the place that covers
// least. Measured in one frame, so the caption moves without showing the places it tried.

import { focusRect } from "./spotlight";

const SLOTS = ["bottom", "top", "br", "bl"] as const;

/** `scale`: the zoom the focus element is about to get (it grows about its own centre). */
export function placeCaption(scale = 1) {
  if (typeof document === "undefined") return;
  const cap = document.querySelector<HTMLElement>(".g-caption");
  if (!cap) return;
  const f0 = focusRect();
  if (!f0) {
    cap.dataset.slot = "bottom";
    return;
  }
  const f = {
    x: f0.x - (f0.w * (scale - 1)) / 2,
    y: f0.y - (f0.h * (scale - 1)) / 2,
    w: f0.w * scale,
    h: f0.h * scale,
  };
  let best: string = "bottom";
  let bestArea = Infinity;
  for (const slot of SLOTS) {
    cap.dataset.slot = slot;
    const r = cap.getBoundingClientRect();
    const ox = Math.max(0, Math.min(r.right, f.x + f.w) - Math.max(r.left, f.x));
    const oy = Math.max(0, Math.min(r.bottom, f.y + f.h) - Math.max(r.top, f.y));
    const area = ox * oy;
    if (area < bestArea - 1) {
      best = slot;
      bestArea = area;
    }
    if (area === 0) break;
  }
  cap.dataset.slot = best;
}
