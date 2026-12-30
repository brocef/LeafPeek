// What a plugin sees of the messages between LeafPeek and it. The messages themselves are in protocol.ts.
// test/answers/states.ts, which the core writes, holds the types here to what is really sent.
import type { EventKind, Events, KindOfEvent } from "./events.js";
import type { Values } from "./values.js";

/** The plugin's own settings, by the names in its manifest, as the player set them. */
export type Settings = Readonly<Record<string, string | number | boolean>>;

/** Something that happened in the game. `kind` says what `data` holds: see `Events`. */
export type Event<Kind extends EventKind = EventKind> = { [Its in KindOfEvent<Kind>]: OneEvent<Its> }[KindOfEvent<Kind>];

interface OneEvent<Kind extends keyof Events> {
  kind: Kind;
  /** Which stretch of one character in one game window it belongs to. */
  stint: number;
  /** In seconds, on the clock of a state's `time`. `leafpeek.clock.secondsOf(time)` gives the seconds since 1970. */
  time: number;
  sequence: number;
  data: Events[Kind];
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

/** A reader, a part, a code, and the facts where only one part with this code is meant. */
export type Told = [reader: string, part: string, code: string, facts?: Record<string, number | string>];
