import type { Metadata } from "next";
import { headers } from "next/headers";
import type { ReactNode } from "react";
import mark from "@leafpeek/web/mark.svg";
import "@leafpeek/web/look.css";
import "@leafpeek/web/styles.css";
import { readSettings, SITE } from "../shared/settings.ts";
import { EARLY } from "./early.ts";
import { OverlayCode } from "./OverlayCode.tsx";
import { ForPrograms } from "./ForPrograms.tsx";
import "./site.css";

export const metadata: Metadata = { title: "LeafPeek", icons: { icon: { url: mark.src, type: "image/svg+xml" } } };

export default async function Layout({ children }: { children: ReactNode }) {
  // The random text of this answer's policy, as Next.js finds it for its own scripts (proxy.ts). The browser hides it from the page, hence the last word.
  const once = (await headers()).get("content-security-policy")?.match(/'nonce-([^']+)'/)?.[1];
  return (
    <html lang="en">
      <head><script nonce={once} dangerouslySetInnerHTML={{ __html: EARLY }} suppressHydrationWarning /></head>
      <body>{children}{readSettings(process.env).address === SITE && <ForPrograms />}<OverlayCode /></body>
    </html>
  );
}
