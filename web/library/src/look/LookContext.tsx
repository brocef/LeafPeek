"use client";
// How the parts get the look the app was given. Empty by default, so with no look a tone's own mark is drawn as none.
import { createContext, type ReactNode } from "react";
import type { Look } from "./look.js";

export const LookContext = createContext<Look>({});

/** Gives the look to the parts inside it. A server page uses this rather than LookContext.Provider, which only a client
 * component can reach; the look is plain data, so it passes from a server page as it is. */
export function LookProvider({ look, children }: { look: Look; children?: ReactNode }) {
  return <LookContext.Provider value={look}>{children}</LookContext.Provider>;
}
