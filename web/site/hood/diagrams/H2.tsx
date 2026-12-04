"use client";
// `h2`: how the models were asked and scored, built in order: the task, the settings, the typed
// reply, the scorer, right or wrong; then what is made from the results: intervals, controls, and
// the rule that turns an answer into what a robot would do.

import { entry } from "../../engine/words";
import Flow, { type FlowSpec } from "../Flow";

type Gap = { label: string };

const spec = (labels: string[]): FlowSpec => ({
  w: 1280,
  h: 470,
  step: 380,
  label: "How the models were asked and scored",
  nodes: [
    { id: "task", x: 10, y: 40, w: 220, h: 112, step: 0, title: "Task", sub: ["the image and the question", "nothing else"] },
    { id: "settings", x: 270, y: 40, w: 220, h: 46 + labels.length * 17 + 10, step: 2, title: "The settings tested", sub: labels },
    { id: "reply", x: 530, y: 40, w: 220, h: 112, step: 4, title: "Reply", sub: ['{"answer": typed value}', "JSON schema, Message Batches"] },
    {
      id: "scorer", x: 790, y: 40, w: 220, h: 130, step: 6, tone: "truth", title: "Typed scorer",
      sub: ["never asks a model", "the programs' vocabulary", "against the program's answer"],
    },
    { id: "result", x: 1050, y: 40, w: 220, h: 112, step: 8, tone: "out", title: "Right or wrong", sub: ["per task, per setting"], count: ["{{TASKS_PER_MODEL}} tasks each"] },
    {
      id: "intervals", x: 10, y: 300, w: 300, h: 120, step: 11, title: "Intervals",
      sub: ["bootstrap over whole scenes", "the same draws for every model"],
      count: ["{{HOOD_BOOT_RESAMPLES}} resamples, {{HOOD_BOOT_SCENES}} scenes"],
    },
    {
      id: "controls", x: 350, y: 300, w: 300, h: 120, step: 11, title: "Controls",
      sub: ["traps against the rest, same family", "and camera; logistic regression"],
      count: ["trap term {{HOOD_CONFLICT_LOGODDS}} log-odds (SE {{HOOD_CONFLICT_SE}})"],
    },
    {
      id: "robot", x: 690, y: 300, w: 580, h: 120, step: 11, title: "From an answer to a robot's action, by rule",
      sub: ["nearest to gripper: right pick, wrong grasp, names no object, no usable answer", "free space: collision, missed placement"],
      count: ["{{WRONG_GRASP_RANGE}} wrong grasps in a hundred picks"],
    },
  ],
  edges: [
    { pts: [[230, 96], [270, 96]], step: 1 },
    { pts: [[490, 96], [530, 96]], step: 3 },
    { pts: [[750, 96], [790, 96]], step: 5 },
    { pts: [[1010, 96], [1050, 96]], step: 7 },
    { pts: [[1160, 152], [1160, 240], [160, 240], [160, 300]], step: 9 },
    { pts: [[500, 240], [500, 300]], step: 10 },
    { pts: [[980, 240], [980, 300]], step: 10 },
  ],
});

export default function H2({ run }: { run: number }) {
  const labels = (entry<Gap[]>("GAP_BY_MODEL") ?? []).map((g) => g.label);
  return <Flow spec={spec(labels)} run={run} />;
}
