"use client";
// The frame every chapter uses, so every chapter reads the same way: a section with
// data-chapter, a title and line, one block per stop with data-stop, and a card per control.
// Chapter lanes build their stop contents inside it.

import type { ReactNode } from "react";
import type { Card, ChapterWords } from "../engine/types";
import { fill } from "../engine/words";
import { openHood } from "../engine/store";
import { SITE } from "../engine/words";

export function ChapterFrame({
  words,
  children,
  className = "",
}: {
  words: ChapterWords;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`chapter ${className}`} data-chapter={words.n} id={words.id} aria-labelledby={`${words.id}-title`}>
      <div className="chapter-head" data-focus={`${words.id}.head`}>
        <p className="kicker">{String(words.n).padStart(2, "0")}</p>
        <h2 id={`${words.id}-title`} className="display">
          {fill(words.title)}
        </h2>
        <p className="line">{fill(words.line)}</p>
        {words.hood ? (
          <button className="hood-open" data-focus={`${words.id}.hood`} onClick={() => openHood(words.hood!)}>
            {SITE["chrome.hood"]}
          </button>
        ) : null}
      </div>
      {children}
    </section>
  );
}

/** One stop's block. Every stop is at least one viewport tall so scrolling and the guide land on it. */
export function StopBlock({ id, children, className = "" }: { id: string; children: ReactNode; className?: string }) {
  return (
    <div className={`stop ${className}`} data-stop={id}>
      {children}
    </div>
  );
}

/** The three-line card every control carries: why, did, solves. */
export function ControlCard({ card, focus }: { card?: Card; focus?: string }) {
  if (!card) return null;
  return (
    <dl className="card" data-focus={focus ? `${focus}.card` : undefined}>
      <div>
        <dt>{SITE["card.why"]}</dt>
        <dd>{fill(card.why)}</dd>
      </div>
      <div>
        <dt>{SITE["card.did"]}</dt>
        <dd>{fill(card.did)}</dd>
      </div>
      <div>
        <dt>{SITE["card.solves"]}</dt>
        <dd>{fill(card.solves)}</dd>
      </div>
    </dl>
  );
}
