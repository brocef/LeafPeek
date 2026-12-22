// Tones and marks as the overlay draws them (leafpeek/host/overlay_layout.py, `tone_of` and `mark_of`), and the class names a
// toned element gets. Colours come only from styles.css, through look.css's variables.
import type { Look } from "../look/look.js";
import type { Mark, ReadValue, Tone } from "../read/types.js";

const WITH_STRENGTH: readonly Tone[] = ["good", "bad"];

/** Strength 0 on good or bad is drawn neutral. */
export function toneOf(tone: Tone, strength = 3): Tone {
  return strength === 0 && WITH_STRENGTH.includes(tone) ? "neutral" : tone;
}

/** The mark beside a toned text: `down` ▼, `up` ▲, `none` nothing, `auto` the tone's own from the look (none for info, neutral
 * and remembered, and none when the look gives none). */
export function markOf(look: Look, tone: Tone, mark: Mark): string {
  if (mark === "down") return "▼";
  if (mark === "up") return "▲";
  if (mark === "none") return "";
  return look[tone]?.mark ?? "";
}

const WORDS: Record<Tone, string> = {
  good: "good", bad: "bad", warning: "warning", unknown: "not known", remembered: "remembered", info: "info", neutral: "",
};

/** A tone as a word: read aloud in place of its mark, and shown where it has no mark. */
export function wordOf(tone: Tone): string {
  return WORDS[tone];
}

/** The classes of a toned element: its tone, its strength (good and bad only) and whether it is a chip. */
export function toneClasses(tone: Tone, strength = 3, chip = false): string {
  const drawn = toneOf(tone, strength);
  const classes = [`lp-tone-${drawn}`];
  if (WITH_STRENGTH.includes(drawn)) classes.push(`lp-strength-${strength}`);
  if (chip) classes.push("lp-chip");
  return classes.join(" ");
}

/** A value inside a toned part (a stat, pairs, a table row): drawn in the part's tone when its own tone is neutral, as the overlay
 * draws a stat (overlay_layout.py, `_stats`). A value with a tone of its own keeps it. `ownMark: false` leaves the part's mark
 * off the value, for a part that draws its mark once itself (pairs, a table row); a mark the value names (up, down, none) stays. */
export function inPartTone(value: ReadValue, tone: Tone, ownMark = true): ReadValue {
  if (tone === "neutral" || value.tone !== "neutral") return value;
  return { ...value, tone, mark: !ownMark && value.mark === "auto" ? "none" : value.mark };
}
