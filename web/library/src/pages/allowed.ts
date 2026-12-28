// What a setting takes, in the words of `Setting::allowed` (rust/host/src/settings/mod.rs), and the page's own check of what a field
// holds before it is sent. The host checks every value again; the page only spares the player a round trip.
import { BIGGEST } from "../read/basics.js";
import type { Declaration } from "../read/view.js";

export const TOO_LARGE = "Too large for this page; change it in the settings file.";
const WHOLE = /^-?\d+$/;
const DECIMAL = /^-?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$/;

/** A limit as LeafPeek's program writes it; JSON gives 2.0 as 2, which is how that writes a whole one too. */
function written(limit: number): string {
  return String(limit);
}

export function allowed(setting: Declaration): string {
  if (setting.type === "boolean") return "true or false";
  if (setting.type === "text") return "text";
  const kind = setting.type === "integer" ? "a whole number" : "a number";
  const { minimum: low, maximum: high } = setting;
  if (low !== null && high !== null) return `${kind} from ${written(low)} to ${written(high)}`;
  if (low !== null) return `${kind} of at least ${written(low)}`;
  return high === null ? kind : `${kind} of at most ${written(high)}`;
}

/** A limit the page checks: one beyond ±(2^53 − 1) is left to the host, whose reason is then shown. */
function checked(limit: number | null): limit is number {
  return limit !== null && Math.abs(limit) <= BIGGEST;
}

/** The value a field's text gives, or why it is not sent. */
export function check(setting: Declaration, text: string): { value: string | number } | { problem: string } {
  if (setting.type === "text") return { value: text };
  const trimmed = text.trim();
  const problem = { problem: `Must be ${allowed(setting)}` };
  let value: number;
  if (setting.type === "integer") {
    if (!WHOLE.test(trimmed)) return problem;
    value = Number(trimmed);
    if (!Number.isSafeInteger(value)) return { problem: TOO_LARGE };
  } else {
    value = Number(trimmed);
    if (!DECIMAL.test(trimmed) || !Number.isFinite(value)) return problem;
  }
  if (checked(setting.minimum) && value < setting.minimum) return problem;
  if (checked(setting.maximum) && value > setting.maximum) return problem;
  // JSON writes -0 as 0, so the view would hold 0 and never the -0 sent: "Saved" would never show.
  return { value: Object.is(value, -0) ? 0 : value };
}
