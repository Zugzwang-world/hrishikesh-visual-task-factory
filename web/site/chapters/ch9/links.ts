// The hub's words and links (web/content/hub.json), shared by the judges' page, the compact hub in
// chapter 9, chapter 8 and the film page.
import hubJson from "@/content/hub.json";
import { NUMBERS } from "../../engine/words";

/** A link. `needs`: shown only when that token is in numbers.json (a claim never runs ahead of its proof). */
export type Link = { label: string; href: string; needs?: string };
export type Step = { text: string; href?: string };
/** "Check it yourself": a command (literal, or a token's value) with what to expect, or two steps. */
export type Check = {
  cmd?: string;
  cmd_token?: string;
  cmd_more?: string;
  steps?: Step[];
  expect?: string;
  /** further ways to check the same row, each a labelled command with what to expect */
  more?: { label: string; cmd: string; expect?: string }[];
  /** one plain line after it all */
  note?: string;
};

export type Row = {
  id: string;
  /** the guide's or the challenge's name for the row (asks use `ask`, the kickoff criteria `name`) */
  item?: string;
  ask?: string;
  name?: string;
  weight?: string;
  status?: "done" | "partly";
  missing?: string;
  answer: string;
  show?: number[];
  proof: Link[];
  check?: Check;
  /** the row is shown only when this token exists */
  needs?: string;
  /** the first variant whose tokens all exist replaces these fields */
  variants?: (Partial<Row> & { needs: string[] })[];
};

export type Section = { id: string; title: string; rows: Row[] };
export type Group = { name: string; ask: string; rows: Row[] };
export type Way = {
  id: string;
  label: string;
  time: string;
  time_note: string;
  body: string;
  needs?: string;
  cmd?: string;
  cmd_token?: string;
  cmd_more?: string;
  steps?: Step[];
  alt?: { needs: string; text: string; href: string; label: string };
  /** one plain line under the commands */
  note?: string;
  tails?: string[];
  tail_from?: string;
  links: Link[];
};
export type Note = { text: string; links: Link[]; needs?: string };
type PageWords = {
  quick: Link[];
  /** short section names for the page's own contents line, in section order */
  toc: string[];
  done: string;
  partly: string;
  waiting: string;
  mine: string;
  tally: string;
  tally_note: string;
  clear: string;
  check: string;
  check_open: string;
  copy: string;
  copied: string;
  expect: string;
  last_lines: string;
  commands: string;
};

export const HUB = hubJson as unknown as {
  title: string;
  line: string;
  blob: string;
  links: Record<string, string>;
  show: string;
  proof: string;
  page: PageWords;
  ways: { id: string; title: string; cards: Way[]; reel: { title: string; label: string; caption: string; link: string } };
  submit: Section;
  track: Section;
  judge: { id: string; title: string; groups: Group[] };
  asks: Section;
  criteria: Section;
  notes: { id: string; title: string; rows: Note[] };
  compact: { ways: string; submit: string; ways_rows: { label: string; time: string; href: string; needs?: string }[] };
  film: { title: string; line: string; caption: string; youtube: string; links: Link[] };
};

/** Is this token in numbers.json? */
export function has(token?: string): boolean {
  return !token || NUMBERS[token] !== undefined;
}

/** "link:key" -> the link table; "token:KEY" -> numbers.json; a repo path -> GitHub; else as is. */
export function href(h: string): string {
  if (h.startsWith("link:")) return HUB.links[h.slice(5)] ?? "#";
  if (h.startsWith("token:")) return String(NUMBERS[h.slice(6)]?.value ?? "#");
  if (h.startsWith("hood:")) return "#";
  if (h.startsWith("/") || h.startsWith("#") || h.startsWith("http")) return h;
  return HUB.blob + h;
}

/** Leaves the site? Then it opens in a new tab. */
export function external(h: string): boolean {
  return /^https?:/.test(href(h));
}

/** The row as shown: its first variant whose tokens all exist, applied. */
export function resolve(r: Row): Row {
  const v = r.variants?.find((x) => x.needs.every((t) => has(t)));
  if (!v) return r;
  const { needs: _needs, ...rest } = v; // eslint-disable-line @typescript-eslint/no-unused-vars
  return { ...r, ...rest, check: rest.check ?? r.check, proof: rest.proof ?? r.proof };
}

/** Tokens a text names that numbers.json does not hold yet (they stay visible on the page). */
export function waiting(...texts: (string | undefined)[]): string[] {
  const out = new Set<string>();
  for (const t of texts) for (const m of (t ?? "").matchAll(/\{\{([A-Z0-9_]+)\}\}/g)) if (!has(m[1])) out.add(m[1]);
  return [...out];
}
