"use client";
// The judges' hub (brief section 8): one compact page of plain words with links. Shown in full at
// /judges/ and compact as the tour's chapter 9. Words and links: web/content/hub.json; numbers by
// token from numbers.json; chapter names from the story's own words.

import "../chapters-c.css";
import { useState } from "react";
import { CHAPTERS, NUMBERS, entry, fill, t } from "../../engine/words";
import { HUB, type Link, external, href } from "./links";

function A({ l, className }: { l: Link; className?: string }) {
  const h = href(l.href);
  return (
    <a className={className} href={h} {...(external(l.href) ? { target: "_blank", rel: "noopener" } : {})}>
      {l.label}
    </a>
  );
}

/** "Show me": jumps into the tour at that chapter, with the guide on. */
function ShowMe({ chapters }: { chapters: number[] }) {
  return (
    <span className="hub-show">
      {chapters.map((n, i) => (
        <a key={n} className={i === 0 ? "hub-show-main" : "hub-show-more"} href={`/?guide=1#${CHAPTERS[n]?.id}`}>
          {i === 0 ? `${HUB.show}: ` : ""}
          {fill(CHAPTERS[n]?.title)}
        </a>
      ))}
    </span>
  );
}

function Proof({ links }: { links: Link[] }) {
  return (
    <span className="hub-proof">
      {links.map((l) => (
        <A key={l.label + l.href} l={l} />
      ))}
    </span>
  );
}

function Run() {
  const cmd = String(entry<string>("QUICKSTART_COMMAND") ?? "");
  const [copied, setCopied] = useState(false);
  return (
    <div className="hub-run" id="run">
      <pre className="c8-pre">
        <code>{cmd}</code>
      </pre>
      <button
        className="c-btn ghost"
        data-focus="hub.copy"
        onClick={async () => {
          try {
            await navigator.clipboard?.writeText(cmd);
            setCopied(true);
          } catch {
            /* nothing to do */
          }
        }}
      >
        {copied ? HUB.run.copied : HUB.run.copy}
      </button>
      <p className="c-note">{HUB.run.note}</p>
    </div>
  );
}

export default function Hub({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`hub${compact ? " hub-compact" : ""}`} data-focus="hub">
      {!compact ? (
        <header className="hub-head">
          <h1 className="display">{HUB.title}</h1>
          <p className="line">{fill(HUB.line)}</p>
        </header>
      ) : null}

      <ol className="hub-path" aria-label={HUB.path.title}>
        {HUB.path.steps.map((s) => (
          <li key={s.n}>
            <a href={href(s.href)} className="hub-step">
              <span className="hub-step-n number">{s.n}</span>
              <span className="hub-step-label">{s.label}</span>
              <span className="hub-step-note">{s.note}</span>
            </a>
          </li>
        ))}
      </ol>

      <section className="hub-block">
        <h2 className="hub-h">{HUB.asks.title}</h2>
        <div className="hub-rows">
          {HUB.asks.rows.map((r) => (
            <div key={r.id} className="hub-row">
              <p className="hub-ask">{r.ask}</p>
              <p className="hub-answer">{fill(r.answer)}</p>
              <div className="hub-meta">
                <ShowMe chapters={r.show} />
                {!compact ? <Proof links={r.proof} /> : null}
              </div>
            </div>
          ))}
        </div>
      </section>

      {!compact ? (
        <>
          <section className="hub-block">
            <h2 className="hub-h">{HUB.criteria.title}</h2>
            <div className="hub-rows">
              {HUB.criteria.rows.map((r) => (
                <div key={r.id} className="hub-row">
                  <p className="hub-ask">
                    {r.name} <span className="hub-weight number">{fill(r.weight)}</span>
                  </p>
                  <p className="hub-answer">{fill(r.answer)}</p>
                  <div className="hub-meta">
                    <ShowMe chapters={r.show} />
                    <Proof links={r.proof} />
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="hub-block">
            <h2 className="hub-h">{HUB.submit.title}</h2>
            <dl className="hub-submit">
              {HUB.submit.rows
                .filter((r) => !r.token || NUMBERS[r.token])
                .map((r) => (
                  <div key={r.item}>
                    <dt>{r.item}</dt>
                    <dd>
                      <Proof links={r.links} />
                    </dd>
                  </div>
                ))}
            </dl>
          </section>

          <section className="hub-block">
            <h2 className="hub-h">{HUB.notes.title}</h2>
            <ul className="hub-notes">
              {HUB.notes.rows.map((r) => (
                <li key={r.text}>
                  <span>{fill(r.text)}</span> <Proof links={r.links} />
                </li>
              ))}
            </ul>
          </section>

          <section className="hub-block">
            <h2 className="hub-h">{HUB.run.title}</h2>
            <Run />
          </section>
        </>
      ) : (
        <p className="hub-more">
          <a className="c-btn" href="/judges/" data-focus="ch9.open_hub">
            {t(9, "open_hub")}
          </a>
        </p>
      )}
    </div>
  );
}
