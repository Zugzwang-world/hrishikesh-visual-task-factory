"use client";
// Lane C's small motion helpers (chapters 5 to 9). Everything runs on the engine clock.

import { useEffect, useRef, useState } from "react";
import { ease, reducedMotion, tween } from "../../engine/clock";

/** 0..1 within [a, b] of a timeline position p, eased. */
export function seg(p: number, a: number, b: number, e: (x: number) => number = ease.inOut): number {
  if (p <= a) return 0;
  if (p >= b) return 1;
  return e((p - a) / (b - a));
}

/**
 * A timeline that plays from 0 to 1 over `dur` ms each time `run` changes to a positive number,
 * the same way every time. run = 0 means the picture's empty start. Reduced motion: the end state.
 */
export function usePlay(run: number, dur: number): number {
  const [p, setP] = useState(0);
  useEffect(() => {
    if (run <= 0) {
      setP(0);
      return;
    }
    setP(0);
    return tween({ dur, ease: ease.linear, onUpdate: setP });
  }, [run, dur]);
  return run > 0 && reducedMotion() ? 1 : p;
}

/** A number that moves to `target` on the clock whenever target changes. */
export function useGlide(target: number, dur: number): number {
  const [v, setV] = useState(target);
  const from = useRef(target);
  const cur = useRef(target);
  useEffect(() => {
    from.current = cur.current;
    const a = from.current;
    return tween({
      dur,
      onUpdate: (k) => {
        cur.current = a + (target - a) * k;
        setV(cur.current);
      },
    });
  }, [target, dur]);
  return v;
}

/** Fill a "{name}" slot in a words string with a value read from numbers.json. */
export function slot(text: string, vals: Record<string, string | number>): string {
  return text.replace(/\{(\w+)\}/g, (m, k: string) => (k in vals ? String(vals[k]) : m));
}
