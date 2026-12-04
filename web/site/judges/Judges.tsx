"use client";
// /judges/ (VTF-13 section 4.5): the organizers' guide, ticked. Seven sections in the brief's order;
// every row has four parts: done or partly, our answer in one line, the proof, and "check it
// yourself". A judge ticks a row once they have checked it (kept in this browser only). Words and
// links: web/content/hub.json; every number by token from numbers.json; a row or link that `needs` a
// token (the Docker run, the mutation report) appears only once that token exists.

import "./judges.css";
import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { CHAPTERS, NUMBERS, fill } from "../engine/words";
import { openHood } from "../engine/store";
import {
  HUB,
  type Check,
  type Link,
  type Note,
  type Row,
  type Way,
  external,
  has,
  href,
  resolve,
  waiting,
} from "../chapters/ch9/links";

const P = HUB.page;
const KEY = "vtf.judges.ticks";

// ---- the judge's own ticks (this browser only) ----
type Ticks = { has: (id: string) => boolean; toggle: (id: string) => void };
const TickCtx = createContext<Ticks>({ has: () => false, toggle: () => {} });

function useTicks() {
  const [set, setSet] = useState<Set<string>>(() => new Set());
  // read after the first paint, so the static page and the browser agree on hydration
  useEffect(() => {
    try {
      const raw = localStorage.getItem(KEY);
      if (raw) setSet(new Set(JSON.parse(raw) as string[]));
    } catch {
      /* no storage here: the ticks just don't persist */
    }
  }, []);
  const save = (s: Set<string>) => {
    try {
      if (s.size) localStorage.setItem(KEY, JSON.stringify([...s]));
      else localStorage.removeItem(KEY);
    } catch {
      /* as above */
    }
  };
  const toggle = (id: string) =>
    setSet((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      save(next);
      return next;
    });
  const clear = () => {
    setSet(new Set());
    save(new Set());
  };
  return { set, toggle, clear };
}

// ---- small parts ----
function A({ l, className }: { l: Link; className?: string }) {
  if (l.needs && !has(l.needs)) return null;
  if (l.href.startsWith("hood:")) {
    return (
      <button type="button" className={`jg-linkbtn ${className ?? ""}`} onClick={() => openHood(l.href.slice(5))}>
        {fill(l.label)}
      </button>
    );
  }
  return (
    <a className={className} href={href(l.href)} {...(external(l.href) ? { target: "_blank", rel: "noopener" } : {})}>
      {fill(l.label)}
    </a>
  );
}

function Copy({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  useEffect(() => {
    if (!done) return;
    const t = setTimeout(() => setDone(false), 2000);
    return () => clearTimeout(t);
  }, [done]);
  return (
    <button
      type="button"
      className="jg-copy"
      onClick={() => {
        setDone(true);
        navigator.clipboard?.writeText(text).catch(() => {});
      }}
    >
      {done ? P.copied : P.copy}
    </button>
  );
}

function Cmd({ text }: { text: string }) {
  return (
    <div className="jg-cmd">
      <pre>
        <code>{text}</code>
      </pre>
      <Copy text={text} />
    </div>
  );
}

function command(c: { cmd?: string; cmd_token?: string; cmd_more?: string }): string {
  const base = c.cmd_token ? String(NUMBERS[c.cmd_token]?.value ?? `{{${c.cmd_token}}}`) : (c.cmd ?? "");
  return [base, c.cmd_more].filter(Boolean).join("\n");
}

function Steps({ steps }: { steps: { text: string; href?: string }[] }) {
  return (
    <ol className="jg-steps">
      {steps.map((s) => (
        <li key={s.text}>
          {s.href ? <A l={{ label: s.text, href: s.href }} /> : fill(s.text)}
        </li>
      ))}
    </ol>
  );
}

function CheckBody({ c }: { c: Check }) {
  return (
    <>
      {c.cmd || c.cmd_token ? <Cmd text={command(c)} /> : null}
      {c.steps ? <Steps steps={c.steps} /> : null}
      {c.expect ? (
        <p className="jg-expect">
          <span className="jg-k">{P.expect}</span> {fill(c.expect)}
        </p>
      ) : null}
      {c.more?.map((m) => (
        <div key={m.label} className="jg-more">
          <p className="jg-more-label">{fill(m.label)}</p>
          <Cmd text={m.cmd} />
          {m.expect ? (
            <p className="jg-expect">
              <span className="jg-k">{P.expect}</span> {fill(m.expect)}
            </p>
          ) : null}
        </div>
      ))}
      {c.note ? <p className="jg-alt">{fill(c.note)}</p> : null}
    </>
  );
}

function Mark({ status }: { status: "done" | "partly" }) {
  return (
    <span className={`jg-mark ${status}`}>
      <span className="jg-mark-i" aria-hidden="true" />
      {status === "done" ? P.done : P.partly}
    </span>
  );
}

function ShowMe({ chapters }: { chapters?: number[] }) {
  if (!chapters?.length) return null;
  const c = CHAPTERS[chapters[0]];
  return (
    <a className="jg-show" href={`/?guide=1#${c?.id}`} title={fill(c?.title)}>
      {HUB.show}
    </a>
  );
}

// ---- one checklist row: mark, item, answer, proof, check it yourself ----
function RowView({ row }: { row: Row }) {
  const r = resolve(row);
  const ticks = useContext(TickCtx);
  const [open, setOpen] = useState(false);
  const item = r.item ?? r.ask ?? r.name ?? "";
  const pending = waiting(r.answer);
  const status = pending.length ? "partly" : (r.status ?? "done");
  const missing = pending.length ? `${P.waiting} ${pending.join(", ")}` : status === "partly" ? r.missing : null;
  const mine = ticks.has(r.id);
  return (
    <li className={`jg-row${mine ? " is-mine" : ""}`} id={`row-${r.id}`}>
      <label className="jg-tick" title={P.mine}>
        <input type="checkbox" checked={mine} onChange={() => ticks.toggle(r.id)} aria-label={`${P.mine}: ${item}`} />
        <span className="jg-box" aria-hidden="true" />
      </label>
      <Mark status={status} />
      <p className="jg-item">
        {item}
        {r.weight ? <span className="jg-weight number"> {fill(r.weight)}</span> : null}
      </p>
      <p className="jg-answer">
        {fill(r.answer)}
        {missing ? <span className="jg-missing"> {missing}</span> : null}
      </p>
      <p className="jg-proof">
        <ShowMe chapters={r.show} />
        {r.proof.map((l) => (
          <A key={l.label + l.href} l={l} className="jg-plink" />
        ))}
      </p>
      {r.check ? (
        <button type="button" className="jg-check-btn" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? P.check_open : P.check}
        </button>
      ) : (
        <span />
      )}
      {open && r.check ? (
        <div className="jg-check">
          <CheckBody c={r.check} />
        </div>
      ) : null}
    </li>
  );
}

function Rows({ rows }: { rows: Row[] }) {
  return (
    <ol className="jg-rows">
      {rows
        .filter((r) => has(r.needs))
        .map((r) => (
          <RowView key={r.id} row={r} />
        ))}
    </ol>
  );
}

function SectionHead({ n, id, title, ids }: { n: number; id: string; title: string; ids: string[] }) {
  const ticks = useContext(TickCtx);
  const k = ids.filter((x) => ticks.has(x)).length;
  return (
    <h2 className="jg-h" id={`h-${id}`}>
      <span className="jg-h-n number">{n}</span>
      <span className="jg-h-t">{title}</span>
      {ids.length ? (
        <span className="jg-h-tally number" aria-label={P.tally.replace("{n}", String(k)).replace("{of}", String(ids.length))}>
          {k}/{ids.length}
        </span>
      ) : null}
    </h2>
  );
}

// ---- 1: ways to check us, and the replay ----
function WayCard({ w, open, onOpen }: { w: Way; open: boolean; onOpen: () => void }) {
  const more = Boolean(w.cmd || w.cmd_token || w.steps || w.tails?.length);
  return (
    <article className={`jg-way${open ? " is-open" : ""}`} id={`way-${w.id}`}>
      <p className="jg-way-time number">{fill(w.time)}</p>
      <p className="jg-way-note">{fill(w.time_note)}</p>
      <h3 className="jg-way-label">{w.label}</h3>
      <p className="jg-way-body">{fill(w.body)}</p>
      <p className="jg-way-links">
        {w.links.map((l) => (
          <A key={l.label} l={l} />
        ))}
        {more ? (
          <button type="button" className="jg-linkbtn jg-way-more" aria-expanded={open} onClick={onOpen}>
            {open ? P.check_open : P.commands}
          </button>
        ) : null}
      </p>
    </article>
  );
}

function WayDetail({ w }: { w: Way }) {
  const tails = (w.tails ?? []).filter((t) => has(t));
  return (
    <div className="jg-way-detail">
      <div className="jg-way-do">
        <p className="jg-k">{w.label}</p>
        {w.cmd || w.cmd_token ? <Cmd text={command(w)} /> : null}
        {w.steps ? <Steps steps={w.steps} /> : null}
        {w.note ? <p className="jg-alt">{fill(w.note)}</p> : null}
        {w.alt && has(w.alt.needs) ? (
          <p className="jg-alt">
            {fill(w.alt.text)} <A l={{ label: w.alt.label, href: w.alt.href }} />
          </p>
        ) : null}
      </div>
      {tails.length ? (
        <div className="jg-way-tail">
          <p className="jg-k">
            {P.last_lines}: {fill(w.tail_from)}
          </p>
          {tails.map((t) => (
            <pre key={t} className="jg-tail">
              <code>{NUMBERS[t]?.text}</code>
            </pre>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function Reel() {
  if (!has("REEL_SRC")) return null;
  const R = HUB.ways.reel;
  return (
    <figure className="jg-reel" id="reel">
      <p className="jg-k">{R.title}</p>
      <video
        src={String(NUMBERS.REEL_SRC.value)}
        poster={String(NUMBERS.REEL_POSTER?.value ?? "")}
        controls
        muted
        playsInline
        preload="metadata"
        width={1920}
        height={1080}
      />
      <figcaption>
        <span className="jg-reel-tag">{R.label}</span> {fill(R.caption)}{" "}
        <A l={{ label: R.link, href: "token:REEL_URL" }} />
      </figcaption>
    </figure>
  );
}

function Ways() {
  const cards = HUB.ways.cards.filter((w) => has(w.needs));
  const [open, setOpen] = useState<string | null>(null);
  const w = cards.find((c) => c.id === open);
  return (
    <section className="jg-sec" id={HUB.ways.id} aria-labelledby={`h-${HUB.ways.id}`}>
      <SectionHead n={1} id={HUB.ways.id} title={HUB.ways.title} ids={[]} />
      <div className="jg-ways-wrap">
        <div className={`jg-ways n${cards.length}`}>
          {cards.map((c) => (
            <WayCard key={c.id} w={c} open={open === c.id} onOpen={() => setOpen(open === c.id ? null : c.id)} />
          ))}
        </div>
        <Reel />
      </div>
      {w ? <WayDetail w={w} /> : null}
    </section>
  );
}

function Notes({ rows }: { rows: Note[] }) {
  return (
    <ul className="jg-notes">
      {rows
        .filter((r) => has(r.needs))
        .map((r) => (
          <li key={r.text}>
            <span>{fill(r.text)}</span>{" "}
            {r.links.map((l) => (
              <A key={l.label} l={l} className="jg-plink" />
            ))}
          </li>
        ))}
    </ul>
  );
}

const visible = (rows: Row[]) => rows.filter((r) => has(r.needs)).map((r) => r.id);

export default function Judges() {
  const t = useTicks();
  const ctx = useMemo<Ticks>(() => ({ has: (id) => t.set.has(id), toggle: t.toggle }), [t.set]); // eslint-disable-line react-hooks/exhaustive-deps
  const groups = HUB.judge.groups;
  const all = [
    ...visible(HUB.submit.rows),
    ...visible(HUB.track.rows),
    ...groups.flatMap((g) => visible(g.rows)),
    ...visible(HUB.asks.rows),
    ...visible(HUB.criteria.rows),
  ];
  const mine = all.filter((id) => t.set.has(id)).length;
  const toc = [HUB.ways.id, HUB.submit.id, HUB.track.id, HUB.judge.id, HUB.asks.id, HUB.criteria.id, HUB.notes.id].map(
    (id, i) => [id, P.toc[i]] as const,
  );
  return (
    <TickCtx.Provider value={ctx}>
      <div className="jg" data-focus="hub">
        <header className="jg-head">
          <div className="jg-head-main">
            <h1 className="display">{HUB.title}</h1>
            <p className="line">{fill(HUB.line)}</p>
            <nav className="jg-quick" aria-label="Quick links">
              {P.quick.map((l) => (
                <A key={l.label} l={l} />
              ))}
            </nav>
          </div>
          <div className="jg-tally" role="status">
            <p className="jg-tally-n number">
              {mine}
              <span className="muted">/{all.length}</span>
            </p>
            <p className="jg-tally-t">{P.tally.replace("{n}", String(mine)).replace("{of}", String(all.length))}</p>
            <p className="jg-tally-note">{P.tally_note}</p>
            {mine ? (
              <button type="button" className="jg-linkbtn" onClick={t.clear}>
                {P.clear}
              </button>
            ) : null}
          </div>
        </header>
        <nav className="jg-toc" aria-label="Sections">
          {toc.map(([id, title], i) => (
            <a key={id} href={`#${id}`}>
              <span className="number">{i + 1}</span> {title}
            </a>
          ))}
        </nav>

        <Ways />

        <section className="jg-sec" id={HUB.submit.id}>
          <SectionHead n={2} id={HUB.submit.id} title={HUB.submit.title} ids={visible(HUB.submit.rows)} />
          <Rows rows={HUB.submit.rows} />
        </section>

        <section className="jg-sec" id={HUB.track.id}>
          <SectionHead n={3} id={HUB.track.id} title={HUB.track.title} ids={visible(HUB.track.rows)} />
          <Rows rows={HUB.track.rows} />
        </section>

        <section className="jg-sec" id={HUB.judge.id}>
          <SectionHead n={4} id={HUB.judge.id} title={HUB.judge.title} ids={groups.flatMap((g) => visible(g.rows))} />
          {groups.map((g) => (
            <div key={g.name} className="jg-group">
              <h3 className="jg-group-h">
                {g.name} <span className="jg-group-ask">{g.ask}</span>
              </h3>
              <Rows rows={g.rows} />
            </div>
          ))}
        </section>

        <section className="jg-sec" id={HUB.asks.id}>
          <SectionHead n={5} id={HUB.asks.id} title={HUB.asks.title} ids={visible(HUB.asks.rows)} />
          <Rows rows={HUB.asks.rows} />
        </section>

        <section className="jg-sec" id={HUB.criteria.id}>
          <SectionHead n={6} id={HUB.criteria.id} title={HUB.criteria.title} ids={visible(HUB.criteria.rows)} />
          <Rows rows={HUB.criteria.rows} />
        </section>

        <section className="jg-sec" id={HUB.notes.id}>
          <SectionHead n={7} id={HUB.notes.id} title={HUB.notes.title} ids={[]} />
          <Notes rows={HUB.notes.rows} />
        </section>
      </div>
    </TickCtx.Provider>
  );
}
