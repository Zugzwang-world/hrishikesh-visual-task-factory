"use client";
// Chapter 5 · Turn the dials. Three dials (hidden evidence, camera quality, objects on the table).
// The example picture changes with the dial; each Claude setting's dot moves along its measured
// curve (DIAL_CURVES, from findings.json). Words: content/story/ch5.json.

import "../chapters-c.css";
import { useEffect, useRef, useState } from "react";
import type { ChapterWords, ControlWords } from "../../engine/types";
import { entry, fill, t } from "../../engine/words";
import {
  getControl,
  registerAction,
  setState,
  useControl,
} from "../../engine/store";
import { DUR } from "../../engine/clock";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { seg, slot, useGlide, usePlay } from "./play";

type Axis = "visible" | "camera" | "objects";
const AXES: Axis[] = ["visible", "camera", "objects"];
type Curve = { bin: string; accuracy: number; ci95: number[] };
type Curves = Record<
  Axis,
  { title: string; bins: string[]; models: Record<string, Curve[]> }
>;
type VisEx = {
  bin: number;
  label: string;
  scene: string;
  camera: string;
  visible: number;
  question: string;
  image: string;
};
type ObjEx = {
  role: string;
  scene: string;
  n_objects: number;
  bin: number;
  image: string;
};
type GapRow = { setting: string; label: string };

const N = 5;

export default function Ch5({ words }: { words: ChapterWords }) {
  const curves = entry<Curves>("DIAL_CURVES");
  const visEx = entry<VisEx[]>("DIAL_VISIBLE_EXAMPLES") ?? [];
  const objEx = entry<ObjEx[]>("DIAL_OBJECT_EXAMPLES") ?? [];
  const labels = Object.fromEntries(
    (entry<GapRow[]>("GAP_BY_MODEL") ?? []).map((g) => [g.setting, g.label]),
  );
  const controls = (words.controls ?? {}) as Record<string, ControlWords>;

  const [axis, setAxis] = useControl<Axis>("ch5.axis", "visible");
  const [visible] = useControl<number>("ch5.visible", 0);
  const [camera] = useControl<number>("ch5.camera", 0);
  const [objects] = useControl<number>("ch5.objects", 0);
  const levels: Record<Axis, number> = { visible, camera, objects };

  // what a press does (the guide and the film press the same thing)
  useEffect(() => {
    const offs = AXES.map((a) =>
      registerAction(`ch5.${a}`, (value) => {
        const bins = curves?.[a]?.bins ?? [];
        const cur = (getControl<number>(`ch5.${a}`) ?? 0) as number;
        const v =
          typeof value === "number"
            ? value
            : (cur + 1) % Math.max(1, bins.length);
        setState((s) => ({
          controls: { ...s.controls, [`ch5.${a}`]: v, "ch5.axis": a },
        }));
      }),
    );
    return () => offs.forEach((f) => f());
  }, [curves]);

  // the curves draw in each time the visitor moves to another dial
  const [axisRun, setAxisRun] = useState(0);
  const lastAxis = useRef(axis);
  useEffect(() => {
    if (lastAxis.current !== axis) {
      lastAxis.current = axis;
      setAxisRun((r) => r + 1);
    }
  }, [axis]);
  const drawP = usePlay(axisRun, DUR.move * 1.4);
  const draw = axisRun > 0 ? drawP : 1;

  const level = levels[axis];
  const pos = useGlide(level, DUR.move);
  const ax = curves?.[axis];

  // the example for this dial and level
  let img: string | null = null;
  let caption = "";
  let quote = "";
  if (axis === "camera" && ax) {
    img = `/site/media/c/camera_${ax.bins[level]?.toLowerCase()}.jpg`;
    caption = t(5, "camera_example");
  } else if (axis === "visible") {
    const ex = visEx.find((x) => x.bin === level);
    if (ex) {
      img = ex.image;
      caption = slot(t(5, "visible_example"), { pct: ex.visible });
      quote = ex.question;
    }
  } else {
    const ex = objEx.find((x) => x.bin === level);
    if (ex) {
      img = ex.image;
      caption = slot(t(5, "objects_example"), { n: ex.n_objects });
    }
  }

  const levelName = (a: Axis, i: number) => {
    if (a === "camera")
      return (
        ((controls["ch5.camera"]?.levels as string[]) ?? [])[i] ??
        curves?.camera.bins[i] ??
        ""
      );
    // plain words around the measured bins: "All in view", "80–99% in view", "2–5 objects"
    const bin = curves?.[a]?.bins[i] ?? "";
    let name = bin;
    if (a === "visible")
      name =
        i === 0 ? t(5, "visible_all") : slot(t(5, "visible_level"), { bin });
    if (a === "objects") name = slot(t(5, "objects_level"), { bin });
    return name.charAt(0).toUpperCase() + name.slice(1);
  };

  return (
    <ChapterFrame words={words} className="c-ch5">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id}>
          <div className="c-panel c5" data-focus={s.focus}>
            <div className="c5-figure">
              <div>
                <p className="c-label">
                  {fill(controls[`ch5.${axis}`]?.label)} ·{" "}
                  {levelName(axis, level)}
                </p>
                <Example
                  img={img}
                  caption={caption}
                  quote={quote}
                  none={t(5, "none_example")}
                />
              </div>
              <div className="c5-chart">
                {ax ? (
                  <Chart
                    title={fill(controls[`ch5.${axis}`]?.label)}
                    bins={ax.bins.map((_, i) => levelName(axis, i))}
                    models={ax.models}
                    labels={labels}
                    pos={pos}
                    level={level}
                    draw={draw}
                    yLabel={t(5, "accuracy")}
                  />
                ) : null}
                <p className="c-note">{t(5, "models")}</p>
              </div>
            </div>
            <div className="c5-dials">
              {AXES.map((a) => {
                const bins = curves?.[a]?.bins ?? [];
                return (
                  <div
                    key={a}
                    className={`c5-dial${axis === a ? " on" : ""}`}
                    data-focus={`ch5.${a}`}
                  >
                    <p className="c-label">
                      {fill(controls[`ch5.${a}`]?.label)}
                    </p>
                    <div
                      className="c-seg"
                      role="radiogroup"
                      aria-label={fill(controls[`ch5.${a}`]?.label)}
                    >
                      {bins.map((_, i) => (
                        <button
                          key={i}
                          role="radio"
                          data-value={i}
                          aria-checked={axis === a && levels[a] === i}
                          className={`c-seg-btn${levels[a] === i ? " sel" : ""}${axis === a && levels[a] === i ? " on" : ""}`}
                          onClick={() => {
                            setAxis(a);
                            setState((st) => ({
                              controls: {
                                ...st.controls,
                                [`ch5.${a}`]: i,
                                "ch5.axis": a,
                              },
                            }));
                          }}
                        >
                          {levelName(a, i)}
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
            <ControlCard
              card={controls[`ch5.${axis}`]?.card}
              focus={`ch5.${axis}`}
            />
          </div>
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}

/** The example picture, crossfading on the clock when it changes. */
function Example({
  img,
  caption,
  quote,
  none,
}: {
  img: string | null;
  caption: string;
  quote: string;
  none: string;
}) {
  const [layers, setLayers] = useState<{
    prev: string | null;
    cur: string | null;
    run: number;
  }>({ prev: null, cur: img, run: 0 });
  useEffect(() => {
    setLayers((l) =>
      l.cur === img ? l : { prev: l.cur, cur: img, run: l.run + 1 },
    );
  }, [img]);
  const p = usePlay(layers.run, DUR.quick * 1.6);
  const k = layers.run > 0 ? p : 1;
  return (
    <figure className="c5-example">
      <div className="c-frame c-frame-43">
        {layers.prev ? (
          <img src={layers.prev} alt="" style={{ opacity: 1 - k }} />
        ) : null}
        {layers.cur ? (
          <img src={layers.cur} alt={caption} style={{ opacity: k }} />
        ) : (
          <div className="c-empty" style={{ opacity: k }}>
            <p>{none}</p>
          </div>
        )}
      </div>
      <figcaption>
        {layers.cur ? caption : null}
        {layers.cur && quote ? (
          <span className="c-quote">“{quote}”</span>
        ) : null}
      </figcaption>
    </figure>
  );
}

const W = 540;
const H = 268;
const PAD = { l: 40, r: 16, t: 20, b: 52 };

function Chart({
  title,
  bins,
  models,
  labels,
  pos,
  level,
  draw,
  yLabel,
}: {
  title: string;
  bins: string[];
  models: Record<string, Curve[]>;
  labels: Record<string, string>;
  pos: number;
  level: number;
  draw: number;
  yLabel: string;
}) {
  const keys = Object.keys(models);
  const all = keys.flatMap((k) => models[k].map((b) => b.accuracy));
  const lo = Math.floor((Math.min(...all) - 4) / 10) * 10;
  const hi = Math.ceil((Math.max(...all) + 4) / 10) * 10;
  const n = bins.length;
  const x = (i: number) =>
    PAD.l + (n <= 1 ? 0 : (i * (W - PAD.l - PAD.r)) / (n - 1));
  const y = (v: number) => PAD.t + ((hi - v) * (H - PAD.t - PAD.b)) / (hi - lo);
  const ticks: number[] = [];
  for (let v = lo; v <= hi; v += 10) ticks.push(v);
  const at = (c: Curve[], p: number) => {
    const i = Math.max(0, Math.min(n - 1, Math.floor(p)));
    const j = Math.min(n - 1, i + 1);
    const f = p - i;
    return c[i].accuracy + (c[j].accuracy - c[i].accuracy) * f;
  };
  return (
    <>
      <svg
        className="c-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={title}
      >
        <text x={0} y={PAD.t - 8} className="c-axis-label">
          {yLabel}
        </text>
        {ticks.map((v) => (
          <g key={v}>
            <line
              x1={PAD.l}
              x2={W - PAD.r}
              y1={y(v)}
              y2={y(v)}
              className="c-grid"
            />
            <text
              x={PAD.l - 8}
              y={y(v) + 4}
              className="c-tick"
              textAnchor="end"
            >
              {v}%
            </text>
          </g>
        ))}
        {bins.map((b, i) => (
          <text
            key={i}
            x={x(i)}
            y={H - PAD.b + 20 + (i % 2) * 17}
            className={`c-tick${i === level ? " on" : ""}`}
            textAnchor={i === 0 ? "start" : i === n - 1 ? "end" : "middle"}
          >
            {b}
          </text>
        ))}
        <line
          x1={x(pos)}
          x2={x(pos)}
          y1={PAD.t}
          y2={H - PAD.b}
          className="c-cursor"
        />
        {keys.map((k, mi) => {
          const pts = models[k]
            .map((b, i) => `${x(i)},${y(b.accuracy)}`)
            .join(" ");
          const len = 2000;
          return (
            <g key={k} className={`c-model c-m${mi}`}>
              <polyline
                points={pts}
                fill="none"
                style={{
                  strokeDasharray: `${len * seg(draw, mi * 0.08, 0.7 + mi * 0.08)} ${len}`,
                }}
                className="c-line"
              />
              <circle
                cx={x(pos)}
                cy={y(at(models[k], pos))}
                r={5}
                className="c-dot"
                style={{ opacity: seg(draw, 0.6, 1) }}
              />
            </g>
          );
        })}
      </svg>
      <ul className="c-legend">
        {keys.map((k, mi) => (
          <li
            key={k}
            className={`c-m${mi}`}
            style={{ opacity: seg(draw, 0.5, 1) }}
          >
            <span className="c-swatch" />
            <b className="number">{models[k][level]?.accuracy}%</b>{" "}
            {labels[k] ?? k}
          </li>
        ))}
      </ul>
    </>
  );
}
