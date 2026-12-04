// The contract's shared types (VTF-12, section 4). Words live in web/content/story/chN.json;
// components hold no sentences of their own. Only the Coordinator edits this file.

/** Three lines on every control and every chapter card: why it is here, what we did, what it solves. */
export type Card = { why: string; did: string; solves: string };

/** What the guide (or the film) does at a stop if the visitor has not done it: press a control. */
export type Act = {
  /** focus id of the control to press (the element carries data-focus="<control>") */
  control: string;
  /** value to set, when the control takes one (a choice, a slider level, a drag position 0..1) */
  value?: string | number | boolean;
  /** seconds after the stop starts at which the act fires in the film (default 0.8) */
  at?: number;
};

export type Stop = {
  id: string; // "ch1.ask"
  /** the guide's caption, the film's narration and its subtitle, all from this one field */
  say: string;
  /** optional spelled-out variant for the voice only (figures), same meaning as `say` */
  voice?: string;
  /** data-focus id of the one element this stop is about */
  focus: string;
  /** how far the guide zooms toward the focus element (1 = none); 3D stops move the stage instead */
  zoom?: number;
  /** the stage's named camera shot for this stop */
  shot?: ShotName;
  act?: Act | null;
  /** hood diagram id this stop offers (map, h1..h8) */
  hood?: string;
  /** seconds held after the line is spoken (film) */
  hold?: number;
  /** false: not in the film */
  film?: boolean;
  /** 1, 2, 3: the length rule drops these lines in that order */
  cut?: number;
};

export type ControlWords = {
  label: string;
  card: Card;
  /** other short strings the control needs (option labels, results) */
  [k: string]: unknown;
};

export type ChapterWords = {
  id: string; // "ch1"
  n: number;
  title: string;
  line: string;
  stops: Stop[];
  /** the chapter's hood diagram id */
  hood?: string;
  /** controls by focus id, each with its label and card */
  controls?: Record<string, ControlWords>;
  /** other short strings, by key (may carry {{TOKENS}}) */
  text?: Record<string, string>;
};

export type ShotName =
  | "arrival" // the workcell, three cameras faintly marked
  | "eye_front" // the robot's eye: exactly the front camera
  | "eye_overhead"
  | "eye_gripper"
  | "pullback" // out of the robot's eye to a three-quarter view
  | "orbit" // slow orbit around the table
  | "top" // straight down
  | "cameras"; // wide view with the three cameras' outlines lit

export type NumberEntry = {
  value: unknown;
  /** how it is shown on screen and in subtitles */
  text: string;
  /** repo-relative file the value came from */
  source: string;
  /** the key path inside that file */
  key: string;
};
export type Numbers = Record<string, NumberEntry>;
