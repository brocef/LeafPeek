"use client";
// The sidebar: the plain mark and "LeafPeek", the connection line, Overview, each plugin with its state, Settings, Controls
// where the program has them, and the foot.
import { useContext, type ReactNode } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { ViewControls, ViewPlugin } from "../read/view.js";
import { Named, namedInWords } from "./Named.js";
import { Link } from "./navigation.js";
import type { Route } from "./routes.js";
import type { Sentence } from "./sentence.js";
import { StateMark, stateOf } from "./State.js";

// GitHub's own mark, from its icon set Octicons (mark-github, 16 pixels; MIT licence).
const GITHUB = "M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 "
  + "3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82"
  + "-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82"
  + "-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z";

/** LeafPeek's leaf and name, and a link to its source. The link opens a tab of its own, since leaving the page could end what it reads.
 * @param version LeafPeek's version, in small text under the name; without one nothing stands there
 * @param pace how many pictures a second are read, such as "4 FPS", under the version. Null keeps the room for it, so that nothing moves when it comes or
 * goes; a page that never has one gives none */
export function Brand({ version, pace }: { version?: string | null; pace?: string | null }) {
  return (
    <div className={`lp-brand${pace === undefined ? "" : " lp-brand-paced"}`}>
      <span className="lp-brand-mark" aria-hidden="true" />
      <span className="lp-brand-name">LeafPeek{version && <span className="lp-version">{`Version ${version}`}</span>}{pace && <span className="lp-pace">{pace}</span>}</span>
      <a className="lp-source" href="https://github.com/brocef/LeafPeek" target="_blank" rel="noopener noreferrer" aria-label="LeafPeek on GitHub" title="LeafPeek on GitHub">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d={GITHUB} /></svg>
      </a>
    </div>
  );
}

/** The page for plugins from files, wherever a link leads to it. */
export const MANAGE = "Manage plugins";

export function ConnectionLine({ sentence }: { sentence: Sentence }) {
  const mark = markOf(useContext(LookContext), sentence.tone, "auto");
  return (
    <div className={`lp-connection ${toneClasses(sentence.tone)}`} role="status">
      {mark && <span className="lp-mark" aria-hidden="true">{mark}</span>}
      <span className="lp-connection-text">{sentence.text}</span>
    </div>
  );
}

export function Sidebar({ plugins, manages = false, route, sentence, controls, foot, version, pace }: {
  /** Null while no game is shared and LeafPeek shows none without one. */
  plugins: ViewPlugin[] | null;
  /** Whether there is a page on which plugins are loaded from files. */
  manages?: boolean; route: Route | null; sentence: Sentence; controls: ViewControls | null; foot?: ReactNode; version?: string | null; pace: string | null;
}) {
  const entry = (to: Route, current: boolean, children: ReactNode, label?: string, title?: string) => (
    <Link to={to} className={`lp-nav${current ? " lp-nav-current" : ""}`} current={current} label={label} title={title}>{children}</Link>
  );
  return (
    <nav className="lp-side" aria-label="LeafPeek">
      <Brand version={version} pace={pace} />
      <ConnectionLine sentence={sentence} />
      {entry({ page: "overview" }, route?.page === "overview", "Overview")}
      <div className="lp-nav-head">Plugins</div>
      {plugins === null && <div className="lp-nav-none">None while no game is shared</div>}
      {plugins?.map((plugin) => {
        const state = stateOf(plugin);
        const current = route?.page === "plugin" && route.name === plugin.name;
        return (
          <span key={plugin.name} className="lp-nav-item">
            {entry({ page: "plugin", name: plugin.name }, current,
              <><span className="lp-nav-text"><Named plugin={plugin} /></span><StateMark state={state} /></>, `${namedInWords(plugin)}, ${state}`, state)}
          </span>
        );
      })}
      {manages && entry({ page: "plugins" }, route?.page === "plugins", MANAGE)}
      <div className="lp-nav-head">You</div>
      {entry({ page: "settings" }, route?.page === "settings", "Settings")}
      {controls !== null && entry({ page: "controls" }, route?.page === "controls", "Controls")}
      <div className="lp-foot">{foot ?? (controls?.here === false ? "On another computer" : "On this computer")}</div>
    </nav>
  );
}
