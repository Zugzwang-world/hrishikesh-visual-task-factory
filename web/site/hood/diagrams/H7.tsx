"use client";
// `h7`: photo to twin, built in order. The photo's markers give the camera pose; G8 checks the
// planned placement and rejects it; each object is measured on the mat (right: it slides from its
// planned spot to the measured one); the twin is rebuilt as placed and passes; its questions go
// through the gates; the question was fixed before any model saw the photo.

import { entry, fill } from "../../engine/words";
import { FlowLayer, type FlowSpec } from "../Flow";
import { mix, seg, useTimeline } from "../timeline";

type RealObj = { name: string; planned_cm: [number, number]; measured_cm: [number, number]; offset_cm: number };

const STEP = 400;
const MAT_AT = 8 * STEP;
const SLIDE_AT = MAT_AT + 700;
const TOTAL = 15 * STEP + 600;

const reasons = (): string[] => String(fill("{{HOOD_REAL_G8_PLANNED}}")).split("; ");

const spec = (): FlowSpec => ({
  w: 1280,
  h: 560,
  step: STEP,
  label: "Photo to twin",
  nodes: [
    { id: "photo", x: 10, y: 40, w: 240, h: 96, step: 0, title: "One phone photo", sub: ["a printed mat", "stand-in objects"] },
    { id: "markers", x: 290, y: 40, w: 240, h: 96, step: 2, title: "ArUco markers", sub: ["on the mat's corners"], count: ["{{HOOD_REAL_MARKERS}} found"] },
    { id: "pose", x: 570, y: 40, w: 240, h: 96, step: 4, title: "Camera pose", sub: ["corner reprojection"], count: ["{{HOOD_REAL_POSE_PX}} px rms"] },
    {
      id: "g8", x: 10, y: 210, w: 240, h: 112, step: 6, tone: "drop", title: "G8, planned layout", sub: ["placement check: rejected"],
      count: reasons().map((r) => r.replace(" from its layout position", "").replace("(tolerance ", "(max ")),
    },
    { id: "measure", x: 290, y: 210, w: 240, h: 112, step: 8, title: "Measure on the mat", sub: ["outline circle fit", "shift search, others masked"], count: ["moved {{REAL_MOVES}} cm"] },
    { id: "twin", x: 570, y: 210, w: 240, h: 112, step: 10, tone: "out", title: "As-placed twin", sub: ["each object at its spot", "G8 placement check"], count: ["{{HOOD_REAL_G8_AS_PLACED}}"] },
    {
      id: "gates", x: 290, y: 400, w: 240, h: 112, step: 12, title: "Gates on its questions",
      sub: ["G1 to G4, G7, as any run", "{{HOOD_REAL_SCREENED}} offered by the programs"], count: ["{{HOOD_REAL_QUESTIONS}} tasks on the photo"],
    },
    { id: "prereg", x: 570, y: 400, w: 240, h: 112, step: 14, tone: "truth", title: "Fixed in advance", sub: ["committed before any model", "saw the photo"], count: ["{{HOOD_REAL_PREREG}}"] },
  ],
  edges: [
    { pts: [[250, 88], [290, 88]], step: 1 },
    { pts: [[530, 88], [570, 88]], step: 3 },
    { pts: [[690, 136], [690, 172], [130, 172], [130, 210]], step: 5 },
    { pts: [[250, 266], [290, 266]], step: 7 },
    { pts: [[530, 266], [570, 266]], step: 9 },
    { pts: [[690, 322], [690, 360], [410, 360], [410, 400]], step: 11 },
    { pts: [[530, 456], [570, 456]], step: 13 },
  ],
});

export default function H7({ run }: { run: number }) {
  const t = useTimeline(TOTAL, run);
  const kMat = seg(t, MAT_AT, 500);
  const kSlide = seg(t, SLIDE_AT, 1400);
  const kLab = seg(t, SLIDE_AT + 1200, 400);
  const objs = Object.values(entry<Record<string, RealObj>>("REAL_OBJECTS") ?? {});
  // the mat plot: cm to px, x to the right, y toward the back edge (up)
  const xs = objs.flatMap((o) => [o.planned_cm[0], o.measured_cm[0]]);
  const ys = objs.flatMap((o) => [o.planned_cm[1], o.measured_cm[1]]);
  const x0 = Math.floor(Math.min(...xs, 0) / 5) * 5 - 5;
  const x1 = Math.ceil(Math.max(...xs, 0) / 5) * 5 + 5;
  const y0 = Math.floor(Math.min(...ys, 0) / 5) * 5 - 5;
  const y1 = Math.ceil(Math.max(...ys, 0) / 5) * 5 + 5;
  const L = 860;
  const W = 400;
  const s = W / Math.max(1, x1 - x0);
  const T = 120;
  const px = (x: number) => L + (x - x0) * s;
  const py = (y: number) => T + (y1 - y) * s;
  const grid: number[] = [];
  for (let g = Math.ceil(x0); g <= x1; g++) grid.push(g);
  const gridY: number[] = [];
  for (let g = Math.ceil(y0); g <= y1; g++) gridY.push(g);
  return (
    <svg className="flow" viewBox="0 0 1280 560" role="img" aria-label="Photo to twin">
      <FlowLayer spec={spec()} t={t} />
      <g opacity={kMat}>
        <text x={L} y={70} className="hood-axis">
          On the mat: planned spot, then measured
        </text>
        <text x={L} y={94} className="flow-sub">
          cm; the photo&apos;s objects, measured
        </text>
        <rect x={px(x0)} y={py(y1)} width={(x1 - x0) * s} height={(y1 - y0) * s} className="h7-mat" />
        {grid.map((g) => (
          <line key={`x${g}`} x1={px(g)} x2={px(g)} y1={py(y1)} y2={py(y0)} className={g % 10 === 0 ? "h7-grid bold" : "h7-grid"} />
        ))}
        {gridY.map((g) => (
          <line key={`y${g}`} x1={px(x0)} x2={px(x1)} y1={py(g)} y2={py(g)} className={g % 10 === 0 ? "h7-grid bold" : "h7-grid"} />
        ))}
        {objs.map((o) => {
          const mx = mix(o.planned_cm[0], o.measured_cm[0], kSlide);
          const my = mix(o.planned_cm[1], o.measured_cm[1], kSlide);
          return (
            <g key={o.name}>
              <line x1={px(o.planned_cm[0])} y1={py(o.planned_cm[1])} x2={px(mx)} y2={py(my)} className="h7-move" />
              <circle cx={px(o.planned_cm[0])} cy={py(o.planned_cm[1])} r={5} className="h6-pred" />
              <circle cx={px(mx)} cy={py(my)} r={4} className="h6-obs" />
              <text x={px(o.measured_cm[0])} y={py(o.measured_cm[1]) + 20} textAnchor="middle" className="flow-elabel" opacity={kLab}>
                {`${o.name} ${o.offset_cm.toFixed(1)}`}
              </text>
            </g>
          );
        })}
        <g transform={`translate(${L} ${py(y0) + 40})`}>
          <circle cx={6} cy={-4} r={5} className="h6-pred" />
          <text x={18} y={0} className="flow-sub">
            planned
          </text>
          <circle cx={96} cy={-4} r={4} className="h6-obs" />
          <text x={108} y={0} className="flow-sub">
            measured
          </text>
        </g>
      </g>
    </svg>
  );
}
