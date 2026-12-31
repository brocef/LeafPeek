// The fields of all that LeafPeek gives a plugin, so that a misspelt one is an error at any depth. What can be missing by its nature, such as a value that was not read yet, stays undefined: only a name that is nowhere in
// these lists is refused. A field that a newer LeafPeek has besides can be read where it is there. TypeScript holds the lists to the types, and test/fields.test.ts to what the core sends.
import type { EquipmentRecord, ScrollRecord } from "./equipment.js";
import { type Events, FIELDS } from "./events.js";
import type { HeldList, ShownPlace } from "./helpers/covered.js";
import type { NameSaid } from "./helpers/names.js";
import type { Silence } from "./helpers/presence.js";
import type { RememberedRow } from "./helpers/remembered-shop.js";
import type { ShopSlot, ShopSpot } from "./helpers/shop-slots.js";
import type { ItemRecord } from "./items.js";
import type { MapRecord } from "./maps.js";
import type { Area, Event, Reading, State, Unread } from "./messages.js";
import { behind } from "./missing.js";
import { ANNOUNCED, PANELS_OF_READERS } from "./panels.js";
import type * as Its from "./values.js";
import { noSuch } from "./words.js";

/** One kind of object. @internal */
export class Kind {
  readonly #fields: ReadonlyMap<string, Kind | null>;
  readonly #others: Kind | null;
  readonly #behind: object;

  /**
   * `what`: the object in words, for an error. `fields`: what each holds, with null for what has no fields of its own; for a list it is what its entries are. `noun`: what a field is called here. `others`: what
   * a field holds that is in no list.
   */
  constructor(what: string, fields: Readonly<Record<string, Kind | null>>, noun = "field", others: Kind | null = null) {
    this.#fields = new Map(Object.entries(fields));
    this.#others = others;
    const names = [...this.#fields.keys()];
    this.#behind = behind((name) => {
      if (this.#fields.has(name)) return undefined;
      throw new TypeError(`${what}: ${noSuch(noun, name, names)}`);
    });
  }

  /** A copy of what LeafPeek sent, in which a misspelt name is an error, and so in all that it holds. */
  of<T>(given: T): T {
    if (Array.isArray(given)) return given.map((one) => this.of(one)) as T;
    if (typeof given !== "object" || given === null) return given;
    const fields = Object.entries(given).map(([name, one]) => {
      const its = this.#fields.has(name) ? this.#fields.get(name) : this.#others;
      return [name, its ? its.of(one) : one];
    });
    return this.alone(Object.fromEntries(fields) as T & object);
  }

  /** The same object, in which a misspelt name is an error. What it holds stays as it is. */
  alone<T extends object>(given: T): T {
    return Object.setPrototypeOf(given, this.#behind) as T;
  }
}

/** The names of a type's fields. One that can have several forms has those of all. */
type Names<T> = T extends unknown ? Extract<keyof T, string> : never;

/** A list that lacks a field of the type, or has another one, is an error of TypeScript's. */
const kind = <T>() => (what: string, fields: Readonly<Record<Names<T>, Kind | null>>): Kind => new Kind(what, fields);

/** All of these names, with nothing inside of them. */
const open = (names: readonly string[]): Record<string, null> => Object.fromEntries(names.map((name) => [name, null]));

const MAP = kind<Its.GameMap | Its.MapTitle>()("a map", { id: null, name: null, street: null, region: null, town: null, ids: null });
const SLOT = kind<Its.Slot>()("a slot of the inventory", { name: null, count: null, id: null, empty: null, place: null, covered: null, could_be: null });
const SHOP_ITEM = kind<Its.ShopItem>()("a row of an NPC's shop", { name: null, price: null, count: null, id: null, place: null });
const SHOP_ROW = kind<Its.PlayerShopRow>()("a row of a player's shop", { name: null, id: null, category: null, count: null, per_bundle: null, price: null, sold: null, place: null });
const STAT = kind<Its.Stat>()("a stat", { name: null, total: null, added: null });
const EQUIPMENT = kind<Its.Equipment>()("the equipment of a description", { type: null, attack_speed: null, requirements: null, jobs: null, stats: STAT, enhancements: null });

/** What each value holds. */
const VALUES: Readonly<Record<keyof Its.Values, Kind | null>> = {
  level: null,
  exp: null,
  exp_percent: null,
  exp_format: null,
  hp: null,
  hp_max: null,
  mp: null,
  mp_max: null,
  job: null,
  character_name: null,
  character_name_folded: null,
  server: null,
  channel: null,
  channel_window: kind<Its.Values["channel_window"]>()("the value of channel_window", { server: null, channel: null }),
  map: MAP,
  minimap_edge: null,
  minimap_bottom: null,
  gain_lines: kind<Its.GainLine>()("a line of gain_lines", { kind: null, amount: null, item: null, category: null, strength: null, drawn: null }),
  gain_unread: null,
  shop: kind<Its.Shop>()("the value of shop", { stock: SHOP_ITEM, own: SHOP_ITEM, own_tab: null, buy_back: null, mesos: null, covered: null }),
  player_shop: kind<Its.PlayerShop>()("the value of player_shop", {
    title: null, seller: null, rows: SHOP_ROW, covered: null, price_end_covered: null, text_in_view: null, first_row_visible: null, last_row_visible: null, scroll_position: null, own_open: null, buy_item: null,
    seller_unread: null, seller_letters: null, seller_info: null,
  }),
  to_sell: kind<Its.ToSell>()("the value of to_sell", { bundle: null, room: null }),
  character_info: kind<Its.CharacterInfo>()("the value of character_info", { seller: null, answer: null }),
  dragged_item: kind<Its.DraggedItem>()("the value of dragged_item", {
    hand: null, mouse: null, tab: null, part: null, description: null, described: null, fits: kind<Its.DraggedItem["fits"][number]>()("an entry of fits", { slot: null, picture: null }), unknown: null,
    near: null, at_description: null,
  }),
  inventory: kind<Its.Inventory>()("the value of inventory", { tab: null, slots: SLOT, mesos: null }),
  inventory_part: null,
  descriptions: kind<Its.Description>()("a description", { name: null, improved: null, gender: null, id: null, equipment: EQUIPMENT, place: null, at_edge: null }),
  equipment_numbers: kind<Its.EquipmentNumbers>()("an entry of equipment_numbers", { stats: STAT, enhancements: null, type: null, name: null, improved: null, gender: null, place: null, at_edge: null, mouse: null }),
};

const reading = (what: string, value: Kind | null): Kind => kind<Reading<unknown>>()(what, { value, read_at: null, visible: null });
const OTHER = reading("a value of state.values", null);
const READINGS: ReadonlyMap<string, Kind> = new Map(Object.entries(VALUES).map(([name, value]) => [name, reading(`state.values.${name}`, value)]));

const AREA = kind<Area>()("an area", { x: null, y: null, width: null, height: null, reason: null, scale: null });
/** An area has the name of what is read there. */
const AREAS = new Kind("state.areas", Object.fromEntries(Object.keys(PANELS_OF_READERS).map((name) => [name, AREA])), "area", AREA);
/** The facts are others for each code. */
const UNREAD = kind<Unread>()("an entry of state.unread", { reader: null, part: null, code: null, facts: null, place: null });
/** The values are done by themselves, as what stands behind them depends on the plugin. */
const STATE = kind<State>()("the state", { time: null, values: null, areas: AREAS, scale: null, text_size: null, picture_time: null, new_picture_time: null, unread: UNREAD, look: null });

/** A state as a plugin gets it. `behindValues`: what stands behind its `values`. @internal */
export function stateFor<S extends State>(given: S, behindValues: object): S {
  const state = STATE.of(given);
  const values = Object.fromEntries(Object.entries(given.values).map(([name, one]) => [name, (READINGS.get(name) ?? OTHER).of(one)]));
  state.values = Object.setPrototypeOf(values, behindValues) as State["values"];
  return state;
}

const changed = new Kind("the event value_changed", Object.fromEntries(ANNOUNCED.map((name) => [name, VALUES[name as keyof Its.Values]])), "value whose change is told");
/** Of the fields in an event's data those that hold something with fields of its own. */
const WITHIN: { readonly [Name in keyof Events]?: Partial<Record<Names<Events[Name]>, Kind>> } = {
  value_changed: { old: changed, new: changed },
  events_dropped: { kinds: new Kind("the kinds of events_dropped", open(Object.keys(FIELDS)), "event") },
};
const DATA: ReadonlyMap<string, Kind> = new Map(Object.entries(FIELDS).map(([name, fields]) => [name, new Kind(`the event ${name}`, { ...open(fields), ...WITHIN[name as keyof Events] }, "field in its data")]));
const EVENT = kind<Event>()("an event", { kind: null, stint: null, time: null, sequence: null, data: null });

/** An event as a plugin gets it. What the data of a kind hold that only a newer LeafPeek knows is not known here. @internal */
export function eventFor(given: Event): Event {
  return EVENT.alone({ ...given, data: DATA.get(given.kind)?.of(given.data) ?? given.data } as Event);
}

const statsOf = (names: readonly string[]): Kind => new Kind("the stats", open(names), "stat");

/** The records of LeafPeek's tables. A stat that a piece does not have is undefined, and one that no piece has is an error. @internal */
export const RECORDS = {
  item: kind<ItemRecord>()("an item", { name: null, category: null, ids: null, id: null, sub_category: null, sub_categories: null, cash: null, one_item: null, npc_price: null }),
  piece: kind<EquipmentRecord>()("a piece of equipment", { id: null, name: null, gender: null, kind: null, slots: null, stats: null }),
  scroll: kind<ScrollRecord>()("a scroll", { name: null, kind: null, tier: null, success: null, destroy: null, adds: null }),
  map: kind<MapRecord>()("a map", { id: null, name: null, street: null, region: null, town: null }),
  statsOf,
};

/** What the helpers answer with. @internal */
export const ANSWERS = {
  silence: kind<Silence>()("a silence", { start: null, end: null, sign: null, away: null }),
  slot: kind<ShopSlot>()("a row's place in the shop", { number: null, certain: null }),
  spot: kind<ShopSpot>()("a spot", { page: null, row: null }),
  row: kind<RememberedRow>()("a row of RememberedShop", { entry: null, readAt: null, coveredSince: null, left: null, byBar: null, remembered: null }),
  place: kind<ShownPlace<unknown>>()("a place of covered.remember", { entry: null, place: null, readAt: null, remembered: null }),
  list: kind<{ memory: HeldList<unknown>; places: unknown }>()("what covered.remember gives", { memory: null, places: null }),
  said: kind<NameSaid>()("what compareLetters gives", { agree: null, against: null }),
};

/** An object of the kit itself, in which a misspelt name is an error, and which nobody can change. @internal */
export function own<T extends object>(what: string, given: T): Readonly<T> {
  return Object.freeze(new Kind(what, open(Object.keys(given))).alone(given));
}

/** The same of all plain objects in it, as a copy. @internal */
export function ownWithin<T extends object>(what: string, given: T): Readonly<T> {
  const isPlain = (value: unknown): value is object => typeof value === "object" && value !== null && Object.getPrototypeOf(value) === Object.prototype;
  return own(what, Object.fromEntries(Object.entries(given).map(([name, one]) => [name, isPlain(one) ? ownWithin(`${what}.${name}`, one) : one])) as T);
}
