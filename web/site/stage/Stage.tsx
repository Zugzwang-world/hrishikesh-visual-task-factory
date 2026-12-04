"use client";
// Lane A replaces this stub with the 3D workcell. Contract: render one fixed full-viewport layer
// behind the story (z-index 0), call setStage() with a StageAPI when mounted, and show the
// scene's own render if WebGL fails (never a blank).

export default function Stage() {
  return <div className="stage" aria-hidden="true" />;
}
