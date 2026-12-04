"use client";
// Chapter 0 (stub from the contract; the chapter's lane replaces it). Words: content/story/ch0.json.

import type { ChapterWords } from "../../engine/types";
import { fill } from "../../engine/words";
import { ChapterFrame, StopBlock } from "../../shell/ChapterFrame";

export default function Ch0({ words }: { words: ChapterWords }) {
  return (
    <ChapterFrame words={words}>
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id}>
          <p className="say" data-focus={s.focus}>
            {fill(s.say)}
          </p>
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}
