// The hood's diagram registry: id -> { title, Component }. The drawer opens these, and the hub
// embeds `map` (render <HOODS.map.Component run={0} />; bump `run` to replay).

import type { ComponentType } from "react";
import "./hood.css"; // so a diagram embedded outside the drawer (the hub's map) is styled too
import { fill } from "../engine/words";
import WORDS from "./words.json";
import MapDiagram from "./diagrams/Map";
import H1 from "./diagrams/H1";
import H2 from "./diagrams/H2";
import H3 from "./diagrams/H3";
import H4 from "./diagrams/H4";
import H5 from "./diagrams/H5";
import H6 from "./diagrams/H6";
import H7 from "./diagrams/H7";
import H8 from "./diagrams/H8";

export type HoodProps = { run: number };
export type HoodEntry = {
  title: string;
  Component: ComponentType<HoodProps>;
  /** the words beside the diagram (at most 60), filled */
  body: string[];
  /** true: it plays from empty and has a replay control; false: a still */
  moves: boolean;
};

type W = { title: string; body: string[] };
const w = WORDS as unknown as Record<string, W>;

function entry(id: string, Component: ComponentType<HoodProps>, moves: boolean): HoodEntry {
  return { title: fill(w[id]?.title ?? id), body: (w[id]?.body ?? []).map(fill), Component, moves };
}

export const HOODS: Record<string, HoodEntry> = {
  map: entry("map", MapDiagram, true),
  h1: entry("h1", H1, true),
  h2: entry("h2", H2, true),
  h3: entry("h3", H3, true),
  h4: entry("h4", H4, true),
  h5: entry("h5", H5, true),
  h6: entry("h6", H6, true),
  h7: entry("h7", H7, true),
  h8: entry("h8", H8, true),
};

/** Hood words shared by the drawer. */
export const HOOD_WORDS = { kicker: WORDS.kicker, replay: WORDS.replay };
