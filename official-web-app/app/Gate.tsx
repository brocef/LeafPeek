import { Brand } from "@leafpeek/web";
import type { ReactNode } from "react";

/** A page outside LeafPeek's interface: one card in the middle of the window. */
export function Gate({ children }: { children: ReactNode }) {
  return (
    <main className="site-gate">
      <div className="lp-card">
        <Brand />
        {children}
      </div>
    </main>
  );
}
