"use client";
// /film/ (VTF-13): the film, web-sized. The copy and its poster are site media made by
// scripts/site/media_lock.py from out/film/vtf_tour.mp4 (never changed); their addresses and sizes
// come by token. A YouTube link appears beside it once docs/submission_inputs.json has one.
import Chrome from "./Chrome";
import Hood from "../hood/Hood";
import "../judges/judges.css";
import { NUMBERS, fill } from "../engine/words";
import { HUB, external, has, href } from "../chapters/ch9/links";

export default function FilmPage() {
  const F = HUB.film;
  const src = String(NUMBERS.FILM_WEB_SRC?.value ?? "/site/media/film/vtf_tour_web.mp4");
  const poster = String(NUMBERS.FILM_WEB_POSTER?.value ?? "");
  return (
    <div className="vtf vtf-film">
      <Chrome page="film" />
      <main className="judges fm">
        <header className="fm-head">
          <h1 className="display">{F.title}</h1>
          <p className="line">{fill(F.line)}</p>
        </header>
        <figure className="fm-video">
          <video controls playsInline preload="metadata" poster={poster || undefined} width={1920} height={1080}>
            <source src={src} type="video/mp4" />
          </video>
          <figcaption>
            {fill(F.caption)}
            {has("FILM_YOUTUBE_URL") ? (
              <>
                {" "}
                <a href={String(NUMBERS.FILM_YOUTUBE_URL.value)} target="_blank" rel="noopener">
                  {F.youtube}
                </a>
              </>
            ) : null}
          </figcaption>
        </figure>
        <ul className="fm-links">
          {F.links.map((l) => (
            <li key={l.label}>
              <a href={href(l.href)} {...(external(l.href) ? { target: "_blank", rel: "noopener" } : {})}>
                {l.label}
              </a>
            </li>
          ))}
        </ul>
      </main>
      <Hood />
    </div>
  );
}
