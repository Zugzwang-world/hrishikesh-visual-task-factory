"use client";
// Chapter 9's compact hub: the judges' page (/judges/) in brief, in its order. The ways to check
// us with their measured times, and the five things to submit, each marked as the page marks it;
// then the way to the full page. Words: web/content/hub.json; numbers by token. This sits on the
// story's surface, so it carries no technical words (the full page does).

import "../chapters-c.css";
import { fill, t } from "../../engine/words";
import { HUB, external, has, href, resolve, waiting } from "./links";

export default function Hub() {
  const C = HUB.compact;
  return (
    <div className="hub hub-compact" data-focus="hub">
      <div className="hub-c-grid">
        <section>
          <h3 className="hub-h">{C.ways}</h3>
          <ul className="hub-c-list">
            {C.ways_rows
              .filter((r) => has(r.needs))
              .map((r) => (
                <li key={r.label}>
                  <a href={href(r.href)} {...(external(r.href) ? { target: "_blank", rel: "noopener" } : {})}>
                    {r.label}
                  </a>
                  <span className="number hub-c-time">{fill(r.time)}</span>
                </li>
              ))}
          </ul>
        </section>
        <section>
          <h3 className="hub-h">{C.submit}</h3>
          <ul className="hub-c-list">
            {HUB.submit.rows.map((row) => {
              const r = resolve(row);
              const done = !waiting(r.answer).length && (r.status ?? "done") === "done";
              return (
                <li key={r.id}>
                  <a href={`/judges/#row-${r.id}`}>{r.item}</a>
                  <span className={`hub-c-mark ${done ? "done" : "partly"}`}>
                    {done ? HUB.page.done : HUB.page.partly}
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
      <p className="hub-more">
        <a className="c-btn" href="/judges/" data-focus="ch9.open_hub">
          {t(9, "open_hub")}
        </a>
      </p>
    </div>
  );
}
