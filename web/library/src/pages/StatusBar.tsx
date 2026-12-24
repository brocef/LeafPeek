// The first of the core's cards on the Overview: what the game's status bar said, each line current, older (with its age) or not read
// (docs/displays.md, the view's `values`).
import { Pairs } from "../parts/Pairs.js";
import { ageText, numberText } from "../read/formats.js";
import type { ReadPairs, ReadValue } from "../read/types.js";
import { readValue } from "../read/values.js";
import type { ViewValue } from "../read/view.js";

type Values = Record<string, ViewValue>;

const FOLDED = "I and l look the same";

function written(value: number | string, decimals = 0): string {
  return typeof value === "number" ? numberText(value, decimals) : value;
}

/** The older of two ages; null, a current value, is the newest. */
function older(a: number | null, b: number | null): number | null {
  if (a === null || b === null) return a ?? b;
  return Math.max(a, b);
}

/** One line's value. Under a second old it looks current, so that lines do not flicker between two pictures. */
function shown(text: string, age: number | null, remark: string | null = null): ReadValue {
  const old = age !== null && age >= 1;
  const notes = [old ? `last known ${ageText(age)}` : null, remark].filter((note) => note !== null);
  return readValue({ text, ...(old ? { tone: "remembered" } : {}), ...(notes.length ? { note: notes.join("; ") } : {}) });
}

function notRead(): ReadValue {
  return readValue({ text: "Not read", tone: "unknown" });
}

function single(value: ViewValue | undefined, remark: string | null = null): ReadValue {
  return value ? shown(written(value.value), value.age, remark) : notRead();
}

/** A line made of two values needs both, and is as old as the older one. */
function both(a: ViewValue | undefined, b: ViewValue | undefined, text: (a: ViewValue, b: ViewValue) => string): ReadValue {
  return a && b ? shown(text(a, b), older(a.age, b.age)) : notRead();
}

/** The newer of the two names, or `character_name` when they are equally new. The folded one, with every I written as l, is
 * newer only after a change to a character whose name has such a letter: the other is then still the old character's. */
function name(values: Values): ReadValue {
  const { character_name: exact, character_name_folded: folded } = values;
  if (exact && (!folded || older(exact.age, folded.age) === folded.age)) return single(exact);
  return single(folded, FOLDED);
}

export function StatusBar({ values }: { values: Values }) {
  const part: ReadPairs = {
    type: "pairs", tone: "neutral",
    pairs: [
      { label: "Name", value: name(values) },
      { label: "Job", value: single(values.job) },
      { label: "Level", value: single(values.level) },
      { label: "EXP", value: both(values.exp, values.exp_percent, (a, b) => `${written(a.value)} (${written(b.value, 2)}%)`) },
      { label: "HP", value: both(values.hp, values.hp_max, (a, b) => `${written(a.value)} / ${written(b.value)}`) },
      { label: "MP", value: both(values.mp, values.mp_max, (a, b) => `${written(a.value)} / ${written(b.value)}`) },
    ],
  };
  return (
    <section className="lp-card lp-w6" aria-label="Status bar">
      <h2 className="lp-card-title">Status bar</h2>
      <div className="lp-parts"><Pairs part={part} /></div>
    </section>
  );
}
