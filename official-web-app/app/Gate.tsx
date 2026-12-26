import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";

/** A page outside LeafPeek's interface: one card in the middle of the window.
 * @param foot what leads to the privacy notice and the terms of use */
export function Gate({ children, foot = <><a href="/privacy">Privacy</a> · <a href="/terms">Terms of use</a></> }: { children: ReactNode; foot?: ReactNode }) {
  return (
    <main className="site-gate">
      <div className="lp-card">
        <Brand />
        {children}
        <p className="lp-card-text">{foot}</p>
      </div>
    </main>
  );
}
