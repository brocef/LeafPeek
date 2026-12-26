import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";
import { leafpeekVersion } from "../shared/version.ts";

/** A passage of such a page, under its own heading. */
export const Card = ({ title, children }: { title: string; children: ReactNode }) => <section className="site-text-part"><h2>{title}</h2>{children}</section>;

/** A page that is read: one card, as wide as a line of text should be. Whoever is signed in or not sees the same. */
export function TextPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="site-gate site-text">
      <div className="lp-card">
        <Brand version={leafpeekVersion()} />
        <h1>{title}</h1>
        {children}
        <p><a href="/">Go to LeafPeek</a></p>
      </div>
    </main>
  );
}
