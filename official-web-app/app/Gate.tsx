import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";
import { leafpeekVersion } from "../shared/version.ts";

/** A page outside LeafPeek's interface: one card in the middle of the window.
 * @param privacy what leads to the privacy notice */
export function Gate({ children, privacy = <a href="/privacy">Privacy</a> }: { children: ReactNode; privacy?: ReactNode }) {
  return (
    <main className="site-gate">
      <div className="lp-card">
        <Brand version={leafpeekVersion()} />
        {children}
        <p className="lp-card-text">{privacy}</p>
      </div>
    </main>
  );
}
