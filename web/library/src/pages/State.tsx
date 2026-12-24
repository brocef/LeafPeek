// A plugin's state, by shape and word as well as colour: a problem (✕ in the bad tone), on (a filled dot), off (a hollow ring).
import type { ViewPlugin } from "../read/view.js";

export type PluginState = "Problem" | "On" | "Off";

/** A problem first, since a plugin may be on and have one; then on; else off. */
export function stateOf(plugin: Pick<ViewPlugin, "problem" | "on">): PluginState {
  if (plugin.problem !== "") return "Problem";
  return plugin.on ? "On" : "Off";
}

/** Whether it is on by its setting and has not begun: plugins that wait for the player's Start. It is off until then, and turning it off now keeps it from starting. */
export const waitsToStart = ({ on, problem, entry }: Pick<ViewPlugin, "on" | "problem" | "entry">): boolean => !on && problem === "" && entry.started === true;

/** The state's mark. The word is given by whoever draws it, in the accessible name and the tooltip. */
export function StateMark({ state }: { state: PluginState }) {
  if (state === "Problem") return <span className="lp-state lp-state-problem lp-tone-bad" aria-hidden="true">✕</span>;
  return <span className={`lp-state lp-state-${state === "On" ? "on" : "off"}`} aria-hidden="true" />;
}
