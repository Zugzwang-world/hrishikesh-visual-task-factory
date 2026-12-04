"use client";
// `h1` (still): how chapter 1's answer is known. The program's own trace (G1) ranks every object
// by distance from the gripper's tip to its nearest surface; the 2D rule picks the nearest in
// pixels; they disagree, so the task is a trap; G2 recomputes from depth pixels; G4's margins.

import { entry, fill, SITE } from "../../engine/words";

type Obj = { id: string; name: string; cm: number; g2_cm: number | null };
type Trace = { truth: string; shortcut: string; runner_up: string; objects: Obj[] };

const SHOW = 7;

export default function H1() {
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
      <text x={20} y={26} className="hood-axis">
        G1 · the program, on the settled 3D scene
      </text>
      <text x={20} y={50} className="flow-sub">
        {fill("gripper's tip to each object's nearest surface, cm ({{HOOD_H1_OBJECTS}} objects)")}
      </text>
      {top.map((o, i) => {
        const y = 92 + i * 44;
        const k = tone(o.id);
        return (
          <g key={o.id} className={`h1-row tone-${k}`}>
            <text x={20} y={y + 5} className="h4-row">
              {o.name}
            </text>
            <rect x={bx} y={y - 9} width={(bw * o.cm) / max} height={18} className="h1-bar" />
            <text x={bx + (bw * o.cm) / max + 10} y={y + 5} className="flow-count">
              {o.cm.toFixed(1)}
            </text>
            {k !== "plain" ? (
              <text x={bx + bw + 46} y={y + 5} className={`h1-tag ${k}`}>
                {k === "truth" ? SITE["label.truth"] : SITE["label.shortcut"]}
              </text>
            ) : null}
          </g>
        );
      })}
      <text x={20} y={92 + SHOW * 44} className="flow-elabel">
        {`+ ${Math.max(0, objs.length - SHOW)} more`}
      </text>

      <line x1={640} x2={640} y1={20} y2={520} className="h4-rule" />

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
      <rect x={670} y={104} width={590} height={44} className="h1-flag" />
      <text x={686} y={131} className="h4-row">
        The two disagree: shortcut conflict, so the task is flagged as a trap
      </text>

      <text x={670} y={196} className="hood-axis">
        G2 · recomputed from the object index and depth pixels
      </text>
      {[truth, short].map((o, i) =>
        o ? (
          <g key={o.id}>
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
      <text x={670} y={300} className="flow-sub">
        {fill("G2 {{HOOD_H1_G2_AGREE}} with G1")}
      </text>

      <text x={670} y={356} className="hood-axis">
        G4 · no near-ties: the margins
      </text>
      {[
        { label: "nearest to runner-up, cm", v: mCm, min: mMin, text: "{{HOOD_H1_MARGIN_CM}} (needs {{HOOD_H1_MARGIN_MIN_CM}})" },
        { label: "in the picture, px", v: pCm, min: pMin, text: "{{HOOD_H1_MARGIN_PX}} (needs {{HOOD_H1_MARGIN_MIN_PX}})" },
      ].map((r, i) => {
        const y = 392 + i * 58;
        const w = 360;
        const scale = Math.max(r.v, r.min) * 1.2 || 1;
        return (
          <g key={i}>
            <text x={670} y={y} className="flow-sub">
              {r.label}
            </text>
            <rect x={670} y={y + 10} width={w} height={8} className="h4-track" />
            <rect x={670} y={y + 10} width={(w * r.v) / scale} height={8} className="h4-rate" />
            <line
              x1={670 + (w * r.min) / scale}
              x2={670 + (w * r.min) / scale}
              y1={y + 4}
              y2={y + 24}
              className="h1-min"
            />
            <text x={1046} y={y + 19} className="flow-count">
              {fill(r.text)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
