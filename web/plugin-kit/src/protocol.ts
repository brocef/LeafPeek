// The messages between LeafPeek and a plugin, as JSON (docs/plugins.md, "In another language"). The kit reads and writes them, so a plugin sees only an `Event` and a `State`, which are in messages.ts.
import type { AtTheTop, Part, Shape } from "./elements.js";
import type { Event, Settings, State, Told } from "./messages.js";

export interface Hello {
  type: "hello";
  protocol?: number;
  leafpeek?: string | null;
  data_folder?: string;
  settings?: Settings;
  /** LeafPeek runs in development mode, and takes a plugin's `report`. Missing outside of it. */
  development?: boolean;
}

/** From LeafPeek to a plugin. */
export type ToPlugin =
  | Hello
  | { type: "event"; event: Event }
  | ({ type: "state" | "now" } & State)
  | { type: "click"; id: string }
  | { type: "input"; id: string; text: string }
  | { type: "page"; id: string; offset: number }
  | { type: "handed"; data: unknown }
  | { type: "settings"; settings: Settings }
  | { type: "goodbye" };

/** From a plugin to LeafPeek: everything that it shows now. */
export interface Draw {
  type: "draw";
  shapes: (Shape & AtTheTop)[];
  panel: (Part & AtTheTop)[];
  /** `at`: the number of a part of `panel`, from 0. */
  explains?: { at: number; of: Told[] }[];
  web_panel?: Part[];
  overview?: Part[];
  data: unknown;
  /** What a report of development mode keeps of the plugin. */
  report?: unknown;
}
