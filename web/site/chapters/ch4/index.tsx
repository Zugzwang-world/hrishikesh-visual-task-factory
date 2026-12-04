"use client";
// Chapter 4 · Proof without AI (lane B). Words: content/story/ch4.json. Data: B_CHECK (a real
// task's seven checks, each read from its record), B_FUNNEL (the run's funnel), B_TWIN (the twin
// pair and every setting's two recorded answers), AUDIT_HUMAN and AUDIT_BY_MODEL.

import { useEffect, useRef } from "react";
import type { ChapterWords } from "../../engine/types";
import { fill, num, t, SITE } from "../../engine/words";
import { registerAction, useControl } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { cw, seg, tok, useAt, usePicture, TruthTag, type TaskCard } from "../ch0/kit";
import "../chapters-b.css";

type Check = { task: TaskCard; gates: { gate: string; pass: boolean }[] };
type Step = { count: number; text: string; change?: number; change_text?: string };
type Twin = {
  question: string;
  moved: string;
  before: { truth: string; image: string };
  after: { truth: string; image: string };
  models: { setting: string; label: string; before: string; before_correct: boolean; after: string; after_correct: boolean }[];
};
type AuditModel = { setting: string; label: string; accuracy: number };

export default function Ch4({ words }: { words: ChapterWords }) {
  const check = tok<Check>("B_CHECK");
  const funnel = tok<Step[]>("B_FUNNEL") ?? [];
  const twin = tok<Twin>("B_TWIN");
  const audit = tok<AuditModel[]>("AUDIT_BY_MODEL") ?? [];
  const human = num("AUDIT_HUMAN");
  const checkW = cw(words, "ch4.check");
  const moveW = cw(words, "ch4.move");
  const auditW = cw(words, "ch4.audit");
  const checks = (checkW.checks as string[] | undefined) ?? [];

  const [checked, setChecked] = useControl<number>("ch4.check", 0);
  const [moved, setMoved] = useControl<number>("ch4.move", 0);
  const [audited, setAudited] = useControl<number>("ch4.audit", 0);
  const run = usePicture(7000, (x) => x);
  const flip = usePicture(2400);
  const bars = usePicture(2200);

  const doCheck = async () => {
    setChecked(1);
    await run.play();
  };
  const doMove = async () => {
    setMoved(1);
    await flip.play();
  };
  const doAudit = async () => {
    setAudited(1);
    await bars.play();
  };
  const refs = useRef({ doCheck, doMove, doAudit });
  refs.current = { doCheck, doMove, doAudit };
  useEffect(() => {
    const offs = [
      registerAction("ch4.check", () => refs.current.doCheck()),
      registerAction("ch4.move", () => refs.current.doMove()),
      registerAction("ch4.audit", () => refs.current.doAudit()),
    ];
    return () => offs.forEach((o) => o());
  }, []);
  const atAudit = useAt(4, 2);
  useEffect(() => {
    if (atAudit && !audited) void refs.current.doAudit();
  }, [atAudit]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!checked) run.reset();
  }, [checked]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!moved) flip.reset();
  }, [moved]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!audited) bars.reset();
  }, [audited]); // eslint-disable-line react-hooks/exhaustive-deps

  // the checks take the first 55% of the picture, one after another; then the funnel narrows
  const kc = checked ? run.k : 0;
  const nGates = check?.gates.length ?? 0;
  const gateK = (i: number) => seg(kc, (0.55 * i) / Math.max(1, nGates), (0.55 * (i + 1)) / Math.max(1, nGates));
  const maxN = Math.max(1, ...funnel.map((s) => s.count));
  const kf = (i: number) => seg(kc, 0.58 + 0.08 * i, 0.58 + 0.08 * i + 0.1);

  const kt = moved ? flip.k : 0;
  const after = kt >= 0.5;
  const ka = audited ? bars.k : 0;

  return (
    <ChapterFrame words={words} className="b-ch4">
      <StopBlock id="ch4.gates">
        {check ? (
          <div className="b-split b-split-even">
            <div className="b-side" data-focus="ch4.check">
              <div className="b-task-head">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={check.task.image} alt="" className="b-thumb" />
                <div>
                  <p className="b-question">{check.task.question}</p>
                  <p className="b-truthline">
                    <TruthTag /> <span className="b-name">{check.task.truth}</span>
                  </p>
                </div>
              </div>
              <ol className="b-checks">
                {checks.map((c, i) => {
                  const g = check.gates[i];
                  const k = gateK(i);
                  return (
                    <li key={c} className={`b-check ${k >= 1 && g?.pass ? "ok" : ""}`} style={{ opacity: 0.35 + 0.65 * (checked ? Math.min(1, k * 2) : 1) }}>
                      <span className="number b-check-n">{i + 1}</span>
                      <span className="b-check-t">{c}</span>
                      <span className="b-check-s meta">{k >= 1 && g?.pass ? t(4, "passed") : " "}</span>
                    </li>
                  );
                })}
              </ol>
              <button type="button" className="btn btn-primary" onClick={() => void doCheck()}>
                {fill(checkW.label)}
              </button>
              <ControlCard card={checkW.card} focus="ch4.check" />
              {/* VTF-13: the mutation result, one plain line on the checks' card */}
              {checkW.broken ? <p className="b-card-line">{fill(checkW.broken as string)}</p> : null}
            </div>
            <div className="b-side b-funnel" data-focus="ch4.funnel">
              {funnel.map((s, i) => {
                const k = kf(i);
                const add = (s.change ?? 0) > 0;
                const last = i === funnel.length - 1;
                if (add) {
                  // the twins join from the side: a branch, not a wider bar, so the funnel only narrows
                  return (
                    <div key={i} className="b-fbranch" style={{ opacity: 0.2 + 0.8 * k }}>
                      <div className="b-fbranch-bar" style={{ width: `${(100 * (s.change ?? 0) * k) / maxN}%` }} />
                      <p className="b-fchange add meta">
                        +{s.change_text} {t(4, `d${i}`)}
                      </p>
                    </div>
                  );
                }
                return (
                  <div key={i} className={`b-fstep ${last ? "last" : ""}`} style={{ opacity: 0.2 + 0.8 * k }}>
                    {s.change !== undefined ? (
                      <p className="b-fchange meta">
                        {"−"}
                        {s.change_text} {t(4, `d${i}`)}
                      </p>
                    ) : null}
                    <div className="b-frow">
                      <div className="b-bartrack">
                        <div className="b-bar" style={{ width: `${(100 * s.count * k) / maxN}%` }} />
                      </div>
                      {last ? null : <span className="number b-fcount">{s.text}</span>}
                    </div>
                    {last ? (
                      <p className="b-shipped">
                        <span className="number">{fill("{{SHIPPED}}")}</span> <span className="b-flabel">{t(4, `f${i}`)}</span>
                      </p>
                    ) : (
                      <p className="b-flabel">{t(4, `f${i}`)}</p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        ) : null}
      </StopBlock>

      <StopBlock id="ch4.twin">
        {twin ? (
          <div className="b-split">
            <figure className="b-photo b-twin">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={twin.before.image} alt={t(4, "before")} />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={twin.after.image} alt={t(4, "after")} className="b-twin-after" style={{ opacity: seg(kt, 0.15, 0.55) }} />
              <figcaption className="meta b-twin-cap">{after ? t(4, "after") : t(4, "before")}</figcaption>
            </figure>
            <div className="b-side" data-focus="ch4.move">
              <p className="b-question">{twin.question}</p>
              <p className="b-truthline">
                <TruthTag />
                <span className="b-name b-flip">{after ? twin.after.truth : twin.before.truth}</span>
                {after ? <span className="meta">{t(4, "moved")}</span> : null}
              </p>
              <table className="b-twin-table">
                <thead>
                  <tr>
                    <th className="meta">{t(4, "models")}</th>
                    <th className="meta">{t(4, "before")}</th>
                    <th className="meta">{t(4, "after")}</th>
                  </tr>
                </thead>
                <tbody>
                  {twin.models.map((m, i) => {
                    const k = seg(kt, 0.6 + i * 0.08, 0.7 + i * 0.08);
                    return (
                      <tr key={m.setting}>
                        <td>{m.label}</td>
                        <td className={m.before_correct ? "right" : "wrong"}>{m.before}</td>
                        <td className={m.after_correct ? "right" : "wrong"} style={{ opacity: moved ? k : 0 }}>
                          {m.after}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <button type="button" className="btn btn-primary" onClick={() => void doMove()}>
                {fill(moveW.label)}
              </button>
              <ControlCard card={moveW.card} focus="ch4.move" />
            </div>
          </div>
        ) : null}
      </StopBlock>

      <StopBlock id="ch4.audit">
        <div className="b-side b-wide" data-focus="ch4.audit">
          <p className="b-head">{fill(auditW.label)}</p>
          <div className="b-bars">
            {[{ key: "person", label: t(4, "person"), v: human, me: true }, ...audit.map((a) => ({ key: a.setting, label: a.label, v: a.accuracy, me: false }))].map((r, i) => {
              const k = seg(ka, i * 0.12, i * 0.12 + 0.5);
              return (
                <div key={r.key} className={`b-barrow ${r.me ? "b-person" : "b-model"}`}>
                  <div className="b-barlabel">
                    <span className="b-name">{r.label}</span>
                  </div>
                  <div className="b-bartrack">
                    <div className="b-bar" style={{ width: `${r.v * k}%` }} />
                  </div>
                  <span className="number b-val">{k >= 1 ? `${r.v}%` : " "}</span>
                </div>
              );
            })}
          </div>
          <button type="button" className="btn b-replay" onClick={() => void doAudit()}>
            {SITE["label.replay"]}
          </button>
          <ControlCard card={auditW.card} focus="ch4.audit" />
        </div>
      </StopBlock>
    </ChapterFrame>
  );
}
