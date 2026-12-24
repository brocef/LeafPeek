"use client";
// The Overview: the status bar's values, "What is read", then a card per plugin in the view's order.
import { PartsContext } from "../parts/context.js";
import { PartList } from "../parts/Parts.js";
import type { ReadPart } from "../read/types.js";
import type { Reading, ViewNow, ViewPlugin, ViewValue } from "../read/view.js";
import { Banner } from "./Banner.js";
import { Link } from "./navigation.js";
import { Now } from "./Now.js";
import { RunSwitch } from "./PluginPage.js";
import { forParts, type Sender } from "./send.js";
import { waitsToStart } from "./State.js";
import { StatusBar } from "./StatusBar.js";

export const NOTHING = "Nothing to show here.";

/** What a running plugin's card draws: its first stat or section, whichever comes first; else its first 3 parts. */
export function preview(panel: ReadPart[]): ReadPart[] {
  const first = panel.find((part) => part.type === "stat" || part.type === "section");
  return first ? [first] : panel.slice(0, 3);
}

function PluginCard({ plugin, send }: { plugin: ViewPlugin; send: Sender | null }) {
  const shown = preview(plugin.excerpt);
  return (
    <section className="lp-card lp-w6" aria-label={plugin.title}>
      <h2 className="lp-card-title"><Link to={{ page: "plugin", name: plugin.name }}>{plugin.title}</Link></h2>
      {plugin.problem !== "" && <Banner text={plugin.problem} tone="bad" />}
      {!plugin.on ? (
        <div className="lp-card-off"><span className="lp-off">{waitsToStart(plugin) ? "Not started" : "Off"}</span><RunSwitch plugin={plugin} send={send} /></div>
      ) : shown.length === 0 ? <p className="lp-empty">{NOTHING}</p> : (
        <PartsContext.Provider value={{ plugin: plugin.name, send: forParts(send) }}>
          <div className="lp-parts"><PartList parts={shown} /></div>
        </PartsContext.Provider>
      )}
    </section>
  );
}

interface OverviewProps {
  plugins: ViewPlugin[];
  areas: string[];
  /** What the host says of each panel, or null from a host that does not say. */
  now: ViewNow[] | null;
  reading: Reading;
  /** The status bar's values, or null when the host gives none: there is then no card for them. */
  values: Record<string, ViewValue> | null;
  send: Sender | null;
}

export function Overview({ plugins, areas, now, reading, values, send }: OverviewProps) {
  return (
    <>
      <header className="lp-page-head"><h1>Overview</h1></header>
      <div className="lp-grid">
        {values !== null && <StatusBar values={values} />}
        <Now areas={areas} now={now} reading={reading} />
        {plugins.map((plugin) => <PluginCard key={plugin.name} plugin={plugin} send={send} />)}
      </div>
    </>
  );
}
