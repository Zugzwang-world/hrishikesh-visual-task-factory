"use client";
// Chapter 5 (stub from the contract; the chapter's lane replaces it). Words: content/story/ch5.json.

import type { ChapterWords } from "../../engine/types";
import { fill } from "../../engine/words";
import { ChapterFrame, StopBlock } from "../../shell/ChapterFrame";

export default function Ch5({ words }: { words: ChapterWords }) {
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
