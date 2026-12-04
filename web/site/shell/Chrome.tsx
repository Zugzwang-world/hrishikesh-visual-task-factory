"use client";
// The chrome, the same on every page: the guide switch, Under the hood, Explorer, For judges.
// Quiet: mono, small, top edge. Moving to /explore/ and /judges/ is one plain page load.

import { SITE } from "../engine/words";
import { getState, openHood, setState, useSite } from "../engine/store";
import { CHAPTERS } from "../engine/words";

export default function Chrome({ page = "story" }: { page?: "story" | "judges" | "film" }) {
  const guide = useSite((s) => s.guide);
  const chapter = useSite((s) => s.chapter);
  const hoodId = CHAPTERS[chapter]?.hood ?? "map";
  return (
    <header className="chrome" data-focus="chrome">
      <a className="chrome-mark" href="/" aria-label={SITE["site.name"]}>
        {SITE["site.name"]}
      </a>
      <nav className="chrome-nav">
        {page === "story" ? (
          <button
            className={`chrome-switch${guide ? " on" : ""}`}
            data-focus="guide.switch"
            aria-pressed={guide}
            onClick={() => setState({ guide: !getState().guide })}
          >
            <span className="dot" aria-hidden="true" />
            {SITE["chrome.guide"]}
          </button>
        ) : (
          <a className="chrome-link" href="/?guide=1" data-focus="guide.switch">
            {SITE["chrome.guide"]}
          </a>
        )}
        <button
          className="chrome-link"
          data-focus="chrome.hood"
          onClick={() => openHood(page === "story" ? hoodId : "map")}
        >
          {SITE["chrome.hood"]}
        </button>
        <a className="chrome-link" href="/explore/" data-focus="chrome.explore">
          {SITE["chrome.explore"]}
        </a>
        <a className="chrome-link" href="/judges/" data-focus="chrome.judges">
          {SITE["chrome.judges"]}
        </a>
      </nav>
    </header>
  );
}
