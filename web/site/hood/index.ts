// The hood's diagram registry: id -> { title, Component }. The drawer opens these, and the hub
// embeds `map` (render <HOODS.map.Component run={0} />; bump `run` to replay).

import type { ComponentType } from "react";
import { fill } from "../engine/words";
import WORDS from "./words.json";
import MapDiagram from "./diagrams/Map";
import H4 from "./diagrams/H4";
import H6 from "./diagrams/H6";

export type HoodProps = { run: number };
export type HoodEntry = { title: string; Component: ComponentType<HoodProps>; body: string[]; moves: boolean };

type W = { title: string; body: string[] };
const w = WORDS as unknown as Record<string, W>;

function entry(id: string, Component: ComponentType<HoodProps>, moves: boolean): HoodEntry {
  return { title: fill(w[id]?.title ?? id), body: (w[id]?.body ?? []).map(fill), Component, moves };
}

export const HOODS: Record<string, HoodEntry> = {
  map: entry("map", MapDiagram, true),
  h4: entry("h4", H4, true),
  h6: entry("h6", H6, true),
};

/** Hood words shared by the drawer. */
export const HOOD_WORDS = { kicker: WORDS.kicker, replay: WORDS.replay };
