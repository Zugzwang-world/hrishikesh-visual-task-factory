"use client";
// Chapter 1 · What the robot sees (lane B). Words: content/story/ch1.json. Data: the v1 pack's
// scene_0103, front camera, task t08138724d906efd6, read through numbers.json (B_TRAP and the two
// lengths from the program's own trace; scripts/site/numbers_b.py). Nothing is recomputed here.

import { useEffect, useRef, useState } from "react";
import { tween, DUR } from "../../engine/clock";
import type { ChapterWords } from "../../engine/types";
import { fill, num, t, SITE } from "../../engine/words";
import { registerAction, useControl, getState } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { stage } from "../../stage/api";
import { cw, insetBeside, seg, tok, useAt, usePicture, useStageLive, ShortcutTag, TruthTag, type TaskCard } from "../ch0/kit";
import "../chapters-b.css";

const SCENE = { pack: "data" as const, sceneId: "scene_0103" };

function verdict(pick: string, c: TaskCard): string {
  if (pick === c.truth) return t(1, "right");
  if (pick === c.shortcut) return t(1, "wrong");
  return t(1, "wrong_other");
}

/** The robot's picture with the two marks; after a pick the marks name the truth and the shortcut. */
function Photo({ c, show, lines }: { c: TaskCard; show: number; lines: number }) {
  const [w, h] = c.image_size ?? [1024, 768];
  const tip = c.tip_uv;
  const truthCm = num("B_TRAP_TRUTH_CM");
  const shortCm = num("B_TRAP_SHORTCUT_CM");
  return (
    <figure className="b-photo">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={c.image} alt={c.question} width={w} height={h} />
      <svg viewBox={`0 0 ${w} ${h}`} className="b-photo-over" aria-hidden="true">
        {(c.marks ?? []).map((m, i) => {
          const x = m.uv[0] * w;
          const y = m.uv[1] * h;
          const role = m.role === "truth" ? "truth" : "shortcut";
          const k = seg(show, i * 0.3, i * 0.3 + 0.7);
          const kl = tip ? seg(lines, i * 0.35, i * 0.35 + 0.65) : 0;
          const tx = tip ? tip[0] * w : x;
          const ty = tip ? tip[1] * h : y;
          const cm = role === "truth" ? truthCm : shortCm;
          return (
            <g key={m.object_id} className={`b-mark b-${role}`}>
              {tip && kl > 0 ? (
                <>
                  <line x1={tx} y1={ty} x2={tx + (x - tx) * kl} y2={ty + (y - ty) * kl} />
                  {kl >= 1 && Number.isFinite(cm) ? (
                    <text x={(tx + x) / 2 + (role === "truth" ? 18 : -18)} y={(ty + y) / 2} textAnchor={role === "truth" ? "start" : "end"}>
                      {cm.toFixed(1)} {t(1, "cm")}
                    </text>
                  ) : null}
                </>
              ) : null}
              {k > 0 ? <circle cx={x} cy={y} r={26 + 10 * (1 - k)} style={{ opacity: k }} /> : null}
              {k >= 1 && !(tip && lines > 0) ? (
                <text className="b-mark-label" x={x} y={y + 64} textAnchor="middle">
                  {role === "truth" ? SITE["label.truth"] : SITE["label.shortcut"]}
                </text>
              ) : null}
            </g>
          );
        })}
        {tip && lines > 0 ? <circle className="b-tip" cx={tip[0] * w} cy={tip[1] * h} r={7} /> : null}
      </svg>
    </figure>
  );
}

export default function Ch1({ words }: { words: ChapterWords }) {
  const c = tok<TaskCard>("B_TRAP");
  const pickW = cw(words, "ch1.pick");
  const turnW = cw(words, "ch1.turn");
  const modelsW = cw(words, "ch1.models");
  const [pick, setPick] = useControl<string | null>("ch1.pick", null);
  const [measured, setMeasured] = useControl<number>("ch1.measure", 0);
  const [shown, setShown] = useControl<number>("ch1.models", 0);
  const marks = usePicture(900);
  const lines = usePicture(2200);
  const bars = usePicture(1800);
  const chips = usePicture(2400);
  const atPull = useAt(1, 1);
  const live = useStageLive();
  const atModels = useAt(1, 2);
  const cRef = useRef(c);
  cRef.current = c;

  // the pick: a press marks the photo, then names the truth and the shortcut
  useEffect(() => {
    if (pick) void marks.play();
    else marks.reset();
  }, [pick, marks.play, marks.reset]); // eslint-disable-line react-hooks/exhaustive-deps

  // the pull-back: the lens move on the stage, then the measured lines draw out from the tip
  const runMeasure = async () => {
    const card = cRef.current;
    if (!card) return;
    const truthCm = num("B_TRAP_TRUTH_CM");
    const shortCm = num("B_TRAP_SHORTCUT_CM");
    stage.mark([
      ...card.truth_object_ids.map((id) => ({ objectId: id, role: "truth" as const, label: SITE["label.truth"] })),
      ...card.shortcut_object_ids.map((id) => ({ objectId: id, role: "shortcut" as const, label: SITE["label.shortcut"] })),
    ]);
    stage.measure([
      { from: "gripper", toObject: card.truth_object_ids[0], role: "truth", cm: truthCm, label: card.truth },
      { from: "gripper", toObject: card.shortcut_object_ids[0], role: "shortcut", cm: shortCm, label: card.shortcut },
    ]);
    // the lens move: the flat picture gives way to the 3D world as the camera pulls back
    // (from its start each time: the picture over the 3D view, then the pull-back)
    lensCancel.current();
    lensRef.current = 0;
    setLensK(0);
    void stage.lens(false, { camera: "front", dur: 0 }).then(() => stage.lens(true, { camera: "front", dur: DUR.camera }));
    lensTo(1);
    setMeasured(getState().controls["ch1.measure"] ? (getState().controls["ch1.measure"] as number) + 1 : 1);
    void bars.play();
    await lines.play();
  };
  // 0 = the flat picture is up; 1 = it has given way to the 3D scene (only when the stage is live)
  const [lensK, setLensK] = useState(0);
  const lensCancel = useRef<() => void>(() => {});
  const lensRef = useRef(0);
  lensRef.current = lensK;
  const lensTo = (target: number) => {
    lensCancel.current();
    const from = lensRef.current;
    lensCancel.current = tween({ dur: DUR.camera, onUpdate: (k) => setLensK(from + (target - from) * k) });
  };
  useEffect(() => () => lensCancel.current(), []);
  const runRef = useRef(runMeasure);
  runRef.current = runMeasure;

  const runModels = async () => {
    setShown(1);
    await chips.play();
  };
  const modelsRef = useRef(runModels);
  modelsRef.current = runModels;

  useEffect(() => {
    const a = registerAction("ch1.pick", (v) => setPick(typeof v === "string" ? v : (cRef.current?.shortcut ?? null)));
    const b = registerAction("ch1.measure", () => runRef.current());
    const m = registerAction("ch1.models", () => modelsRef.current());
    return () => {
      a();
      b();
      m();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // load the trap's scene once this chapter is near, and play each picture when its stop arrives
  const inCh = useAt(1);
  useEffect(() => {
    if (inCh) void stage.load(SCENE);
    else stage.inset(null);
  }, [inCh]);
  // the 3D scene is framed in the part of the view the panel leaves clear
  const pullPanel = useRef<HTMLDivElement>(null);
  const modelsPanel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (atPull) insetBeside(pullPanel.current, "right");
  }, [atPull]);
  useEffect(() => {
    if (atModels) insetBeside(modelsPanel.current, "left");
  }, [atModels]);
  useEffect(() => {
    if (!atPull) return;
    if (!measured) void runRef.current();
    else if (lensRef.current < 1) {
      void stage.lens(true, { camera: "front", dur: DUR.camera });
      lensTo(1);
    }
  }, [atPull]); // eslint-disable-line react-hooks/exhaustive-deps
  // the reverse move: back at the question, the 3D world gives way to the flat picture again
  const atAsk = useAt(1, 0);
  // at the question the robot's picture comes first, bright; the answers arrive after it
  const intro = usePicture(1600);
  const [introRan, setIntroRan] = useState(false);
  const askPhoto = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!atAsk) return;
    // the stage's eye shot lines up with the robot's picture: frame it in the rectangle where the
    // picture lands once the stop sits at the top of the view (where the guide puts it)
    const el = askPhoto.current;
    const stop = el?.closest<HTMLElement>("[data-stop]");
    if (el && stop && window.innerWidth >= 860) {
      const r = el.getBoundingClientRect();
      const s = stop.getBoundingClientRect();
      stage.inset({ x: r.left, y: r.top - s.top, w: r.width, h: r.height });
    } else stage.inset(null);
    setIntroRan(true);
    void intro.play();
  }, [atAsk]); // eslint-disable-line react-hooks/exhaustive-deps
  const answersK = introRan ? seg(intro.k, 0.4, 1) : 1;
  useEffect(() => {
    if (atAsk && lensRef.current > 0) {
      void stage.lens(false, { camera: "front", dur: DUR.camera });
      lensTo(0);
    }
  }, [atAsk]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (atModels && !shown) void modelsRef.current();
  }, [atModels]); // eslint-disable-line react-hooks/exhaustive-deps
  // a chapter reset (control back to default) empties its pictures
  useEffect(() => {
    if (!measured) {
      lines.reset();
      bars.reset();
    }
  }, [measured]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!shown) chips.reset();
  }, [shown]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!c) {
    return (
      <ChapterFrame words={words} className="b-ch1">
        <StopBlock id="ch1.ask">{null}</StopBlock>
      </ChapterFrame>
    );
  }

  const truthCm = num("B_TRAP_TRUTH_CM");
  const shortCm = num("B_TRAP_SHORTCUT_CM");
  const maxCm = Math.max(truthCm, shortCm) || 1;

  return (
    <ChapterFrame words={words} className="b-ch1">
      <StopBlock id="ch1.ask">
        <div className="b-split" data-focus="ch1.pick">
          <div ref={askPhoto} className="b-lens">
            <Photo c={c} show={pick ? marks.k : 0} lines={0} />
          </div>
          <div className="b-side" style={{ opacity: 0.2 + 0.8 * answersK }}>
            <p className="meta">{t(1, "question")}</p>
            <p className="b-question">{c.question}</p>
            <div className="b-choices" role="group" aria-label={fill(pickW.label)}>
              {c.choices.map((ch) => {
                const role = pick ? (ch === c.truth ? "truth" : ch === c.shortcut ? "shortcut" : "") : "";
                return (
                  <button
                    key={ch}
                    type="button"
                    className={`b-choice ${role ? `b-${role}` : ""} ${pick === ch ? "picked" : ""}`}
                    aria-pressed={pick === ch}
                    onClick={() => setPick(ch)}
                  >
                    <span>{ch}</span>
                    {role === "truth" ? <TruthTag /> : role === "shortcut" ? <ShortcutTag /> : null}
                  </button>
                );
              })}
            </div>
            <p className="b-verdict" aria-live="polite">
              {pick ? verdict(pick, c) : " "}
            </p>
            <ControlCard card={pickW.card} focus="ch1.pick" />
          </div>
        </div>
      </StopBlock>

      <StopBlock id="ch1.pullback">
        <div className="b-split">
          <div className="b-lens" style={{ opacity: live ? 1 - lensK : 1 }} aria-hidden={live && lensK >= 1}>
            <Photo c={c} show={1} lines={lines.k} />
          </div>
          <div className="b-side b-pull-side" data-focus="ch1.turn" ref={pullPanel}>
            <p className="b-head">{fill(turnW.label)}</p>
            <p className="meta">{t(1, "measured")}</p>
            <div className="b-bars" data-focus="ch1.measure">
              {[
                { role: "truth", name: c.truth, cm: truthCm, at: 0 },
                { role: "shortcut", name: c.shortcut, cm: shortCm, at: 0.35 },
              ].map((r) => {
                const k = seg(bars.k, r.at, r.at + 0.65);
                return (
                  <div key={r.role} className={`b-barrow b-${r.role}`}>
                    <div className="b-barlabel">
                      {r.role === "truth" ? <TruthTag /> : <ShortcutTag />}
                      <span className="b-name">{r.name}</span>
                    </div>
                    <div className="b-bartrack">
                      <div className="b-bar" style={{ width: `${(100 * k * r.cm) / maxCm}%` }} />
                    </div>
                    <span className="number b-val">{k >= 1 ? `${r.cm.toFixed(1)} ${t(1, "cm")}` : " "}</span>
                  </div>
                );
              })}
            </div>
            <button type="button" className="btn b-replay" onClick={() => void runMeasure()}>
              {SITE["label.replay"]}
            </button>
            <ControlCard card={turnW.card} focus="ch1.turn" />
          </div>
        </div>
      </StopBlock>

      <StopBlock id="ch1.models">
        <div className="b-side b-wide b-models" data-focus="ch1.models" ref={modelsPanel}>
          <p className="b-head">{fill(modelsW.label)}</p>
          <p className="b-question">{c.question}</p>
          <ul className="b-chips">
            {c.models.map((m, i) => {
              const k = seg(chips.k, i * 0.18, i * 0.18 + 0.4);
              const role = m.correct ? "truth" : m.took_shortcut ? "shortcut" : "";
              return (
                <li key={m.setting} className={`b-chip ${role ? `b-${role}` : ""}`} style={{ opacity: 0.15 + 0.85 * k }}>
                  <span className="b-chip-model">{m.label}</span>
                  <span className="b-chip-answer">{k > 0.5 ? m.answer : " "}</span>
                  {k > 0.5 && role === "shortcut" ? <ShortcutTag /> : null}
                  {k > 0.5 && role === "truth" ? <TruthTag /> : null}
                </li>
              );
            })}
          </ul>
          <p className="b-truthline">
            <TruthTag /> <span className="b-name">{c.truth}</span>
          </p>
          <button type="button" className="btn b-replay" onClick={() => void runModels()}>
            {SITE["label.replay"]}
          </button>
          <ControlCard card={modelsW.card} focus="ch1.models" />
        </div>
      </StopBlock>
    </ChapterFrame>
  );
}
