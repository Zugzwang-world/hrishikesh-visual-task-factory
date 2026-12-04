"use client";
// Chapter 9 · For judges. The hub, compact, with the way to the full page; then the close: the
// title, the line and the site's address. Words: content/story/ch9.json and content/hub.json.

import "../chapters-c.css";
import type { ChapterWords } from "../../engine/types";
import { CHAPTERS, SITE, fill, t } from "../../engine/words";
import { ChapterFrame, StopBlock } from "../../shell/ChapterFrame";
import Hub from "./Hub";
import { HUB } from "./links";

export default function Ch9({ words }: { words: ChapterWords }) {
  return (
    <ChapterFrame words={words} className="c-ch9">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id} className={s.id === "ch9.close" ? "c9-close-stop" : ""}>
          {s.id === "ch9.hub" ? (
            <div className="c-panel c9-hub" data-focus={s.focus}>
              <Hub compact />
            </div>
          ) : (
            <div className="c9-close" data-focus={s.focus}>
              <h2 className="display display-xl">{SITE["site.name"]}</h2>
              <p className="line">{fill(CHAPTERS[0]?.line)}</p>
              <p className="c9-address">
                <a href={HUB.links.site}>{t(9, "address")}</a>
              </p>
            </div>
          )}
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}
