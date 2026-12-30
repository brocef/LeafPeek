// The messages between LeafPeek and a plugin, as JSON (docs/plugins.md, "In another language"). The kit reads and writes them, so a plugin sees only an `Event` and a `State`.
// test/answers/states.ts, which the core writes, holds the types here to what is really sent.
import type { AtTheTop, Part, Shape } from "./elements.js";
import type { Values } from "./values.js";

/** The plugin's own settings, by the names in its manifest, as the player set them. */
export type Settings = Readonly<Record<string, string | number | boolean>>;

/** Something that happened in the game. docs/design.md, section 7.5, lists the kinds and what each one's `data` holds. */
export interface Event {
  kind: string;
  /** Which stretch of one character in one game window it belongs to. */
  stint: number;
  /** In seconds, on the clock of a state's `time`. `leafpeek.clock.secondsOf(time)` gives the seconds since 1970. */
  time: number;
  sequence: number;
  /** Each kind has other data. */
  data: Record<string, any>;
}

/** A value that was read. */
export interface Reading<T> {
  value: T;
  read_at: number;
  /** It was read in the newest picture. */
  visible: boolean;
}

/** Where LeafPeek looks for something, in pixels of the game's picture. */
export interface Area {
  x: number;
  y: number;
  width: number;
  height: number;
  /** Why nothing reads there, or empty. */
  reason: string;
  scale: number;
}

/** A part of the newest picture that LeafPeek looked at and could not read. */
export interface Unread {
  reader: string;
  part: string;
  code: string;
  facts: Record<string, number | string>;
  /** x, y, width and height in the picture's pixels. */
  place: [number, number, number, number] | null;
}

/** What LeafPeek knows now. */
export interface State {
  /** In seconds, on a clock of LeafPeek's own: no date. `leafpeek.clock.secondsOf(time)` gives the seconds since 1970. */
  time: number;
  /** Only those of the panels that the manifest names under `reads`, and of the status bar, the map, the world and the channel. One that was never read is missing. */
  values: { [Name in keyof Values]?: Reading<Values[Name]> };
  areas: Record<string, Area>;
  /** How many pixels of the picture one pixel of the game's interface takes. */
  scale: number;
  /** The player's choice for text on the game. */
  text_size: number;
  /** When the newest picture was taken. A value is current when its `read_at` is not before it. null when no picture arrives. */
  picture_time: number | null;
  /** The same, without a picture that was only sent once more. */
  new_picture_time: number | null;
  unread: Unread[];
  /** Only with `every_picture` in the manifest. False: the picture is only for showing, so nothing may be counted or remembered by it. */
  look?: boolean;
}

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

/** A reader, a part, a code, and the facts where only one part with this code is meant. */
export type Told = [reader: string, part: string, code: string, facts?: Record<string, number | string>];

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
}
