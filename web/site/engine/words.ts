// The words (contract points 1 and 6). Every sentence on the story comes from
// web/content/story/chN.json; every number from web/public/site/numbers.json by token.
// Both are imported at build time, so the first paint already has them.

import ch0 from "@/content/story/ch0.json";
import ch1 from "@/content/story/ch1.json";
import ch2 from "@/content/story/ch2.json";
import ch3 from "@/content/story/ch3.json";
import ch4 from "@/content/story/ch4.json";
import ch5 from "@/content/story/ch5.json";
import ch6 from "@/content/story/ch6.json";
import ch7 from "@/content/story/ch7.json";
import ch8 from "@/content/story/ch8.json";
import ch9 from "@/content/story/ch9.json";
import site from "@/content/story/site.json";
import numbersJson from "@/public/site/numbers.json";
import type { ChapterWords, Numbers, Stop } from "./types";

export const CHAPTERS = [ch0, ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9] as unknown as ChapterWords[];
export const NUMBERS = numbersJson as unknown as Numbers;
/** words that belong to the whole site (chrome, guide, hub labels) */
export const SITE = site as unknown as Record<string, string>;

const TOKEN = /\{\{([A-Z0-9_]+)\}\}/g;

/** Replace {{TOKENS}} with their on-screen text. An unknown token stays visible, so it gets caught. */
export function fill(text: string | undefined | null): string {
  if (!text) return "";
  return text.replace(TOKEN, (m, k: string) => NUMBERS[k]?.text ?? m);
}

/** A number's value by token (for charts). */
export function num(token: string): number {
  const v = NUMBERS[token]?.value;
  return typeof v === "number" ? v : Number(v);
}

/** A raw entry, for things that carry structured values (arrays, objects) in `value`. */
export function entry<T = unknown>(token: string): T {
  return NUMBERS[token]?.value as T;
}

export function chapter(n: number): ChapterWords {
  return CHAPTERS[n];
}

export function stopById(id: string): { chapter: number; index: number; stop: Stop } | null {
  for (const c of CHAPTERS) {
    const i = c.stops.findIndex((s) => s.id === id);
    if (i >= 0) return { chapter: c.n, index: i, stop: c.stops[i] };
  }
  return null;
}

/** A chapter string by key, filled. */
export function t(n: number, key: string): string {
  return fill(CHAPTERS[n]?.text?.[key]);
}
