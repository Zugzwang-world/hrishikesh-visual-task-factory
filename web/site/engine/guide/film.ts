"use client";
// Film mode (lane E). ?film=1 plays the whole tour; ?film=1&ch=N plays chapter N alone, with
// times relative to that chapter's start. The tour plays from /site/film/timeline.json on the
// engine clock (or, if that file is missing, from a timeline built from the words).
//
// The protocol with the recorder:
//   window.__vtfFilm = { ready: false, ended: false } from the moment this module loads.
//   Before `ready`: the timeline is read, fonts load, every image in the chapters to play is
//   decoded, the stage has mounted (or 8 s passed), and the first stop is already on screen.
//   ready = true: the first frame is ready. The film's time zero is the first moment after
//   `ready` at which the page clock is the recorder's (Playwright's clock installed); if no
//   recorder clock appears within 3 s of real time, it plays on the page's own clock.
//   At each stop's `start`: go to it (goTo, focus, zoom). At `start + act.at` (default 0.8 s)
//   the cursor arrives and presses the act. Stops with film: false are skipped.
//   ended = true once the last stop's `start + dur` has passed.
// Extra fields for the recorder: t0 (clock ms at time zero), total (s), started, chapter, error.

import type { Stop } from "../types";
import { CHAPTERS, fill, stopById } from "../words";
import { getState, setState } from "../store";
import { now, wait } from "../clock";
import { stageMounted } from "../../stage/api";
import { enterStop, performAct, reveal, stopAt } from "./tour";
import * as cursor from "./cursor";

export type FilmStop = {
  id: string;
  chapter: number;
  start: number;
  lead?: number;
  speak?: number;
  hold?: number;
  dur: number;
  say?: string;
  audio?: string;
};
export type Timeline = {
  fps?: number;
  width?: number;
  height?: number;
  total?: number;
  chapters?: { n: number; start: number; dur: number }[];
  stops: FilmStop[];
};

type FilmFlags = {
  ready: boolean;
  ended: boolean;
  started?: boolean;
  t0?: number;
  total?: number;
  chapter?: number | null;
  /** what the film is waiting on before `ready` (for a recorder that wants to say why) */
  step?: string;
  error?: string;
  time?: () => number;
};

declare global {
  interface Window {
    __vtfFilm?: FilmFlags;
    __pwClock?: unknown;
  }
}

export function isFilmURL(): boolean {
  if (typeof window === "undefined") return false;
  return new URLSearchParams(window.location.search).get("film") === "1";
}

// Set the flags as early as possible: at module load, before React mounts anything.
if (typeof window !== "undefined" && isFilmURL() && !window.__vtfFilm) {
  window.__vtfFilm = { ready: false, ended: false };
}

/** Speech pace and lead for the fallback timeline (the brief: 2.6 words a second, 0.6 s lead). */
const WPS = 2.6;
const LEAD = 0.6;

export function fallbackTimeline(): Timeline {
  const stops: FilmStop[] = [];
  const chapters: { n: number; start: number; dur: number }[] = [];
  let t = 0;
  for (const c of CHAPTERS) {
    const c0 = t;
    for (const s of c.stops) {
      if (s.film === false) continue;
      const say = fill(s.say);
      const words = say.split(/\s+/).filter(Boolean).length;
      const speak = Math.round((words / WPS) * 100) / 100;
      const hold = s.hold ?? 1;
      const dur = Math.round((LEAD + speak + hold) * 100) / 100;
      stops.push({ id: s.id, chapter: c.n, start: Math.round(t * 100) / 100, lead: LEAD, speak, hold, dur, say });
      t += dur;
    }
    if (t > c0) chapters.push({ n: c.n, start: Math.round(c0 * 100) / 100, dur: Math.round((t - c0) * 100) / 100 });
  }
  return { fps: 30, width: 1920, height: 1080, total: Math.round(t * 100) / 100, chapters, stops };
}

async function readTimeline(): Promise<Timeline> {
  try {
    const r = await fetch("/site/film/timeline.json", { cache: "no-store" });
    if (!r.ok) throw new Error(String(r.status));
    const j = (await r.json()) as Timeline;
    if (!Array.isArray(j.stops) || !j.stops.length) throw new Error("empty");
    return j;
  } catch {
    return fallbackTimeline();
  }
}

/** A real-time timeout that the recorder's paused clock can't hold back (a tiny worker's timer). */
function realTimeout(ms: number): Promise<void> {
  return new Promise<void>((resolve) => {
    try {
      const pw = window.__pwClock as { builtins?: { setTimeout?: (f: () => void, ms: number) => void } } | undefined;
      if (pw?.builtins?.setTimeout) {
        pw.builtins.setTimeout(() => resolve(), ms);
        return;
      }
      const src = `setTimeout(function(){postMessage(1)},${Math.round(ms)})`;
      const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
      const w = new Worker(url);
      w.onmessage = () => {
        w.terminate();
        URL.revokeObjectURL(url);
        resolve();
      };
    } catch {
      /* no worker: fall back to the page clock only */
    }
  });
}

async function decodeImages(chapters: number[]): Promise<void> {
  const imgs: HTMLImageElement[] = [];
  for (const n of chapters) {
    const sec = document.querySelector<HTMLElement>(`[data-chapter="${n}"]`);
    if (!sec) continue;
    sec.querySelectorAll("img").forEach((img) => imgs.push(img));
  }
  await Promise.all(
    imgs.map(async (img) => {
      try {
        if (img.loading === "lazy") img.loading = "eager";
        if (!img.complete) {
          await new Promise<void>((res) => {
            img.addEventListener("load", () => res(), { once: true });
            img.addEventListener("error", () => res(), { once: true });
          });
        }
        await img.decode();
      } catch {
        /* a broken image must not hold the film */
      }
    }),
  );
}

const clockIsRecorders = () => typeof window !== "undefined" && !!window.__pwClock;

/** Wait for time zero: the first moment the page clock is the recorder's, or 3 s of real time. */
async function timeZero(): Promise<void> {
  if (clockIsRecorders()) return;
  let gaveUp = false;
  void realTimeout(3000).then(() => {
    gaveUp = true;
  });
  for (;;) {
    if (clockIsRecorders() || gaveUp) return;
    // setTimeout is the page's (native until the recorder installs its clock, then its fake one)
    await new Promise<void>((r) => setTimeout(r, 16));
  }
}

let running = false;

export async function runFilm(): Promise<void> {
  if (running) return;
  running = true;
  const flags: FilmFlags = window.__vtfFilm ?? { ready: false, ended: false };
  window.__vtfFilm = flags;
  flags.ready = false;
  flags.ended = false;
  setState({ film: true, guide: true });
  document.documentElement.classList.add("film");

  const q = new URLSearchParams(window.location.search);
  const only = q.has("ch") ? Number(q.get("ch")) : null;
  flags.chapter = only;

  const tl = await readTimeline();
  // the stops to play, with their words; ids not in the words or not in the film are skipped
  let stops = tl.stops
    .map((f) => ({ f, at: stopById(f.id) }))
    .filter((x): x is { f: FilmStop; at: { chapter: number; index: number; stop: Stop } } => !!x.at && x.at.stop.film !== false);
  let offset = 0;
  let end = tl.total ?? Math.max(0, ...stops.map((x) => x.f.start + x.f.dur));
  if (only !== null && Number.isFinite(only)) {
    stops = stops.filter((x) => x.at.chapter === only);
    const ch = tl.chapters?.find((c) => c.n === only);
    offset = ch ? ch.start : stops.length ? Math.min(...stops.map((x) => x.f.start)) : 0;
    end = ch ? ch.dur : Math.max(0, ...stops.map((x) => x.f.start + x.f.dur - offset));
  }
  if (!stops.length) {
    flags.error = "no stops to play";
    flags.ready = true;
    flags.ended = true;
    return;
  }
  stops.sort((a, b) => a.f.start - b.f.start);
  flags.total = end;

  // everything the chapters need, before the first frame
  const chapters = Array.from(new Set(stops.map((x) => x.at.chapter)));
  // each wait is bounded in real time, so a stuck load can't hold the film forever
  const bounded = (p: Promise<unknown>, ms: number) => Promise.race([p, realTimeout(ms), wait(ms)]);
  flags.step = "fonts";
  await bounded(Promise.resolve((document as Document & { fonts?: FontFaceSet }).fonts?.ready).catch(() => {}), 5000);
  flags.step = "stage";
  await bounded(stageMounted(), 8000);
  flags.step = "images";
  await bounded(decodeImages(chapters), 10000);

  // the first stop, on screen at once; the cursor rests where a visitor's hand would
  flags.step = "first stop";
  const first = stops[0];
  await bounded(enterStop({ chapter: first.at.chapter, stop: first.at.index }, { instant: true, reset: true }), 3000);
  cursor.place({ x: window.innerWidth * 0.7, y: window.innerHeight * 0.6 });
  cursor.show({ instant: true });
  // images that the first stop's state revealed
  flags.step = "images again";
  await bounded(decodeImages(chapters), 5000);

  flags.step = "ready";
  flags.ready = true;
  await timeZero();
  const t0 = now();
  flags.t0 = t0;
  flags.started = true;
  flags.time = () => (now() - t0) / 1000;

  // one list of timed events, each fired on the clock without waiting for the one before
  type Ev = { t: number; run: () => void };
  const evs: Ev[] = [];
  stops.forEach((x, k) => {
    const start = x.f.start - offset;
    if (k > 0) evs.push({ t: start, run: () => void enterStop({ chapter: x.at.chapter, stop: x.at.index }) });
    const act = x.at.stop.act;
    if (act) {
      const at = Math.max(0, act.at ?? 0.8);
      // the cursor sets off early enough to press at start + at
      evs.push({ t: Math.max(start, start + at - 0.7), run: () => void filmAct(x.at.chapter, x.at.index) });
    }
  });
  evs.push({
    t: end,
    run: () => {
      flags.ended = true;
    },
  });
  evs.sort((a, b) => a.t - b.t);
  for (const e of evs) {
    const ms = t0 + e.t * 1000 - now();
    if (ms > 0) await wait(ms);
    try {
      e.run();
    } catch (err) {
      flags.error = String(err);
    }
  }
}

/** The film presses a stop's act with the cursor (unless the stop's control is already done). */
async function filmAct(chapter: number, index: number) {
  const s = stopAt({ chapter, stop: index });
  if (!s?.act) return;
  if (getState().chapter !== chapter) return;
  // a beat after the press the dim lifts on everything the stop shows (what the act produced)
  await performAct(s.act, {
    film: true,
    afterPress: () => {
      if (getState().chapter === chapter && getState().stop === index) reveal(s);
    },
  });
}
