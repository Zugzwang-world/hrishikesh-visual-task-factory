"use client";
// Chapter 8 · Run it yourself. The README's quickstart command (QUICKSTART_COMMAND), copied with
// one press; then our Mac and GitHub's machine side by side, their rows ticking in from the
// rerun's own table (RERUN_ROWS, from docs/reports/improvements/rerun.md). Words: ch8.json.

import "../chapters-c.css";
import { useEffect, useRef, useState } from "react";
import type { ChapterWords, ControlWords } from "../../engine/types";
import { entry, fill, t } from "../../engine/words";
import { registerAction, useControl } from "../../engine/store";
import { wait } from "../../engine/clock";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { seg, slot, usePlay } from "../ch5/play";
import { external, has, href } from "../ch9/links";

type Row = { truth: string; status: "match" | "differ"; n: number; of: number };
const TICK_MS = 4200;

function rowKey(truth: string): string {
  const s = truth.toLowerCase();
  if (s.includes("scene file")) return "rows.scenes";
  if (s.includes("settled")) return "rows.settled";
  if (s.includes("mask") || s.includes("depth")) return "rows.pixels";
  if (s.includes("task")) return "rows.tasks";
  return "rows.answers";
}

export default function Ch8({ words }: { words: ChapterWords }) {
  const controls = (words.controls ?? {}) as Record<string, ControlWords>;
  return (
    <ChapterFrame words={words} className="c-ch8">
      {words.stops.map((s) => (
        <StopBlock key={s.id} id={s.id}>
          <RunStop focus={s.focus} card={controls["ch8.copy"]} />
        </StopBlock>
      ))}
    </ChapterFrame>
  );
}

/** The Docker run's own count for a row, marked = or ≠ against our Mac (it may differ from the rerun's). */
function DockerCell({ d, k }: { d?: Row; k: number }) {
  return (
    <span role="cell" className={`c8-cell number c8-dcell ${d?.status ?? ""}`}>
      {d && k > 0 ? (
        <span style={{ opacity: k }}>
          <b>{d.status === "match" ? "=" : "≠"}</b>
          {d.of}
        </span>
      ) : (
        <span className="c8-empty" />
      )}
    </span>
  );
}

function RunStop({ focus, card }: { focus: string; card?: ControlWords }) {
  const cmd = String(entry<string>("QUICKSTART_COMMAND") ?? "");
  const rows = [...(entry<Row[]>("RERUN_ROWS") ?? [])].sort(
    (a, b) => (a.status === "match" ? 0 : 1) - (b.status === "match" ? 0 : 1),
  );
  // VTF-13: Docker appears only once its run is green (DOCKER_CHECK_URL exists only then)
  const docker = has("DOCKER_CHECK_URL");
  const drows = docker ? (entry<Row[]>("SITE_DOCKER_ROWS") ?? []) : [];
  const drow = (truth: string) => drows.find((d) => d.truth === truth);
  const [runs, setRuns] = useControl<number>("ch8.copy", 0);
  const runsRef = useRef(runs);
  runsRef.current = runs;
  const [copied, setCopied] = useState(false);

  const press = async () => {
    // the confirmation and the picture never wait on the clipboard (it can stall on a permission)
    setRuns(runsRef.current + 1);
    setCopied(true);
    try {
      navigator.clipboard?.writeText(cmd).catch(() => {});
    } catch {
      /* no clipboard here */
    }
    await wait(2600);
    setCopied(false);
  };
  const pressRef = useRef(press);
  pressRef.current = press;
  useEffect(
    () => registerAction("ch8.copy", () => void pressRef.current()),
    [],
  );

  const p = usePlay(runs, TICK_MS);
  const n = rows.length;
  return (
    <div className="c-panel c8" data-focus={focus}>
      <div className="c8-cmd">
        <pre className="c8-pre">
          <code>{cmd}</code>
        </pre>
        <div className="c8-copy">
          <button
            className="c-btn"
            data-focus="ch8.copy"
            data-press
            onClick={() => void press()}
          >
            {fill(card?.label)}
          </button>
          <span
            className="c8-copied"
            role="status"
            aria-live="polite"
            style={{ opacity: copied ? 1 : 0 }}
          >
            {copied ? t(8, "copied") : ""}
          </span>
        </div>
        {docker ? (
          <div className="c8-docker">
            <p className="c-note">{t(8, "docker.label")}</p>
            <pre className="c8-pre">
              <code>{t(8, "docker.cmd")}</code>
            </pre>
          </div>
        ) : null}
      </div>

      <div className={`c8-table${drows.length ? " has-docker" : ""}`} role="table">
        <div className="c8-row c8-head" role="row">
          <span role="columnheader" />
          <span role="columnheader">{t(8, "ours")}</span>
          <span role="columnheader">{t(8, "theirs")}</span>
          {drows.length ? <span role="columnheader">{t(8, "docker")}</span> : null}
          <span role="columnheader" />
        </div>
        {rows.map((r, i) => {
          const a = 0.04 + (i * 0.9) / n;
          const ours = seg(p, a, a + 0.06);
          const theirs = seg(p, a + 0.05, a + 0.11);
          const verdict = seg(p, a + 0.1, a + 0.16);
          const count = slot(t(8, "count"), { n: r.n, of: r.of });
          return (
            <div key={r.truth} className={`c8-row ${r.status}`} role="row">
              <span role="cell" className="c8-what">
                {t(8, rowKey(r.truth))}
              </span>
              {[ours, theirs].map((k, j) => (
                <span key={j} role="cell" className="c8-cell number">
                  {k > 0 ? (
                    <span style={{ opacity: k }}>{r.of}</span>
                  ) : (
                    <span className="c8-empty" />
                  )}
                </span>
              ))}
              {drows.length ? (
                <DockerCell d={drow(r.truth)} k={seg(p, a + 0.075, a + 0.135)} />
              ) : null}
              <span role="cell" className={`c8-verdict ${r.status}`}>
                {verdict > 0 ? (
                  <span style={{ opacity: verdict }}>
                    <b>{r.status === "match" ? "=" : "≠"}</b> {t(8, r.status)}{" "}
                    <span className="muted number">{count}</span>
                  </span>
                ) : (
                  <span className="c8-empty" />
                )}
              </span>
            </div>
          );
        })}
      </div>
      <p
        className="c-note c8-plain"
        style={{ opacity: runs > 0 ? seg(p, 0.9, 1) : 1 }}
      >
        {t(8, "plain")}
      </p>

      <ul className="c8-links">
        {(
          [
            ["link.repo", "link:repo"],
            ["link.release", "link:release"],
            ["link.rerun", "link:rerun"],
            ...(docker ? ([["link.docker", "token:DOCKER_CHECK_URL"]] as const) : []),
            ["link.dataset", "link:dataset"],
            ["link.report", "link:report"],
          ] as const
        ).map(([k, h]) => (
          <li key={k}>
            <a
              href={href(h)}
              {...(external(h) ? { target: "_blank", rel: "noopener" } : {})}
            >
              {t(8, k)}
            </a>
          </li>
        ))}
      </ul>
      <p className="c-note">{t(8, "fork")}</p>
      <ControlCard card={card?.card} focus="ch8.copy" />
    </div>
  );
}
