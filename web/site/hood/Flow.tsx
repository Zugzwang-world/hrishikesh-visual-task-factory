"use client";
// A flow diagram drawn from data: boxes and orthogonal edges, built from empty in step order on
// the diagram's timeline. Step s starts at s * step ms: a box rises into place, an edge draws
// from its source to its target, and a count fades in once the thing it counts is there.
// Used by the system map, the factory line and the hunt.

import { useId, type ReactNode } from "react";
import { fill } from "../engine/words";
import { rise, seg, svgId, useTimeline } from "./timeline";

export type Tone = "plain" | "truth" | "side" | "drop" | "out";

export type FNode = {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  /** small lines under the title (names, methods) */
  sub?: string[];
  /** count lines (may carry {{TOKENS}}) */
  count?: string[];
  step: number;
  tone?: Tone;
  /** a short tag above the box ("the truth", "side branch") */
  tag?: string;
};

export type FEdge = {
  /** polyline points, in order, from source to target */
  pts: [number, number][];
  step: number;
  label?: string;
  /** where the label sits */
  at?: [number, number];
  anchor?: "start" | "middle" | "end";
  dashed?: boolean;
  tone?: Tone;
};

export type FlowSpec = {
  w: number;
  h: number;
  nodes: FNode[];
  edges: FEdge[];
  /** ms per step */
  step?: number;
  label: string;
};

const BEAT = 520;

function len(pts: [number, number][]): number {
  let s = 0;
  for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return s;
}

function d(pts: [number, number][]): string {
  return pts.map((p, i) => `${i ? "L" : "M"}${p[0]} ${p[1]}`).join(" ");
}

export function flowTotal(spec: FlowSpec): number {
  const step = spec.step ?? 460;
  const last = Math.max(...spec.nodes.map((n) => n.step), ...spec.edges.map((e) => e.step));
  return (last + 1) * step + BEAT;
}

export default function Flow({ spec, run, children }: { spec: FlowSpec; run: number; children?: ReactNode }) {
  const t = useTimeline(flowTotal(spec), run);
  return (
    <svg
      className="flow"
      viewBox={`0 0 ${spec.w} ${spec.h}`}
      role="img"
      aria-label={spec.label}
      preserveAspectRatio="xMidYMid meet"
    >
      <FlowLayer spec={spec} t={t} />
      {children}
    </svg>
  );
}

/** A still: the end state of a spec, with anything else drawn over it. */
export function FlowStill({ spec, children }: { spec: FlowSpec; children?: ReactNode }) {
  return (
    <svg className="flow" viewBox={`0 0 ${spec.w} ${spec.h}`} role="img" aria-label={spec.label}>
      <FlowLayer spec={spec} t={Number.MAX_SAFE_INTEGER} />
      {children}
    </svg>
  );
}

/** The boxes and edges of a spec at time t (ms), as a group, for diagrams that compose several parts. */
export function FlowLayer({ spec, t }: { spec: FlowSpec; t: number }) {
  const step = spec.step ?? 460;
  const uid = svgId(useId());
  return (
    <g className="flow-layer">
      <defs>
        {spec.edges.map((e, i) =>
          e.dashed ? (
            <mask id={`${uid}m${i}`} key={i} maskUnits="userSpaceOnUse" x="0" y="0" width={spec.w} height={spec.h}>
              <path
                d={d(e.pts)}
                fill="none"
                stroke="#fff"
                strokeWidth={8}
                strokeDasharray={len(e.pts)}
                strokeDashoffset={len(e.pts) * (1 - seg(t, e.step * step, BEAT))}
              />
            </mask>
          ) : null,
        )}
      </defs>
      {spec.edges.map((e, i) => {
        const k = seg(t, e.step * step, BEAT);
        const L = len(e.pts);
        const end = e.pts[e.pts.length - 1];
        const prev = e.pts[e.pts.length - 2];
        const ang = Math.atan2(end[1] - prev[1], end[0] - prev[0]);
        const a = 7;
        const head = [
          [end[0], end[1]],
          [end[0] - a * Math.cos(ang - 0.45), end[1] - a * Math.sin(ang - 0.45)],
          [end[0] - a * Math.cos(ang + 0.45), end[1] - a * Math.sin(ang + 0.45)],
        ]
          .map((p) => p.join(","))
          .join(" ");
        const kl = seg(t, e.step * step + BEAT * 0.7, BEAT);
        return (
          <g key={i} className={`flow-edge tone-${e.tone ?? "plain"}`}>
            {e.dashed ? (
              <path d={d(e.pts)} className="flow-line dashed" mask={`url(#${uid}m${i})`} />
            ) : (
              <path d={d(e.pts)} className="flow-line" strokeDasharray={L} strokeDashoffset={L * (1 - k)} />
            )}
            <polygon points={head} className="flow-head" opacity={k >= 0.98 ? 1 : 0} />
            {e.label ? (
              <text
                x={e.at?.[0] ?? (e.pts[0][0] + end[0]) / 2}
                y={e.at?.[1] ?? (e.pts[0][1] + end[1]) / 2 - 8}
                textAnchor={e.anchor ?? "middle"}
                className="flow-elabel"
                opacity={kl}
              >
                {fill(e.label)}
              </text>
            ) : null}
          </g>
        );
      })}
      {spec.nodes.map((n) => {
        const k = seg(t, n.step * step, BEAT);
        const kc = seg(t, n.step * step + BEAT * 0.6, BEAT);
        const r = rise(k);
        const sub = n.sub ?? [];
        const count = n.count ?? [];
        return (
          <g key={n.id} className={`flow-node tone-${n.tone ?? "plain"}`} opacity={r.opacity} transform={r.transform}>
            {n.tag ? (
              <text x={n.x} y={n.y - 8} className="flow-tag">
                {n.tag}
              </text>
            ) : null}
            <rect x={n.x} y={n.y} width={n.w} height={n.h} rx={2} className="flow-box" />
            <text x={n.x + 14} y={n.y + 26} className="flow-title">
              {fill(n.title)}
            </text>
            {sub.map((s, i) => (
              <text key={i} x={n.x + 14} y={n.y + 46 + i * 17} className="flow-sub">
                {fill(s)}
              </text>
            ))}
            {count.map((s, i) => (
              <text
                key={`c${i}`}
                x={n.x + 14}
                y={n.y + 46 + sub.length * 17 + 4 + i * 17}
                className="flow-count"
                opacity={kc}
              >
                {fill(s)}
              </text>
            ))}
          </g>
        );
      })}
    </g>
  );
}
