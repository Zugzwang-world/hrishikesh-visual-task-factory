"use client";
// `h8` (still): run it yourself. What one command makes, what verify re-makes and compares, and
// the same command on GitHub's Linux machines against the Mac.

import { entry, fill } from "../../engine/words";
import { FlowStill, type FlowSpec } from "../Flow";

type Row = { what: string; verdict: string; n: number; of: number };

const SPEC: FlowSpec = {
  w: 1280,
  h: 520,
  label: "Quickstart and verify",
  nodes: [
    { id: "q1", x: 10, y: 60, w: 170, h: 96, step: 0, title: "Sample", sub: ["recipe and seed"], count: ["{{RERUN_SCENES}} scenes"] },
    { id: "q2", x: 205, y: 60, w: 170, h: 96, step: 0, title: "Render", sub: ["Blender, {{CAMERAS}} cameras"], count: ["{{RERUN_IMAGES}} images"] },
    { id: "q3", x: 400, y: 60, w: 170, h: 96, step: 0, title: "Questions, gates", sub: ["typed programs", "G1 to G7"], count: ["{{RERUN_TASKS}} tasks"] },
    { id: "q4", x: 595, y: 60, w: 170, h: 96, step: 0, tone: "out", title: "Score, report", sub: ["fake oracle checks", "the scorer; no API key"] },
    { id: "v1", x: 10, y: 300, w: 170, h: 96, step: 0, title: "Re-sample", sub: ["from each scene's seed"] },
    { id: "v2", x: 205, y: 300, w: 170, h: 96, step: 0, title: "Re-render", sub: ["the same scenes"] },
    {
      id: "v3", x: 400, y: 300, w: 365, h: 112, step: 0, tone: "truth", title: "Compare content hashes",
      sub: ["scene files, settled scenes, object index,", "depth, masks, answers, G7 hashes"], count: ["truth: one verdict; images: SSIM apart"],
    },
  ],
  edges: [
    { pts: [[180, 108], [205, 108]], step: 0 },
    { pts: [[375, 108], [400, 108]], step: 0 },
    { pts: [[570, 108], [595, 108]], step: 0 },
    { pts: [[680, 156], [680, 220], [95, 220], [95, 300]], step: 0, label: "vtf verify --sample 2", at: [110, 212], anchor: "start" },
    { pts: [[180, 348], [205, 348]], step: 0 },
    { pts: [[375, 348], [400, 348]], step: 0 },
  ],
};

export default function H8() {
  const rows = entry<Row[]>("HOOD_RERUN_ROWS") ?? [];
  const X = 830;
  return (
    <FlowStill spec={SPEC}>
      <text x={10} y={36} className="hood-axis">
        uv run vtf quickstart: one command
      </text>
      <text x={X} y={36} className="hood-axis">
        The same command: Linux against the Mac
      </text>
      <text x={X} y={62} className="flow-sub">
        {fill("Mac: {{HOOD_RERUN_MAC}}")}
      </text>
      <text x={X} y={82} className="flow-sub">
        Linux: GitHub&apos;s machines, the rerun workflow
      </text>
      {rows.map((r, i) => {
        const y = 128 + i * 52;
        const differ = r.verdict !== "match";
        return (
          <g key={r.what}>
            <line x1={X} x2={1270} y1={y - 26} y2={y - 26} className="h4-rule" />
            <text x={X} y={y} className="h4-row">
              {r.what}
            </text>
            <text x={1110} y={y} className={differ ? "h8-verdict differ" : "h8-verdict"}>
              {r.verdict}
            </text>
            <text x={1270} y={y} textAnchor="end" className="flow-count">
              {`${r.n} of ${r.of}`}
            </text>
          </g>
        );
      })}
      <line x1={X} x2={1270} y1={128 + rows.length * 52 - 26} y2={128 + rows.length * 52 - 26} className="h4-rule" />
    </FlowStill>
  );
}
