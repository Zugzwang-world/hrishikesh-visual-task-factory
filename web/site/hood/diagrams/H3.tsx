"use client";
// `h3`: the factory line in full, on the system map's movement: recipe to tasks, built in order.

import Flow, { type FlowSpec } from "../Flow";

export const LINE: FlowSpec = {
  w: 1280,
  h: 560,
  step: 430,
  label: "The factory line: recipe, seeded sampler, scene file, Blender settle, settled scene, Cycles render and typed programs, tasks",
  nodes: [
    { id: "recipe", x: 10, y: 40, w: 220, h: 110, step: 0, title: "Recipe", sub: ["objects, cameras, dials", "as YAML"] },
    { id: "sampler", x: 330, y: 40, w: 220, h: 110, step: 2, title: "Seeded sampler", sub: ["same seed, same scene", "task IDs are content hashes"] },
    {
      id: "scene", x: 650, y: 40, w: 220, h: 110, step: 4, tone: "truth", tag: "the truth",
      title: "Scene file", sub: ["every pose, size, material", "renderer-independent JSON"],
      count: ["{{HOOD_SCENES_GENERATED}} sampled for v1"],
    },
    {
      id: "settle", x: 970, y: 40, w: 300, h: 110, step: 6,
      title: "Blender {{HOOD_BLENDER}}, headless", sub: ["rigid-body settle", "objects come to rest"],
      count: ["{{HOOD_SCENES_SETTLE}} scenes failed to settle"],
    },
    {
      id: "settled", x: 10, y: 330, w: 220, h: 110, step: 8,
      title: "Settled scene", sub: ["poses written back", "to the scene file"], count: ["{{HOOD_SCENES_VALIDATED}} validated"],
    },
    {
      id: "cycles", x: 330, y: 250, w: 300, h: 110, step: 10,
      title: "Cycles render", sub: ["an image per camera", "object index, depth, masks"], count: ["{{CAMERAS}} cameras per scene"],
    },
    {
      id: "programs", x: 330, y: 410, w: 300, h: 110, step: 10,
      title: "Typed programs", sub: ["{{FAMILIES}} families", "read the settled scene"], count: ["{{CANDIDATES}} candidate questions"],
    },
    {
      id: "tasks", x: 760, y: 330, w: 240, h: 110, step: 12, tone: "out",
      title: "Tasks", sub: ["question, answer, trace", "image and evidence"], count: ["{{SHIPPED}} shipped in v1"],
    },
  ],
  edges: [
    { pts: [[230, 95], [330, 95]], step: 1 },
    { pts: [[550, 95], [650, 95]], step: 3 },
    { pts: [[870, 95], [970, 95]], step: 5 },
    { pts: [[1120, 150], [1120, 205], [120, 205], [120, 330]], step: 7 },
    { pts: [[230, 385], [280, 385], [280, 305], [330, 305]], step: 9 },
    { pts: [[230, 385], [280, 385], [280, 465], [330, 465]], step: 9 },
    { pts: [[630, 305], [695, 305], [695, 370], [760, 370]], step: 11, label: "G2, G3: pixels", at: [700, 296], anchor: "start" },
    { pts: [[630, 465], [695, 465], [695, 405], [760, 405]], step: 11, label: "G1: answers", at: [700, 486], anchor: "start" },
  ],
};

export default function H3({ run }: { run: number }) {
  return <Flow spec={LINE} run={run} />;
}
