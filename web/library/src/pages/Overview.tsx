"use client";
// The Overview: the cards that plugins give themselves, the status bar's values, "What is read", then the other plugins' cards, and last those of the plugins that the player
// turned off. Beside the heading stands what does not read, since "What is read" can be below the window's edge.
import { useContext, useState } from "react";
import { LookContext } from "../look/LookContext.js";
import { PartsContext } from "../parts/context.js";
import { PartList } from "../parts/Parts.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { ReadPart } from "../read/types.js";
import type { Reading, ViewNow, ViewPlugin, ViewValue } from "../read/view.js";
import { Banner } from "./Banner.js";
import { Named, namedInWords, problemOf } from "./Named.js";
import { Link } from "./navigation.js";
import { Now, type Told } from "./Now.js";
import { RunSwitch } from "./PluginPage.js";
import { forParts, type Sender } from "./send.js";
import { waitsToStart } from "./State.js";
import { StatusBar } from "./StatusBar.js";

const NOTHING = "Nothing to show here.";
/** In its place while a plugin with a database opens its records, which takes long only with very many of them or on a slow computer. */
const STARTING = "It is still starting. With many records this can take up to a minute.";

/** What stands where a plugin draws nothing. */
export const nothingOf = ({ starting }: Pick<ViewPlugin, "starting">): string => (starting ? STARTING : NOTHING);

/** What a running plugin's card draws when the plugin gives none itself: the panel's first stat or section, whichever comes first; else its first 3 parts. */
export function preview(panel: ReadPart[]): ReadPart[] {
  const first = panel.find((part) => part.type === "stat" || part.type === "section");
  return first ? [first] : panel.slice(0, 3);
}

/** Where a plugin's card stands: 0, before the core's cards, for one that gives its card, also while it has no drawing: after a problem, or when it was just turned on; 1, after
 * them, for the others that are on by their setting; 2 for those that the player turned off. `given`: the plugins that have given a card since the page was opened. */
function group(plugin: ViewPlugin, given: ReadonlySet<string>): 0 | 1 | 2 {
  if (plugin.entry.started === false) return 2;
  return plugin.overview !== null || given.has(plugin.name) ? 0 : 1;
}

/** `first`: it stands before the core's cards, where a card takes the whole width of a narrower window. */
function PluginCard({ plugin, first, send }: { plugin: ViewPlugin; first: boolean; send: Sender | null }) {
  const shown = plugin.overview ?? preview(plugin.excerpt);
  return (
    <section className={`lp-card lp-w6${first ? " lp-own-card" : ""}`} aria-label={namedInWords(plugin)}>
      <h2 className="lp-card-title"><Link to={{ page: "plugin", name: plugin.name }}><Named plugin={plugin} /></Link></h2>
      {plugin.problem !== "" && <Banner text={problemOf(plugin)} tone="bad" />}
      {!plugin.on ? (
        <div className="lp-card-off"><span className="lp-off">{waitsToStart(plugin) ? "Not started" : "Off"}</span><RunSwitch plugin={plugin} send={send} /></div>
      ) : shown.length === 0 && plugin.overview === null ? <p className="lp-empty">{nothingOf(plugin)}</p> : (
        <PartsContext.Provider value={{ plugin: plugin.name, send: forParts(send) }}>
          <div className={`lp-parts${plugin.overview === null ? "" : " lp-overview"}`}>{shown.length === 0 ? <p className="lp-empty">{NOTHING}</p> : <PartList parts={shown} />}</div>
        </PartsContext.Provider>
      )}
    </section>
  );
}

/** The short form of what does not read, chosen as the overlay chooses: first what the player can do something about. It leaves out nothing that a plugin tells on its panel, as
 * the Overview does not draw that panel. Nothing where nothing has a short form. */
function UnreadLine({ now }: { now: ViewNow[] | null }) {
  const mark = markOf(useContext(LookContext), "warning", "auto");
  const all = (now ?? []).flatMap((entry) => entry.unread).filter((one) => one.short !== "");
  const said = all.find((one) => one.do !== "") ?? all[0];
  return said === undefined ? null : <p className="lp-unread"><span className={`lp-mark ${toneClasses("warning")}`} aria-hidden="true">{mark}</span> {said.short}</p>;
}

interface OverviewProps {
  plugins: ViewPlugin[];
  /** The plugins that have given a card of their own since the page was opened: such a card keeps its place while its plugin is on and has no drawing. */
  given: ReadonlySet<string>;
  areas: string[];
  /** What the host says of each panel, or null from a host that does not say. */
  now: ViewNow[] | null;
  /** The panels that are left unread, since no plugin that is on needs them. */
  not_needed: string[];
  /** The plugins, by name, for which everything is read, since LeafPeek cannot tell what they need. */
  silent: string[];
  reading: Reading;
  /** The status bar's values, or null when the host gives none: there is then no card for them. */
  values: Record<string, ViewValue> | null;
  send: Sender | null;
}

export function Overview({ plugins, given, areas, now, not_needed, silent, reading, values, send }: OverviewProps) {
  // While a picture is missing, the line beside the heading and "What is read" stay as they were. Without any picture there is nothing to say.
  const [before, setBefore] = useState<Told | null>(null);
  const told = reading.state !== "reading" ? null : reading.missed ? before : { areas, now, not_needed, silent };
  if (told?.areas !== before?.areas || told?.now !== before?.now || told?.not_needed !== before?.not_needed || told?.silent !== before?.silent) setBefore(told); // kept while drawing, as React has it for what an earlier view said
  // One list, each card with its key, so that a card that changes its place stays the same element.
  const cards = (wanted: 0 | 1 | 2) => plugins.filter((plugin) => group(plugin, given) === wanted)
    .map((plugin) => <PluginCard key={`plugin ${plugin.name}`} plugin={plugin} first={wanted === 0} send={send} />);
  return (
    <>
      <header className="lp-page-head lp-overview-head"><h1>Overview</h1><UnreadLine now={told?.now ?? null} /></header>
      <div className="lp-grid">
        {[...cards(0), ...(values === null ? [] : [<StatusBar key="status bar" values={values} />]), <Now key="now" told={told} plugins={plugins} />, ...cards(1), ...cards(2)]}
      </div>
    </>
  );
}
