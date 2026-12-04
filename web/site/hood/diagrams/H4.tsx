"use client";
// `h4`: proof without AI. The v1 funnel builds row by row (each gate takes its share away, the
// twins add theirs), then each gate's method and count, then the audit's loop.

import { entry, fill, num } from "../../engine/words";
import { FlowLayer, type FlowSpec } from "../Flow";
import { rise, seg, useTimeline } from "../timeline";

type G = Record<string, { run: number; pass: number; rate: number }>;

const fmt = (n: number) => n.toLocaleString("en-US");

const ROW = 680;
const GATES_AT = 3700;
const AUDIT_AT = 5500;
const TOTAL = AUDIT_AT + 9 * 320 + 600;

const BAR_X = 250;
const BAR_W = 430;

const AUDIT: FlowSpec = {
  w: 1280,
  h: 640,
  step: 320,
  label: "The audit's loop",
  nodes: [
    { id: "sample", x: 20, y: 494, w: 270, h: 106, step: 0, title: "Sample", sub: ["from frozen v1"], count: ["{{AUDIT_SAMPLED}} tasks"] },
    {
      id: "blind", x: 340, y: 494, w: 270, h: 106, step: 2, title: "Answer blind",
      sub: ["one person, image and question"], count: ["{{AUDIT_ANSWERED}} answered, {{AUDIT_HUMAN}} right"],
    },
    {
      id: "label", x: 660, y: 494, w: 280, h: 106, step: 4, title: "Label each miss",
      sub: ["against the factory's own evidence"],
      count: ["{{HOOD_AUDIT_HUMAN_ERROR}} person, {{HOOD_AUDIT_AMBIGUOUS}} ambiguous, {{HOOD_AUDIT_OUR_BUG}} our bug"],
    },
    {
      id: "fix", x: 990, y: 494, w: 270, h: 106, step: 6, tone: "out", title: "Fix for new runs",
      sub: ["{{HOOD_AUDIT_BUGS}} bugs; frozen v1 keeps them"], count: ["{{HOOD_BUG_TASKS}} v1 tasks touched ({{HOOD_BUG_SHARE}})", "gap without them {{HOOD_GAP_WITHOUT_BUGS}} pts"],
    },
  ],
  edges: [
    { pts: [[290, 547], [340, 547]], step: 1 },
    { pts: [[610, 547], [660, 547]], step: 3 },
    { pts: [[940, 547], [990, 547]], step: 5 },
    { pts: [[1125, 600], [1125, 620], [155, 620], [155, 600]], step: 7, label: "next run", at: [640, 613], tone: "side" },
  ],
};

export default function H4({ run }: { run: number }) {
  const t = useTimeline(TOTAL, run);
  const gates = entry<G>("GATES") ?? {};
  const rows = [
    { title: "Candidate questions", n: num("CANDIDATES"), note: "{{HOOD_SCENES_VALIDATED}} scenes × {{CAMERAS}} cameras, {{FAMILIES}} families" },
    { title: "Reached the gates", n: num("REACHED_GATES"), note: "{{HOOD_COMPILE_DROPPED}} dropped while compiling, each with a reason" },
    { title: "Passed G1 to G4, G7", n: num("PASSED_GATES"), note: "{{HOOD_GATE_REJECTED}} rejected, {{HOOD_G2_REJECTED}} of them by G2" },
    { title: "With G6 twins", n: num("WITH_TWINS"), note: "+{{TWIN_TASKS}} twins whose answer changed", add: true },
    { title: "Shipped, frozen v1", n: num("SHIPPED"), note: "{{HOOD_G5_DROPPED}} dropped by G5 to balance answers" },
  ];
  const max = rows[0].n || 1;
  const w = (n: number) => (BAR_W * n) / max;
  const g = (k: string) => gates[k] ?? { run: 0, pass: 0, rate: 0 };
  const table = [
    { id: "G1", name: "Truth by execution", how: "program run on the settled 3D scene", pass: g("G1").pass, of: g("G1").run },
    { id: "G2", name: "Second computation", how: "recomputed from index and depth pixels", pass: g("G2").pass, of: g("G2").run },
    { id: "G3", name: "Evidence visible", how: "each needed object visible enough", pass: g("G3").pass, of: g("G3").run },
    { id: "G4", name: "No near-ties", how: "metric and pixel margins", pass: g("G4").pass, of: g("G4").run },
    { id: "G5", name: "Vision necessity", how: "balanced; no image {{BLIND_NO_IMAGE}}, prior {{BLIND_PRIOR}}", pass: num("SHIPPED"), of: num("WITH_TWINS") },
    { id: "G6", name: "Counterfactual twin", how: "move one object: the answer changes", pass: g("G6").pass, of: g("G6").run },
    { id: "G7", name: "Determinism", how: "same seed, same bytes", pass: g("G7").pass, of: g("G7").run },
  ];

  return (
    <svg className="flow h4" viewBox="0 0 1280 640" role="img" aria-label="The funnel, the gates and the audit's loop">
      <text x={20} y={26} className="hood-axis" opacity={seg(t, 0, 400)}>
        FROZEN V1, QUESTIONS
      </text>
      {rows.map((r, i) => {
        const s = i * ROW;
        const y = 64 + i * 70;
        const kIn = seg(t, s, 400);
        const kMove = seg(t, s + 250, 650);
        const kText = seg(t, s + 650, 400);
        const prev = i ? rows[i - 1].n : 0;
        let solid: number;
        let ghost = 0;
        let added = 0;
        if (i === 0) solid = w(r.n) * seg(t, s, 800);
        else if (r.add) {
          solid = w(prev);
          added = (w(r.n) - w(prev)) * kMove;
        } else {
          solid = w(prev) - (w(prev) - w(r.n)) * kMove;
          ghost = w(prev);
        }
        return (
          <g key={i} opacity={kIn}>
            <text x={20} y={y + 4} className="h4-row">
              {r.title}
            </text>
            {ghost ? <rect x={BAR_X} y={y - 12} width={ghost} height={20} className="h4-ghost" /> : null}
            <rect x={BAR_X} y={y - 12} width={Math.max(0, solid)} height={20} className="h4-bar" />
            {added ? <rect x={BAR_X + solid} y={y - 12} width={added} height={20} className="h4-add" /> : null}
            <text x={BAR_X + Math.max(w(r.n), ghost) + 12} y={y + 4} className="flow-count h4-n" opacity={kText}>
              {fmt(r.n)}
            </text>
            <text x={BAR_X} y={y + 28} className="flow-sub" opacity={kText}>
              {fill(r.note)}
            </text>
          </g>
        );
      })}
      <g {...rise(seg(t, GATES_AT - 400, 500))}>
        <text x={20} y={430} className="hood-axis">
          {fill("REJECTED LOG: {{HOOD_DROPS_LOGGED}} DROPS, EACH WITH ITS REASON")}
        </text>
      </g>
      <text x={790} y={26} className="hood-axis" opacity={seg(t, GATES_AT - 200, 400)}>
        EACH GATE: METHOD, PASSED OF RUN
      </text>
      {table.map((r, j) => {
        const s = GATES_AT + j * 200;
        const k = seg(t, s, 420);
        const kb = seg(t, s + 200, 600);
        const y = 60 + j * 54;
        return (
          <g key={r.id} {...rise(k)}>
            <line x1={790} x2={1260} y1={y - 22} y2={y - 22} className="h4-rule" />
            <text x={790} y={y} className="h4-gate">
              {r.id}
            </text>
            <text x={830} y={y} className="h4-row">
              {r.name}
            </text>
            <text x={830} y={y + 19} className="flow-sub">
              {fill(r.how)}
            </text>
            <text x={1260} y={y} textAnchor="end" className="flow-count">
              {`${fmt(r.pass)} of ${fmt(r.of)}`}
            </text>
            <rect x={1150} y={y + 12} width={110} height={3} className="h4-track" />
            <rect x={1150} y={y + 12} width={110 * (r.of ? r.pass / r.of : 0) * kb} height={3} className="h4-rate" />
          </g>
        );
      })}
      {/* VTF-13: mutation testing, the count of broken versions the tests and gates caught */}
      <g {...rise(seg(t, GATES_AT + table.length * 200, 500))}>
        <line x1={790} x2={1260} y1={412} y2={412} className="h4-rule" />
        <text x={790} y={436} className="hood-axis">
          {fill("MUTATION TESTING: {{MUT_CAUGHT}} OF {{MUT_MADE}} BROKEN VERSIONS CAUGHT")}
        </text>
      </g>
      <text x={20} y={478} className="hood-axis" opacity={seg(t, AUDIT_AT - 300, 400)}>
        THE AUDIT&apos;S LOOP
      </text>
      <FlowLayer spec={AUDIT} t={t - AUDIT_AT} />
    </svg>
  );
}
