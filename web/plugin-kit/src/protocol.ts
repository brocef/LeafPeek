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
  /** Why its drawing was refused. Only to a plugin in a web page, once for the same words. */
  | { type: "refused"; why: string }
  | { type: "goodbye" };

/** From a plugin in a web page. A program says the others by its end, and by what it writes beside its messages. */
export type FromPlugin =
  | Draw
  /** It has started, with the first message that it got. Nothing comes before this. */
  | { type: "ready" }
  /** It could not start, and why. `log`: the lines that it had written by then. */
  | { type: "failed"; why: string; log: string[] }
  /** One line for its log. */
  | { type: "log"; line: string }
  /** What it does at its end is done. */
  | { type: "bye" }
  | OfFiles;

/** What it wants of its files, one thing at a time and also before it has started. With a number of `bytes` the text is followed by a message that holds them. A program writes into its folder by itself. */
export type OfFiles = { type: "file"; does: "read" | "write" | "append" | "move" | "remove" | "list"; name?: string; to?: string; bytes?: number } | OfDatabase;

/** What the kit wants of the plugin's database, in a web page (database-place.ts). `change`: one piece of a hand-over, whose bytes follow; `wants`: bytes that the file would need for a change that failed for want of room, where that is still so. `start_anew`: SQLite has taken much memory, which only a new start of the plugin gives back. */
export type OfDatabase = { type: "file"; name: string } & (
  | { does: "change"; number: number; version: number | null; size: number; parts: number; before: number; bytes: number; wants?: number }
  | { does: "stands"; wants?: number }
  | { does: "gave_up" | "start_anew" }
);

/** What came of it. The bytes of a file that was read come beside it; `there` is false when there is none. */
export interface FileCame {
  refused?: string;
  there?: boolean;
  files?: { name: string; size: number }[];
  /** Of a database: its version, and the bytes that it may have. */
  version?: number;
  may_become?: number;
  /** The last hand-over of this run that was taken. */
  taken?: { number: number; version: number };
  /** Whether the plugin is going to be started anew. */
  will?: boolean;
}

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
