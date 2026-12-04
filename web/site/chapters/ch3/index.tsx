"use client";
// Chapter 3 · So we built a factory (lane B). Words: content/story/ch3.json. Data: B_MAKE (three
// real scenes: seed, recipe values, the three cameras' images, outline and distance images built
// from the run's own passes) and B_KINDS (a real task of each of the twelve kinds), both from
// scripts/site/numbers_b.py and media_b.py.

import { useEffect, useRef, type PointerEvent as RPointerEvent } from "react";
import type { ChapterWords } from "../../engine/types";
import { fill, t, SITE } from "../../engine/words";
import { getState, registerAction, useControl, useSite } from "../../engine/store";
import { ChapterFrame, ControlCard, StopBlock } from "../../shell/ChapterFrame";
import { stage } from "../../stage/api";
import { tween, wait, DUR } from "../../engine/clock";
import { cw, insetBeside, seg, tok, useAt, usePicture, useStageLive, TruthTag } from "../ch0/kit";
import "../chapters-b.css";

type Made = {
  scene: string;
  seed: string;
  n_objects: number;
  clutter: string;
  lighting: string;
  n_stacks: number;
  n_containers: number;
  objects?: string[];
  images: Record<string, string>;
  known: { outline: string; distance: string };
};
type Kind = { family: string; scene: string; camera: string; image: string; question: string; truth: string };

const CAMS = ["front", "overhead", "gripper"] as const;

export default function Ch3({ words }: { words: ChapterWords }) {
  const made = tok<Made[]>("B_MAKE") ?? [];
  const kinds = tok<Kind[]>("B_KINDS") ?? [];
  const makeW = cw(words, "ch3.make");
  const sceneW = cw(words, "ch3.scene");
  const wipeW = cw(words, "ch3.wipe");
  const kindW = cw(words, "ch3.kind");
  const names = (kindW.names as string[] | undefined) ?? [];

  const [si, setSi] = useControl<number>("ch3.scene", 0);
  const [madeN, setMadeN] = useControl<number>("ch3.make", 0);
  const [camsOn, setCamsOn] = useControl<number>("ch3.cameras", 0);
  const [wipe, setWipe] = useControl<number>("ch3.wipe", 0.1);
  const [layer, setLayer] = useControl<string>("ch3.layer", "outline");
  const [kind, setKind] = useControl<number | null>("ch3.kind", null);
  const s = made[Math.min(si, Math.max(0, made.length - 1))];

  const build = usePicture(1800);
  const arrive = usePicture(3400);
  const cams = usePicture(2000);
  const open = usePicture(700);
  const makePanel = useRef<HTMLDivElement>(null);

  // cause and effect: the stage clears, the recipe and the seed fill in, then the scene's objects
  // appear where they were placed and settle where physics left them (lane A's settle replay)
  const make = async (index?: number) => {
    // "Make a scene" makes the next of the three real scenes (the first press, the first one), so
    // every press visibly changes the seed, the recipe and what is on the table
    const n = (getState().controls["ch3.make"] as number | undefined) ?? 0;
    const cur = (getState().controls["ch3.scene"] as number | undefined) ?? 0;
    const i = typeof index === "number" ? index : n === 0 ? cur : (cur + 1) % Math.max(1, made.length);
    const sc = made[i];
    if (!sc) return;
    setSi(i);
    setMadeN(n + 1);
    build.reset();
    arrive.reset();
    insetBeside(makePanel.current, "left");
    void stage.dim(1, { dur: DUR.quick });
    const loading = stage.load({ pack: "data", sceneId: sc.scene });
    await build.play();
    await loading;
    void arrive.play();
    await stage.settle({ dur: 3400 });
  };
  const showCams = async () => {
    setCamsOn(1);
    stage.cameras(true);
    await cams.play();
  };
  const wipeCancel = useRef<() => void>(() => {});
  const wipeTo = async (v: number) => {
    setLayer("outline");
    wipeCancel.current();
    const from = (getState().controls["ch3.wipe"] as number | undefined) ?? 0.1;
    await new Promise<void>((resolve) => {
      wipeCancel.current = tween({ dur: DUR.camera, onUpdate: (k) => setWipe(from + (v - from) * k), onDone: resolve });
    });
    await wait(DUR.camera);
    setLayer("distance");
  };
  const refs = useRef({ make, showCams, wipeTo });
  refs.current = { make, showCams, wipeTo };

  useEffect(() => {
    const offs = [
      registerAction("ch3.make", () => refs.current.make()),
      registerAction("ch3.scene", (v) => {
        const i = typeof v === "number" ? v : 0;
        setSi(i);
        return refs.current.make(i);
      }),
      registerAction("ch3.cameras", () => refs.current.showCams()),
      registerAction("ch3.wipe", (v) => refs.current.wipeTo(typeof v === "number" ? v : 0.55)),
      registerAction("ch3.kind", (v) => setKind(typeof v === "number" ? v : 0)),
    ];
    return () => offs.forEach((o) => o());
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // the scene is not put on the table before the recipe: making it is the picture. Scrolling in
  // with the guide off plays it on arrival; the guide presses it itself.
  const inCh = useAt(3);
  const atMake = useAt(3, 0);
  const guideOn = useSite((s) => s.guide);
  useEffect(() => {
    if (!inCh) stage.inset(null);
  }, [inCh]);
  useEffect(() => {
    if (atMake) insetBeside(makePanel.current, "left");
    if (atMake && !guideOn && !madeN) void refs.current.make();
  }, [atMake]); // eslint-disable-line react-hooks/exhaustive-deps
  const atCams = useAt(3, 1);
  const live = useStageLive();
  // the three pictures sit low; the stage's lit cameras are framed in the clear band above them
  const camsRow = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!atCams) return;
    const el = camsRow.current;
    const stop = el?.closest<HTMLElement>("[data-stop]");
    if (el && stop && window.innerWidth >= 860) {
      const top = el.getBoundingClientRect().top - stop.getBoundingClientRect().top;
      stage.inset({ x: 0, y: 56, w: window.innerWidth, h: Math.max(200, top - 56 - 16) });
    } else stage.inset(null);
  }, [atCams]);
  useEffect(() => {
    if (atCams && !camsOn) void refs.current.showCams();
    if (!atCams) stage.cameras(false);
  }, [atCams]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!madeN) build.reset();
  }, [madeN]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!camsOn) cams.reset();
  }, [camsOn]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (kind !== null) void open.play();
    else open.reset();
  }, [kind]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => wipeCancel.current(), []);

  // the wipe follows a drag on the picture
  const dragging = useRef(false);
  const onPointer = (e: RPointerEvent<HTMLDivElement>) => {
    if (e.type === "pointerdown") {
      dragging.current = true;
      e.currentTarget.setPointerCapture(e.pointerId);
    }
    if (e.type === "pointerup" || e.type === "pointercancel") dragging.current = false;
    if (!dragging.current) return;
    wipeCancel.current();
    const r = e.currentTarget.getBoundingClientRect();
    setWipe(Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)));
  };

  if (!s) {
    return (
      <ChapterFrame words={words} className="b-ch3">
        <StopBlock id="ch3.make">{null}</StopBlock>
      </ChapterFrame>
    );
  }

  const recipe: [string, string | number][] = [
    [t(3, "r_objects"), s.n_objects],
    [t(3, "r_clutter"), s.clutter],
    [t(3, "r_lighting"), s.lighting],
    [t(3, "r_stacks"), s.n_stacks],
    [t(3, "r_containers"), s.n_containers],
  ];
  const k = madeN ? build.k : 0;
  const ex = kind !== null ? kinds[kind] : null;

  return (
    <ChapterFrame words={words} className="b-ch3">
      <StopBlock id="ch3.make">
        <div className="b-split b-split-rev">
          <figure className={`b-photo b-made ${live ? "b-gone" : ""}`} aria-hidden={live}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={s.images.front} alt="" style={{ opacity: madeN ? arrive.k : 0 }} />
          </figure>
          <div className="b-side" data-focus="ch3.make" ref={makePanel}>
            <div className="b-switch" role="group" aria-label={fill(sceneW.label)} data-focus="ch3.scene">
              {made.map((m, i) => (
                <button
                  key={m.scene}
                  type="button"
                  className={`btn ${si === i ? "on" : ""}`}
                  aria-pressed={si === i}
                  onClick={() => {
                    setSi(i);
                    void make(i);
                  }}
                >
                  {fill(sceneW.label)} {i + 1}
                </button>
              ))}
            </div>
            <div className="b-recipe">
              <p className="meta">{t(3, "recipe")}</p>
              <dl>
                {recipe.map(([lab, v], i) => (
                  <div key={lab}>
                    <dt>{lab}</dt>
                    <dd className="number" style={{ opacity: seg(k, i * 0.12, i * 0.12 + 0.2) }}>
                      {madeN ? v : " "}
                    </dd>
                  </div>
                ))}
                <div>
                  <dt>{t(3, "seed")}</dt>
                  <dd className="number b-seed" style={{ opacity: seg(k, 0.62, 0.85) }}>
                    {madeN ? s.seed : " "}
                  </dd>
                </div>
              </dl>
              <p className="b-made-line" style={{ opacity: seg(k, 0.85, 1) }}>
                {madeN ? `${fill(sceneW.label)} ${si + 1} · ${t(3, "made")}` : " "}
              </p>
              <p className="b-objlist" style={{ opacity: madeN ? arrive.k : 0 }}>
                <span className="meta">{t(3, "r_list")}</span> {madeN ? (s.objects ?? []).join(", ") : ""}
              </p>
            </div>
            <button type="button" className="btn btn-primary" onClick={() => void make()}>
              {fill(makeW.label)}
            </button>
            <ControlCard card={makeW.card} focus="ch3.make" />
            <ControlCard card={sceneW.card} focus="ch3.scene" />
          </div>
        </div>
      </StopBlock>

      <StopBlock id="ch3.cameras" className="b-cams-stop">
        <div className="b-cams" data-focus="ch3.cameras" ref={camsRow}>
          {CAMS.map((c, i) => {
            const kk = camsOn ? seg(cams.k, i * 0.25, i * 0.25 + 0.5) : 0;
            return (
              <figure key={c} className="b-photo b-cam" style={{ opacity: 0.12 + 0.88 * kk }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={s.images[c]} alt={t(3, c)} />
                <figcaption className="meta">{t(3, c)}</figcaption>
              </figure>
            );
          })}
        </div>
      </StopBlock>

      <StopBlock id="ch3.knows">
        <div className="b-split">
          <div
            className="b-wipe"
            data-focus="ch3.wipe"
            onPointerDown={onPointer}
            onPointerMove={onPointer}
            onPointerUp={onPointer}
            onPointerCancel={onPointer}
            role="slider"
            aria-label={fill(wipeW.label)}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(wipe * 100)}
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight") setWipe(Math.min(1, wipe + 0.05));
              if (e.key === "ArrowLeft") setWipe(Math.max(0, wipe - 0.05));
            }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={s.images.front} alt={t(3, "photo")} draggable={false} />
            <div className="b-wipe-known" style={{ clipPath: `inset(0 0 0 ${100 * (1 - wipe)}%)` }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={layer === "distance" ? s.known.distance : s.known.outline} alt={t(3, "known")} draggable={false} />
            </div>
            <div className="b-wipe-handle" style={{ left: `${100 * (1 - wipe)}%` }}>
              <span className="b-wipe-knob meta">{t(3, "drag")}</span>
            </div>
            <span className="b-wipe-l meta">{t(3, "photo")}</span>
            <span className="b-wipe-r meta" style={{ opacity: wipe > 0.05 ? 1 : 0 }}>
              {t(3, "known")}
            </span>
          </div>
          <div className="b-side">
            <p className="b-head">{fill(wipeW.label)}</p>
            <div className="b-switch" role="group">
              {(["outline", "distance"] as const).map((l) => (
                <button key={l} type="button" className={`btn ${layer === l ? "on" : ""}`} aria-pressed={layer === l} onClick={() => setLayer(l)}>
                  {t(3, l === "outline" ? "outlines" : "distance")}
                </button>
              ))}
            </div>
            <button type="button" className="btn b-replay" onClick={() => void wipeTo(0.55)}>
              {SITE["label.replay"]}
            </button>
            <ControlCard card={wipeW.card} focus="ch3.wipe" />
          </div>
        </div>
      </StopBlock>

      <StopBlock id="ch3.kinds">
        <div className="b-kinds-wrap" data-focus="ch3.kinds">
          <p className="b-head">{fill(kindW.label)}</p>
          <div className="b-kinds">
            {names.map((nm, i) => (
              <button
                key={nm}
                type="button"
                data-focus={`ch3.kind.${i}`}
                className={`b-kind ${kind === i ? "on" : ""}`}
                aria-pressed={kind === i}
                disabled={!kinds[i]}
                onClick={() => setKind(kind === i ? null : i)}
              >
                <span className="number b-kind-n">{String(i + 1).padStart(2, "0")}</span>
                <span>{nm}</span>
                <span className="b-kind-open meta">{t(3, "open")}</span>
              </button>
            ))}
          </div>
          {ex ? (
            <div className="b-example" style={{ opacity: 0.2 + 0.8 * open.k }}>
              <figure className="b-photo">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={ex.image} alt={ex.question} />
              </figure>
              <div>
                <p className="b-question">{ex.question}</p>
                <p className="b-truthline">
                  <TruthTag /> <span className="b-name">{ex.truth}</span>
                </p>
              </div>
            </div>
          ) : null}
          <ControlCard card={kindW.card} focus="ch3.kind" />
        </div>
      </StopBlock>
    </ChapterFrame>
  );
}
