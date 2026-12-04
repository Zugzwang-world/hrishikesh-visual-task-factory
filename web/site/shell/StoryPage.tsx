"use client";
// The story page's shell (Coordinator). It stacks the ten chapters over the fixed stage, maps
// scrolling to the story position when the guide is off, and moves the page on the clock when
// the guide or the film moves the position.

import { useEffect } from "react";
import Stage from "../stage/Stage";
import Hood from "../hood/Hood";
import Guide from "../engine/Guide";
import Chrome from "./Chrome";
import { CHAPTERS } from "../engine/words";
import { CHAPTER_VIEWS } from "../chapters/registry";
import { getState, setGoTo, setState } from "../engine/store";
import { scrollToY } from "../engine/clock";

/** The page y at which a stop's element sits at the top of the viewport. */
export function stopY(chapter: number, stop: number): number {
  const id = CHAPTERS[chapter]?.stops[stop]?.id;
  const el =
    (id && document.querySelector<HTMLElement>(`[data-stop="${id}"]`)) ||
    document.querySelector<HTMLElement>(`[data-chapter="${chapter}"]`);
  if (!el) return 0;
  let y = el.getBoundingClientRect().top + window.scrollY;
  // the stop's focus element must be in view: if it sits above the block (a chapter's head) or
  // starts below the first screen, frame it instead, just under the chrome
  const focus = CHAPTERS[chapter]?.stops[stop]?.focus;
  const fe = focus ? document.querySelector<HTMLElement>(`[data-focus="${focus}"]`) : null;
  if (fe) {
    const r = fe.getBoundingClientRect();
    const fy = r.top + window.scrollY;
    const room = window.innerHeight * 0.85;
    if (fy < y || fy + Math.min(r.height, room) > y + window.innerHeight) y = fy - 72;
  }
  return Math.max(0, y);
}

let moving = false;

export default function StoryPage() {
  useEffect(() => {
    const film = new URLSearchParams(window.location.search).get("film") === "1";
    if (film) setState({ film: true, guide: true });
    document.documentElement.classList.toggle("film", film);
    if ("scrollRestoration" in history) history.scrollRestoration = "manual";
    // read-only hooks for the site checks (scripts/site/check_site.py) and the recorder
    Object.assign(window, {
      __vtfState: getState,
      __vtfStops: CHAPTERS.flatMap((c) => c.stops.map((s) => ({ chapter: c.n, id: s.id, focus: s.focus, hood: s.hood ?? c.hood, film: s.film !== false }))),
    });

    setGoTo(async (chapter, stop = 0, opts) => {
      setState({ chapter, stop, progress: 0 });
      const y = stopY(chapter, stop);
      moving = true;
      try {
        if (opts?.instant) window.scrollTo(0, y);
        else await scrollToY(y);
      } finally {
        moving = false;
      }
    });

    // Scrolling moves the story position when the guide is off.
    const onScroll = () => {
      if (moving || getState().guide) return;
      const mid = window.innerHeight * 0.45;
      let best = { chapter: 0, stop: 0, progress: 0 };
      for (const c of CHAPTERS) {
        const sec = document.querySelector<HTMLElement>(`[data-chapter="${c.n}"]`);
        if (!sec) continue;
        const r = sec.getBoundingClientRect();
        if (r.top <= mid) {
          const progress = Math.min(1, Math.max(0, (mid - r.top) / Math.max(1, r.height)));
          let stop = 0;
          c.stops.forEach((s, i) => {
            const el = document.querySelector<HTMLElement>(`[data-stop="${s.id}"]`);
            if (el && el.getBoundingClientRect().top <= mid) stop = i;
          });
          best = { chapter: c.n, stop, progress };
        }
      }
      const s = getState();
      if (s.chapter !== best.chapter || s.stop !== best.stop || Math.abs(s.progress - best.progress) > 0.01)
        setState(best);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <div className="vtf">
      <Stage />
      <Chrome />
      <main className="story">
        {CHAPTERS.map((c) => {
          const View = CHAPTER_VIEWS[c.n];
          return <View key={c.id} words={c} />;
        })}
      </main>
      <Hood />
      <Guide />
    </div>
  );
}
