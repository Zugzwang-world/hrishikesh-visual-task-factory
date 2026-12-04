"use client";
// `h5`: how a breaking-point curve is made, built in order. The dials and their bins (the four camera
// presets among them); each bin's accuracy adjusted for question kind (the camera dial, every
// setting); the regression's terms as odds ratios against 1.

import { entry, fill } from "../../engine/words";
import { rise, seg, useTimeline } from "../timeline";

type Pt = { bin: string; accuracy: number; ci95: [number, number] };
type Curves = Record<string, { title: string; bins: string[]; models: Record<string, Pt[]> }>;
type Term = { or: number; ci95: [number, number] };
type Gap = { setting: string; label: string };

// the per-unit of a term is read from its name (objects_per_10: per 10 objects)
const per = (k: string) => k.match(/per_(\d+)/)?.[1] ?? "";
const TERMS: [string, string][] = [
  ["objects_per_10", `${per("objects_per_10")} more objects`],
  ["hidden_per_25pts", `${per("hidden_per_25pts")} points more hidden`],
  ["camera_mild", "camera: mild"],
  ["camera_harsh", "camera: harsh"],
  ["camera_cctv", "camera: CCTV"],
];

const CURVE_AT = 1700;
const TERMS_AT = 4100;
const TOTAL = TERMS_AT + 400 + 5 * 300 + 800;

export default function H5({ run }: { run: number }) {
  const t = useTimeline(TOTAL, run);
  const curves = entry<Curves>("DIAL_CURVES") ?? {};
  const terms = entry<Record<string, Term>>("HOOD_REG_TERMS") ?? {};
  const settings = entry<Gap[]>("GAP_BY_MODEL") ?? [];
  const dials = ["objects", "visible", "camera"].filter((k) => curves[k]);
  const cam = curves.camera;

  // the camera curve
  const CX = 450;
  const CW = 290;
  const CY = 110;
  const CH = 300;
  const n = cam?.bins.length ?? 1;
  const bx = (i: number) => CX + (n > 1 ? (i * CW) / (n - 1) : 0);
  const ay = (a: number) => CY + CH - (a / 100) * CH;
  const shades = ["#6b7280", "#a7aebb", "#d6d2ca", "#f2efe8"];

  // the forest plot of odds ratios (log scale)
  const FX = 975;
  const FW = 285;
  const lo = 0.25;
  const hi = 4;
  const fx = (v: number) => FX + ((Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo))) * FW;

  // end labels, nudged apart so none overlap
  const ends = settings
    .map((s, j) => ({ j, y: ay(cam?.models[s.setting]?.slice(-1)[0]?.accuracy ?? 0) }))
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 15);
  const endY = (j: number) => ends.find((e) => e.j === j)?.y ?? 0;

  return (
    <svg className="flow h5" viewBox="0 0 1280 520" role="img" aria-label="How a breaking-point curve is made">
      <text x={10} y={26} className="hood-axis" opacity={seg(t, 0, 400)}>
        The dials, binned
      </text>
      {dials.map((k, d) => {
        const c = curves[k];
        const y = 70 + d * 120;
        return (
          <g key={k} opacity={seg(t, d * 500, 400)}>
            <text x={10} y={y} className="h4-row">
              {c.title}
            </text>
            {c.bins.map((b, i) => (
              <g key={b} {...rise(seg(t, d * 500 + 150 + i * 90, 300), 4)}>
                <rect x={10 + i * 78} y={y + 14} width={72} height={30} rx={2} className="h5-chip" />
                <text x={10 + i * 78 + 36} y={y + 34} textAnchor="middle" className="flow-elabel">
                  {b}
                </text>
              </g>
            ))}
          </g>
        );
      })}

      <g opacity={seg(t, CURVE_AT, 400)}>
      <text x={CX} y={26} className="hood-axis">
        Camera dial: accuracy per bin, adjusted for question kind
      </text>
      {[0, 25, 50, 75, 100].map((p) => (
        <g key={p}>
          <line x1={CX} x2={CX + CW} y1={ay(p)} y2={ay(p)} className="h6-grid" />
          <text x={CX - 10} y={ay(p) + 4} textAnchor="end" className="flow-elabel">
            {`${p}%`}
          </text>
        </g>
      ))}
      {cam?.bins.map((b, i) => (
        <text key={b} x={bx(i)} y={CY + CH + 24} textAnchor="middle" className="flow-elabel">
          {b}
        </text>
      ))}
      </g>
      {settings.map((s, j) => {
        const pts = cam?.models[s.setting] ?? [];
        const d = pts.map((p, i) => `${i ? "L" : "M"}${bx(i)} ${ay(p.accuracy)}`).join(" ");
        let L = 0;
        for (let i = 1; i < pts.length; i++) L += Math.hypot(bx(i) - bx(i - 1), ay(pts[i].accuracy) - ay(pts[i - 1].accuracy));
        const k = seg(t, CURVE_AT + 400 + j * 450, 900);
        const at = (i: number) => (pts.length > 1 && k >= i / (pts.length - 1) - 1e-6 ? 1 : 0);
        const last = pts[pts.length - 1];
        return (
          <g key={s.setting} opacity={k > 0 ? 1 : 0}>
            {pts.map((p, i) => (
              <line key={i} x1={bx(i) + (j - 1.5) * 5} x2={bx(i) + (j - 1.5) * 5} y1={ay(p.ci95[0])} y2={ay(p.ci95[1])} stroke={shades[j]} strokeOpacity={0.45 * at(i)} />
            ))}
            <path d={d} fill="none" stroke={shades[j]} strokeWidth={1.8} strokeDasharray={L} strokeDashoffset={L * (1 - k)} />
            {pts.map((p, i) => (
              <circle key={`c${i}`} cx={bx(i)} cy={ay(p.accuracy)} r={3} fill={shades[j]} opacity={at(i)} />
            ))}
            {last ? (
              <text x={CX + CW + 12} y={endY(j) + 4} className="flow-elabel" style={{ fill: shades[j] }} opacity={k >= 1 ? 1 : 0}>
                {s.label}
              </text>
            ) : null}
          </g>
        );
      })}

      <g opacity={seg(t, TERMS_AT, 400)}>
        <text x={FX} y={26} className="hood-axis">
          Logistic regression: odds ratios
        </text>
        <text x={FX} y={50} className="flow-sub">
          {fill("{{HOOD_REG_N}} answers; family, rig and model terms")}
        </text>
        <line x1={fx(1)} x2={fx(1)} y1={70} y2={70 + TERMS.length * 56} className="h1-min" />
        <text x={fx(1)} y={66} textAnchor="middle" className="flow-elabel">
          1
        </text>
      </g>
      {TERMS.map(([k, label], i) => {
        const tm = terms[k];
        if (!tm) return null;
        const y = 100 + i * 56;
        return (
          <g key={k} {...rise(seg(t, TERMS_AT + 400 + i * 300, 400))}>
            <text x={FX} y={y - 12} className="flow-sub">
              {label}
            </text>
            <line x1={fx(tm.ci95[0])} x2={fx(tm.ci95[1])} y1={y} y2={y} className="h5-ci" />
            <circle cx={fx(tm.or)} cy={y} r={5} className="h6-obs" />
            <text x={FX + FW} y={y - 12} textAnchor="end" className="flow-count">
              {tm.or.toFixed(2)}
            </text>
          </g>
        );
      })}
      <text x={FX} y={100 + TERMS.length * 56} className="flow-elabel" opacity={seg(t, TERMS_AT + 400 + TERMS.length * 300, 400)}>
        below one: the odds of a right answer fall
      </text>
    </svg>
  );
}
