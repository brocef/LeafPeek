"use client";
// The Overview: the status bar's values, a card per plugin in the view's order, then "What is read".
import { useContext } from "react";
import { LookContext } from "../look/LookContext.js";
import { PartsContext } from "../parts/context.js";
import { PartList } from "../parts/Parts.js";
import { markOf, toneClasses } from "../parts/tone.js";
import { panels } from "../read/panels.js";
import type { ReadPart } from "../read/types.js";
import type { ViewPlugin, ViewValue } from "../read/view.js";
import { Banner } from "./Banner.js";
import { Link } from "./navigation.js";
import { forParts, type Sender } from "./send.js";
import { StatusBar } from "./StatusBar.js";
import { Switch } from "./Switch.js";

export const NOTHING = "Nothing to show here.";

/** What a running plugin's card draws: its first stat or section, whichever comes first; else its first 3 parts. */
export function preview(panel: ReadPart[]): ReadPart[] {
  const first = panel.find((part) => part.type === "stat" || part.type === "section");
  return first ? [first] : panel.slice(0, 3);
}

function PluginCard({ plugin, send }: { plugin: ViewPlugin; send: Sender | null }) {
  const shown = preview(plugin.panel);
  const turn = send ? (on: boolean) => void send({ type: "turn", plugin: plugin.name, on }) : null;
  return (
    <section className="lp-card lp-w6" aria-label={plugin.title}>
      <h2 className="lp-card-title"><Link to={{ page: "plugin", name: plugin.name }}>{plugin.title}</Link></h2>
      {plugin.problem !== "" && <Banner text={plugin.problem} tone="bad" />}
      {!plugin.on ? (
        <div className="lp-card-off"><span className="lp-off">Off</span><Switch label="Run" on={false} change={turn} /></div>
      ) : shown.length === 0 ? <p className="lp-empty">{NOTHING}</p> : (
        <PartsContext.Provider value={{ plugin: plugin.name, send: forParts(send) }}>
          <div className="lp-parts"><PartList parts={shown} /></div>
        </PartsContext.Provider>
      )}
    </section>
  );
}

/** Each panel's line: in the picture when any of its readers found it. A key no panel names adds nothing. */
function WhatIsRead({ areas }: { areas: string[] }) {
  const look = useContext(LookContext);
  const found = new Set(areas);
  return (
    <section className="lp-card lp-w6" aria-label="What is read">
      <h2 className="lp-card-title">What is read</h2>
      <ul className="lp-read">
        {panels.map((panel) => {
          const seen = panel.keys.some((key) => found.has(key));
          const tone = seen ? "good" : "unknown";
          return (
            <li key={panel.panel} className="lp-read-line">
              <span className={`lp-mark ${toneClasses(tone)}`} aria-hidden="true">{markOf(look, tone, "auto")}</span>
              <span className="lp-read-name">{panel.shown_as}</span>
              <span className="lp-read-state">{seen ? "in the picture" : "not in the picture"}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

interface OverviewProps {
  plugins: ViewPlugin[];
  areas: string[];
  /** The status bar's values, or null when the host gives none: there is then no card for them. */
  values: Record<string, ViewValue> | null;
  send: Sender | null;
}

export function Overview({ plugins, areas, values, send }: OverviewProps) {
  return (
    <>
      <header className="lp-page-head"><h1>Overview</h1></header>
      <div className="lp-grid">
        {values !== null && <StatusBar values={values} />}
        {plugins.map((plugin) => <PluginCard key={plugin.name} plugin={plugin} send={send} />)}
        <WhatIsRead areas={areas} />
      </div>
    </>
  );
}
