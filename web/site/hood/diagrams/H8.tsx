"use client";
// `h8`: run it yourself. What one command makes, what verify re-makes and compares, then the same
// command on GitHub's Linux machines against the Mac, row by row.

import { entry, fill } from "../../engine/words";
import { FlowLayer, flowTotal, type FlowSpec } from "../Flow";
import { rise, seg, useTimeline } from "../timeline";

type Row = { what: string; verdict: string; n: number; of: number };
type DRow = { truth: string; status: string; n: number; of: number };

const SPEC: FlowSpec = {
  w: 1280,
  h: 440,
  step: 380,
  label: "Quickstart and verify",
  nodes: [
    { id: "q1", x: 10, y: 60, w: 170, h: 96, step: 0, title: "Sample", sub: ["recipe and seed"], count: ["{{RERUN_SCENES}} scenes"] },
    { id: "q2", x: 205, y: 60, w: 170, h: 96, step: 2, title: "Render", sub: ["Blender, {{CAMERAS}} cameras"], count: ["{{RERUN_IMAGES}} images"] },
    { id: "q3", x: 400, y: 60, w: 170, h: 96, step: 4, title: "Questions, gates", sub: ["typed programs", "G1 to G7"], count: ["{{RERUN_TASKS}} tasks"] },
    { id: "q4", x: 595, y: 60, w: 170, h: 96, step: 6, tone: "out", title: "Score, report", sub: ["fake oracle checks", "the scorer; no API key"] },
    { id: "v1", x: 10, y: 300, w: 170, h: 96, step: 8, title: "Re-sample", sub: ["from each scene's seed"] },
    { id: "v2", x: 205, y: 300, w: 170, h: 96, step: 10, title: "Re-render", sub: ["the same scenes"] },
    {
      id: "v3", x: 400, y: 300, w: 365, h: 112, step: 12, tone: "truth", title: "Compare content hashes",
      sub: ["scene files, settled scenes, object index,", "depth, masks, answers, G7 hashes"], count: ["truth verdict; images by SSIM"],
    },
  ],
  edges: [
    { pts: [[180, 108], [205, 108]], step: 1 },
    { pts: [[375, 108], [400, 108]], step: 3 },
    { pts: [[570, 108], [595, 108]], step: 5 },
    { pts: [[680, 156], [680, 220], [95, 220], [95, 300]], step: 7, label: "vtf verify --sample 2", at: [110, 212], anchor: "start" },
    { pts: [[180, 348], [205, 348]], step: 9 },
    { pts: [[375, 348], [400, 348]], step: 11 },
  ],
};

const TABLE_AT = flowTotal(SPEC);
const ROW = 380;

export default function H8({ run }: { run: number }) {
  const rows = entry<Row[]>("HOOD_RERUN_ROWS") ?? [];
  const t = useTimeline(TABLE_AT + 600 + rows.length * ROW + 600, run);
  const X = 830;
  // VTF-13: once the Docker run is green, its verdicts stand beside the rerun's (the judges' page's ways)
  const docker = entry<DRow[]>("SITE_DOCKER_ROWS") ?? [];
  const dk = (what: string) => docker.find((d) => d.truth === what);
  const top = docker.length ? 168 : 128;
  return (
    <svg className="flow" viewBox={`0 0 ${SPEC.w} ${SPEC.h}`} role="img" aria-label={SPEC.label}>
      <text x={10} y={36} className="hood-axis" opacity={seg(t, 0, 400)}>
        uv run vtf quickstart: one command
      </text>
      <FlowLayer spec={SPEC} t={t} />
      <g {...rise(seg(t, TABLE_AT, 500))}>
        <text x={X} y={36} className="hood-axis">
          {docker.length ? "The same command: Linux and Docker against the Mac" : "The same command: Linux against the Mac"}
        </text>
        <text x={X} y={62} className="flow-sub">
          {fill("Mac: {{HOOD_RERUN_MAC}}")}
        </text>
        <text x={X} y={82} className="flow-sub">
          Linux: GitHub&apos;s machines, the rerun workflow
        </text>
        {docker.length ? (
          <>
            <text x={X} y={102} className="flow-sub">
              {fill("Docker: docker build, docker run ({{SITE_DOCKER_MODE}}), no network")}
            </text>
            <text x={1060} y={136} className="hood-axis">
              Linux
            </text>
            <text x={1170} y={136} className="hood-axis">
              Docker
            </text>
          </>
        ) : null}
      </g>
      {rows.map((r, i) => {
        const y = top + i * 52;
        const differ = r.verdict !== "match";
        const d = dk(r.what);
        return (
          <g key={r.what} {...rise(seg(t, TABLE_AT + 600 + i * ROW, 450))}>
            <line x1={X} x2={1270} y1={y - 26} y2={y - 26} className="h4-rule" />
            <text x={X} y={y} className="h4-row">
              {r.what}
            </text>
            {docker.length ? (
              <>
                <text x={1060} y={y} className={differ ? "h8-verdict differ" : "h8-verdict"}>
                  {r.verdict}
                </text>
                <text x={1170} y={y} className={d?.status !== "match" ? "h8-verdict differ" : "h8-verdict"}>
                  {d ? d.status : "-"}
                </text>
              </>
            ) : (
              <>
                <text x={1110} y={y} className={differ ? "h8-verdict differ" : "h8-verdict"}>
                  {r.verdict}
                </text>
                <text x={1270} y={y} textAnchor="end" className="flow-count">
                  {`${r.n} of ${r.of}`}
                </text>
              </>
            )}
          </g>
        );
      })}
      <line
        x1={X}
        x2={1270}
        y1={top + rows.length * 52 - 26}
        y2={top + rows.length * 52 - 26}
        className="h4-rule"
        opacity={seg(t, TABLE_AT + 600 + rows.length * ROW, 400)}
      />
    </svg>
  );
}
