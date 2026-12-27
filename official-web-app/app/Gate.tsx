import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";
import { leafpeekVersion } from "../shared/version.ts";

/** A page outside LeafPeek's interface: one card in the middle of the window.
 * @param foot what leads to the Privacy Policy and the Terms of Service */
export function Gate({ children, foot = <><a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Service</a></> }: { children: ReactNode; foot?: ReactNode }) {
  return (
    <main className="site-gate">
      <div className="lp-card">
        <Brand version={leafpeekVersion()} />
        {children}
        <p className="lp-card-text">{foot}</p>
      </div>
    </main>
  );
}
