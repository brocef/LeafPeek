"use client";
// The sidebar: the plain mark and "LeafPeek", the connection line, Overview, each plugin with its state, Settings, Controls
// where the program has them, and the foot.
import { useContext, type ReactNode } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { ViewControls, ViewPlugin } from "../read/view.js";
import { Link } from "./navigation.js";
import type { Route } from "./routes.js";
import type { Sentence } from "./sentence.js";
import { StateMark, stateOf } from "./State.js";

export function Brand() {
  return <div className="lp-brand"><span className="lp-brand-mark" aria-hidden="true" />LeafPeek</div>;
}

export function ConnectionLine({ sentence }: { sentence: Sentence }) {
  const mark = markOf(useContext(LookContext), sentence.tone, "auto");
  return (
    <div className={`lp-connection ${toneClasses(sentence.tone)}`} role="status">
      {mark && <span className="lp-mark" aria-hidden="true">{mark}</span>}
      <span className="lp-connection-text">{sentence.text}</span>
    </div>
  );
}

export function Sidebar({ plugins, route, sentence, controls, foot }: {
  plugins: ViewPlugin[]; controls: ViewControls | null; route: Route; sentence: Sentence; foot?: ReactNode;
}) {
  const entry = (to: Route, current: boolean, children: ReactNode, label?: string, title?: string) => (
    <Link to={to} className={`lp-nav${current ? " lp-nav-current" : ""}`} current={current} label={label} title={title}>{children}</Link>
  );
  return (
    <nav className="lp-side" aria-label="LeafPeek">
      <Brand />
      <ConnectionLine sentence={sentence} />
      {entry({ page: "overview" }, route.page === "overview", "Overview")}
      <div className="lp-nav-head">Plugins</div>
      {plugins.map((plugin) => {
        const state = stateOf(plugin);
        const current = route.page === "plugin" && route.name === plugin.name;
        return (
          <span key={plugin.name} className="lp-nav-item">
            {entry({ page: "plugin", name: plugin.name }, current,
              <><span className="lp-nav-text">{plugin.title}</span><StateMark state={state} /></>, `${plugin.title}, ${state}`, state)}
          </span>
        );
      })}
      <div className="lp-nav-head">You</div>
      {entry({ page: "settings" }, route.page === "settings", "Settings")}
      {controls !== null && entry({ page: "controls" }, route.page === "controls", "Controls")}
      <div className="lp-foot">{foot ?? (controls?.here === false ? "On another computer" : "On this computer")}</div>
    </nav>
  );
}
