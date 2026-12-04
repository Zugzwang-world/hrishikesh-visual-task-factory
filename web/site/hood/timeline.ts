"use client";
// A diagram's own timeline: t in ms since it started, driven by the engine clock (onFrame), so the
// film's stepped clock drives it too. Each element is a pure function of t: the same every time.
// Reduced motion starts at the end. `run` changes on replay; the timeline restarts from 0.

import { useEffect, useState } from "react";
import { ease, now, onFrame, reducedMotion } from "../engine/clock";

export function useTimeline(total: number, run: number): number {
  const [t, setT] = useState(0);
  useEffect(() => {
    if (reducedMotion()) {
      setT(total);
      return;
    }
    setT(0);
    const t0 = now();
    const stop = onFrame((tt) => {
      const e = tt - t0;
      if (e >= total) {
        setT(total);
        stop();
      } else setT(e);
    });
    return stop;
  }, [total, run]);
  return t;
}

/** Progress 0..1 of a beat that starts at `start` ms and lasts `dur` ms, eased. */
export function seg(t: number, start: number, dur: number, e: (x: number) => number = ease.inOut): number {
  if (t <= start) return 0;
  if (t >= start + dur) return 1;
  return e((t - start) / dur);
}

/** Linear interpolation. */
export function mix(a: number, b: number, k: number): number {
  return a + (b - a) * k;
}

/** An element fading up into place: opacity and a small rise, from progress k. */
export function rise(k: number, dy = 6): { opacity: number; transform: string } {
  return { opacity: k, transform: `translate(0 ${(1 - k) * dy})` };
}

/** SVG-safe id from React's useId. */
export function svgId(id: string): string {
  return "h" + id.replace(/[^a-zA-Z0-9_-]/g, "");
}
