import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";

/** A page that is read: one card, as wide as a line of text should be. Whoever is signed in or not sees the same. */
export function TextPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="site-gate site-text">
      <div className="lp-card">
        <Brand />
        <h1>{title}</h1>
        {children}
        <p><a href="/">Go to LeafPeek</a></p>
      </div>
    </main>
  );
}
