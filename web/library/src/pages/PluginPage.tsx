"use client";
// A plugin's page: its title with Run and Show on game, its problem as a banner, its parts on the 12-column grid (its parts for
// web pages alone where it sends them, else its panel), and its own page in a card where it has one. Every group is drawn in the
// plugin's one PartsContext, each part keyed by its place among the top-level parts, so what a part keeps (open rows, a sort, a
// range, typed text) survives the next view.
import { useMemo } from "react";
import { PartsContext } from "../parts/context.js";
import { PartList, partKey } from "../parts/Parts.js";
import type { ViewPlugin } from "../read/view.js";
import { Banner } from "./Banner.js";
import { groups, type Group } from "./layout.js";
import { NOTHING } from "./Overview.js";
import { OwnPage } from "./OwnPage.js";
import { forParts, type Sender } from "./send.js";
import { Switch } from "./Switch.js";

/** Run and Show on game, which send what the plugin page and the settings form both send. */
export function PluginSwitches({ plugin, send }: { plugin: ViewPlugin; send: Sender | null }) {
  const run = send ? (on: boolean) => void send({ type: "turn", plugin: plugin.name, on }) : null;
  const show = send ? (value: boolean) => void send({ type: "setting", owner: plugin.name, name: "shown", value }) : null;
  return (
    <>
      <Switch label="Run" on={plugin.on} change={run} />
      <Switch label="Show on game" on={plugin.shown} change={show} />
    </>
  );
}

function drawn(group: Group) {
  const key = partKey(group.parts[0], group.start);
  const list = (parts = group.parts, start = group.start) => <div className="lp-parts"><PartList parts={parts} start={start} /></div>;
  if (group.kind === "tiles") {
    return group.parts.map((part, place) => (
      <div key={partKey(part, group.start + place)} className="lp-w3">{list([part], group.start + place)}</div>
    ));
  }
  if (group.kind === "banner") return <div key={key} className="lp-w12">{list()}</div>;
  return <div key={key} className={`lp-card lp-w${group.width}`}>{list()}</div>;
}

export function PluginPage({ plugin, send }: { plugin: ViewPlugin; send: Sender | null }) {
  const placed = groups(plugin.web_panel ?? plugin.panel);
  const partsSend = useMemo(() => forParts(send), [send]);
  return (
    <>
      <header className="lp-page-head">
        <h1>{plugin.title}</h1>
        <div className="lp-page-actions"><PluginSwitches plugin={plugin} send={send} /></div>
      </header>
      {plugin.problem !== "" && <Banner text={plugin.problem} tone="bad" />}
      <PartsContext.Provider value={{ plugin: plugin.name, send: partsSend }}>
        <div className="lp-grid">
          {placed.flatMap(drawn)}
          {placed.length === 0 && !plugin.own_page && <p className="lp-empty lp-w12">{NOTHING}</p>}
          {plugin.own_page && <OwnPage plugin={plugin} send={partsSend} />}
        </div>
      </PartsContext.Provider>
    </>
  );
}
