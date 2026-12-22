"use client";
// Controls: what LeafPeek itself does when asked (docs/displays.md, "LeafPeek's own controls").
import type { ViewControls } from "../read/view.js";

export function Controls(_: { controls: ViewControls }) {
  return <header className="lp-page-head"><h1>Controls</h1></header>;
}
