// What the parts need of the look in script, not in CSS: each tone's mark. Read leniently from look.json (the local app fetches
// it from the Python host; another web app can pass the library's copy), so a look that cannot be read gives no marks, never an error.
import { TONES, type Tone } from "../read/types.js";

export interface ToneLook {
  /** The tone's own mark (✓ ✕ ! ?), or null where it has none. */
  mark: string | null;
  /** The mark a price in this tone takes (▼ ▲), or null. */
  price_mark: string | null;
}

export type Look = Partial<Record<Tone, ToneLook>>;

function text(value: unknown): string | null {
  return typeof value === "string" && value !== "" ? value : null;
}

function dict(value: unknown): Record<string, unknown> | null {
  return typeof value === "object" && value !== null && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

/** Each tone's marks from `themes.dark.tones`, leaving out a tone it cannot read. Never throws. */
export function readLook(json: unknown): Look {
  const tones = dict(dict(dict(dict(json)?.themes)?.dark)?.tones);
  const look: Look = {};
  if (!tones) return look;
  for (const tone of TONES) {
    const entry = dict(tones[tone]);
    if (entry) look[tone] = { mark: text(entry.mark), price_mark: text(entry.price_mark) };
  }
  return look;
}
