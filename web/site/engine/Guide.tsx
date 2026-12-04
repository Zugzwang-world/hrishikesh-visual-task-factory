"use client";
// The guide (lane E): the invitation beside the switch, focus and zoom (guide/spotlight.ts),
// next and back with the caption and the arrow keys, the chapter rail, the drawn cursor
// (guide/cursor.ts), doing a stop's act for the visitor (guide/tour.ts), and film mode
// (guide/film.ts: ?film=1, ?film=1&ch=N, window.__vtfFilm = { ready, ended }).
// The switch itself is in the chrome (data-focus="guide.switch"); it toggles `guide` in the store.

import "./guide/guide.css";
import { useEffect, useLayoutEffect, useRef } from "react";
import { CHAPTERS, SITE, fill } from "./words";
import { closeHood, getState, openHood, setState, touched, useSite } from "./store";
import { attachScrim, setBottomReserve, setRightReserve } from "./guide/spotlight";
import { attachCursor } from "./guide/cursor";
import { getUI, setUI, useUI } from "./guide/gstore";
import {
  ALL,
  actPending,
  back,
  enterStop,
  indexOf,
  isMoving,
  jump,
  keepInView,
  leave,
  load,
  next,
  parseHash,
  reveal,
  save,
  stopAt,
} from "./guide/tour";
import { placeAgain } from "./guide/place";
import { isFilmURL, runFilm } from "./guide/film";

const INVITED = "vtf.guide.invited";

/** Where the guide starts when it is switched on by something other than the visitor's scroll. */
let pending: { chapter: number; stop: number; reset: boolean; instant: boolean } | null = null;

function startGuide() {
  const s = getState();
  const p = pending ?? { chapter: s.chapter, stop: s.stop, reset: false, instant: false };
  pending = null;
  setUI({ started: true, invited: true });
  try {
    localStorage.setItem(INVITED, "1");
  } catch {
    /* blocked storage: the invitation just shows again next time */
  }
  save({ on: true });
  void enterStop({ chapter: p.chapter, stop: p.stop }, { reset: p.reset, instant: p.instant });
}

function stripURL(dropGuide: boolean) {
  try {
    const u = new URL(window.location.href);
    if (dropGuide) u.searchParams.delete("guide");
    u.hash = "";
    window.history.replaceState(window.history.state, "", u.pathname + u.search);
  } catch {
    /* ignore */
  }
}

export default function Guide() {
  const guide = useSite((s) => s.guide);
  const film = useSite((s) => s.film);
  const started = useRef(false);

  // First load: ?film=1, ?guide=1, #chN / #chN.i, or the saved tour (survives a refresh).
  useEffect(() => {
    let cancelled = false;
    // after every mount effect of this commit (the shell sets goTo in its own effect)
    void Promise.resolve().then(() => {
      if (cancelled) return;
      if (isFilmURL()) {
        void runFilm();
        return;
      }
      const url = new URL(window.location.href);
      const saved = load();
      const fromHash = parseHash(url.hash);
      const want = url.searchParams.get("guide") === "1" || saved.on === true;
      let invited = false;
      try {
        invited = localStorage.getItem(INVITED) === "1";
      } catch {
        invited = false;
      }
      setUI({ invited });
      if (want) {
        const at = fromHash ?? (saved.on && saved.chapter !== undefined ? { chapter: saved.chapter, stop: saved.stop ?? 0 } : { chapter: 0, stop: 0 });
        pending = { ...at, reset: true, instant: true };
        if (fromHash) stripURL(false);
        if (getState().guide) startGuide();
        else setState({ guide: true });
      }
    });
    // A "Show me" link on this same page (/?guide=1#chN) changes only the hash.
    const onHash = () => {
      if (getState().film) return;
      const at = parseHash(window.location.hash);
      if (!at) return;
      stripURL(false);
      if (getState().guide) {
        void enterStop(at, { reset: true });
      } else {
        pending = { ...at, reset: true, instant: false };
        setState({ guide: true });
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => {
      cancelled = true;
      window.removeEventListener("hashchange", onHash);
    };
  }, []);

  // The switch: on starts the tour where the visitor is; off lifts everything.
  useEffect(() => {
    if (film) return;
    if (guide) {
      started.current = true;
      startGuide();
    } else if (started.current) {
      started.current = false;
      leave();
      stripURL(true);
    }
  }, [guide, film]);

  // Keys: right and left for next and back, escape to leave (or to close the hood first).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const s = getState();
      if (!s.guide || s.film) return;
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      const t = e.target as HTMLElement | null;
      const typing =
        t &&
        (t.isContentEditable ||
          t.tagName === "TEXTAREA" ||
          t.tagName === "SELECT" ||
          (t.tagName === "INPUT" && !["button", "checkbox", "radio", "submit"].includes((t as HTMLInputElement).type)) ||
          // a control that takes the arrow keys itself (a wipe, a slider, a dial)
          !!t.closest?.('[role="slider"],[role="spinbutton"],[role="radiogroup"],[role="tablist"],[role="listbox"]'));
      if (e.key === "Escape") {
        e.preventDefault();
        if (s.hood) closeHood();
        else setState({ guide: false });
        return;
      }
      if (typing || s.hood) return;
      if (e.key === "ArrowRight") {
        e.preventDefault();
        void next();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        void back();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, []);

  return (
    <>
      <Scrim />
      <CursorView />
      {!film && !guide ? <Invite /> : null}
      {!film && guide ? <Caption /> : null}
      {!film && guide ? <Rail /> : null}
    </>
  );
}

function Scrim() {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    attachScrim(ref.current);
    return () => attachScrim(null);
  }, []);
  return <div ref={ref} className="g-scrim" aria-hidden="true" />;
}

function CursorView() {
  const ref = useRef<HTMLDivElement>(null);
  const ring = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    attachCursor(ref.current, ring.current);
    return () => attachCursor(null, null);
  }, []);
  return (
    <div ref={ref} className="g-cursor" aria-hidden="true">
      <div ref={ring} className="g-cursor-ring" />
      <svg width="26" height="30" viewBox="0 0 26 30">
        <path
          d="M3 2 L3 23.5 L8.6 18.4 L12.4 27 L16.2 25.3 L12.5 16.9 L20 16.9 Z"
          fill="#f2efe8"
          stroke="#0b0d12"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

/** The invitation: beside the switch, for a first-time visitor. Off, only the switch is left. */
function Invite() {
  const invited = useUI((g) => g.invited);
  const chapter = useSite((s) => s.chapter);
  const full = !invited && chapter === 0;
  const ref = useRef<HTMLElement>(null);
  // Past chapter 0 the card folds away and only the switch keeps a quiet highlight, so the
  // invitation never covers a chapter's content.
  useEffect(() => {
    document.documentElement.classList.toggle("g-invite-pending", !invited);
    return () => document.documentElement.classList.remove("g-invite-pending");
  }, [invited]);
  // sit under the switch, with the notch pointing at it
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const place = () => {
      const sw = document.querySelector<HTMLElement>('[data-focus="guide.switch"]');
      if (!sw || window.innerWidth <= 720) {
        // a narrow screen: the sheet at the bottom (guide.css) needs no placing
        el.style.left = el.style.right = el.style.top = "";
        return;
      }
      const r = sw.getBoundingClientRect();
      const w = el.offsetWidth;
      const cx = r.left + r.width / 2;
      const left = Math.max(16, Math.min(window.innerWidth - w - 16, cx - w + 56));
      el.style.left = `${left}px`;
      el.style.right = "auto";
      el.style.top = `${r.bottom + 12}px`;
      el.style.setProperty("--g-notch", `${Math.max(12, Math.min(w - 22, cx - left - 5))}px`);
    };
    place();
    window.addEventListener("resize", place);
    return () => window.removeEventListener("resize", place);
  }, [full]);
  if (!full) return null;
  const dismiss = () => {
    setUI({ invited: true });
    try {
      localStorage.setItem(INVITED, "1");
    } catch {
      /* ignore */
    }
  };
  return (
    <aside ref={ref} className="g-invite" data-focus="guide.invite" aria-label={SITE["chrome.guide"]}>
      <p className="g-invite-say">{SITE["guide.invite"]}</p>
      <dl className="g-invite-card">
        <div>
          <dt>{SITE["card.why"]}</dt>
          <dd>{SITE["guide.card.why"]}</dd>
        </div>
        <div>
          <dt>{SITE["card.did"]}</dt>
          <dd>{SITE["guide.card.did"]}</dd>
        </div>
        <div>
          <dt>{SITE["card.solves"]}</dt>
          <dd>{SITE["guide.card.solves"]}</dd>
        </div>
      </dl>
      <div className="g-row">
        <button className="g-btn g-btn-primary" data-focus="guide.start" onClick={() => setState({ guide: true })}>
          {SITE["guide.start"]}
        </button>
        <button className="g-btn" data-focus="guide.dismiss" onClick={dismiss}>
          {SITE["guide.dismiss"]}
        </button>
      </div>
    </aside>
  );
}

/** The caption: the stop's line, next and back, the counter, the hood, and leave. */
function Caption() {
  const chapter = useSite((s) => s.chapter);
  const stopI = useSite((s) => s.stop);
  useSite((s) => s.controls);
  const busy = useUI((g) => g.busy);
  const ref = useRef<HTMLDivElement>(null);
  const p = { chapter, stop: stopI };
  const s = stopAt(p);
  const c = CHAPTERS[chapter];
  const i = indexOf(p);
  const say = fill(s?.say) || fill(c?.line);
  const pendingAct = actPending(s);
  const hood = s?.hood ?? c?.hood ?? "map";
  // "Press “<the control's own label>”", so it is plain what to press
  const label = s?.act ? (c?.controls?.[s.act.control]?.label as string | undefined) : undefined;
  const pressLine = label && SITE["guide.press_named"] ? SITE["guide.press_named"].replace("{label}", fill(label)) : SITE["guide.press"];
  // the last stop: the tour says it is done, and next becomes the way to the judges' page
  const last = i >= ALL.length - 1 && !pendingAct;

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const set = () => setBottomReserve(el.getBoundingClientRect().height + 24);
    set();
    const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(set) : null;
    ro?.observe(el);
    return () => {
      ro?.disconnect();
      setBottomReserve(0);
    };
  }, []);

  // One place per stop (chosen in tour.ts as the stop starts); only a window resize moves it.
  useEffect(() => {
    placeAgain();
    let t: ReturnType<typeof setTimeout> | undefined;
    const later = () => {
      if (t) clearTimeout(t);
      t = setTimeout(() => {
        if (!isMoving()) placeAgain();
      }, 160);
    };
    window.addEventListener("resize", later);
    return () => {
      if (t) clearTimeout(t);
      window.removeEventListener("resize", later);
    };
  }, []);

  // The visitor did the stop's thing by hand: the dim lifts on the whole stop (nothing moves).
  const doneByHand = !!s?.act && touched(s.act.control) && !busy;
  useEffect(() => {
    if (doneByHand && !isMoving()) reveal(s, { still: true });
  }, [doneByHand, s]);
  // Any control the visitor changes inside this stop: what it produced is eased into view above
  // the caption if it ran below it (the view never jumps, and never re-scrolls to the stop).
  const controls = useSite((st) => st.controls);
  const firstControls = useRef(controls);
  useEffect(() => {
    if (controls === firstControls.current) return;
    if (!getUI().busy && !isMoving()) void keepInView(s);
  }, [controls, s]);
  // ...and the same when the stop's content grows by itself after a press (a next trap, a result)
  useEffect(() => {
    if (!s || typeof ResizeObserver === "undefined") return;
    const block = document.querySelector<HTMLElement>(`[data-stop="${s.id}"]`);
    if (!block) return;
    let first = true;
    let t: ReturnType<typeof setTimeout> | undefined;
    const ro = new ResizeObserver(() => {
      if (first) {
        first = false;
        return;
      }
      if (t) clearTimeout(t);
      t = setTimeout(() => {
        if (!getUI().busy && !isMoving()) void keepInView(s);
      }, 120);
    });
    Array.from(block.children).forEach((c) => ro.observe(c));
    return () => {
      if (t) clearTimeout(t);
      ro.disconnect();
    };
  }, [s]);

  return (
    <div className="g-caption" ref={ref} role="region" aria-label={SITE["chrome.guide"]} aria-live="polite" data-focus="guide.caption">
      <div className="g-meta">
        <span>
          {String(chapter).padStart(2, "0")} · {fill(c?.title)}
        </span>
        <span className="g-count">
          {i + 1} / {ALL.length}
        </span>
      </div>
      <p className="g-say">{say}</p>
      {pendingAct ? <p className="g-press">{pressLine}</p> : null}
      {last ? (
        <p className="g-done">
          <strong>{SITE["guide.done"]}</strong> {SITE["guide.done_line"]}
        </p>
      ) : null}
      <div className="g-row">
        <button className="g-btn" data-focus="guide.back" onClick={() => void back()} disabled={i <= 0 || busy}>
          <span aria-hidden="true">←</span> {SITE["guide.back"]}
        </button>
        {last ? (
          <a className="g-btn g-btn-primary" data-focus="guide.finish" href="/judges/">
            {SITE["guide.finish"]} <span aria-hidden="true">→</span>
          </a>
        ) : (
          <button className="g-btn g-btn-primary" data-focus="guide.next" onClick={() => void next()} aria-busy={busy}>
            {SITE["guide.next"]} <span aria-hidden="true">→</span>
          </button>
        )}
        <span className="g-grow" />
        <button className="g-link" data-focus="guide.hood" onClick={() => openHood(hood)}>
          {SITE["chrome.hood"]}
        </button>
        <button className="g-link" data-focus="guide.leave" onClick={() => setState({ guide: false })}>
          {SITE["guide.leave"]}
        </button>
      </div>
      <p className="g-keys">{SITE["guide.keys"]}</p>
      <Rail row />
    </div>
  );
}

/** The chapter rail: where the visitor is, and a jump to any chapter. On a narrow screen it is
 *  a row inside the caption (`row`), so it never sits over a chapter's content. */
function Rail({ row = false }: { row?: boolean }) {
  const chapter = useSite((s) => s.chapter);
  const id = row ? "guide.railrow" : "guide.rail";
  // the side rail keeps a thin strip at the right edge for itself (no content is placed there)
  useEffect(() => {
    if (row) return;
    const set = () => setRightReserve(window.innerWidth > 720 ? 34 : 0);
    set();
    window.addEventListener("resize", set);
    return () => {
      window.removeEventListener("resize", set);
      setRightReserve(0);
    };
  }, [row]);
  return (
    <nav className={row ? "g-rail-row" : "g-rail"} aria-label={SITE["rail.label"]} data-focus={id}>
      <ol>
        {CHAPTERS.map((c) => (
          <li key={c.id}>
            <button
              className={`g-rail-item${c.n === chapter ? " on" : ""}${c.n < chapter ? " past" : ""}`}
              aria-current={c.n === chapter ? "step" : undefined}
              aria-label={`${String(c.n).padStart(2, "0")} ${fill(c.title)}`}
              data-focus={`${id}.${c.n}`}
              onClick={() => {
                if (getUI().busy && c.n === chapter) return;
                void jump(c.n);
              }}
            >
              <span className="g-rail-tick" aria-hidden="true" />
              <span className="g-rail-n" aria-hidden="true">
                {String(c.n).padStart(2, "0")}
              </span>
              <span className="g-rail-t" aria-hidden="true">
                {String(c.n).padStart(2, "0")} · {fill(c.title)}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );
}
