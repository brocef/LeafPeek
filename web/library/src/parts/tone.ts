// Tones and marks as the overlay draws them (leafpeek/host/overlay_layout.py, `tone_of` and `mark_of`), and the class names a
// toned element gets. Colours come only from styles.css, through look.css's variables.
import type { Look } from "../look/look.js";
import type { Mark, Tone } from "../read/types.js";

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

/** The classes of a toned element: its tone, its strength (good and bad only) and whether it is a chip. */
export function toneClasses(tone: Tone, strength = 3, chip = false): string {
  const drawn = toneOf(tone, strength);
  const classes = [`lp-tone-${drawn}`];
  if (WITH_STRENGTH.includes(drawn)) classes.push(`lp-strength-${strength}`);
  if (chip) classes.push("lp-chip");
  return classes.join(" ");
}
