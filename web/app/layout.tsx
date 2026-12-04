import type { Metadata, Viewport } from "next";

// The root layout carries no styles: the story and the judges' hub load app/site.css, the
// Explorer at /explore/ loads app/globals.css, and neither leaks into the other.
export const metadata: Metadata = {
  title: "Visual Task Factory",
  description:
    "Questions a robot must get right. Answers that are proven, not guessed. A guided tour, the Task Explorer and everything for judges.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
