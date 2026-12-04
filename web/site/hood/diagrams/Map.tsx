"use client";
// `map`: the system map, after the README's "How it works". Built left to right in the order
// things happen; v1's counts appear on each box once it is there; the side branches (hunt, the
// physical twin) are drawn last, dashed.

import Flow, { type FlowSpec } from "../Flow";

export const MAP: FlowSpec = {
  w: 1280,
  h: 620,
  step: 390,
  label: "System map: recipe and seed, sampler, scene file, Blender and typed programs, gates, task package, eval harness, findings",
  nodes: [
    { id: "recipe", x: 10, y: 216, w: 160, h: 80, step: 0, title: "Recipe and seed", sub: ["YAML parameters", "one run seed"] },
    { id: "sampler", x: 205, y: 216, w: 160, h: 80, step: 2, title: "Seeded sampler", sub: ["pure function of", "pack, seed, params"] },
    {
      id: "scene", x: 400, y: 196, w: 175, h: 126, step: 4, tone: "truth", tag: "the truth",
      title: "Scene file", sub: ["JSON, versioned", "content hashes"],
      count: ["{{HOOD_SCENES_V1}} scenes in v1", "{{HOOD_SCENES_VALIDATED}} validated"],
    },
    {
      id: "blender", x: 620, y: 52, w: 200, h: 126, step: 6,
      title: "Blender {{HOOD_BLENDER}}", sub: ["headless rigid-body settle", "Cycles image", "object index, depth, masks"],
      count: ["{{CAMERAS}} cameras per scene"],
    },
    {
      id: "programs", x: 620, y: 330, w: 200, h: 126, step: 6,
      title: "Typed programs", sub: ["{{FAMILIES}} families", "question and answer", "G1 truth by execution"],
      count: ["{{CANDIDATES}} candidates"],
    },
    {
      id: "gates", x: 865, y: 196, w: 175, h: 126, step: 8,
      title: "Gates G2 to G7", sub: ["model-free", "3D against pixels", "twins, determinism"],
      count: ["{{REACHED_GATES}} in, {{PASSED_GATES}} pass"],
    },
    {
      id: "package", x: 1085, y: 196, w: 185, h: 126, step: 10, tone: "out",
      title: "Task package", sub: ["manifest, images, traces", "G6 twins, G5 balance"],
      count: ["+{{TWIN_TASKS}} G6 twins", "{{SHIPPED}} shipped after G5"],
    },
    {
      id: "rejected", x: 865, y: 420, w: 175, h: 96, step: 10, tone: "drop",
      title: "Rejected log", sub: ["every drop logged", "with its reason"],
      count: ["{{HOOD_DROPS_LOGGED}} drops"],
    },
    {
      id: "eval", x: 1085, y: 372, w: 185, h: 96, step: 12,
      title: "Eval harness", sub: ["Message Batches, cached", "typed scorer"],
      count: ["{{V1_SETTINGS}} settings × {{TASKS_PER_MODEL}}"],
    },
    {
      id: "findings", x: 1085, y: 512, w: 185, h: 96, step: 14,
      title: "Findings, Explorer", sub: ["scene bootstrap intervals", "the Task Explorer"],
      count: ["gap about {{GAP_ABOUT}} points"],
    },
    {
      id: "hunt", x: 300, y: 24, w: 200, h: 96, step: 16, tone: "side",
      title: "vtf hunt", sub: ["screens before rendering", "ray caster, every camera"],
      count: ["{{HUNT_CANDIDATES}} to {{HUNT_KEPT}} scenes"],
    },
    {
      id: "twin", x: 400, y: 440, w: 175, h: 124, step: 18, tone: "side",
      title: "Physical twin", sub: ["G8 placement check", "ArUco markers, pose", "as-placed twin"], count: ["{{HOOD_REAL_QUESTIONS}} tasks, one photo"],
    },
  ],
  edges: [
    { pts: [[170, 256], [205, 256]], step: 1 },
    { pts: [[365, 256], [400, 256]], step: 3 },
    { pts: [[575, 236], [597, 236], [597, 115], [620, 115]], step: 5 },
    { pts: [[575, 276], [597, 276], [597, 393], [620, 393]], step: 5 },
    { pts: [[820, 115], [842, 115], [842, 236], [865, 236]], step: 7 },
    { pts: [[820, 393], [842, 393], [842, 276], [865, 276]], step: 7 },
    { pts: [[1040, 259], [1085, 259]], step: 9, label: "pass", at: [1062, 250] },
    { pts: [[952, 322], [952, 420]], step: 9, label: "fail", at: [962, 376], anchor: "start", tone: "drop" },
    { pts: [[1177, 322], [1177, 372]], step: 11 },
    { pts: [[1177, 468], [1177, 512]], step: 13 },
    { pts: [[240, 216], [240, 72], [300, 72]], step: 15, dashed: true, tone: "side" },
    { pts: [[500, 72], [530, 72], [530, 196]], step: 15, dashed: true, tone: "side" },
    { pts: [[487, 322], [487, 440]], step: 17, dashed: true, tone: "side" },
  ],
};

export default function MapDiagram({ run }: { run: number }) {
  return <Flow spec={MAP} run={run} />;
}
