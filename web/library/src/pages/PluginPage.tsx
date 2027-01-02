"use client";
// A plugin's page: its title with Run, its problem as a banner, its parts on the 12-column grid (its parts for
// web pages alone where it sends them, else its panel), and its own page in a card where it has one. Every group is drawn in the
// plugin's one PartsContext, and each part and each card is found again in the next view (layout.ts), so what a part keeps (open
// rows, a sort, a range, typed text) survives it.
import { useMemo } from "react";
import { PartsContext } from "../parts/context.js";
import { useKept } from "../parts/keys.js";
import { Part } from "../parts/Parts.js";
import { clockText } from "../read/formats.js";
import type { ViewPlugin } from "../read/view.js";
import { Banner } from "./Banner.js";
import { place, type Placed } from "./layout.js";
import { LOADED, Named, problemOf } from "./Named.js";
import { Link } from "./navigation.js";
import { nothingOf } from "./Overview.js";
import { OwnPage } from "./OwnPage.js";
import { forParts, type Sender } from "./send.js";
import { MANAGE } from "./Sidebar.js";
import { waitsToStart } from "./State.js";
import { Switch } from "./Switch.js";

/** Run, on the plugin's page, in its settings form, and on its card while it is off. */
export function RunSwitch({ plugin, send }: { plugin: ViewPlugin; send: Sender | null }) {
  const run = send ? (on: boolean) => void send({ type: "turn", plugin: plugin.name, on }) : null;
  return <Switch label="Run" on={plugin.on || waitsToStart(plugin)} change={run} />;
}

function drawn({ groups, groupKeys, keys }: Placed) {
  return groups.flatMap((group, at) => {
    const parts = group.parts.map((part, inside) => <Part key={keys[group.start + inside]} part={part} />);
    if (group.kind === "tiles") return parts.map((part) => <div key={part.key} className="lp-w3"><div className="lp-parts">{part}</div></div>);
    const place = group.kind === "banner" ? "lp-w12" : `lp-card lp-w${group.width}`;
    return <div key={groupKeys[at]} className={place}><div className="lp-parts">{parts}</div></div>;
  });
}

/** What a player reads whose overlay gets no plugins from files (`OverlayState.leavesOutFiles`). */
export const OVERLAY_TOO_OLD = "The overlay on your computer is too old to show plugins from files. Get the new one.";

/** What a player reads whose plugin was refused a file for want of room. It says nothing of what else is saved, which the page may not know. */
export const NO_ROOM = "This plugin has no room for more files. If it can delete something of its own, that makes room.";

/** The same where it is the plugin's database that has no room. */
export const NO_ROOM_FOR_RECORDS = "There is no room for new records of this plugin, so they are not being kept. To make room, delete older records on this page, if the plugin lets you.";

/** What a player reads of records that are lost, since the database of a plugin had no room for them. */
export const notKept = (since: number | null): string => `There was no room. ${since === null ? "Nothing that came in was kept." : `What came in after ${clockText(since)} was not kept.`}`;

/** A plugin of LeafPeek's own is started again however often it ends, so without this nobody would learn of a fault in it. */
const startedAgain = (count: number): string => `Started again ${count === 1 ? "once" : `${count} times`}.`;

/** What a plugin that runs apart from LeafPeek takes of the computer's time. Its page says it of one from a file alone: that one the player can remove. */
export const takesTime = (milliseconds: number): string => `Needs about ${milliseconds} ms each time LeafPeek looks at the game.`;

/** @param manages whether the app has the page on which such a plugin is updated and removed */
export function PluginPage({ plugin, send, overlayTooOldForFiles = false, manages = false }: { plugin: ViewPlugin; send: Sender | null; overlayTooOldForFiles?: boolean; manages?: boolean }) {
  const placed = useKept(plugin.web_panel ?? plugin.panel, place);
  const partsSend = useMemo(() => forParts(send), [send]);
  return (
    <>
      <header className="lp-page-head">
        <h1><Named plugin={plugin} /></h1>
        {plugin.from === "file" && <span className="lp-loaded">{LOADED}</span>}
        {plugin.from === "file" && manages && <Link to={{ page: "plugins" }}>{MANAGE}</Link>}
        {plugin.from === "file" && plugin.takes !== null && <span className="lp-loaded">{takesTime(plugin.takes)}</span>}
        {plugin.started_again > 0 && <span className="lp-loaded">{startedAgain(plugin.started_again)}</span>}
        <div className="lp-page-actions"><RunSwitch plugin={plugin} send={send} /></div>
      </header>
      {overlayTooOldForFiles && plugin.from === "file" && <Banner text={OVERLAY_TOO_OLD} tone="warning" />}
      {plugin.no_room && <Banner text={plugin.no_room_for_records ? NO_ROOM_FOR_RECORDS : NO_ROOM} tone="warning" />}
      {plugin.not_kept && <Banner tone="warning" text={<>{notKept(plugin.not_kept.since)} <button type="button" className="lp-button" disabled={!send} onClick={() => void send?.({ type: "seen", plugin: plugin.name })}>OK</button></>} />}
      {plugin.problem !== "" && <Banner text={problemOf(plugin)} tone="bad" />}
      <PartsContext.Provider value={{ plugin: plugin.name, send: partsSend }}>
        <div className="lp-grid">
          {drawn(placed)}
          {placed.groups.length === 0 && (plugin.starting || !plugin.own_page) && <p className="lp-empty lp-w12">{nothingOf(plugin)}</p>}
          {plugin.own_page && <OwnPage plugin={plugin} send={partsSend} />}
        </div>
      </PartsContext.Provider>
    </>
  );
}
