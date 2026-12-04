"use client";
// The hood drawer (lane D replaces this stub). Contract: reads `hood` from the store; when it is
// set, opens that diagram in place over the story and closes back (closeHood()) to where the
// visitor was. Diagram ids: map, h1 .. h8 (brief section 7). Escape closes it.

import { closeHood, useSite } from "../engine/store";

export default function Hood() {
  const id = useSite((s) => s.hood);
  if (!id) return null;
  return (
    <div className="hood" role="dialog" aria-label="Under the hood" data-focus="hood">
      <button className="btn" onClick={closeHood} data-focus="hood.close">
        Close
      </button>
      <p className="muted">{id}</p>
    </div>
  );
}
