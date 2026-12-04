import type { Metadata, Viewport } from "next";
import "../site.css";
import JudgesPage from "@/site/shell/JudgesPage";

export const metadata: Metadata = { title: "For judges · Visual Task Factory" };
export const viewport: Viewport = { themeColor: "#0b0d12" };

export default function Page() {
  return <JudgesPage />;
}
