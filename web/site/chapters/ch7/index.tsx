"use client";
// Chapter 7 · The real table. The phone photo against its as-placed 3D twin, rendered from the
// phone's own estimated pose (a drag wipe). Then "Check the plan": the five objects slide from
// planned to measured (REAL_OBJECTS, drawn as a top view on the clock, and stage.slide when the
// stage is live), the planned question's gap is measured and stamped, then the question asked
// instead (REAL_CHOSEN) and the results. Words: content/story/ch7.json.

import "../chapters-c.css";
import { useCallback, useEffect, useRef } from "react";
import type { ChapterWords, ControlWords } from "../../engine/types";
import { SITE, entry, fill, num, t } from "../../engine/words";
import {
  getControl,
  registerAction,
  setState,
  useControl,
  useSite,
} from "../../engine/store";
import { DUR, tween } from "../../engine/clock";
import { stage } from "../../stage/api";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { seg, usePlay } from "../ch5/play";

const SCENE = "hero_0297_asplaced";
const PHOTO = `/data_real/${SCENE}/front.jpg`;
const TWIN = "/site/media/c/real_twin.jpg";
const CHECK_MS = 7000;
const WIPE_DEFAULT = 0.94;

type Obj = {
  name: string;
  planned_cm: number[];
  measured_cm: number[];
  offset_cm: number;
};
type Size = { across_cm: number; planned_across_cm: number };
type Chosen = {
  question: string;
  answer: string;
  task_index: number;
  scene: string;
};

export default function Ch7({ words }: { words: ChapterWords }) {
  const controls = (words.controls ?? {}) as Record<string, ControlWords>;
  const chapter = useSite((s) => s.chapter);

  // the stage shows the twin from the phone's position while this chapter is on screen
  useEffect(() => {
    if (chapter !== 7) return;
    stage
      .load({ pack: "data_real", sceneId: SCENE })
      .then(() => stage.shot("eye_front"))
      .catch(() => {});
  }, [chapter]);

  return (
    <ChapterFrame words={words} className="c-ch7">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id}>
          {s.id === "ch7.wipe" ? (
            <WipeStop focus={s.focus} card={controls["ch7.wipe"]} />
          ) : null}
          {s.id === "ch7.refuse" ? (
            <CheckStop focus={s.focus} card={controls["ch7.check"]} />
          ) : null}
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}

// ---------------------------------------------------------------- the wipe

function WipeStop({ focus, card }: { focus: string; card?: ControlWords }) {
  const [w, setW] = useControl<number>("ch7.wipe", WIPE_DEFAULT);
  const frame = useRef<HTMLDivElement>(null);
  const drag = useRef(false);
  const cancel = useRef<() => void>(() => {});

  const set = useCallback((v: number) => {
    setState((s) => ({
      controls: { ...s.controls, "ch7.wipe": Math.max(0, Math.min(1, v)) },
    }));
  }, []);

  // a press (the guide, the film) moves the wipe on the clock
  useEffect(
    () =>
      registerAction("ch7.wipe", (value) => {
        const to = typeof value === "number" ? value : 0.5;
        const from = (getControl<number>("ch7.wipe") ?? WIPE_DEFAULT) as number;
        cancel.current();
        return new Promise<void>((done) => {
          cancel.current = tween({
            dur: DUR.move * 1.6,
            onUpdate: (k) => set(from + (to - from) * k),
            onDone: done,
          });
        });
      }),
    [set],
  );

  const at = (clientX: number) => {
    const r = frame.current?.getBoundingClientRect();
    if (!r) return;
    cancel.current();
    set((clientX - r.left) / r.width);
  };

  return (
    <div className="c-panel c7w" data-focus={focus}>
      <div
        ref={frame}
        className="c-frame c-frame-43 c7w-frame"
        role="slider"
        aria-label={fill(card?.label)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(100 * w)}
        tabIndex={0}
        onPointerDown={(e) => {
          drag.current = true;
          (e.target as Element).setPointerCapture?.(e.pointerId);
          at(e.clientX);
        }}
        onPointerMove={(e) => drag.current && at(e.clientX)}
        onPointerUp={() => (drag.current = false)}
        onPointerCancel={() => (drag.current = false)}
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft") set(w - 0.05);
          if (e.key === "ArrowRight") set(w + 0.05);
        }}
      >
        <img src={TWIN} alt={t(7, "twin")} draggable={false} />
        <img
          src={PHOTO}
          alt={t(7, "photo")}
          draggable={false}
          style={{ clipPath: `inset(0 ${100 - 100 * w}% 0 0)` }}
        />
        <span className="c7w-line" style={{ left: `${100 * w}%` }}>
          <span className="c7w-knob" />
        </span>
        <span className="c7w-tag left" style={{ opacity: w > 0.12 ? 1 : 0 }}>
          {t(7, "photo")}
        </span>
        <span className="c7w-tag right" style={{ opacity: w < 0.88 ? 1 : 0 }}>
          {t(7, "twin")}
        </span>
      </div>
      <p className="c-note">{fill(card?.label)}</p>
      <ControlCard card={card?.card} focus="ch7.wipe" />
    </div>
  );
}

// ---------------------------------------------------------------- check the plan

function short(name: string): string {
  const w = name.trim().split(/\s+/);
  return w[w.length - 1];
}

function CheckStop({ focus, card }: { focus: string; card?: ControlWords }) {
  const [runs, setRuns] = useControl<number>("ch7.check", 0);
  const runsRef = useRef(runs);
  runsRef.current = runs;
  useEffect(
    () =>
      registerAction("ch7.check", () => {
        setRuns(runsRef.current + 1);
      }),
    [setRuns],
  );
  // the stage's objects slide too, when it is live
  useEffect(() => {
    if (runs > 0) {
      stage
        .slide({ to: "planned", dur: 0 })
        .then(() => stage.slide({ to: "measured", dur: CHECK_MS * 0.28 }))
        .catch(() => {});
    }
  }, [runs]);
  const p = usePlay(runs, CHECK_MS);

  const objs = entry<Record<string, Obj>>("REAL_OBJECTS") ?? {};
  const sizes = entry<Record<string, Size>>("REAL_OBJECT_SIZES") ?? {};
  const mat = entry<number[]>("REAL_MAT_CM") ?? [0, 0];
  const chosen = entry<Chosen>("REAL_CHOSEN");

  // at rest: the plan. Pressed: the objects slide to where they stood, then the planned trap's
  // gap is drawn between its two objects, the tape is laid in it, and the verdict is stamped.
  const slide = seg(p, 0.04, 0.3);
  const gapIn = seg(p, 0.34, 0.44);
  const tapeIn = seg(p, 0.44, 0.52);
  const yesIn = seg(p, 0.52, 0.58);
  const stamp = seg(p, 0.6, 0.66);
  const asked = seg(p, 0.72, 0.8);
  const result = seg(p, 0.82, 0.92);

  const S = 10; // svg units per cm
  const mw = mat[0] * S;
  const md = mat[1] * S;
  const X = (cm: number) => mw / 2 + cm * S;
  const Y = (cm: number) => md / 2 - cm * S; // the back edge at the top

  // the planned trap: room for the tape between its two objects, where they stood
  const pair = entry<{ a: string; b: string; item: string }>("REAL_TRAP_PAIR");
  const tr = (num("REAL_TAPE") * S) / 2;
  const geom = (() => {
    const A = pair && objs[pair.a];
    const B = pair && objs[pair.b];
    if (!pair || !A || !B) return null;
    const ra = ((sizes[pair.a]?.across_cm ?? 0) * S) / 2;
    const rb = ((sizes[pair.b]?.across_cm ?? 0) * S) / 2;
    const ax = X(A.measured_cm[0]);
    const ay = Y(A.measured_cm[1]);
    const bx = X(B.measured_cm[0]);
    const by = Y(B.measured_cm[1]);
    const len = Math.hypot(bx - ax, by - ay) || 1;
    const ux = (bx - ax) / len;
    const uy = (by - ay) / len;
    const sx = ax + ux * ra;
    const sy = ay + uy * ra;
    const ex = bx - ux * rb;
    const ey = by - uy * rb;
    // a unit normal to the gap, for the end ticks and the two labels
    const nx = uy;
    const ny = -ux;
    return { sx, sy, ex, ey, mx: (sx + ex) / 2, my: (sy + ey) / 2, nx, ny };
  })();

  return (
    <div className="c-panel c7c" data-focus={focus}>
      <div className="c7c-grid">
        <figure className="c7c-top">
          <p className="c-label">{t(7, "top")}</p>
          <svg
            viewBox={`-12 -12 ${mw + 24} ${md + 74}`}
            className="c7c-svg"
            role="img"
            aria-label={t(7, "top")}
          >
            <rect x={0} y={0} width={mw} height={md} className="c7-mat" />
            {Array.from({ length: Math.floor(mat[0] / 10) + 1 }, (_, i) => (
              <line
                key={`x${i}`}
                x1={i * 10 * S}
                x2={i * 10 * S}
                y1={0}
                y2={md}
                className="c7-grid"
              />
            ))}
            {Array.from({ length: Math.floor(mat[1] / 10) + 1 }, (_, i) => (
              <line
                key={`y${i}`}
                x1={0}
                x2={mw}
                y1={md - i * 10 * S}
                y2={md - i * 10 * S}
                className="c7-grid"
              />
            ))}
            {Object.entries(objs).map(([id, o]) => {
              const sz = sizes[id];
              const r0 = ((sz?.planned_across_cm ?? 0) * S) / 2;
              const r1 = ((sz?.across_cm ?? 0) * S) / 2;
              const px = X(o.planned_cm[0]);
              const py = Y(o.planned_cm[1]);
              const mx = X(o.measured_cm[0]);
              const my = Y(o.measured_cm[1]);
              const cx = px + (mx - px) * slide;
              const cy = py + (my - py) * slide;
              const r = r0 + (r1 - r0) * slide;
              const lx = slide > 0 ? cx : px;
              const below = py > md / 2; // labels go to the side away from the mat's middle
              const ly = below
                ? Math.max(py + r0, slide > 0 ? cy + r : py + r0) + 20
                : Math.min(py - r0, slide > 0 ? cy - r : py - r0) - 10;
              return (
                <g key={id}>
                  <circle cx={px} cy={py} r={r0} className="c7-planned" />
                  {slide > 0 ? (
                    <>
                      <line
                        x1={px}
                        y1={py}
                        x2={cx}
                        y2={cy}
                        className="c7-trail"
                      />
                      <circle
                        cx={cx}
                        cy={cy}
                        r={r}
                        className="c7-obj"
                        style={{ opacity: Math.min(1, slide * 3) }}
                      />
                    </>
                  ) : null}
                  <text x={lx} y={ly} className="c7-name" textAnchor="middle">
                    {short(o.name)}
                  </text>
                </g>
              );
            })}
            {geom && gapIn > 0 ? (
              <g className="c7-gapdraw">
                <line
                  x1={geom.sx}
                  y1={geom.sy}
                  x2={geom.sx + (geom.ex - geom.sx) * gapIn}
                  y2={geom.sy + (geom.ey - geom.sy) * gapIn}
                  className="c7-gapline"
                />
                {[
                  [geom.sx, geom.sy],
                  [geom.ex, geom.ey],
                ].map(([x, y], i) => (
                  <line
                    key={i}
                    x1={x - geom.nx * 9}
                    y1={y - geom.ny * 9}
                    x2={x + geom.nx * 9}
                    y2={y + geom.ny * 9}
                    className="c7-gapline"
                    style={{ opacity: i === 0 || gapIn >= 1 ? 1 : 0 }}
                  />
                ))}
                <circle
                  cx={geom.mx}
                  cy={geom.my}
                  r={tr}
                  className="c7-tape"
                  style={{ opacity: tapeIn }}
                />
                {/* the two measures, in the strip under the mat, with one leader to the gap */}
                <line
                  x1={geom.mx}
                  y1={geom.my}
                  x2={geom.mx}
                  y2={md + 26}
                  className="c7-leader"
                  style={{ opacity: gapIn }}
                />
                <text
                  x={geom.mx - 10}
                  y={md + 44}
                  className="c7-gaplbl"
                  textAnchor="end"
                  style={{ opacity: gapIn }}
                >
                  {t(7, "mat_gap")}
                </text>
                <text
                  x={geom.mx + 10}
                  y={md + 44}
                  className="c7-tapelbl"
                  textAnchor="start"
                  style={{ opacity: tapeIn }}
                >
                  {t(7, "mat_tape")}
                </text>
              </g>
            ) : null}
          </svg>
          <div className="c7c-legend">
            <span className="c7-key planned" /> {t(7, "planned")}
            <span
              style={{
                opacity: slide,
                display: "inline-flex",
                alignItems: "center",
                gap: 10,
              }}
            >
              <span className="c7-key measured" /> {t(7, "measured")}
            </span>
          </div>
          {slide > 0 ? (
            <figcaption style={{ opacity: slide }}>{t(7, "moves")}</figcaption>
          ) : null}
        </figure>

        <div className="c7c-side">
          <div>
            <p className="c-label">{t(7, "planned_question")}</p>
            <button
              className="c-btn"
              data-focus="ch7.check.button"
              data-press
              onClick={() => setRuns(runs + 1)}
            >
              {fill(card?.label)}
            </button>
          </div>
          {gapIn > 0 ? (
            <div className="c7c-gap" style={{ opacity: gapIn }}>
              <p className="c7c-gaptext number">{t(7, "gap")}</p>
              <p className="c-note" style={{ opacity: yesIn }}>
                {t(7, "bar_spare")} · {t(7, "bar_yes")}
              </p>
              <p
                className="c7-stamp"
                style={{
                  opacity: stamp,
                  transform: `scale(${1.08 - 0.08 * stamp})`,
                }}
              >
                {t(7, "stamp")}
              </p>
            </div>
          ) : null}
          {asked > 0 ? (
            <div className="c7c-asked" style={{ opacity: asked }}>
              <p className="c-label">{t(7, "asked")}</p>
              {chosen ? (
                <>
                  <p className="c7c-q">“{chosen.question}”</p>
                  <p>
                    <span className="tag-truth">
                      {SITE["label.truth"]}: {chosen.answer}
                    </span>
                  </p>
                </>
              ) : null}
            </div>
          ) : null}
          {result > 0 ? (
            <div className="c7c-result" style={{ opacity: result }}>
              <p>{t(7, "result")}</p>
              <p className="muted">{t(7, "honest")}</p>
            </div>
          ) : null}
          <ControlCard card={card?.card} focus="ch7.check" />
        </div>
      </div>
    </div>
  );
}
