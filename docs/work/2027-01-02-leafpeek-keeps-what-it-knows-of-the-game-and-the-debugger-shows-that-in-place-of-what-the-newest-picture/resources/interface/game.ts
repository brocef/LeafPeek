// What LeafPeek knows of the game: the types of the third draft. A design, not used by any code yet.
// Plugins, web pages and programs in other languages get the same; outside JavaScript it is this as JSON.

// ---------------------------------------------------------------------------------------------------------------------
// One known thing

/** A word from a list that can grow. Handle the words that you do not know. */
export type Word<T extends string> = T | (string & {});

export type WhyOld = Word<
  | "covered"
  | "out_of_sight"
  | "too_long_between_looks" // it could have changed and come back unseen
  | "could_be_exchanged" // for another one that looks the same
  | "being_checked"
>;
export type WhyMissing = Word<
  | "never_seen"
  | "does_not_read"
  | "cannot_be_read_here" // such as a browser's picture at the normal interface size
  | "not_asked_for" // the plugin's manifest does not name the panel
  | "no_permission" // the player did not allow other players' names
  | "who_plays_is_unsure"
  | "not_built_yet"
>;

/** `sure`: seen, with no sign that it changed, and no time in which it could change unseen. `was`: so when last seen. `missing`: not known. */
export type Known<T> =
  | { is: "sure"; value: T; seen_at: Seconds }
  | { is: "was"; was: T; seen_at: Seconds; why: WhyOld }
  | { is: "missing"; why: WhyMissing };

/** Seconds since 1 January 1970 in UTC, by the clock of the computer that takes the pictures. */
export type Seconds = number;

// ---------------------------------------------------------------------------------------------------------------------
// The whole

export interface Game {
  /** When the newest picture was taken. */
  time: Seconds;
  /** Whether pictures come. Where they do not, all below is as it was at `time`. */
  pictures: { state: "arriving" | "paused" | "lost"; since: Seconds };
  screen: Known<Word<"playing" | "before_play" | "cash_shop" | "dark">>;
  /** One character's continuous play. Another number: everything below belongs to somebody else or to a new login. */
  stint: number;
  character: Character;
  where: { world: Known<string>; channel: Known<number>; map: Known<GameMap> };
  mesos: Known<number>;
  inventory: Inventory;
  npc_shop: NpcShop;
  player_shop: PlayerShop;
  /** The window in which an offer is put into the player's own shop. */
  to_sell: { window: Opening; by_bundle: Known<boolean> };
  /** What the mouse points at. */
  pointed_at: Known<Pointed>;
  /** What the mouse drags. */
  dragged: Known<{ item: Known<Item>; from: SlotRef | null }>;
}

export interface Character {
  name: Known<string>;
  level: Known<number>;
  job: Known<string>;
  exp: Known<Exp>;
  hp: Known<Bar>;
  mp: Known<Bar>;
}
/** From about level 57 the game shows the percentage alone: then `amount` is null. */
export interface Exp { amount: number | null; percent: number }
export interface Bar { now: number; most: number }

/** `id` is null when several maps have this title; `could_be` has their numbers then. */
export interface GameMap { id: number | null; could_be: readonly number[]; name: string; street: string; region: string | null; town: boolean | null }

export interface Item { id: number | null; name: string }

/** A window of the game. Its state is told to every plugin, also to one that did not ask for what is in it. */
export interface Opening {
  state: "open" | "closed" | "unknown";
  /** One opening of it. Another number: what is in it has nothing to do with what was. */
  number: number;
  /** When it was last surely open; null if never. */
  seen_at: Seconds | null;
}

/** Ready to draw: in the units of a plugin's shapes, in the newest picture alone. Null: it is not to be seen there. */
export type OnScreen = { x: number; y: number; width: number; height: number } | null;

// ---------------------------------------------------------------------------------------------------------------------
// The inventory

export type Tab = "equip" | "use" | "setup" | "etc" | "cash" | "deco";

export interface Inventory {
  window: Opening;
  open_tab: Known<Tab>;
  tabs: Record<Tab, Tabful>;
}

export interface Tabful {
  /** Slot by slot, when the place of each in the tab is known; null while it is not. */
  slots: readonly Slot[] | null;
  /** When `slots` is null: what was seen, part by part. Parts can show the same slot twice, so never add them up. */
  parts: readonly (readonly Slot[])[];
  /** How many there are of each item, by LeafPeek's own count. Add nothing up yourself. */
  totals: readonly Total[];
}

export interface Total {
  item: Item;
  /** What is surely there: seen, named, and with no sign of a change. */
  at_least: number;
  /** With what was there when last seen, and what could be this item. Null: no limit is known. */
  at_most: number | null;
  /** What to show: the sum as last seen of what has this name. */
  likely: number;
  /** When the oldest part of `likely` was seen. */
  seen_at: Seconds;
}

/** `empty` is said by `look` alone. A slot whose item is missing is not empty. */
export interface Slot {
  /** From 0; null while the part's place in the tab is not known. */
  slot: number | null;
  /** What the newest picture shows of it. */
  look: "item" | "empty" | "in_no_table" | "covered" | "does_not_read" | "not_in_sight";
  item: Known<Item | null>; // null: surely empty
  /** What it can be, while `item` is not sure. Null: no idea. */
  one_of: readonly Item[] | null;
  /** When the mouse last said what it is; null: never, or its picture says it alone. */
  named_at: Seconds | null;
  count: Known<number>;
  on_screen: OnScreen;
}
export interface SlotRef { tab: Tab; slot: number }

// ---------------------------------------------------------------------------------------------------------------------
// Shops

export interface NpcShop {
  window: Opening;
  /** What it sells; its left side can list what the player sold instead (`buy_back`). */
  stock: Listing<Offer>;
  buy_back: Known<boolean>;
  own: Listing<Offer>;
  own_tab: Known<Tab>;
}
export interface Offer extends Row { price: Known<number>; count: Known<number> }

export interface PlayerShop {
  window: Opening;
  /** Whose it is. `own`: the player's. */
  whose: Known<"own" | "other">;
  /** Of the player's own: whether it is open for others, or still being stocked. */
  own_open: Known<boolean>;
  seller: Known<string>;
  title: Known<string>;
  rows: Listing<PlayerRow>;
}
export interface PlayerRow extends Row {
  category: Known<Word<"equip" | "use" | "setup" | "etc" | "cash">>;
  /** For one bundle. */
  price: Known<number>;
  /** Bundles in stock; 0 when sold. */
  bundles: Known<number>;
  per_bundle: Known<number>;
  sold: Known<boolean>;
  /** What the mouse said of this piece, for equipment. */
  piece: Known<Piece>;
}

export interface Row {
  /** In the whole list, from 0; null while not known. */
  row: number | null;
  /** A page that is likely and not certain gives likely rows. */
  row_is: "certain" | "likely" | "unknown";
  look: "item" | "sold" | "in_no_table" | "covered" | "does_not_read" | "not_in_sight";
  item: Known<Item>;
  on_screen: OnScreen;
}
/** All rows that were seen in this opening. `length` is missing until the list's end is known. */
export interface Listing<R extends Row> { rows: readonly R[]; length: Known<number>; page: Known<number> }

// ---------------------------------------------------------------------------------------------------------------------
// The mouse, and a piece's stats

export interface Pointed {
  item: Item;
  piece: Known<Piece>;
  /** What it lies in: null when LeafPeek does not know, and `why_no_place` says why. */
  place: { in: "inventory"; slot: SlotRef } | { in: "npc_shop" | "player_shop"; row: number } | null;
  why_no_place: Word<"row_covered" | "page_not_known" | "several_rows_fit" | "mouse_moved" | "too_far_at_the_edge" | "not_in_the_list"> | null;
  /** The rows or slots that it could be, when there are several. */
  could_be: readonly number[];
  on_screen: OnScreen;
}

export interface Piece {
  type: Known<string>;
  improved: Known<number>;
  /** How many scrolls can still be used on it. */
  scrolls_left: Known<number>;
  stats: readonly { name: string; total: Known<number>; added: Known<number> }[];
  requirements: readonly { need: string; amount: number }[];
  jobs: readonly string[];
}

// ---------------------------------------------------------------------------------------------------------------------
// What happened

interface Happened {
  /** In order, never twice. */
  number: number;
  stint: number;
  /** It happened after this and not after `seen_at`. */
  not_before: Seconds;
  seen_at: Seconds;
  /** False: at least one look was missed in between, such as while the window was closed. */
  watched: boolean;
  /** Changes of one cause share a number, as when a stack moves from one slot to another. */
  cause: number | null;
}

/** A change says all that it is about, so you need no `game` to understand it. */
export type Event =
  | (Happened & { kind: "value"; of: "level" | "exp" | "hp" | "mp" | "mesos" | "map" | "world" | "channel" | "job"; before: Json | null; after: Json | null })
  | (Happened & { kind: "slot"; tab: Tab; slot: number; before: Stack | null; after: Stack | null })
  | (Happened & { kind: "total"; item: Item; before: number; after: number })
  | (Happened & { kind: "row"; shop: "npc_shop" | "player_shop"; opening: number; row: number; item: Item; what: Word<"sold" | "count" | "price" | "put_in" | "taken_out"> })
  | (Happened & { kind: "gained"; what: "exp" | "party_exp" | "mesos" | "item"; amount: number; item: Item | null })
  | (Happened & { kind: "level_up"; level: number })
  | (Happened & { kind: "died"; exp_lost: number | null })
  /** More became known of an earlier event, such as the EXP lost by a death. */
  | (Happened & { kind: "amended"; earlier: number; exp_lost: number })
  | (Happened & { kind: "stint_started" | "stint_ended" | "pictures_stopped" | "pictures_back" })
  | (Happened & { kind: "window"; window: "inventory" | "npc_shop" | "player_shop"; state: "opened" | "closed"; opening: number });

/** `item` is null for a stack that was seen and whose item is not known. */
export interface Stack { item: Item | null; count: number | null }
export type Json = string | number | boolean | null | readonly Json[] | { readonly [key: string]: Json };

// ---------------------------------------------------------------------------------------------------------------------
// How it arrives

/** One call, or one line of JSON: what is known now, and all that happened since the last one. So no event is older or newer than it seems. */
export interface Update {
  /** The form of this message. It grows only when something is taken away. */
  form: 1;
  game: Game;
  /** In order. Empty in the first update: what was before it is not told. */
  events: readonly Event[];
  /** So much happened that some events were left out. Begin again from `game`. */
  events_lost: boolean;
}

/** In a web page. In a plugin the kit calls the same function: `plugin.update((update) => …)`. */
export interface Core {
  /** What is asked for, as a plugin's manifest does; all if nothing is given. */
  onUpdate(listener: (update: Update) => void, asked?: { reads: readonly Panel[] }): () => void;
  /** The application's own pictures, or the player's shared window. */
  picture(picture: ImageBitmap | VideoFrame, taken: Seconds): void;
  end(): void;
}
export type Panel = "status" | "map" | "gains" | "inventory" | "npc_shop" | "player_shop" | "pointed_at" | "to_sell" | "dragged";

// ---------------------------------------------------------------------------------------------------------------------
// Two helpers

/** The value, if it is sure. */
export const sure = <T>(known: Known<T>): T | null => (known.is === "sure" ? known.value : null);

/** The value with its doubt, to be shown to a player. Not for a decision. */
export const shown = <T>(known: Known<T>): { value: T; old: boolean; seen_at: Seconds } | null =>
  known.is === "sure" ? { value: known.value, old: false, seen_at: known.seen_at } : known.is === "was" ? { value: known.was, old: true, seen_at: known.seen_at } : null;
