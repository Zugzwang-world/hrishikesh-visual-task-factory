"use client";
// The stage (lane A): one WebGL canvas fixed behind the story, built from the packs' own scene
// files. It follows the words: when the story's (chapter, stop) changes and that stop names a
// shot, the camera goes there in one calm move on the engine clock. Chapters drive it directly
// through `stage` (api.ts). If WebGL fails, the scene's own picture stays in its place.

import { useEffect, useRef, useState } from "react";
import { DUR, now, tween } from "../engine/clock";
import { getState, registerAction, setState, useSite } from "../engine/store";
import { CHAPTERS } from "../engine/words";
import type { ShotName } from "../engine/types";
import { setStage, type SceneRef, type StageAPI } from "./api";
import type { World } from "./world";

/** The scene on stage at mount, and behind the chapters that don't ask for another. */
export const HOME: SceneRef = { pack: "data", sceneId: "scene_0103" };

/** How far the stage recedes behind flat content (a stop with no shot). */
const DIM_BEHIND = 0.78;

/** Which scene sits behind a chapter by default (a chapter's own load() call wins). */
const CHAPTER_SCENE: Record<number, SceneRef> = {
  0: HOME,
  1: HOME,
  2: HOME,
  // the factory: the first of the three scenes whose settle is replayed
  3: { pack: "data", sceneId: "scene_0014" },
  4: HOME,
  5: HOME,
  6: HOME,
  // the real table's as-placed twin
  7: { pack: "data_real", sceneId: "hero_0297_asplaced" },
  8: HOME,
  9: HOME,
};

function stillFor(ref: SceneRef): string {
  return `/${ref.pack}/${ref.sceneId}/front.jpg`;
}

export default function Stage() {
  const host = useRef<HTMLDivElement>(null);
  const labels = useRef<HTMLDivElement>(null);
  const veil = useRef<HTMLDivElement>(null);
  const worldRef = useRef<World | null>(null);
  const [live, setLive] = useState(false);
  const [still, setStill] = useState(stillFor(HOME));
  const stillRef = useRef<HTMLImageElement>(null);
  // the still gives way to the live scene on the clock (and comes back if WebGL is lost)
  useEffect(() => {
    const img = stillRef.current;
    if (!img) return;
    const from = parseFloat(img.style.opacity || "0.55");
    const to = live ? 0 : 0.55;
    img.style.visibility = "visible";
    return tween({
      dur: DUR.move,
      onUpdate: (k) => {
        img.style.opacity = String(from + (to - from) * k);
      },
      onDone: () => {
        if (live) img.style.visibility = "hidden";
      },
    });
  }, [live]);
  const chapter = useSite((s) => s.chapter);
  const stop = useSite((s) => s.stop);
  const film = useSite((s) => s.film);

  // Mount the world once (three is loaded on demand, so the first paint stays light).
  useEffect(() => {
    let cancelled = false;
    let w: World | null = null;
    (async () => {
      try {
        const mod = await import("./world");
        if (cancelled || !host.current || !labels.current || !veil.current) return;
        // ?still=1 shows the fallback on purpose (to check it without breaking WebGL)
        if (new URLSearchParams(window.location.search).get("still") === "1") throw new Error("still");
        w = mod.createWorld(host.current, labels.current, veil.current);
        worldRef.current = w;
        w.onDrag(() => {
          // the visitor turned the scene themselves
          setState((s) => ({ controls: { ...s.controls, "ch1.turn": true } }));
        });
        w.onLost(() => setLive(false));
        w.setFilm(getState().film);
        const s = getState();
        const first = CHAPTER_SCENE[s.chapter] ?? HOME;
        await w.load(first);
        if (cancelled) return;
        setStage(withStill(w, setStill));
        (window as unknown as { __stage?: World }).__stage = w; // for checks and the recorder
        setLive(true);
        const shot = CHAPTERS[s.chapter]?.stops[s.stop]?.shot;
        last.current = { chapter: s.chapter, stop: s.stop };
        if (shot && shot !== "arrival") follow(w, shot, true);
        else if (!shot) {
          void w.dim(DIM_BEHIND, { dur: 0 });
          w.drift();
        }
      } catch {
        // no WebGL: the still stays
        if (w) {
          try {
            w.dispose();
          } catch {}
        }
        worldRef.current = null;
        setLive(false);
        if (!cancelled) setStage(stillStage(setStill));
      }
    })();
    return () => {
      cancelled = true;
      if (w) w.dispose();
      worldRef.current = null;
    };
  }, []);

  // Chapter 1's turn: the guide (or the film) presses it, and the stage turns itself.
  useEffect(
    () =>
      registerAction("ch1.turn", async () => {
        setState((s) => ({ controls: { ...s.controls, "ch1.turn": true } }));
        await worldRef.current?.turn(40);
      }),
    [],
  );

  useEffect(() => {
    worldRef.current?.setFilm(film);
  }, [film]);

  // Follow the words.
  const last = useRef({ chapter: -1, stop: -1 });
  const chapterStart = useRef(0);
  useEffect(() => {
    const w = worldRef.current;
    if (!w || !live) return;
    const prev = last.current;
    last.current = { chapter, stop };
    if (prev.chapter === chapter && prev.stop === stop) return;
    const chapterChanged = prev.chapter !== chapter && prev.chapter !== -1;
    if (chapterChanged) chapterStart.current = now();
    if (chapterChanged) {
      // every chapter starts from its own default state (the whole viewport, nothing marked)
      w.clear();
      void w.home();
      w.inset(null);
      const ref = CHAPTER_SCENE[chapter];
      if (ref) void w.load(ref);
    }
    const shot = CHAPTERS[chapter]?.stops[stop]?.shot;
    const prevShot = CHAPTERS[prev.chapter]?.stops[prev.stop]?.shot;
    // the same shot on the next stop of a chapter holds the view (what the visitor turned stays)
    if (shot && !chapterChanged && shot === prevShot && prev.chapter === chapter) return;
    if (shot) follow(w, shot, false);
    // (chapters start loading and framing a little before they arrive, so a use just before counts)
    else if (w.lastUse() < chapterStart.current - 3000) {
      // flat content in front: the stage recedes and drifts (any move on stage lights it again).
      // A chapter that is using the stage (a shot, the lens, a replay) keeps it as it left it.
      void w.dim(DIM_BEHIND);
      w.drift();
    }
  }, [chapter, stop, live]);

  return (
    <div className="stage" aria-hidden="true">
      {/* the scene's own picture: under the canvas while it loads, and in its place if WebGL fails */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        ref={stillRef}
        src={still}
        alt=""
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          objectFit: "cover",
          opacity: 0.55,
        }}
      />
      <div ref={host} style={{ position: "absolute", inset: 0 }} />
      <div
        style={{
          position: "absolute",
          inset: 0,
          pointerEvents: "none",
          background:
            "radial-gradient(ellipse 120% 90% at 50% 45%, rgba(11,13,18,0) 55%, rgba(11,13,18,0.55) 100%)",
        }}
      />
      <div ref={labels} style={{ position: "absolute", inset: 0, pointerEvents: "none", overflow: "hidden" }} />
      <div
        ref={veil}
        style={{ position: "absolute", inset: 0, pointerEvents: "none", background: "var(--ground)", opacity: 0 }}
      />
    </div>
  );
}

/** Shots named by the words. The robot's eye shows its own picture; the pull-back lets it go. */
function follow(w: World, shot: ShotName, instant: boolean) {
  const dur = instant ? 0 : undefined;
  if (shot === "eye_front" || shot === "eye_overhead" || shot === "eye_gripper") {
    void w.lens(false, { camera: shot.slice(4) as "front" | "overhead" | "gripper", dur });
    return;
  }
  if (shot === "pullback") {
    void w.lens(true, { dur });
    return;
  }
  if (shot !== "cameras") w.cameras(false);
  void w.shot(shot, { dur });
}

/** Without WebGL: every call resolves at once, and load() swaps the still to that scene's picture. */
function stillStage(setStill: (s: string) => void): StageAPI {
  const done = async () => {};
  return {
    live: false,
    load: async (ref) => setStill(stillFor(ref)),
    shot: done,
    lens: done,
    mark: () => {},
    measure: () => {},
    travel: done,
    settle: done,
    cameras: () => {},
    slide: done,
    clear: () => {},
    dim: done,
    turn: done,
    home: done,
    inset: () => {},
    drift: () => {},
    zoom: done,
  };
}

/** Keep the fallback still on the current scene's picture. */
function withStill(w: World, setStill: (s: string) => void): World {
  const load = w.load.bind(w);
  w.load = async (ref) => {
    setStill(stillFor(ref));
    await load(ref);
  };
  return w;
}
