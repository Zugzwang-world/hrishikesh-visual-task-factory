import type { Viewport } from "next";
import "./site.css";
import StoryPage from "@/site/shell/StoryPage";

export const viewport: Viewport = { themeColor: "#0b0d12" };

// Old links (/?view=…, /?pack=…, /?scene=…&task=…) open the Explorer at /explore/ with the same
// query, before the story paints.
const OLD_LINKS = `(function(){var q=new URLSearchParams(location.search);if(q.has("view")||q.has("pack")||q.has("scene")||q.has("task")){location.replace("/explore/"+location.search+location.hash);document.documentElement.style.visibility="hidden";}})();`;

export default function Page() {
  return (
    <>
      <script dangerouslySetInnerHTML={{ __html: OLD_LINKS }} />
      <StoryPage />
    </>
  );
}
