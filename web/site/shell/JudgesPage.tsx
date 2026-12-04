"use client";
// /judges/: the chrome and the hub (the hub's content is lane C's, in chapters/ch9/Hub.tsx).
import Chrome from "./Chrome";
import Hub from "../chapters/ch9/Hub";
import Hood from "../hood/Hood";

export default function JudgesPage() {
  return (
    <div className="vtf vtf-judges">
      <Chrome page="judges" />
      <main className="judges">
        <Hub />
      </main>
      {/* Under the hood opens the system map here too (brief section 7: reachable from the hub) */}
      <Hood />
    </div>
  );
}
