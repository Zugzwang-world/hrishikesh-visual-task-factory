"use client";
// Lane B's small kit for chapters 0 to 4: a picture that plays on the engine clock, the story
// position as a boolean, control words, and the meaning tags. No sentences live here.

import { useCallback, useEffect, useRef, useState } from "react";
import type { ChapterWords, ControlWords } from "../../engine/types";
import { tween, ease as easing, DUR } from "../../engine/clock";
import { useSite } from "../../engine/store";
import { stage, stageMounted } from "../../stage/api";
import { SITE, entry } from "../../engine/words";

/** A control's words from the chapter file. */
export function cw(words: ChapterWords, id: string): ControlWords {
  return (words.controls?.[id] ?? { label: "", card: { why: "", did: "", solves: "" } }) as ControlWords;
}

/** A structured token, or null when numbers.json does not carry it yet. */
export function tok<T>(token: string): T | null {
  return (entry<T>(token) ?? null) as T | null;
}

/**
 * Frame the stage's subject in the part of the viewport a panel leaves clear: the panel sits at
 * one side ("left" or "right"), the 3D scene takes the rest. Below 860 px wide panels stack, so the
 * stage takes the whole view.
 */
export function insetBeside(el: HTMLElement | null, side: "left" | "right") {
  if (typeof window === "undefined") return;
  const W = window.innerWidth;
  const H = window.innerHeight;
  if (!el || W < 860) return stage.inset(null);
  const r = el.getBoundingClientRect();
  const top = 56;
  const gap = 24;
  if (side === "right") stage.inset({ x: 0, y: top, w: Math.max(200, r.left - gap), h: H - top });
  else stage.inset({ x: r.right + gap, y: top, w: Math.max(200, W - r.right - gap), h: H - top });
}

/** True once the live 3D stage is drawing (false while the stub or the fallback still shows). */
export function useStageLive(): boolean {
  const [live, setLive] = useState(false);
  useEffect(() => {
    let on = true;
    void stageMounted().then(() => {
      if (on) setLive(stage.live);
    });
    return () => {
      on = false;
    };
  }, []);
  return live;
}

/** True while the story position is at this chapter (and, if given, this stop). */
export function useAt(chapter: number, stop?: number): boolean {
  return useSite((s) => s.chapter === chapter && (stop === undefined || s.stop === stop));
}

/**
 * A moving picture: k runs 0 -> 1 on the engine clock when play() is called, the same way each
 * time, replayable. Reduced motion jumps to the end (tween does that). reset() empties it.
 */
export function usePicture(dur: number, ease = easing.inOut) {
  const [k, setK] = useState(0);
  const cancel = useRef<() => void>(() => {});
  const play = useCallback(
    () =>
      new Promise<void>((resolve) => {
        cancel.current();
        setK(0);
        cancel.current = tween({ dur, ease, onUpdate: setK, onDone: resolve });
      }),
    [dur, ease],
  );
  const reset = useCallback(() => {
    cancel.current();
    setK(0);
  }, []);
  useEffect(() => () => cancel.current(), []);
  return { k, play, reset, setK };
}

/** The share of a beat inside a picture's k: 0 before `from`, 1 after `to`. */
export function seg(k: number, from: number, to: number): number {
  if (k <= from) return 0;
  if (k >= to) return 1;
  return (k - from) / (to - from);
}

export const LABEL_TRUTH = () => SITE["label.truth"];
export const LABEL_SHORTCUT = () => SITE["label.shortcut"];

export function TruthTag() {
  return <span className="tag-truth">{SITE["label.truth"]}</span>;
}
export function ShortcutTag() {
  return <span className="tag-shortcut">{SITE["label.shortcut"]}</span>;
}

export { DUR };

/** One task card as numbers_b.py writes it. */
export type TaskCard = {
  scene: string;
  task_id: string;
  family: string;
  camera: string;
  image: string;
  question: string;
  truth: string;
  shortcut: string;
  truth_object_ids: string[];
  shortcut_object_ids: string[];
  choices: string[];
  models: { setting: string; label: string; answer: string; correct: boolean; took_shortcut: boolean }[];
  marks?: { object_id: string; role: string; name: string; uv: [number, number] }[];
  tip_uv?: [number, number];
  image_size?: [number, number];
};
