"use client";
// `h1`: how chapter 1's answer is known, built in the order it is proven. The program's own trace
// (G1) measures every object from the gripper's tip to its nearest surface; the 2D rule picks the
// nearest in pixels; they disagree, so the task is a trap; G2 recomputes from depth pixels and
// agrees; G4's margins clear their thresholds.

import { entry, fill, SITE } from "../../engine/words";
import { rise, seg, useTimeline } from "../timeline";

type Obj = { id: string; name: string; cm: number; g2_cm: number | null };
type Trace = { truth: string; shortcut: string; runner_up: string; objects: Obj[] };

const SHOW = 7;
const BAR = 260;
const RULE_AT = 300 + SHOW * BAR + 500;
const FLAG_AT = RULE_AT + 900;
const G2_AT = FLAG_AT + 900;
const G4_AT = G2_AT + 1300;
const TOTAL = G4_AT + 1600;

export default function H1({ run }: { run: number }) {
  const t = useTimeline(TOTAL, run);
  const tr = entry<Trace>("HOOD_H1_TRACE");
  const objs = tr?.objects ?? [];
  const top = objs.slice(0, SHOW);
  const max = Math.max(1, ...top.map((o) => o.cm));
  const bx = 190;
  const bw = 300;
  const tone = (id: string) => (id === tr?.truth ? "truth" : id === tr?.shortcut ? "shortcut" : "plain");
  const g2 = (id: string) => objs.find((o) => o.id === id)?.g2_cm;
  const truth = objs.find((o) => o.id === tr?.truth);
  const short = objs.find((o) => o.id === tr?.shortcut);
  const mCm = Number(entry("HOOD_H1_MARGIN_CM"));
  const mMin = Number(entry("HOOD_H1_MARGIN_MIN_CM"));
  const pCm = Number(entry("HOOD_H1_MARGIN_PX"));
  const pMin = Number(entry("HOOD_H1_MARGIN_MIN_PX"));
  return (
    <svg className="flow h1" viewBox="0 0 1280 540" role="img" aria-label="How the answer to chapter 1's question is known">
      <g opacity={seg(t, 0, 400)}>
        <text x={20} y={26} className="hood-axis">
          G1 · the program, on the settled 3D scene
        </text>
        <text x={20} y={50} className="flow-sub">
          {fill("gripper's tip to each object's nearest surface, cm ({{HOOD_H1_OBJECTS}} objects)")}
        </text>
      </g>
      {top.map((o, i) => {
        const y = 92 + i * 44;
        const k = tone(o.id);
        const s = 300 + i * BAR;
        const kIn = seg(t, s, 300);
        const kBar = seg(t, s, 600);
        const kTag = seg(t, s + 500, 400);
        const wBar = ((bw * o.cm) / max) * kBar;
        return (
          <g key={o.id} className={`h1-row tone-${k}`} opacity={kIn}>
            <text x={20} y={y + 5} className="h4-row">
              {o.name}
            </text>
            <rect x={bx} y={y - 9} width={wBar} height={18} className="h1-bar" />
            <text x={bx + wBar + 10} y={y + 5} className="flow-count" opacity={kTag}>
              {o.cm.toFixed(1)}
            </text>
            {k !== "plain" ? (
              <text x={bx + bw + 46} y={y + 5} className={`h1-tag ${k}`} opacity={k === "truth" ? kTag : seg(t, RULE_AT + 400, 400)}>
                {k === "truth" ? SITE["label.truth"] : SITE["label.shortcut"]}
              </text>
            ) : null}
          </g>
        );
      })}
      <text x={20} y={92 + SHOW * 44} className="flow-elabel" opacity={seg(t, 300 + SHOW * BAR, 400)}>
        {`+ ${Math.max(0, objs.length - SHOW)} more`}
      </text>

      <line x1={640} x2={640} y1={20} y2={520} className="h4-rule" opacity={seg(t, 0, 400)} />

      <g {...rise(seg(t, RULE_AT, 500))}>
        <text x={670} y={26} className="hood-axis">
          The 2D rule
        </text>
        <text x={670} y={56} className="h4-row">
          {fill("{{HOOD_H1_RULE}}")}
        </text>
        <text x={670} y={82} className="flow-sub">
          picks
        </text>
        <text x={712} y={82} className="h1-tag shortcut">
          {short?.name ?? ""}
        </text>
        <text x={820} y={82} className="flow-count">
          {fill("{{HOOD_H1_SHORTCUT_PX}} px from the tip")}
        </text>
      </g>
      <g {...rise(seg(t, FLAG_AT, 500))}>
        <rect x={670} y={104} width={590} height={44} className="h1-flag" />
        <text x={686} y={131} className="h4-row">
          The two disagree: shortcut conflict, so the task is flagged as a trap
        </text>
      </g>

      <g opacity={seg(t, G2_AT, 400)}>
        <text x={670} y={196} className="hood-axis">
          G2 · recomputed from the object index and depth pixels
        </text>
      </g>
      {[truth, short].map((o, i) =>
        o ? (
          <g key={o.id} {...rise(seg(t, G2_AT + 250 + i * 300, 400))}>
            <text x={670} y={232 + i * 30} className={`h1-tag ${i === 0 ? "truth" : "shortcut"}`}>
              {o.name}
            </text>
            <text x={820} y={232 + i * 30} className="flow-count">
              {`${g2(o.id)?.toFixed(1) ?? "?"} cm from pixels`}
            </text>
            <text x={1010} y={232 + i * 30} className="flow-sub">
              {`${o.cm.toFixed(1)} cm in 3D`}
            </text>
          </g>
        ) : null,
      )}
      <text x={670} y={300} className="flow-sub" opacity={seg(t, G2_AT + 900, 400)}>
        {fill("G2 {{HOOD_H1_G2_AGREE}} with G1")}
      </text>

      <text x={670} y={356} className="hood-axis" opacity={seg(t, G4_AT, 400)}>
        G4 · no near-ties: the margins
      </text>
      {[
        { label: "nearest to runner-up, cm", v: mCm, min: mMin, text: "{{HOOD_H1_MARGIN_CM}} (needs {{HOOD_H1_MARGIN_MIN_CM}})" },
        { label: "in the picture, px", v: pCm, min: pMin, text: "{{HOOD_H1_MARGIN_PX}} (needs {{HOOD_H1_MARGIN_MIN_PX}})" },
      ].map((r, i) => {
        const y = 392 + i * 58;
        const w = 360;
        const scale = Math.max(r.v, r.min) * 1.2 || 1;
        const s = G4_AT + 200 + i * 400;
        const kb = seg(t, s + 200, 700);
        return (
          <g key={i} opacity={seg(t, s, 400)}>
            <text x={670} y={y} className="flow-sub">
              {r.label}
            </text>
            <rect x={670} y={y + 10} width={w} height={8} className="h4-track" />
            <rect x={670} y={y + 10} width={((w * r.v) / scale) * kb} height={8} className="h4-rate" />
            <line x1={670 + (w * r.min) / scale} x2={670 + (w * r.min) / scale} y1={y + 4} y2={y + 24} className="h1-min" />
            <text x={1046} y={y + 19} className="flow-count" opacity={seg(t, s + 700, 400)}>
              {fill(r.text)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
