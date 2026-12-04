// One clock (contract point 2). Every movement on the site reads time from here: one
// requestAnimationFrame loop, performance.now() and setTimeout. The film's recorder installs a
// paused page clock and steps it 1/30 s per frame; that controls exactly these three, and nothing
// else. So: no CSS transitions or animations, no Web Animations API, no autoplaying video and no
// browser smooth-scroll on anything the tour shows. Animate by calling tween() or onFrame().

type Tick = (t: number) => void;

const subs = new Set<Tick>();
let raf = 0;

export function now(): number {
  return typeof performance !== "undefined" ? performance.now() : 0;
}

function loop() {
  const t = now();
  for (const f of Array.from(subs)) f(t);
  raf = subs.size ? requestAnimationFrame(loop) : 0;
}

/** Call f(t) on every frame until the returned function is called. */
export function onFrame(f: Tick): () => void {
  subs.add(f);
  if (!raf && typeof requestAnimationFrame !== "undefined") raf = requestAnimationFrame(loop);
  return () => {
    subs.delete(f);
  };
}

export const ease = {
  linear: (x: number) => x,
  /** the site's one move: a calm cubic in-out */
  inOut: (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  out: (x: number) => 1 - Math.pow(1 - x, 3),
  in: (x: number) => x * x * x,
};

/** Standard durations (ms), so every move has the same grammar. */
export const DUR = {
  /** a small state change (a bar, a chip, a label) */
  quick: 380,
  /** a view moving to a focus element, a card opening */
  move: 900,
  /** the stage's camera between named shots; the lens move */
  camera: 1800,
  /** one beat of a moving picture */
  beat: 700,
};

export type TweenOpts = {
  dur: number; // ms
  ease?: (x: number) => number;
  delay?: number; // ms
  onUpdate: (k: number) => void; // k from 0 to 1, eased
  onDone?: () => void;
};

/** Tween k from 0 to 1 on the clock. Returns cancel(). Reduced motion jumps to the end. */
export function tween(o: TweenOpts): () => void {
  if (reducedMotion() || o.dur <= 0) {
    o.onUpdate(1);
    o.onDone?.();
    return () => {};
  }
  const e = o.ease ?? ease.inOut;
  const t0 = now() + (o.delay ?? 0);
  let stop = () => {};
  stop = onFrame((t) => {
    if (t < t0) return;
    const x = Math.min(1, (t - t0) / o.dur);
    o.onUpdate(e(x));
    if (x >= 1) {
      stop();
      o.onDone?.();
    }
  });
  return stop;
}

/** Promise form of tween. */
export function play(o: Omit<TweenOpts, "onDone">): Promise<void> {
  return new Promise((resolve) => tween({ ...o, onDone: resolve }));
}

/** Wait on the clock (setTimeout is controlled by the recorder's clock). */
export function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

let rm: boolean | null = null;
/** Visitors who ask for reduced motion get each picture's end state as a still. Never in film mode. */
export function reducedMotion(): boolean {
  if (typeof window === "undefined") return false;
  if (new URLSearchParams(window.location.search).get("film") === "1") return false;
  if (rm === null) rm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
  return rm;
}

/** Scroll the window to y on the clock (never the browser's smooth scroll). */
export function scrollToY(y: number, dur = DUR.move): Promise<void> {
  const y0 = window.scrollY;
  return play({ dur, onUpdate: (k) => window.scrollTo(0, y0 + (y - y0) * k) });
}
