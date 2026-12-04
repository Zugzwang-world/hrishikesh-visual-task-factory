"use client";
// Chapter 0 · Arrival (lane B). Words: content/story/ch0.json. The workcell sits behind on the
// stage's default shot; this chapter carries the title, the line and the two ways in.

import { useEffect } from "react";
import type { ChapterWords } from "../../engine/types";
import { fill } from "../../engine/words";
import { goTo, registerAction, setState } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { cw } from "./kit";
import "../chapters-b.css";

export function startTour() {
  setState({ guide: true });
  return goTo(1);
}

export default function Ch0({ words }: { words: ChapterWords }) {
  const tour = cw(words, "ch0.tour");
  const explore = cw(words, "ch0.explore");

  useEffect(() => {
    const a = registerAction("ch0.tour", () => startTour());
    const b = registerAction("ch0.explore", () => {
      window.location.href = "/explore/";
    });
    return () => {
      a();
      b();
    };
  }, []);

  return (
    <ChapterFrame words={words} className="b-ch0">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id} className="b-arrive">
          <div className="b-ways">
            <div className="b-way" data-focus="ch0.tour">
              <button type="button" className="btn btn-primary" onClick={() => void startTour()}>
                {fill(tour.label)}
              </button>
              <ControlCard card={tour.card} focus="ch0.tour" />
            </div>
            <div className="b-way" data-focus="ch0.explore">
              <a className="btn" href="/explore/">
                {fill(explore.label)}
              </a>
              <ControlCard card={explore.card} focus="ch0.explore" />
            </div>
          </div>
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}
