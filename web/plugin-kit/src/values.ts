// What LeafPeek reads: the values of a state, as rust/types/src/ has them and test/answers/states.ts shows them. docs/plugins.md, "What your plugin reads", says which panel each one belongs to, and "Writing one" what
// to look out for. A value or an entry that is null was not read, or is not certain.

/** x, y, width and height, in pixels of the game's interface. */
export type Place = [x: number, y: number, width: number, height: number];

export interface GameMap {
  id: number;
  name: string;
  /** The minimap shows the street above the name. */
  street: string;
  region: string;
  town: boolean;
}

/** A title that several maps share, so that it is not known which one it is. */
export interface MapTitle {
  street: string;
  name: string;
  ids: number[];
  id: null;
}

export interface Slot {
  /** null when it is empty, covered, or not known. */
  name: string | null;
  count: number | null;
  /** The game's number of the item; null when several items have the name. */
  id: number | null;
  empty: boolean;
  place: Place | null;
  /** Of a slot that is neither empty nor named: whether the mouse covers it. */
  covered: boolean | null;
  /** Of a slot without a name whose picture several items have: their names. */
  could_be: string[];
}

export interface Inventory {
  tab: "equip" | "use" | "setup" | "etc" | "cash" | "deco" | null;
  /** The visible ones, row by row. */
  slots: Slot[];
  mesos: number | null;
}

export interface ShopItem {
  name: string;
  price: number;
  count: number | null;
  id: number | null;
  place: Place | null;
}

/** An NPC's shop. A row that could not be read is null. */
export interface Shop {
  stock: (ShopItem | null)[];
  /** What the player can sell. */
  own: (ShopItem | null)[];
  own_tab: "equip" | "use" | "setup" | "etc" | null;
  /** The left side lists what was sold, not the stock. */
  buy_back: boolean | null;
  mesos: number | null;
  /** One entry for each row of `stock`, then of `own`: whether something lies over a row that was not read. */
  covered: (boolean | null)[];
}

export interface PlayerShopRow {
  name: string;
  id: number | null;
  category: "Equip" | "Use" | "Setup" | "Etc" | "Cash" | null;
  /** Bundles in stock; 0 when sold. */
  count: number;
  per_bundle: number;
  /** For a bundle. */
  price: number;
  sold: boolean;
  place: Place | null;
}

export interface PlayerShop {
  title: string | null;
  seller: string | null;
  /** The visible ones, from the top; null for one that could not be read. The next three lists have an entry for each. */
  rows: (PlayerShopRow | null)[];
  covered: (boolean | null)[];
  price_end_covered: boolean[];
  text_in_view: boolean[];
  first_row_visible: boolean | null;
  last_row_visible: boolean | null;
  scroll_position: number | null;
  /** Of the player's own shop: whether it is open. */
  own_open: boolean | null;
  buy_item: boolean;
  seller_unread: "covered" | "in_view" | null;
  seller_letters: [letter: string, column: number][];
  seller_info: boolean;
}

export interface Stat {
  /** As the game writes it, such as "Weapon Attack". */
  name: string;
  total: number;
  /** How much of it differs from a normal item of this kind. */
  added: number;
}

export interface Equipment {
  /** Such as "Hat" or "One-handed Sword". */
  type: string;
  attack_speed: string | null;
  /** `level`, `str`, `dex`, `int`, `luk` and `fame`. */
  requirements: [need: string, amount: number][];
  jobs: string[];
  stats: Stat[];
  /** How many scrolls can still be used on it. */
  enhancements: number;
}

export interface Description {
  name: string;
  /** The N of (+N), or 0. */
  improved: number;
  gender: "F" | "M" | null;
  id: number | null;
  /** null for what is no equipment, and when a part of it could not be read. */
  equipment: Equipment | null;
  place: Place | null;
  at_edge: boolean;
}

export interface EquipmentNumbers {
  stats: Stat[] | null;
  enhancements: number | null;
  type: string | null;
  name: string | null;
  improved: number | null;
  gender: "F" | "M" | null;
  place: Place;
  at_edge: boolean;
  mouse: [x: number, y: number] | null;
}

export interface GainLine {
  kind: "exp" | "party_exp" | "mesos" | "item";
  /** Or how many of the item. */
  amount: number;
  /** Empty for what is no item. */
  item: string;
  category: string;
  /** 1 when new, falling to 0. */
  strength: number;
  drawn: boolean;
}

/** The window "To sell". */
export interface ToSell {
  bundle: boolean | null;
  room: [right: number, below: number];
}

/** The window "Character Info", beside a player's shop. */
export interface CharacterInfo {
  seller: string | null;
  answer: "same" | "other" | "not_enough" | "in_part";
}

export interface DraggedItem {
  hand: string | null;
  mouse: number | null;
  tab: string | null;
  part: string | null;
  description: boolean;
  described: string | null;
  fits: { slot: number; picture: string }[];
  unknown: number[];
  /** True where the colours are only near the game's, as from a browser: compare two pictures by how far they are off in the mean. */
  near: boolean;
  /** Whether the mouse is where the open description puts it, from a browser alone. */
  at_description: boolean | null;
}

/** Every value by its name. */
export interface Values {
  level: number;
  exp: number;
  exp_percent: number;
  /** How the game writes the EXP, such as "number_and_percent". */
  exp_format: string;
  hp: number;
  hp_max: number;
  mp: number;
  mp_max: number;
  job: string;
  character_name: string;
  /** With every capital I written as a small l. It is what tells characters apart. */
  character_name_folded: string;
  /** The world, such as "Windia". */
  server: string;
  channel: number;
  channel_window: { server: string; channel: number };
  map: GameMap | MapTitle;
  minimap_edge: number;
  minimap_bottom: number;
  gain_lines: (GainLine | null)[];
  gain_unread: number[];
  shop: Shop;
  player_shop: PlayerShop;
  to_sell: ToSell;
  character_info: CharacterInfo;
  dragged_item: DraggedItem;
  inventory: Inventory;
  /** "whole", or a number that grows as the list is scrolled down. */
  inventory_part: "whole" | number;
  descriptions: Description[];
  equipment_numbers: EquipmentNumbers[];
}
