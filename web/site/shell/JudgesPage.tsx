"use client";
// /judges/: the chrome and the organizers' guide, ticked (site/judges/Judges.tsx; its words are
// web/content/hub.json, shared with chapter 9's compact hub).
import Chrome from "./Chrome";
import Judges from "../judges/Judges";
import Hood from "../hood/Hood";

export default function JudgesPage() {
  return (
    <div className="vtf vtf-judges">
      <Chrome page="judges" />
      <main className="judges judges-wide">
        <Judges />
      </main>
      {/* Under the hood opens the system map here too (brief section 7: reachable from the hub) */}
      <Hood />
    </div>
  );
}
