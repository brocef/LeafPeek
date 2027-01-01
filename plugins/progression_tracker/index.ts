// The Progression Tracker: EXP, mesos and items in sessions, which the player starts, pauses and ends.
//
// - tracker.ts: the course of a session. session.ts and things.ts: what was gained in it. bag/: the rule by which the inventory corrects the game's messages, and looks.ts, which hands it the pictures.
// - panel.ts and card.ts: what the player sees, with texts.ts.
// - saving.ts: the files, and kept.ts: what a kept session has to look like.
import type { EventKind, Plugin } from "@leafpeek/plugin-kit";
import { Card } from "./card.js";
import { Panel } from "./panel.js";
import { Tracker } from "./tracker.js";

/** Those of the manifest. Some are only a sign that the player is there. */
const EVENTS: readonly EventKind[] = ["stint_started", "exp_progress", "exp_received", "item_not_in_table", "died", "death_updated", "mesos_gained", "item_gained", "capture_paused", "capture_resumed", "game_window_lost", "game_window_found"];

const plugin: Plugin = async (leafpeek) => {
  const tracker = new Tracker(leafpeek), panel = new Panel(tracker, leafpeek.where === "page"), card = new Card(tracker, panel, leafpeek);
  for (const kind of EVENTS) leafpeek.on(kind, (event) => tracker.add(event));
  // LeafPeek asks for the data first, and they tell of the state before, as in Rust: nothing is taken in here
  leafpeek.data(() => tracker.data());
  leafpeek.draw((state) => panel.rows(state));
  leafpeek.overview(() => card.parts());
  leafpeek.end(() => tracker.close());
  await tracker.open();
};
export default plugin;
