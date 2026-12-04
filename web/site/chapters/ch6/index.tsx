"use client";
// Chapter 6 · It hunts for failures. A labelled replay of the hunt run's real records:
// the candidates (out/v1_hard/hunt_screen.jsonl, via media_c.py) swept by the geometry check,
// the kept ones lit, traps per scene from YIELD_V1 to YIELD_HARD; then the sealed prediction
// opened beside the measured scores (HUNT_PREDICTION); then twelve hard cases in the Explorer.

import "../chapters-c.css";
import { useEffect, useRef, useState } from "react";
import type { ChapterWords, ControlWords } from "../../engine/types";
import { SITE, entry, fill, num, t } from "../../engine/words";
import { registerAction, useControl } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { seg, usePlay } from "../ch5/play";

type Hunt = {
  score: number[];
  traps: number[];
  kept: number[];
  score_max: number;
};
type Pred = {
  setting: string;
  label: string;
  predicted: number;
  predicted_ci95: number[];
  observed: number;
  inside: boolean;
};
type Case = {
  task_id: string;
  scene_id: string;
  task_index: number;
  question: string;
  truth: string | string[];
  shortcut_answer: string | string[];
  thumb: string;
};

const HUNT_MS = 6400;

/** Each file is fetched once per page, however often the chapter mounts. */
const cache = new Map<string, Promise<Response>>();
function once(url: string): Promise<Response> {
  if (!cache.has(url)) cache.set(url, fetch(url));
  return cache.get(url)!.then((r) => r.clone());
}
const OPEN_MS = 3400;

export default function Ch6({ words }: { words: ChapterWords }) {
  const controls = (words.controls ?? {}) as Record<string, ControlWords>;
  const replay = t(6, "replay");
  return (
    <ChapterFrame words={words} className="c-ch6">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id}>
          {s.id === "ch6.hunt" ? (
            <HuntStop
              focus={s.focus}
              replay={replay}
              card={controls["ch6.hunt"]}
            />
          ) : null}
          {s.id === "ch6.predict" ? (
            <PredictStop
              focus={s.focus}
              replay={replay}
              card={controls["ch6.open"]}
            />
          ) : null}
          {s.id === "ch6.cases" ? (
            <CasesStop focus={s.focus} card={controls["ch6.cases"]} />
          ) : null}
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}

// ---------------------------------------------------------------- the hunt

function HuntStop({
  focus,
  replay,
  card,
}: {
  focus: string;
  replay: string;
  card?: ControlWords;
}) {
  const [runs, setRuns] = useControl<number>("ch6.hunt", 0);
  const runsRef = useRef(runs);
  runsRef.current = runs;
  useEffect(
    () => registerAction("ch6.hunt", () => setRuns(runsRef.current + 1)),
    [setRuns],
  );
  const p = usePlay(runs, HUNT_MS);

  const [data, setData] = useState<Hunt | null>(null);
  useEffect(() => {
    let live = true;
    once("/site/media/c/hunt.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => live && setData(d))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  const yv1 = num("YIELD_V1");
  const yh = num("YIELD_HARD");
  const ymax = Math.max(yv1, yh);
  const kShown = seg(p, 0.54, 0.64);
  return (
    <div className="c-panel c6" data-focus={focus}>
      <p className="c-replay">{replay}</p>
      <div className="c6-top">
        <button
          className="c-btn"
          data-focus="ch6.hunt.button"
          data-press
          onClick={() => setRuns(runs + 1)}
        >
          {fill(card?.label)}
        </button>
        <div className="c6-counts">
          <span className="c6-count">
            <b className="number">{fill("{{HUNT_CANDIDATES}}")}</b>{" "}
            {t(6, "candidates")}
          </span>
          <span className="c6-count lit" style={{ opacity: kShown }}>
            <b className="number">{fill("{{HUNT_KEPT}}")}</b> {t(6, "kept")}
          </span>
        </div>
      </div>
      <Field data={data} p={p} />
      <p className="c-note">
        {t(6, "geometry")} {t(6, "lit")}
      </p>
      <div className="c6-bottom">
        <div className="c6-yield">
          <p className="c-label">{t(6, "traps_per_scene")}</p>
          {[
            {
              label: t(6, "random"),
              v: yv1,
              text: fill("{{YIELD_V1}}"),
              a: 0.7,
              b: 0.8,
              lit: false,
            },
            {
              label: t(6, "hunted"),
              v: yh,
              text: fill("{{YIELD_HARD}}"),
              a: 0.8,
              b: 0.94,
              lit: true,
            },
          ].map((r) => {
            const k = seg(p, r.a, r.b);
            return (
              <div key={r.label} className="c6-bar-row">
                <span className="c6-bar-label">{r.label}</span>
                <span className="c6-bar-track">
                  <span
                    className={`c6-bar${r.lit ? " lit" : ""}`}
                    style={{ width: `${(100 * r.v * k) / ymax}%` }}
                  />
                </span>
                <span
                  className="c6-bar-val number"
                  style={{ opacity: k >= 1 ? 1 : 0 }}
                >
                  {r.text}
                </span>
              </div>
            );
          })}
        </div>
        <ControlCard card={card?.card} focus="ch6.hunt" />
      </div>
    </div>
  );
}

/** The candidates as points: at rest all of them, unlit; the check sweeps them; the kept ones stay lit. */
function Field({ data, p }: { data: Hunt | null; p: number }) {
  const wrap = useRef<HTMLDivElement>(null);
  const cv = useRef<HTMLCanvasElement>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setW(el.clientWidth));
    ro.observe(el);
    setW(el.clientWidth);
    return () => ro.disconnect();
  }, []);
  const n = data?.score.length ?? 0;
  const cols = w >= 900 ? 96 : w >= 600 ? 72 : 40;
  const rows = n ? Math.ceil(n / cols) : 0;
  const cell = w / cols;
  const h = Math.ceil(rows * cell);
  useEffect(() => {
    const c = cv.current;
    if (!c || !data || !w) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    c.width = Math.round(w * dpr);
    c.height = Math.round(h * dpr);
    const g = c.getContext("2d");
    if (!g) return;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const kept = new Set(data.kept);
    const sweepX = seg(p, 0.04, 0.5, (x) => x) * (cols + 2) - 1; // in columns
    const settle = seg(p, 0.54, 0.66);
    const r = Math.max(1.2, cell * 0.28);
    for (let i = 0; i < n; i++) {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const x = col * cell + cell / 2;
      const y = row * cell + cell / 2;
      const s = data.score[i] / Math.max(1, data.score_max);
      const swept = col < sweepX;
      let a = 0.22;
      if (swept && p > 0) a = 0.22 + 0.68 * s;
      const isKept = kept.has(i);
      if (settle > 0)
        a = isKept ? a + (1 - a) * settle : a + (0.1 - a) * settle;
      g.globalAlpha = a;
      g.fillStyle = isKept && settle > 0 ? "#7fd1cc" : "#f2efe8";
      g.beginPath();
      g.arc(
        x,
        y,
        isKept && settle > 0 ? r * (1 + 0.5 * settle) : r,
        0,
        Math.PI * 2,
      );
      g.fill();
    }
    // the check's sweep line
    if (p > 0.04 && p < 0.52) {
      g.globalAlpha = 0.6;
      g.fillStyle = "#7fd1cc";
      g.fillRect(Math.max(0, sweepX) * cell, 0, 1.5, h);
    }
    g.globalAlpha = 1;
  }, [data, p, w, h, n, cols, cell]);
  return (
    <div ref={wrap} className="c6-field" style={{ height: h || undefined }}>
      <canvas
        ref={cv}
        style={{ width: "100%", height: h }}
        aria-hidden="true"
      />
    </div>
  );
}

// ---------------------------------------------------------------- the prediction

function PredictStop({
  focus,
  replay,
  card,
}: {
  focus: string;
  replay: string;
  card?: ControlWords;
}) {
  const [runs, setRuns] = useControl<number>("ch6.open", 0);
  const runsRef = useRef(runs);
  runsRef.current = runs;
  useEffect(
    () => registerAction("ch6.open", () => setRuns(runsRef.current + 1)),
    [setRuns],
  );
  const p = usePlay(runs, OPEN_MS);
  const rows = entry<Pred[]>("HUNT_PREDICTION") ?? [];
  const seal = 1 - seg(p, 0, 0.16);
  // the scale runs from nothing to just past the largest value on it
  const hi =
    Math.ceil(
      (Math.max(0, ...rows.flatMap((r) => [...r.predicted_ci95, r.observed])) +
        8) /
        10,
    ) * 10;
  const at = (v: number) => `${(100 * v) / hi}%`;
  return (
    <div className="c-panel c6p" data-focus={focus}>
      <p className="c-replay">{replay}</p>
      <div className={`c6p-card${p > 0 ? " open" : ""}`}>
        <div className="c6p-head">
          <span className="c6p-seal" style={{ opacity: seal }}>
            {t(6, "sealed")}
          </span>
          <span className="c6p-time">{t(6, "committed")}</span>
          <span className="c6p-time muted">{t(6, "first_batch")}</span>
        </div>
        <button
          className="c-btn"
          data-focus="ch6.open.button"
          data-press
          onClick={() => setRuns(runs + 1)}
        >
          {fill(card?.label)}
        </button>
        {p > 0 ? (
          <div className="c6p-rows">
            <div className="c6p-legend" style={{ opacity: seg(p, 0.16, 0.3) }}>
              <span className="c6p-key band" /> {t(6, "range")}
              <span className="c6p-key pred" /> {t(6, "predicted")}
              <span className="c6p-key meas" /> {t(6, "measured")}
            </div>
            {rows.map((r, i) => {
              const a = seg(p, 0.18 + i * 0.1, 0.34 + i * 0.1);
              const b = seg(p, 0.62 + i * 0.1, 0.76 + i * 0.1);
              return (
                <div key={r.setting} className="c6p-row" style={{ opacity: a }}>
                  <span className="c6p-name">{r.label}</span>
                  <span className="c6p-scale">
                    <span
                      className="c6p-band"
                      style={{
                        left: at(r.predicted_ci95[0]),
                        width: at(r.predicted_ci95[1] - r.predicted_ci95[0]),
                      }}
                    />
                    <span
                      className="c6p-pred"
                      style={{ left: at(r.predicted) }}
                    />
                    <span
                      className="c6p-meas"
                      style={{
                        left: at(r.observed),
                        opacity: b,
                        scale: String(0.4 + 0.6 * b),
                      }}
                    />
                    {i === rows.length - 1 ? (
                      <>
                        <span className="c6p-end lo">0%</span>
                        <span className="c6p-end hi">{hi}%</span>
                      </>
                    ) : null}
                  </span>
                  <span className="c6p-vals number">
                    <span>
                      {t(6, "predicted")} {r.predicted}%
                    </span>
                    <span style={{ opacity: b }}>
                      {t(6, "measured")} {r.observed}%
                    </span>
                  </span>
                </div>
              );
            })}
          </div>
        ) : null}
      </div>
      <ControlCard card={card?.card} focus="ch6.open" />
    </div>
  );
}

// ---------------------------------------------------------------- the hard cases

function words(v: string | string[] | null | undefined): string {
  if (v == null) return "";
  return Array.isArray(v) ? v.join(", ") : String(v);
}

function CasesStop({ focus, card }: { focus: string; card?: ControlWords }) {
  const [cases, setCases] = useState<Case[]>([]);
  useEffect(() => {
    let live = true;
    once("/data_hard/index.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => live && d && setCases(d.gallery ?? []))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);
  return (
    <div className="c-panel c6c" data-focus={focus}>
      <div className="c6c-top">
        <p className="c6c-line">{t(6, "hardest")}</p>
        <ControlCard card={card?.card} focus="ch6.cases" />
      </div>
      <div className="c6c-grid">
        {cases.map((c) => (
          <a
            key={c.task_id}
            className="c6c-case"
            href={`/explore/?pack=hard&scene=${c.scene_id}&task=${c.task_index + 1}`}
            data-focus={`ch6.case.${c.task_id}`}
          >
            <span className="c-frame c-frame-43">
              <img src={`/data_hard/${c.thumb}`} alt="" loading="lazy" />
            </span>
            <span className="c6c-q">{c.question}</span>
            <span className="c6c-tags">
              <span className="tag-truth">
                {SITE["label.truth"]}: {words(c.truth)}
              </span>
              <span className="tag-shortcut">
                {SITE["label.shortcut"]}: {words(c.shortcut_answer)}
              </span>
            </span>
            <span className="c6c-open">{t(6, "open_case")}</span>
          </a>
        ))}
      </div>
    </div>
  );
}
