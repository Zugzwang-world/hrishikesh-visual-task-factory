"use client";
// The guide's own small state (lane E): what its caption, rail and invitation show. The story
// position, the guide switch and the focus id live in the shared store (../store.ts).

import { useSyncExternalStore } from "react";

export type GuideUI = {
  /** the guide is doing a stop's act for the visitor (cursor moving, pressing) */
  busy: boolean;
  /** the invitation was seen and answered, or the guide was used */
  invited: boolean;
  /** the guide has been started at least once in this page's life (caption mounted) */
  started: boolean;
};

let ui: GuideUI = { busy: false, invited: true, started: false };
const ls = new Set<() => void>();

export function getUI(): GuideUI {
  return ui;
}

export function setUI(p: Partial<GuideUI>) {
  ui = { ...ui, ...p };
  ls.forEach((l) => l());
}

export function useUI<T>(sel: (g: GuideUI) => T): T {
  return useSyncExternalStore(
    (l) => {
      ls.add(l);
      return () => {
        ls.delete(l);
      };
    },
    () => sel(ui),
    () => sel({ busy: false, invited: true, started: false }),
  );
}
