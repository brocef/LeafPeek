// Asks the kit's helpers what a book of single functions asks, in the form in which rust/web/src/proof/helpers.rs asks those in Rust. Node runs this file as it is for
// tests/node/plugin-kit-helpers.test.mjs, so it holds nothing of TypeScript but types, and is given the helpers.
import type { EquipmentRecord, Helpers, LeafPeek, MapRecord, PlayerShop, PlayerShopRow, ShopPage, State } from "../src/index.js";

type Fields = Record<string, any>;
type Step = [what: string, ...given: any[]];

/**
 * What the kit has no answer to. `helper_events`: the core makes its events from what it reads, such as `died` or `item_gained`, and a plugin is told of them, so that nobody works them
 * out a second time. `table_equipment_named`: only the reader looks for a name whose capitals it cannot tell.
 */
export const ELSEWHERE = /^(helper_events|table_equipment_named)$/;

const bits = new DataView(new ArrayBuffer(8));

/** With the numbers that stand by their bits, `{"f64": …}`, as numbers. */
export function unpacked(value: any): any {
  if (Array.isArray(value)) return value.map(unpacked);
  if (typeof value !== "object" || value === null) return value;
  if (typeof value.f64 === "string") {
    bits.setBigUint64(0, BigInt(`0x${value.f64}`));
    return bits.getFloat64(0);
  }
  return Object.fromEntries(Object.entries(value).map(([name, one]) => [name, unpacked(one)]));
}

const isSame = (one: unknown, other: unknown): boolean => JSON.stringify(one) === JSON.stringify(other);

/** Of each answer what differs from the one before. */
function differences(answers: Iterable<Fields>): Fields[] {
  let before: Fields = {};
  return Array.from(answers, (now) => {
    const found = Object.fromEntries(Object.entries(now).filter(([name, one]) => !(name in before) || !isSame(before[name], one)));
    before = now;
    return found;
  });
}

/** Makes the states again from what changed. In a player's shop the numbers of the rows become the rows. */
class Held {
  #now = new Map<string, any>();
  #rows: PlayerShopRow[];

  constructor(rows: PlayerShopRow[] = []) {
    this.#rows = rows;
  }

  shop(value: Fields): PlayerShop {
    return { ...value, rows: value.rows.map((row: unknown) => (typeof row === "number" ? this.#rows[row] : row)) } as PlayerShop;
  }

  take([what, ...changed]: Step): State {
    if (what === "anew") this.#now.clear();
    for (const [name, ...value] of changed) {
      if (value.length > 0) this.#now.set(name, value[0]);
      else this.#now.delete(name);
    }
    const [time, picture, newest] = ["time", "picture", "new"].map((name) => this.#now.get(name) ?? null);
    const state: State = { time, values: {}, areas: {}, scale: 1, text_size: 1, picture_time: picture, new_picture_time: newest, unread: [] };
    for (const [key, one] of this.#now) {
      const name = key.slice(2);
      if (key.startsWith("v:")) {
        const [read_at, visible] = this.#now.get(`r:${name}`);
        const value = name === "player_shop" && "own_open" in one ? this.shop(one) : one;
        (state.values as Fields)[name] = { value, read_at: read_at ?? picture, visible };
      } else if (key.startsWith("a:")) {
        const [x, y, reason, scale] = one;
        state.areas[name] = { x, y, width: 0, height: 0, reason, scale };
      }
    }
    return state;
  }
}

/** Python has the page as a text, also where it is the bar's position. */
const pageOf = (page: ShopPage | null): string | null => (page === null ? null : String(page));

function rememberedShop({ RememberedShop }: Helpers, { rows, steps }: Fields, isItem: (name: string) => boolean): Fields[] {
  const [shop, held] = [new RememberedShop({ isItem }), new Held(rows)];
  return differences(steps.map((step: Step) => {
    let looked: number | null | undefined;
    if (step[0] === "forget") shop.forget();
    else {
      const state = held.take(step);
      const at = state.values.player_shop?.read_at;
      looked = at !== undefined && state.new_picture_time !== null ? Math.min(at, state.new_picture_time) : at;
      shop.follow(state);
    }
    const now: Fields = { places: shop.rows.length, page: pageOf(shop.page), pages: shop.pages, under: shop.underMouse, moved: shop.movedFrom };
    for (const [at, { entry, readAt, coveredSince, left, byBar, remembered }] of shop.rows.entries()) {
      now[at] = entry && [rows.findIndex((row: PlayerShopRow) => isSame(row, entry)), readAt === looked ? "now" : readAt, coveredSince, left, byBar, remembered];
    }
    return now;
  }));
}

function shopSlots({ ShopSlots, shopWindow }: Helpers, { rows, steps }: Fields): Fields[] {
  const [slots, held] = [new ShopSlots(), new Held(rows)];
  return differences(steps.map((step: Step) => {
    if (step[0] === "forget") slots.forget();
    else if (step[0] === "take") slots.take(held.shop(step[1]));
    else slots.follow(held.take(step));
    const { number, pages, page, read, length } = slots;
    return { number, pages, page: pageOf(page), read, length, text: slots.pageText(), rows: Array.from({ length: shopWindow.rows }, (_, row) => slots.rowText(row)).join(" ") };
  }));
}

function presence({ Presence }: Helpers, { time, away_after: awayAfter, steps }: Fields): Fields[] {
  const [there, held] = [new Presence(time, awayAfter === undefined || awayAfter === null ? {} : { awayAfter }), new Held()];
  return differences(steps.map((step: Step) => {
    const [what, first, at, data] = step;
    const ended = what === "event" ? there.hear({ kind: first, stint: 1, time: at, sequence: 1, data }) : what === "sign" ? there.sign(first, at) : there.see(held.take(step));
    return { silence: ended && [ended.start, ended.end, ended.sign, ended.away], away: there.awaySince };
  }));
}

/** A step that only `Stretches` has. */
function stretch(leftOut: InstanceType<Helpers["Stretches"]>, [what, first, second]: Step): unknown {
  switch (what) {
    case "add": case "leave_out": leftOut.add(first, second); return null;
    case "begin": leftOut.begin(first, second); return null;
    case "end": leftOut.end(first, second); return null;
    case "cancel": leftOut.cancel(first); return null;
    case "forget": leftOut.forget(first); return null;
    case "begun": return leftOut.begun(first);
    case "goes_on": return leftOut.goesOn(first);
    case "seconds": return leftOut.seconds(first, second);
    default: throw new Error(`no step ${what}`);
  }
}

function rate({ RateTracker, Stretches }: Helpers, { window: minutes, own, steps }: Fields): unknown[] {
  const leftOut = new Stretches();
  const its = new RateTracker({ ...(minutes === undefined || minutes === null ? {} : { minutes }), ...(own ? {} : { leftOut }) });
  return steps.map((step: Step) => {
    const [what, first, second] = step;
    if (what === "add") its.add(first, second);
    else if (what === "skip") its.skip(first, second);
    else return what === "per_hour" ? its.perHour(first) : stretch(leftOut, step);
    return null;
  });
}

/** An entry is a list of fields. With "known", one that is null is unknown, and is filled from the memory. */
function coveredList({ covered }: Helpers, given: Fields): unknown[] {
  type Entry = unknown[];
  const known = (now: Entry, before: Entry): boolean => now.every((one, at) => at >= before.length || one === null || before[at] === null || isSame(one, before[at]));
  const complete = (now: Entry, before: Entry): Entry | null => {
    const whole = now.slice(0, before.length).map((one, at) => one ?? before[at]);
    return isSame(whole, now) ? null : whole;
  };
  const rule = { ...(given.same === "known" ? { same: known, complete } : {}), shifts: given.shifts, unknownDiffers: given.unknown_differs };
  const memory = given.memory && { key: given.memory[0], places: given.memory[1].map(([entry, place, readAt]: any[]) => ({ entry, place, readAt })) };
  const picture = given.picture.map(([entry, place]: any[]) => ({ entry, place }));
  const kept = covered.remember<Entry, unknown>(memory, given.key, picture, given.read_at, rule);
  return [
    covered.unmoved(memory, given.key, picture, rule),
    kept.memory.key,
    kept.memory.places.map(({ entry, place, readAt }) => [entry, place, readAt]),
    kept.places.map(({ entry, place, readAt, remembered }) => [entry, place, readAt, remembered]),
  ];
}

/** What the function of this name gives in the kit, in the book's form. `isItem`: whether an item has this name. */
export function answer(helpers: Helpers, name: string, given: Fields, isItem: (name: string) => boolean): unknown {
  switch (name) {
    case "helper_remembered": return rememberedShop(helpers, given, isItem);
    case "helper_slots": return shopSlots(helpers, given);
    case "helper_presence": return presence(helpers, given);
    case "helper_rate": return rate(helpers, given);
    case "helper_covered": return coveredList(helpers, given);
    case "helper_said": return helpers.whereaboutsInWords(given as { server: string | null }, given.world);
    case "helper_stretches": {
      const leftOut = new helpers.Stretches();
      return given.steps.flatMap((step: Step) => [stretch(leftOut, step), [leftOut.since, ...leftOut.all()]]);
    }
    case "same_name": return helpers.sameName(given.name, given.folded);
    case "compare_letters": return helpers.compareLetters(given.name, given.seen);
    default: throw new Error(`no helper of the kit answers ${name}`);
  }
}

const pieceOf = (one: EquipmentRecord | null) => one && [one.id, one.name, one.gender, one.slots, Object.entries(one.stats), one.kind];
const mapOf = (map: MapRecord | null) => map && [map.id, map.name, map.street, map.region, map.town];

/** What the tables of the kit answer, in the book's form. `every`: the IDs of all maps and all equipment and the names of all items, for the questions that ask for a whole table. */
export function answerOfTable({ equipment, items, maps }: Pick<LeafPeek, "equipment" | "items" | "maps">, name: string, given: Fields, every: { maps: number[]; equipment: number[]; items: string[] }): unknown {
  switch (name) {
    case "table_maps": return every.maps.map((id) => mapOf(maps.byId(id)));
    case "table_map": return [mapOf(maps.byId(given.id))]; // the book also has its address on a web site, which is no part of the kit
    case "table_titled": return maps.titled(given.street, given.name).map(({ id }) => id);
    case "table_equipment": return every.equipment.map((id) => pieceOf(equipment.byId(id)));
    case "table_equipment_by_id": return pieceOf(equipment.byId(given.id));
    case "table_equipment_of": return equipment.of(given.name, given.gender, given.kind).map(({ id }) => id);
    case "table_scrolls_for": return equipment.scrollsFor(given.kind).map(({ name: scroll, kind, tier, success, destroy, adds }) => [scroll, kind, tier, success, destroy, Object.entries(adds)]);
    case "table_kind_of_type": return equipment.kindOfType(given.type);
    case "table_stat_names": return equipment.statNames;
    case "table_shared": {
      const names = [...new Set(every.items)].sort();
      return [names.length, names.map((one) => [one, equipment.shared(one)]).filter(([, shared]) => shared !== null)];
    }
    case "table_same_builds": {
      const pieces = every.equipment.map((id) => equipment.byId(id)).filter((one) => one !== null);
      return pieces.flatMap((one) => pieces.filter((other) => one.id < other.id && equipment.sameBuild(one, other)).map((other) => [one.id, other.id]));
    }
    default: throw new Error(`no table of the kit answers ${name}`);
  }
}
