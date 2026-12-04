// The hub's words and links (web/content/hub.json), shared by the hub, chapter 8 and chapter 9.
import hubJson from "@/content/hub.json";
import { NUMBERS } from "../../engine/words";

export type Link = { label: string; href: string };
export const HUB = hubJson as unknown as {
  title: string;
  line: string;
  blob: string;
  links: Record<string, string>;
  path: { title: string; steps: { n: string; label: string; note: string; href: string }[] };
  show: string;
  proof: string;
  asks: { title: string; rows: { id: string; ask: string; answer: string; show: number[]; proof: Link[] }[] };
  criteria: {
    title: string;
    rows: { id: string; name: string; weight: string; answer: string; show: number[]; proof: Link[] }[];
  };
  submit: { title: string; rows: { item: string; token?: string; links: Link[] }[] };
  notes: { title: string; rows: { text: string; links: Link[] }[] };
  run: { title: string; note: string; copy: string; copied: string };
};

/** "link:key" -> the link table; "token:KEY" -> numbers.json; a repo path -> GitHub; else as is. */
export function href(h: string): string {
  if (h.startsWith("link:")) return HUB.links[h.slice(5)] ?? "#";
  if (h.startsWith("token:")) return String(NUMBERS[h.slice(6)]?.value ?? "#");
  if (h.startsWith("/") || h.startsWith("#") || h.startsWith("http")) return h;
  return HUB.blob + h;
}

/** Leaves the site? Then it opens in a new tab. */
export function external(h: string): boolean {
  return /^https?:/.test(href(h));
}
