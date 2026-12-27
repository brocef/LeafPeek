"use client";
// Controls: what LeafPeek itself does when asked (docs/displays.md, "LeafPeek's own controls"), and where to report an issue. A card is
// there only for what the program offers this page; on another computer that is only the report.
import type { ReadView, ViewControls } from "../read/view.js";
import { AskButton, openMessage } from "./Ask.js";
import { Capture } from "./Capture.js";
import type { Sender } from "./send.js";
import { ShutDown, unsavedSettings } from "./ShutDown.js";

function Report({ controls, send }: { controls: ViewControls; send: Sender | null }) {
  return (
    <section className="lp-card lp-w6 lp-control" aria-label="Report an issue">
      <h2 className="lp-card-title">Report an issue</h2>
      <p className="lp-card-text">Say what you saw and what you expected.{controls.version !== "" && ` This is LeafPeek ${controls.version}.`}</p>
      <p className="lp-card-text">A capture shows other players' names and chat. Do not attach a whole one.</p>
      {controls.can.includes("logs") && (
        <p className="lp-card-text">The log can hold your character's name. Look through it before you attach it.</p>
      )}
      <div className="lp-card-actions">
        {controls.report !== null && (
          <a className="lp-button" href={controls.report} target="_blank" rel="noopener noreferrer">Report an issue</a>
        )}
        {controls.can.includes("logs") && <AskButton label="Open LeafPeek's log" message={openMessage("logs")} send={send} />}
      </div>
    </section>
  );
}

export function Controls({ controls, view, send, ending, shuttingDown }: {
  controls: ViewControls;
  view: ReadView;
  send: Sender | null;
  /** What the page says while LeafPeek ends and once it has, or null. */
  ending: string | null;
  /** Called once this page's own Shut down was taken. */
  shuttingDown(): void;
}) {
  return (
    <>
      <header className="lp-page-head"><h1>Controls</h1></header>
      {!controls.here && <p className="lp-card-text">LeafPeek runs on another computer. Its files and Shut down are there.</p>}
      <div className="lp-grid">
        {controls.can.includes("capture") && <Capture controls={controls} send={send} />}
        <Report controls={controls} send={send} />
        {controls.can.includes("shut_down") && (
          <ShutDown controls={controls} unsaved={unsavedSettings(view)} send={send} ending={ending} taken={shuttingDown} />
        )}
      </div>
    </>
  );
}
