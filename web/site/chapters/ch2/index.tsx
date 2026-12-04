"use client";
// Chapter 2 · It isn't one bad picture (lane B). Words: content/story/ch2.json. Numbers:
// GAP_BY_MODEL and WRONG_GRASP_BY_MODEL (scripts/site_data.py), B_YOU (scripts/site/numbers_b.py).

import { useEffect, useRef } from "react";
import type { ChapterWords } from "../../engine/types";
import { fill, t, SITE } from "../../engine/words";
import { registerAction, touched, useControl } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { stage } from "../../stage/api";
import { cw, insetBeside, seg, tok, useAt, usePicture, ShortcutTag, TruthTag, type TaskCard } from "../ch0/kit";
import "../chapters-b.css";

type Gap = { setting: string; label: string; agree: number; conflict: number; gap: number };
type Grasp = { setting: string; label: string; all: number; trap: number };
type You = { tasks: TaskCard[]; models: { setting: string; label: string; right: number; of: number }[] };

const MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"];
const OPUS = "claude-opus-5-5";
const XHIGH = "claude-opus-5-5-xhigh";
const TRAP_SCENE = { pack: "data" as const, sceneId: "scene_0103" };

function effective(model: string, think: boolean) {
  return model === OPUS && think ? XHIGH : model;
}

/**
 * Which of a hundred picks went wrong: the first n places of a fixed shuffle of 0..99 (a seeded
 * generator, so the pattern looks irregular and is the same every time). Only the count, n, comes
 * from the records; where the wrong picks fall in the grid is illustration.
 */
function shuffled(seed: number): number[] {
  let s = seed >>> 0;
  const rnd = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const a = Array.from({ length: 100 }, (_, i) => i);
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
const ORDER = shuffled(20261204);
function litSet(n: number): Set<number> {
  return new Set(ORDER.slice(0, Math.max(0, Math.min(100, Math.round(n)))));
}

function Picks({ n, k, label }: { n: number; k: number; label: string }) {
  const shown = Math.floor(k * 100);
  const wrongSet = litSet(n);
  const lit = (i: number) => wrongSet.has(i);
  const wrong = Array.from({ length: shown }, (_, i) => (lit(i) ? 1 : 0)).reduce((a: number, b: number) => a + b, 0);
  return (
    <div className="b-picks">
      <div className="b-grid" aria-hidden="true">
        {Array.from({ length: 100 }, (_, i) => (
          <span key={i} className={`b-cell ${i < shown ? (lit(i) ? "wrong" : "done") : ""}`} />
        ))}
      </div>
      <p className="b-picks-n">
        <span className="b-picks-model">{label}</span> <span className="number">{k > 0 ? wrong : "\u00a0"}</span>
      </p>
    </div>
  );
}

function YouAgainst({ words }: { words: ChapterWords }) {
  const you = tok<You>("B_YOU");
  const w = cw(words, "ch2.you");
  const [st, setSt] = useControl<{ i: number; picks: string[] } | null>("ch2.you", null);
  const reveal = usePicture(1200);
  const stRef = useRef(st);
  stRef.current = st;
  useEffect(
    () =>
      registerAction("ch2.you", (v) => {
        const s = stRef.current;
        if (!s) return setSt({ i: 0, picks: [] });
        const task = you?.tasks[s.i];
        if (task && s.picks.length <= s.i) setSt({ ...s, picks: [...s.picks, typeof v === "string" ? v : task.shortcut] });
        else if (s.i < (you?.tasks.length ?? 0)) setSt({ ...s, i: s.i + 1 });
      }),
    [], // eslint-disable-line react-hooks/exhaustive-deps
  );
  const answered = st ? st.picks.length > st.i : false;
  useEffect(() => {
    if (answered) void reveal.play();
    else reveal.reset();
  }, [answered, st?.i]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!you) return null;
  const n = you.tasks.length;
  const done = st && st.i >= n;
  const score = st ? st.picks.filter((p, i) => you.tasks[i] && p === you.tasks[i].truth).length : 0;

  return (
    <div className="b-side b-wide b-you" data-focus="ch2.you">
      <p className="b-head">{fill(w.label)}</p>
      {!st ? (
        <button type="button" className="btn btn-primary" onClick={() => setSt({ i: 0, picks: [] })}>
          {t(2, "start")}
        </button>
      ) : done ? (
        <div className="b-score">
          <p className="meta">{t(2, "score")}</p>
          <ul className="b-chips">
            <li className="b-chip b-me">
              <span className="b-chip-model">{t(2, "you")}</span>
              <span className="b-chip-answer number">
                {score} {t(2, "of")} {n}
              </span>
            </li>
            {you.models.map((m) => (
              <li key={m.setting} className="b-chip">
                <span className="b-chip-model">{m.label}</span>
                <span className="b-chip-answer number">
                  {m.right} {t(2, "of")} {m.of}
                </span>
              </li>
            ))}
          </ul>
          <button type="button" className="btn b-replay" onClick={() => setSt({ i: 0, picks: [] })}>
            {SITE["label.replay"]}
          </button>
        </div>
      ) : (
        (() => {
          const task = you.tasks[st.i];
          const pick = st.picks[st.i];
          return (
            <div className="b-you-task">
              <p className="meta number">
                {st.i + 1} / {n}
              </p>
              <figure className="b-photo">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={task.image} alt={task.question} />
              </figure>
              <p className="b-question">{task.question}</p>
              <div className="b-choices" role="group">
                {task.choices.map((ch) => {
                  const role = answered ? (ch === task.truth ? "truth" : ch === task.shortcut ? "shortcut" : "") : "";
                  return (
                    <button
                      key={ch}
                      type="button"
                      disabled={answered}
                      className={`b-choice ${role ? `b-${role}` : ""} ${pick === ch ? "picked" : ""}`}
                      aria-pressed={pick === ch}
                      onClick={() => setSt({ ...st, picks: [...st.picks.slice(0, st.i), ch] })}
                    >
                      <span>{ch}</span>
                      {role === "truth" ? <TruthTag /> : role === "shortcut" ? <ShortcutTag /> : null}
                    </button>
                  );
                })}
              </div>
              {answered ? (
                <>
                  <div className="b-you-next">
                    <p className="b-verdict">{pick === task.truth ? t(2, "you_right") : t(2, "you_wrong")}</p>
                    <button type="button" className="btn btn-primary" onClick={() => setSt({ ...st, i: st.i + 1 })}>
                      {t(2, "next_trap")}
                    </button>
                  </div>
                  <ul className="b-chips b-chips-4">
                    {task.models.map((m, i) => {
                      const k = seg(reveal.k, i * 0.15, i * 0.15 + 0.4);
                      const role = m.correct ? "truth" : m.took_shortcut ? "shortcut" : "";
                      return (
                        <li key={m.setting} className={`b-chip ${role ? `b-${role}` : ""}`} style={{ opacity: 0.15 + 0.85 * k }}>
                          <span className="b-chip-model">{m.label}</span>
                          <span className="b-chip-answer">{m.answer}</span>
                          {role === "truth" ? <TruthTag /> : role === "shortcut" ? <ShortcutTag /> : null}
                        </li>
                      );
                    })}
                  </ul>
                </>
              ) : null}
            </div>
          );
        })()
      )}
      <ControlCard card={w.card} focus="ch2.you" />
    </div>
  );
}

export default function Ch2({ words }: { words: ChapterWords }) {
  const gaps = tok<Gap[]>("GAP_BY_MODEL") ?? [];
  const grasps = tok<Grasp[]>("WRONG_GRASP_BY_MODEL") ?? [];
  const trap = tok<TaskCard>("B_TRAP");
  const modelW = cw(words, "ch2.model");
  const thinkW = cw(words, "ch2.think");
  const sendW = cw(words, "ch2.send");
  const [model, setModel] = useControl<string>("ch2.model", OPUS);
  const [think, setThink] = useControl<boolean>("ch2.think", false);
  const [sent, setSent] = useControl<number>("ch2.send", 0);
  const setting = effective(model, think);
  const g = gaps.find((x) => x.setting === setting);
  // the robot's cost follows the chosen model at its standard setting (think harder belongs to the gap alone)
  const gr = grasps.find((x) => x.setting === model);

  // the two bars move from where they were to the chosen setting's values, on the clock
  const bars = usePicture(900);
  const from = useRef({ agree: 0, conflict: 0 });
  const to = useRef({ agree: 0, conflict: 0 });
  const atGap = useAt(2, 0);
  const grow = (next: { agree: number; conflict: number }) => {
    const k = bars.k;
    from.current = {
      agree: from.current.agree + (to.current.agree - from.current.agree) * k,
      conflict: from.current.conflict + (to.current.conflict - from.current.conflict) * k,
    };
    to.current = next;
    void bars.play();
  };
  useEffect(() => {
    if (g && (atGap || touched("ch2.model") || touched("ch2.think"))) grow({ agree: g.agree, conflict: g.conflict });
  }, [setting, atGap]); // eslint-disable-line react-hooks/exhaustive-deps
  const cur = {
    agree: from.current.agree + (to.current.agree - from.current.agree) * bars.k,
    conflict: from.current.conflict + (to.current.conflict - from.current.conflict) * bars.k,
  };

  // send the robot: the gripper travels to the object the models named, then a hundred picks tick by
  const picks = usePicture(3600, (x) => x);
  const costPanel = useRef<HTMLDivElement>(null);
  const atCost = useAt(2, 1);
  useEffect(() => {
    if (atCost) insetBeside(costPanel.current, "right");
    else stage.inset(null);
  }, [atCost]);
  // the gripper travels in the open first; the hundred picks arrive only once it has got there
  const send = async () => {
    setSent(1);
    picks.reset();
    insetBeside(costPanel.current, "right");
    await stage.load(TRAP_SCENE);
    if (trap) {
      stage.mark([
        ...trap.truth_object_ids.map((id) => ({ objectId: id, role: "truth" as const, label: SITE["label.truth"] })),
        ...trap.shortcut_object_ids.map((id) => ({ objectId: id, role: "shortcut" as const, label: SITE["label.shortcut"] })),
      ]);
    }
    const target = trap?.shortcut_object_ids[0];
    if (target) await stage.travel(target);
    await picks.play();
  };
  const sendRef = useRef(send);
  sendRef.current = send;
  useEffect(() => {
    if (!sent) picks.reset();
  }, [sent]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const a = registerAction("ch2.model", (v) => {
      if (typeof v === "string" && MODELS.includes(v)) setModel(v);
    });
    const b = registerAction("ch2.think", (v) => {
      setModel(OPUS);
      setThink(typeof v === "boolean" ? v : true);
    });
    const c = registerAction("ch2.send", () => sendRef.current());
    return () => {
      a();
      b();
      c();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <ChapterFrame words={words} className="b-ch2">
      <StopBlock id="ch2.gap">
        <div className="b-side b-wide" data-focus="ch2.gap">
          <div className="b-switch" role="group" aria-label={fill(modelW.label)} data-focus="ch2.model">
            {MODELS.map((m) => {
              const lab = gaps.find((x) => x.setting === m)?.label ?? m;
              return (
                <button key={m} type="button" className={`btn ${model === m ? "on" : ""}`} aria-pressed={model === m} onClick={() => setModel(m)}>
                  {lab}
                </button>
              );
            })}
            <button
              type="button"
              data-focus="ch2.think"
              className={`btn b-think ${think && model === OPUS ? "on" : ""}`}
              aria-pressed={think && model === OPUS}
              disabled={model !== OPUS}
              onClick={() => setThink(!think)}
            >
              {fill(thinkW.label)}
            </button>
          </div>
          <p className="b-setting">{g?.label}</p>
          <div className="b-bars">
            {[
              { key: "agree", label: t(2, "agree"), v: cur.agree, final: g?.agree },
              { key: "conflict", label: t(2, "conflict"), v: cur.conflict, final: g?.conflict },
            ].map((r) => (
              <div key={r.key} className={`b-barrow b-gap-${r.key}`}>
                <div className="b-barlabel">
                  <span className="b-name">{r.label}</span>
                </div>
                <div className="b-bartrack">
                  <div className="b-bar" style={{ width: `${r.v}%` }} />
                </div>
                <span className="number b-val">
                  {bars.k >= 1 && r.final !== undefined && to.current.agree > 0 ? `${r.final}%` : " "}
                </span>
              </div>
            ))}
          </div>
          <p className="b-note">{t(2, "gapnote")}</p>
          <div className="b-cards2">
            <ControlCard card={modelW.card} focus="ch2.model" />
            <ControlCard card={thinkW.card} focus="ch2.think" />
          </div>
        </div>
      </StopBlock>

      <StopBlock id="ch2.cost">
        <div className="b-side b-cost" data-focus="ch2.send" ref={costPanel}>
          <button type="button" className="btn btn-primary b-send" onClick={() => void send()}>
            {fill(sendW.label)}
          </button>
          {gr ? (
            <div className="b-picks2" style={{ opacity: picks.k > 0 ? 1 : 0 }}>
              {[
                { range: fill("{{WRONG_GRASP_RANGE}}"), label: t(2, "picks"), n: gr.all, k: seg(picks.k, 0, 0.45) },
                { range: fill("{{WRONG_GRASP_TRAPS_RANGE}}"), label: t(2, "picks_traps"), n: gr.trap, k: seg(picks.k, 0.45, 0.9) },
              ].map((p) => (
                <div key={p.label} className="b-pickcol">
                  <p className="b-range">
                    <span className="number" style={{ opacity: seg(picks.k, 0.9, 1) }}>
                      {p.range}
                    </span>{" "}
                    <span className="muted">{p.label}</span>
                  </p>
                  <Picks n={p.n} k={p.k} label={gr.label} />
                </div>
              ))}
            </div>
          ) : null}
          <ControlCard card={sendW.card} focus="ch2.send" />
        </div>
      </StopBlock>

      <StopBlock id="ch2.you">
        <YouAgainst words={words} />
      </StopBlock>
    </ChapterFrame>
  );
}
