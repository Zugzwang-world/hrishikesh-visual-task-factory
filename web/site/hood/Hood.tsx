"use client";
// The hood drawer. Reads `hood` from the store; when set, opens that diagram in place over the
// story, and closeHood() returns to where the visitor was (the story underneath never moves).
// Escape closes it. Every diagram links to `map`. Each diagram plays from its start when opened,
// the same every time, with a replay control; reduced motion shows the end state.

import { useEffect, useRef, useState } from "react";
import { closeHood, openHood, registerAction, useSite } from "../engine/store";
import { SITE } from "../engine/words";
import { HOOD_WORDS, HOODS } from "./index";
import "./hood.css";

export default function Hood() {
  const id = useSite((s) => s.hood);
  const film = useSite((s) => s.film);
  const [run, setRun] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const back = useRef<HTMLElement | null>(null);

  // restart from empty whenever another diagram opens
  useEffect(() => {
    setRun(0);
  }, [id]);

  // focus in on open, back to where it was on close
  useEffect(() => {
    if (!id) return;
    back.current = (document.activeElement as HTMLElement) ?? null;
    box.current?.focus({ preventScroll: true });
    return () => {
      back.current?.focus?.({ preventScroll: true });
    };
  }, [id]);

  // Escape closes; while open, the arrow keys close it too instead of moving the story behind it,
  // and Tab stays inside the drawer
  useEffect(() => {
    if (!id) return;
    const onKey = (e: KeyboardEvent) => {
      const inFrame = (e.target as HTMLElement | null)?.classList?.contains("hood-scroll");
      if (e.key === "Escape" || ((e.key === "ArrowRight" || e.key === "ArrowLeft") && !inFrame)) {
        e.preventDefault();
        e.stopImmediatePropagation();
        closeHood();
      } else if (e.key === "Tab" && box.current) {
        const els = Array.from(box.current.querySelectorAll<HTMLElement>("button, a[href], [tabindex='0']"));
        if (!els.length) return;
        const first = els[0];
        const last = els[els.length - 1];
        const at = document.activeElement;
        if (e.shiftKey && (at === first || at === box.current)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && (at === last || !box.current.contains(at))) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [id]);

  // the guide and the film press what a visitor can
  useEffect(() => {
    const offs = [
      registerAction("hood.close", () => closeHood()),
      registerAction("hood.replay", () => setRun((r) => r + 1)),
      registerAction("hood.map", () => openHood("map")),
    ];
    return () => offs.forEach((f) => f());
  }, []);

  if (!id) return null;
  const h = HOODS[id] ?? HOODS.map;
  const D = h.Component;
  return (
    <div
      className={`hood hood-drawer${film ? " is-film" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-label={`${HOOD_WORDS.kicker}: ${h.title}`}
      data-focus="hood"
      data-hood={id}
      tabIndex={-1}
      ref={box}
    >
      <header className="hood-bar">
        <div className="hood-heading">
          <p className="hood-kicker">{HOOD_WORDS.kicker}</p>
          <h2 className="hood-title">{h.title}</h2>
        </div>
        <nav className="hood-actions">
          {h.moves ? (
            <button className="hood-btn" data-focus="hood.replay" onClick={() => setRun((r) => r + 1)}>
              {HOOD_WORDS.replay}
            </button>
          ) : null}
          {id !== "map" ? (
            <button className="hood-btn" data-focus="hood.map" onClick={() => openHood("map")}>
              {SITE["hood.map"]}
            </button>
          ) : null}
          <button className="hood-btn hood-close" data-focus="hood.close" onClick={closeHood}>
            {SITE["hood.close"]}
          </button>
        </nav>
      </header>
      <div className="hood-body">
        <figure className="hood-figure" data-focus={`hood.${id}`}>
          <div className="hood-scroll" tabIndex={0} aria-label={h.title}>
            <D key={`${id}:${run}`} run={run} />
          </div>
        </figure>
        <div className="hood-words">
          {h.body.map((p, i) => (
            <p key={i}>{p}</p>
          ))}
        </div>
      </div>
    </div>
  );
}
