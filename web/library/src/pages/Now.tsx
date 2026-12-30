"use client";
// "What is read": a line for each panel of the game. It says what LeafPeek reads there now, or which part does not read, why, and what to do (the view's `now`,
// whose words the host makes). A panel that is not open is no fault, and neither is one that LeafPeek leaves unread since no plugin that is on needs it. The words of an older host, which sends no `now`, are those from before: in the picture or not.
import { useContext } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import { panels } from "../read/panels.js";
import type { Tone } from "../read/types.js";
import type { ViewNow, ViewPlugin } from "../read/view.js";
import { Named } from "./Named.js";

/** Sentences of one panel that are shown; the rest are counted. */
const SHOWN = 2;

/** What a line says, one sentence or more, and its tone. `seen`: whether the panel is in the picture. One of which nothing reads has an entry and no area.
 * `needed`: whether anything of it is read when it is open. */
export function said(entry: ViewNow | undefined, seen: boolean, needed: boolean): { tone: Tone; lines: string[] } {
  if (!needed) return { tone: "unknown", lines: ["not read, since no plugin that is on needs it"] };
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

/** What one view says of the panels. `areas`: the readers whose panel was found. `now`: null from a host that does not say. `not_needed`: the panels left unread. `silent`: the
 * plugins, by name, for which everything is read. */
export interface Told { areas: string[]; now: ViewNow[] | null; not_needed: string[]; silent: string[] }

const NO_PICTURE = { tone: "unknown" as const, lines: ["no picture"] };

/** `told`: null while there is no picture. The page says so above, and no line says that its panel is not in it. `plugins`: those of the view, for their titles. */
export function Now({ told, plugins }: { told: Told | null; plugins: ViewPlugin[] }) {
  const found = new Set(told?.areas);
  const unneeded = new Set(told?.not_needed);
  const entries = new Map((told?.now ?? []).map((entry) => [entry.panel, entry]));
  const others = (told?.now ?? []).filter((entry) => !panels.some((panel) => panel.panel === entry.panel)); // of somebody's own readers
  return (
    <section className="lp-card lp-w6" aria-label="What is read">
      <h2 className="lp-card-title">What is read</h2>
      <ul className="lp-read">
        {panels.map((panel) => (
          <Line key={panel.panel} name={panel.shown_as} {...(told === null ? NO_PICTURE : said(entries.get(panel.panel), entries.has(panel.panel) || panel.keys.some((key) => found.has(key)), !unneeded.has(panel.panel)))} />
        ))}
        {others.map((entry) => <Line key={entry.panel} name={entry.title} {...said(entry, true, !unneeded.has(entry.panel))} />)}
      </ul>
      {told?.silent.map((name) => {
        const silent = plugins.find((plugin) => plugin.name === name);
        return <p key={name} className="lp-read-note">Everything is read while {silent ? <Named plugin={silent} /> : name} is on, since LeafPeek cannot tell what it needs.</p>;
      })}
    </section>
  );
}
