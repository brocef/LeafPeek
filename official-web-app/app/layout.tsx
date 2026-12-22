import type { Metadata } from "next";
import type { ReactNode } from "react";
import mark from "@leafpeek/web/mark.svg";
import "@leafpeek/web/look.css";
import "@leafpeek/web/styles.css";
import "./site.css";

export const metadata: Metadata = { title: "LeafPeek", icons: { icon: { url: mark.src, type: "image/svg+xml" } } };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
