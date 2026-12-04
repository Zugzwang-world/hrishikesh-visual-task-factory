// Chapter n -> its view (Coordinator). Each lane owns its chapter folder's index.tsx.
import type { ComponentType } from "react";
import type { ChapterWords } from "../engine/types";
import Ch0 from "./ch0";
import Ch1 from "./ch1";
import Ch2 from "./ch2";
import Ch3 from "./ch3";
import Ch4 from "./ch4";
import Ch5 from "./ch5";
import Ch6 from "./ch6";
import Ch7 from "./ch7";
import Ch8 from "./ch8";
import Ch9 from "./ch9";

export const CHAPTER_VIEWS: ComponentType<{ words: ChapterWords }>[] = [Ch0, Ch1, Ch2, Ch3, Ch4, Ch5, Ch6, Ch7, Ch8, Ch9];
