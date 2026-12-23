"use client";
// The app's shell over a connection holding one fixed view, drawn on the server and then in the browser: the two must agree.
import { App, readLook, type Connection, type Snapshot } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { chooseWindow, missing } from "@leafpeek/web/share";

const VIEW = {
  reading: { state: "reading", reason: null, per_second: 4 },
  notices: [{ text: "The app's shell builds under Next.js.", tone: "info" }],
  areas: { hp_text: [0, 0, 1, 1] },
  settings: {},
  declarations: { core: [] },
  plugins: [
    { name: "kills", title: "Kill Counter", on: true, problem: "", shown: true, own_page: false, settings: {},
      panel: [{ type: "stat", label: "Kills", value: { number: 12 } }] },
    { name: "debugger", title: "Debugger", on: false, problem: "", shown: true, own_page: false, settings: {}, panel: [] },
  ],
};

const SNAPSHOT: Snapshot = { view: VIEW, state: "connected", failures: 0 };

const fixed: Connection = {
  current: () => SNAPSHOT,
  subscribe: () => () => undefined,
  send: async () => ({ taken: true }),
  close: () => undefined,
};

export function Shell() {
  return <App connection={fixed} look={readLook(look)} route={{ page: "overview" }} go={() => undefined} foot={<ShareButton />} />;
}

/** The share kit builds here too. This check only builds the page: nobody presses the button. */
function ShareButton() {
  return <button type="button" onClick={() => void (missing().length === 0 && chooseWindow())}>Choose a window</button>;
}
