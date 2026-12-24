"use client";
// "What is read": a line for each panel of the game. It says what LeafPeek reads there now, or which part does not read, why, and what to do (the view's `now`,
// whose words the host makes). A panel that is not open is no fault. The words of an older host, which sends no `now`, are those from before: in the picture or not.
import { useContext, useState } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import { panels } from "../read/panels.js";
import type { Tone } from "../read/types.js";
import type { Reading, ViewNow } from "../read/view.js";

/** Sentences of one panel that are shown; the rest are counted. */
const SHOWN = 2;

/** What a line says, one sentence or more, and its tone. `seen`: whether the panel is in the picture. One of which nothing reads has an entry and no area. */
export function said(entry: ViewNow | undefined, seen: boolean): { tone: Tone; lines: string[] } {
  if (entry !== undefined && entry.unread.length > 0) {
    const more = entry.unread.length - SHOWN;
    const lines = entry.unread.slice(0, SHOWN).map((one) => (one.do === "" ? one.text : `${one.text} ${one.do}`));
    // A part without `short` is no fault, such as a row under the item details that the player opened.
    return { tone: entry.unread.some((one) => one.short !== "") ? "warning" : "unknown", lines: more > 0 ? [...lines, more === 1 ? "One more thing does not read." : `${more} more things do not read.`] : lines };
  }
  if (!seen) return { tone: "unknown", lines: ["not in the picture"] };
  return { tone: "good", lines: [entry?.reads ?? "in the picture"] };
}

function Line({ name, tone, lines }: { name: string; tone: Tone; lines: string[] }) {
  const mark = markOf(useContext(LookContext), tone, "auto");
  return (
    <li className="lp-read-line">
      <span className={`lp-mark ${toneClasses(tone)}`} aria-hidden="true">{mark}</span>
      <span className="lp-read-name">{name}</span>
      <span className="lp-read-state">{lines.map((line) => <span key={line}>{line}</span>)}</span>
    </li>
  );
}

interface Told { areas: string[]; now: ViewNow[] | null }

const NO_PICTURE = { tone: "unknown" as const, lines: ["no picture"] };

/** `areas`: the readers whose panel was found. `now`: null from a host that does not say. While a picture is missing the lines stay as they were; with none at all, which
 * the page says above, no line says that its panel is not in it. */
export function Now({ areas, now, reading }: Told & { reading: Reading }) {
  const [before, setBefore] = useState<Told | null>(null);
  const reads = reading.state === "reading";
  const told = !reads ? null : reading.missed ? before : { areas, now };
  if (told?.areas !== before?.areas || told?.now !== before?.now) setBefore(told); // kept while drawing, as React has it for what an earlier view said
  const found = new Set(told?.areas);
  const entries = new Map((told?.now ?? []).map((entry) => [entry.panel, entry]));
  const others = (told?.now ?? []).filter((entry) => !panels.some((panel) => panel.panel === entry.panel)); // of somebody's own readers
  return (
    <section className="lp-card lp-w6" aria-label="What is read">
      <h2 className="lp-card-title">What is read</h2>
      <ul className="lp-read">
        {panels.map((panel) => (
          <Line key={panel.panel} name={panel.shown_as} {...(told === null ? NO_PICTURE : said(entries.get(panel.panel), entries.has(panel.panel) || panel.keys.some((key) => found.has(key))))} />
        ))}
        {others.map((entry) => <Line key={entry.panel} name={entry.title} {...said(entry, true)} />)}
      </ul>
    </section>
  );
}
