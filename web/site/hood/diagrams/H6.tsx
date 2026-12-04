"use client";
// `h6`: `vtf hunt` end to end. The pipeline builds left to right (screen before rendering), then
// the prediction's clock: written, committed, first render batch; then each setting's predicted
// interval, with the observed accuracy placed on it only after the prediction is drawn.

import { entry, fill } from "../../engine/words";
import { FlowLayer, type FlowSpec } from "../Flow";
import { rise, seg, useTimeline } from "../timeline";

type Pred = { setting: string; label: string; predicted: number; predicted_ci95: [number, number]; observed: number; inside: boolean };

const STEP = 340;
const CLOCK_AT = 12 * STEP + 400;
const PRED_AT = CLOCK_AT + 2400;
const TOTAL = PRED_AT + 3 * 700 + 1200;

const X = (i: number) => 10 + i * 218;
const PIPE: FlowSpec = {
  w: 1280,
  h: 640,
  step: STEP,
  label: "The hunt's pipeline",
  nodes: [
    { id: "cand", x: X(0), y: 44, w: 170, h: 112, step: 0, title: "Candidates", sub: ["scene files only", "no render yet"], count: ["{{HUNT_CANDIDATES}} scenes"] },
    { id: "screen", x: X(1), y: 44, w: 170, h: 112, step: 2, title: "Ray-cast screen", sub: ["mesh ray caster", "every camera"], count: ["{{HOOD_HUNT_WITH_TRAP}} with a trap"] },
    { id: "kept", x: X(2), y: 44, w: 170, h: 112, step: 4, tone: "truth", title: "Kept, pinned", sub: ["scene geometry only", "no model answer read"], count: ["{{HUNT_KEPT}} scenes", "{{HOOD_HUNT_PINNED}} traps pinned"] },
    { id: "render", x: X(3), y: 44, w: 170, h: 112, step: 6, title: "Render", sub: ["Blender, settle", "image, index, depth"], count: ["{{HOOD_HUNT_RENDERED}} rendered", "{{HUNT_VALIDATED}} validated"] },
    { id: "gates", x: X(4), y: 44, w: 170, h: 112, step: 8, title: "Gates G1 to G7", sub: ["the same gates", "as every run"], count: ["{{HOOD_HUNT_REACHED}} in", "{{HOOD_HUNT_PASSED}} pass"] },
    { id: "ship", x: X(5), y: 44, w: 170, h: 112, step: 10, tone: "out", title: "Shipped", sub: ["the hard split", "{{YIELD_V1}} to {{YIELD_HARD}} traps/scene"], count: ["{{HUNT_SHIPPED}} tasks"] },
  ],
  edges: [0, 1, 2, 3, 4].map((i) => ({ pts: [[X(i) + 170, 100], [X(i + 1), 100]] as [number, number][], step: 2 * i + 1 })),
};

const secs = (iso: string) => new Date(iso).getTime() / 1000;

export default function H6({ run }: { run: number }) {
  const t = useTimeline(TOTAL, run);
  const preds = entry<Pred[]>("HUNT_PREDICTION") ?? [];
  const made = secs(entry<string>("HOOD_PREDICTION_MADE") ?? "");
  const committed = secs(entry<string>("PREDICTION_COMMITTED") ?? "");
  const first = secs(entry<string>("PREDICTION_FIRST_BATCH") ?? "");
  const span = Math.max(1, first - made);
  const tx = (s: number) => 180 + ((s - made) / span) * 900;
  const marks = [
    { at: made, label: "prediction written", time: "{{HOOD_PREDICTION_MADE}}" },
    { at: committed, label: "committed {{HOOD_PREDICTION_COMMIT}}", time: "{{PREDICTION_COMMITTED}}" },
    { at: first, label: "first render batch", time: "{{PREDICTION_FIRST_BATCH}}" },
  ];
  const kAxis = seg(t, CLOCK_AT, 900);
  const px = (p: number) => 250 + p * 9;

  return (
    <svg className="flow h6" viewBox="0 0 1280 640" role="img" aria-label="The hunt end to end, and its prediction against the result">
      <text x={10} y={26} className="hood-axis" opacity={seg(t, 0, 400)}>
        {fill("vtf hunt, {{HUNT_DATE}}")}
      </text>
      <FlowLayer spec={PIPE} t={t} />

      <text x={10} y={222} className="hood-axis" opacity={seg(t, CLOCK_AT - 300, 400)}>
        The prediction, before any answer
      </text>
      <line x1={180} x2={180 + 900 * kAxis} y1={290} y2={290} className="h6-axis" />
      {marks.map((m, i) => {
        const k = seg(t, CLOCK_AT + 300 + i * 600, 500);
        const x = tx(m.at);
        return (
          <g key={i} {...rise(k)}>
            <line x1={x} x2={x} y1={278} y2={302} className={i === 1 ? "h6-tick key" : "h6-tick"} />
            <text x={x} y={266} textAnchor="middle" className="flow-count">
              {fill(m.time)}
            </text>
            <text x={x} y={322} textAnchor="middle" className="flow-sub">
              {fill(m.label)}
            </text>
          </g>
        );
      })}
      <g opacity={seg(t, CLOCK_AT + 1800, 500)}>
        <line x1={tx(committed)} x2={tx(first)} y1={340} y2={340} className="h6-lead" />
        <text x={(tx(committed) + tx(first)) / 2} y={358} textAnchor="middle" className="flow-elabel">
          {fill("{{HOOD_PREDICTION_LEAD_S}} s earlier")}
        </text>
      </g>

      <text x={10} y={410} className="hood-axis" opacity={seg(t, PRED_AT - 300, 400)}>
        Trap accuracy: predicted interval, then observed
      </text>
      <g opacity={seg(t, PRED_AT - 200, 400)}>
        {[0, 25, 50, 75, 100].map((p) => (
          <g key={p}>
            <line x1={px(p)} x2={px(p)} y1={428} y2={612} className="h6-grid" />
            <text x={px(p)} y={630} textAnchor="middle" className="flow-elabel">
              {`${p}%`}
            </text>
          </g>
        ))}
      </g>
      {preds.map((p, i) => {
        const s = PRED_AT + i * 700;
        const k = seg(t, s, 500);
        const ko = seg(t, s + 1600, 500);
        const y = 460 + i * 58;
        const [lo, hi] = p.predicted_ci95;
        return (
          <g key={p.setting} opacity={k}>
            <text x={10} y={y + 5} className="h4-row">
              {p.label}
            </text>
            <rect x={px(lo)} y={y - 7} width={(px(hi) - px(lo)) * k} height={14} className="h6-band" />
            <circle cx={px(p.predicted)} cy={y} r={6} className="h6-pred" />
            <text x={px(hi) + 14} y={y - 6} className="flow-elabel">
              {`predicted ${p.predicted}%`}
            </text>
            <g opacity={ko}>
              <circle cx={px(p.observed)} cy={y} r={4.5} className="h6-obs" />
              <text x={px(hi) + 14} y={y + 12} className="flow-count">
                {`observed ${p.observed}%, ${p.inside ? "inside" : "outside"} the interval`}
              </text>
            </g>
          </g>
        );
      })}
    </svg>
  );
}
