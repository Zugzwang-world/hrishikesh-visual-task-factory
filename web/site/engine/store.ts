"use client";
// One store (contract points 3 and 4): the story position, the guide, the hood, film mode, and
// every control's state. Every control has a focus id (the element carries data-focus="<id>") and
// a state key, so the guide and the film can press anything a visitor can.

import { useSyncExternalStore } from "react";

export type SiteState = {
  /** story position: chapter 0..9, stop index inside it, progress 0..1 inside the chapter */
  chapter: number;
  stop: number;
  progress: number;
  /** the guide switch */
  guide: boolean;
  /** open hood diagram id, or null */
  hood: string | null;
  /** ?film=1 */
  film: boolean;
  /** the focus id the guide is on, or null */
  focus: string | null;
  /** control state by key ("ch1.pick" -> "box") */
  controls: Record<string, unknown>;
};

const initial: SiteState = {
  chapter: 0,
  stop: 0,
  progress: 0,
  guide: false,
  hood: null,
  film: false,
  focus: null,
  controls: {},
};

let state: SiteState = initial;
const listeners = new Set<() => void>();

export function getState(): SiteState {
  return state;
}

export function setState(patch: Partial<SiteState> | ((s: SiteState) => Partial<SiteState>)) {
  const p = typeof patch === "function" ? patch(state) : patch;
  state = { ...state, ...p };
  listeners.forEach((l) => l());
}

export function subscribe(l: () => void): () => void {
  listeners.add(l);
  return () => {
    listeners.delete(l);
  };
}

/** Read a slice of the store; re-renders when it changes. */
export function useSite<T>(sel: (s: SiteState) => T): T {
  return useSyncExternalStore(
    subscribe,
    () => sel(state),
    () => sel(initial),
  );
}

// ---- controls -------------------------------------------------------------------------------

const defaults: Record<string, unknown> = {};

/** A control's state, by key. The key is also its focus id unless the control says otherwise. */
export function useControl<T>(key: string, initialValue: T): [T, (v: T) => void] {
  if (!(key in defaults)) defaults[key] = initialValue;
  const v = useSite((s) => (key in s.controls ? (s.controls[key] as T) : initialValue));
  const set = (nv: T) => setState((s) => ({ controls: { ...s.controls, [key]: nv } }));
  return [v, set];
}

export function getControl<T>(key: string): T | undefined {
  return (key in state.controls ? state.controls[key] : defaults[key]) as T | undefined;
}

/** Was this control changed from its default (did the visitor do the thing)? */
export function touched(key: string): boolean {
  return key in state.controls && state.controls[key] !== defaults[key];
}

/** Every chapter starts from its own default state: drop the controls whose key starts "chN.". */
export function resetChapter(n: number) {
  const prefix = `ch${n}.`;
  setState((s) => ({
    controls: Object.fromEntries(Object.entries(s.controls).filter(([k]) => !k.startsWith(prefix))),
  }));
}

// ---- actions: what pressing a control does, so the guide and the film can press it ---------

type Action = (value?: unknown) => void | Promise<void>;
const actions = new Map<string, Action>();

/** A control registers what a press does, under its focus id. Returns unregister(). */
export function registerAction(focusId: string, fn: Action): () => void {
  actions.set(focusId, fn);
  return () => {
    if (actions.get(focusId) === fn) actions.delete(focusId);
  };
}

/** Press a control as a visitor would (the guide's cursor and the film call this). */
export async function press(focusId: string, value?: unknown): Promise<void> {
  const fn = actions.get(focusId);
  if (fn) await fn(value);
}

export function hasAction(focusId: string): boolean {
  return actions.has(focusId);
}

// ---- story position, hood ----------------------------------------------------------------

/** Ask the story to move to a chapter and stop. The shell scrolls there on the clock. */
type GoTo = (chapter: number, stop?: number, opts?: { instant?: boolean }) => Promise<void>;
let goToImpl: GoTo = async (chapter, stop = 0) => setState({ chapter, stop, progress: 0 });
export function setGoTo(fn: GoTo) {
  goToImpl = fn;
}
export function goTo(chapter: number, stop = 0, opts?: { instant?: boolean }): Promise<void> {
  return goToImpl(chapter, stop, opts);
}

export function openHood(id: string) {
  setState({ hood: id });
}
export function closeHood() {
  setState({ hood: null });
}
