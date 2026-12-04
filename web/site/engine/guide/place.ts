"use client";
// Where the guide's caption sits (lane E). Chosen once per stop, before the stop's zoom starts,
// and never moved during the stop (only a window resize places it again). It avoids the focus
// element first and the rest of the stop's content second; a bottom corner is preferred, then
// bottom centre, then the top. Measured in one frame, so the places it tried never show.

type Rect = { x: number; y: number; w: number; h: number };

const SLOTS = ["bl", "br", "bottom", "top"] as const;

let lastFocus: Rect | null = null;
let lastContent: Rect | null = null;

function overlap(a: DOMRect, b: Rect | null): number {
  if (!b) return 0;
  const ox = Math.max(0, Math.min(a.right, b.x + b.w) - Math.max(a.left, b.x));
  const oy = Math.max(0, Math.min(a.bottom, b.y + b.h) - Math.max(a.top, b.y));
  return ox * oy;
}

/**
 * Place the caption for a stop. `focus`: the focus element's rect as it will be once zoomed;
 * `content`: everything the stop's block shows (what the act will reveal), also as it will be.
 */
export function placeCaption(focus: Rect | null, content: Rect | null) {
  if (typeof document === "undefined") return;
  lastFocus = focus;
  lastContent = content;
  const cap = document.querySelector<HTMLElement>(".g-caption");
  if (!cap) return;
  if (!focus && !content) {
    cap.dataset.slot = "bl";
    return;
  }
  let best: string = SLOTS[0];
  let bestScore = Infinity;
  for (const slot of SLOTS) {
    cap.dataset.slot = slot;
    const r = cap.getBoundingClientRect();
    // covering the focus element costs far more than covering the rest of the stop
    const score = overlap(r, focus) * 20 + overlap(r, content);
    if (score < bestScore - 1) {
      best = slot;
      bestScore = score;
    }
    if (score === 0) break;
  }
  cap.dataset.slot = best;
}

/** The window changed size: place again from the same stop. */
export function placeAgain() {
  placeCaption(lastFocus, lastContent);
}
