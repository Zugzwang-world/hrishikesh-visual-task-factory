// The stage API (contract point 5). One WebGL canvas, fixed behind the story, built from the
// Explorer packs' own scene files (/data/, /data_hard/, /data_real/). Chapters drive it only
// through this object; lane A implements it in web/site/stage/ and calls setStage() on mount.
// Every move runs on the engine clock (web/site/engine/clock.ts).

import type { ShotName } from "../engine/types";

export type Pack = "data" | "data_hard" | "data_real";
export type SceneRef = { pack: Pack; sceneId: string };
export type Role = "truth" | "shortcut" | "evidence";
export type Camera = "front" | "overhead" | "gripper";

export type Mark = {
  objectId: string;
  role: Role;
  /** on-screen label; truth is always labelled "true answer", shortcut always with its label */
  label: string;
};

export type Measure = {
  /** from the gripper's tip, or from an object's nearest surface */
  from: "gripper" | { objectId: string };
  toObject: string;
  role: Role;
  /** the length printed on the line, from the program's own trace (never recomputed here) */
  cm: number;
  label?: string;
};

export interface StageAPI {
  /** Load a scene (cached). Resolves when it is drawable. */
  load(scene: SceneRef): Promise<void>;
  /** Move the camera to a named shot on the clock (dur in ms, default DUR.camera). */
  shot(name: ShotName, opts?: { dur?: number; camera?: Camera }): Promise<void>;
  /**
   * The lens move: the camera's flat picture sitting exactly over the 3D view from the same
   * camera (open = false), giving way to the 3D world as the camera pulls back (open = true).
   */
  lens(open: boolean, opts?: { camera?: Camera; dur?: number }): Promise<void>;
  /** Outline and label objects by role. Replaces previous marks. */
  mark(marks: Mark[]): void;
  /** Draw measured lines with their length in centimetres. Replaces previous lines. */
  measure(lines: Measure[]): void;
  /** The gripper travels to an object (chapter 2's "Send the robot"). */
  travel(objectId: string, opts?: { dur?: number }): Promise<void>;
  /** Replay objects from their sampled pose to their settled pose (chapter 3), or the reverse. */
  settle(opts?: { dur?: number; reverse?: boolean }): Promise<void>;
  /** Light the three cameras' outlines (chapter 3) or clear them. */
  cameras(on: boolean): void;
  /** Move named objects from one pose set to another (chapter 7: planned to measured). */
  slide(opts?: { dur?: number; to?: "planned" | "measured" }): Promise<void>;
  /** Clear marks, lines and highlights; keep the scene. */
  clear(): void;
  /** Dim the stage behind flat content (0 = full, 1 = hidden). */
  dim(level: number, opts?: { dur?: number }): Promise<void>;
  // ---- lane A additions ----
  /** Turn the scene about what it looks at, on the clock (chapter 1's turn, about 40 degrees);
   * the robot's picture gives way if it is showing. The guide presses it as "ch1.turn". */
  turn(deg?: number, opts?: { dur?: number }): Promise<void>;
  /** Put the gripper and every object back where the scene file has them. */
  home(opts?: { dur?: number }): Promise<void>;
  /** Frame the stage's subject inside a rectangle of the viewport (px), or inside an element's box
   * (followed every frame, so it holds while the page scrolls), or the whole viewport (null). Moves
   * there on the clock. An eye shot then lines up, pixel for pixel, with that camera's picture
   * shown at the same box (the picture's aspect must match the camera's, 4:3 for the packs). */
  inset(target: { x: number; y: number; w: number; h: number } | HTMLElement | null, opts?: { dur?: number }): void;
  /** A slow orbit from wherever the camera is, without a move to start it (behind flat content). */
  drift(): void;
  /** The guide's zoom on a 3D stop: the view narrows toward its centre on the clock (1 = as framed;
   * 2 = twice as close). An eye view stays lined up with its picture. A new shot returns it to 1. */
  zoom(factor: number, opts?: { dur?: number }): Promise<void>;
  /** True once WebGL is running; false means the fallback still is showing. */
  readonly live: boolean;
}

const noop = async () => {};

/** The stub until lane A's stage mounts: every call is a no-op that resolves at once. */
const stub: StageAPI = {
  load: noop,
  shot: noop,
  lens: noop,
  mark: () => {},
  measure: () => {},
  travel: noop,
  settle: noop,
  cameras: () => {},
  slide: noop,
  clear: () => {},
  dim: noop,
  turn: noop,
  home: noop,
  inset: () => {},
  drift: () => {},
  zoom: noop,
  live: false,
};

let impl: StageAPI = stub;
const waiters: Array<() => void> = [];

export function setStage(s: StageAPI) {
  impl = s;
  waiters.splice(0).forEach((w) => w());
}

/** The stage. Always callable; delegates to the live implementation once mounted. */
export const stage: StageAPI = new Proxy(stub, {
  get(_t, p: keyof StageAPI) {
    return impl[p];
  },
}) as StageAPI;

/** Resolves when the real stage has mounted (film mode waits on it before `ready`). */
export function stageMounted(): Promise<void> {
  return impl === stub ? new Promise((r) => waiters.push(r)) : Promise.resolve();
}
