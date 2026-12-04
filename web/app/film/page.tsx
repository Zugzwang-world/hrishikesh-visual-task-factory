import type { Metadata, Viewport } from "next";
import "../site.css";
import FilmPage from "@/site/shell/FilmPage";

export const metadata: Metadata = { title: "The film · Visual Task Factory" };
export const viewport: Viewport = { themeColor: "#0b0d12" };

export default function Page() {
  return <FilmPage />;
}
