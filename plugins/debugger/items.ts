// What the Debugger draws of the items on screen: the inventory, the shops and the item details.
import type { Area, Description, Helpers, Inventory, PlayerShop, Reading, Shop, Stat, State, Values } from "@leafpeek/plugin-kit";
import { type Group, type Item, type Tone, isLabel, isOutline, label, outline, row } from "./geometry.js";
import { type Entry, type Kept, type Remembered, asRead, slotReads } from "./memory.js";
import { age, either, field, filled, grouped, listed, shown, signed } from "./words.js";

/** The inventory's slots in a row: it scrolls by whole rows. */
const COLUMNS = 5;
/** Seconds after which items are not shown. During an identity check LeafPeek keeps the last ones that it accepted. */
const OLD = 2;
/** Said of a place of a player's shop that was seen empty before. */
export const PAST_THE_END = "the list ended before it when last seen";
/** Of a remembered row that can have changed, or be another shop's with the same title. */
export const LEFT = ", page perhaps left since";
/** The values that are drawn as items. Descriptions are last, since they come and go with the mouse. */
export const ITEMS = ["inventory", "shop", "player_shop", "descriptions"] as const;
export type ItemValue = (typeof ITEMS)[number];
export const isItemValue = (name: string): name is ItemValue => (ITEMS as readonly string[]).includes(name);

/** The group of each reader's area. Each kind of item has its own, also when it was not read; every other area is one of the read areas. */
const GROUPS = new Map([["inventory", "inventory"], ["shop", "shops"], ["player_shop", "player_shops"], ["descriptions", "descriptions"], ["gain_lines", "gain_messages"]]);
export const groupOf = (reader: string): string => GROUPS.get(reader) ?? "read_areas";

type Place = readonly [number, number, number, number] | null;

/** An outline at a place of an area, and in its corner the number. */
function framed(area: Area, place: Place, tone: Tone, number?: string): Item[] {
  if (!place) return [];
  const { scale } = area;
  const [x, y] = [area.x + place[0] * scale, area.y + place[1] * scale];
  return [outline(x, y, place[2] * scale, place[3] * scale, tone), ...(number === undefined ? [] : [label(x + scale, y + scale, number, tone, 8 * scale)])];
}

const numbered = (id: unknown): string => (id === null ? "" : ` #${shown(id)}`);

function itemInWords(entry: Entry): string {
  const count = field(entry, "count");
  return `${count === null ? "" : `${shown(count)} × `}${shown(field(entry, "name"))}${numbered(field(entry, "id"))}`;
}

function mesosOf(value: Inventory | Shop): string {
  const mesos = field(value as Inventory, "mesos");
  return mesos === null ? "? mesos" : `${grouped(mesos)} mesos`;
}

/** What is added to a remembered entry's row: its age, and which of its fields are remembered when it is read in part now. */
function since(raw: Entry | null, entry: Entry, now: number, readAt: number): string {
  const taken = Object.entries(entry).filter(([name, value]) => name !== "place" && value !== null && raw !== null && field(raw, name as keyof Entry) === null).map(([name]) => name);
  return `, ${taken.length > 0 ? `${taken.join(" and ")} ` : ""}from ${age(now, readAt)}`;
}

/** What is said of something that does not read, by whether the mouse is over it, or neither can be told. */
const notRead = (covered: boolean | null, inView: string): string => (covered === true ? "covered" : covered === false ? inView : `${inView} or covered`);

/** `kept`: each slot as the memory gives it; null where the value was not read in the newest picture. `part`: which part of the tab is in sight, null where that does not read. */
function inventory(area: Area, value: Inventory, kept: Kept[] | null, now: number, part: unknown): Item[] {
  const found: Item[] = [row(`inventory: ${either(field(value, "tab"))}, ${mesosOf(value)}${part === null ? "" : `, part ${shown(part)}`}`, "good")];
  for (const [at, slot] of (field(value, "slots") ?? []).entries()) {
    const number = at + 1;
    const place = field(slot, "place");
    const one = kept?.[at];
    if (one?.remembered) {
      if (!one.entry || filled(field(one.entry as typeof slot, "empty"))) continue; // an empty slot is not drawn, remembered or not
      const old = since(slotReads(slot) ? slot : null, one.entry, now, one.readAt);
      found.push(...framed(area, place, "remembered", String(number)), row(`${String(number).padStart(3)}. ${itemInWords(one.entry)}${old}`, "remembered"));
    } else if (!filled(field(slot, "empty"))) {
      const named = filled(field(slot, "name"));
      const tone = named ? "good" : "bad";
      found.push(...framed(area, place, tone, String(number)), row(`${String(number).padStart(3)}. ${named ? itemInWords(slot) : notRead(field(slot, "covered"), "unknown")}`, tone));
    }
  }
  return found;
}

/** What a shop's value says of each of its rows: whether the mouse covers it. */
function coveredOf(value: Shop | PlayerShop, rows: number): (boolean | null)[] {
  const said = field(value as Shop, "covered") ?? [];
  return said.length === rows ? said : Array<null>(rows).fill(null);
}

const rowsOf = (value: Shop): Shop["stock"] => [...(field(value, "stock") ?? []), ...(field(value, "own") ?? [])];

/** An NPC's shop. A row that does not read has a number and no outline. `kept`: the rows of the stock and then the player's own, as `inventory` has them. */
function shop(area: Area, value: Shop, kept: Kept[] | null, now: number): Item[] {
  const buyBack = field(value, "buy_back");
  const stock = buyBack === null ? "?" : buyBack ? "buy back" : "stock";
  const found: Item[] = [row(`shop: ${stock} and own ${either(field(value, "own_tab"))}, ${mesosOf(value)}`, "good")];
  const rows = rowsOf(value);
  const covered = coveredOf(value, rows.length);
  for (const [at, raw] of rows.entries()) {
    const number = String(at + 1);
    const one = kept?.[at] ?? { entry: raw, place: field(raw, "place"), readAt: 0, remembered: false };
    if (!one.entry) {
      found.push(row(`${number.padStart(3)}. ${notRead(covered[at], "unreadable")}`, "bad"));
      continue;
    }
    const tone = one.remembered ? "remembered" : "good";
    const old = one.remembered ? since(raw, one.entry, now, one.readAt) : "";
    found.push(...framed(area, one.place, tone, number), row(`${number.padStart(3)}. ${itemInWords(one.entry)}, ${grouped(field(one.entry as NonNullable<typeof raw>, "price"))} mesos${old}`, tone));
  }
  return found;
}

/** What of the list the scroll bar shows. */
function partInSight(value: PlayerShop): string {
  const [first, last, position] = [field(value, "first_row_visible"), field(value, "last_row_visible"), field(value, "scroll_position")];
  const part = first === null || last === null ? "part of the list unknown" : `${first && last ? "start and end" : first ? "start" : last ? "end" : "middle"} of the list shown`;
  return position === null ? part : `${part}, scroll bar at ${shown(position)} of 186`;
}

/**
 * A player's shop. Each row's number is its slot in the shop. A row that does not read has a number here, and its outline and reason from rows.ts. The player's own shop says so, and has another
 * colour. An empty slot is grey, and drawn only from a picture that read the shop.
 */
function playerShop(area: Area, value: PlayerShop, player: string | null, isRead: boolean, now: number, { shop: kept, slots }: Remembered, { sameName, shopWindow }: Helpers): Item[] {
  const isOwn = sameName(field(value, "seller"), player) === true;
  const own: Tone = isOwn ? "info" : "good";
  const found: Item[] = [row(`${isOwn ? "your shop" : "player shop"}: ${either(field(value, "title"))} by ${either(field(value, "seller"))}, ${slots.pageText()}, ${partInSight(value)}`, own)];
  const raw = field(value, "rows") ?? [];
  const covered = coveredOf(value, raw.length);
  // Fewer than the value has where the list is known to end before the last ones
  const rows = isRead ? kept.rows : raw.map(asRead);
  for (const at of raw.keys()) {
    const number = slots.rowText(at);
    const one = rows[at];
    if (!one?.entry) {
      found.push(row(`${number.padStart(3)}. ${notRead(covered[at], "unreadable")}${one ? "" : `; ${PAST_THE_END}`}`, "bad"));
      continue;
    }
    const { entry, remembered, readAt, left } = one;
    const tone = remembered ? "remembered" : own;
    const old = remembered && readAt !== null ? `, from ${age(now, readAt)}${left ? LEFT : ""}` : "";
    const stock = entry.sold ? "sold" : `${entry.count} left`;
    found.push(...framed(area, entry.place, tone, number), row(`${number.padStart(3)}. ${entry.name}${numbered(entry.id)}, ${entry.per_bundle} for ${grouped(entry.price)} mesos, ${stock}${old}`, tone));
  }
  // LeafPeek gives no row for a slot that it saw to be empty, nor for those after it
  if (isRead && raw.length < shopWindow.rows) {
    const empty = Array.from({ length: shopWindow.rows - raw.length }, (_, at) => raw.length + at);
    const { x, y, width, height } = shopWindow.firstRow;
    for (const at of empty) found.push(...framed(area, [x, y + at * shopWindow.pitch, width, height], "unknown", `${slots.rowText(at)} empty`));
    found.push(row(`${listed(empty.map((at) => slots.rowText(at)))}: empty`, "unknown"));
  }
  return found;
}

/** A stat's line, as the item details and `equipment_numbers` have it. */
export function statLine(stat: Stat): Item {
  const added = field(stat, "added");
  return row(`     ${shown(field(stat, "name"))} ${shown(field(stat, "total"))}${filled(added) ? ` (${signed(added)})` : ""}`, "good");
}

/** Whose details these are, by their place in the list. */
export const whose = (at: number): string => (at > 0 ? "worn" : "under the mouse");

function descriptions(area: Area, value: Description[]): Item[] {
  const found: Item[] = [];
  for (const [at, item] of value.entries()) {
    const [gender, improved, equipment] = [field(item, "gender"), field(item, "improved"), field(item, "equipment")];
    const name = `${shown(field(item, "name"))}${filled(gender) ? ` (${shown(gender)})` : ""}${filled(improved) ? ` (+${shown(improved)})` : ""}`;
    found.push(...framed(area, field(item, "place"), "good"), row(`${whose(at)}: ${name}${numbered(field(item, "id"))}`, "good"));
    if (!equipment || !filled(equipment)) continue;
    const needs = (field(equipment, "requirements") ?? []).filter(([, amount]) => filled(amount)).map(([need, amount]) => `${need} ${shown(amount)}`).join(", ");
    const speed = field(equipment, "attack_speed");
    found.push(
      row(`     ${shown(field(equipment, "type"))}${filled(speed) ? `, ${shown(speed)}` : ""}, ${shown(field(equipment, "enhancements"))} enhancements left`, "good"),
      row(`     for ${(field(equipment, "jobs") ?? []).join(", ")}; needs ${needs || "nothing"}`, "good"),
      ...(field(equipment, "stats") ?? []).map(statLine),
    );
  }
  return found;
}

/** Each entry that reads, and where it is, for the memory. */
const placesOf = (entries: readonly (Entry | null)[]): { entry: Entry | null; place: Entry["place"] }[] => entries.map((entry) => ({ entry, place: field(entry, "place") }));

/** The rows of a shop as the memory gives them, the stock's first. The two lists scroll separately. */
function keptShop(value: Shop, readAt: number, memory: Remembered): Kept[] {
  const [stock, own] = [field(value, "stock") ?? [], field(value, "own") ?? []];
  const inView = coveredOf(value, stock.length + own.length).map((covered) => covered === false);
  return [
    ...memory.keep("shop.stock", { key: [field(value, "buy_back")], places: placesOf(stock), inView: inView.slice(0, stock.length), readAt }),
    // What is sold leaves its row to the one below; nothing but the mesos says so while both are covered
    ...memory.keep("shop.own", { key: [field(value, "own_tab"), field(value, "mesos")], places: placesOf(own), inView: inView.slice(stock.length), readAt }),
  ];
}

function keptInventory(value: Inventory, readAt: number, part: unknown, memory: Remembered): Kept[] {
  const slots = field(value, "slots") ?? [];
  const byRows = Array.from({ length: Math.max(0, 2 * slots.length - 1) }, (_, at) => at + 1 - slots.length).filter((shift) => shift % COLUMNS === 0);
  return memory.keep("inventory", {
    key: [field(value, "tab"), part], places: placesOf(slots.map((slot) => (slotReads(slot) ? slot : null))).map((one, at) => ({ ...one, place: field(slots[at], "place") })),
    inView: slots.map((slot) => field(slot, "covered") === false), readAt, shifts: byRows,
  });
}

/** Whether one of `ITEMS` is drawn, and where: when it was read in the newest picture, or not long before. */
export function drawn<Name extends ItemValue>(state: State, name: Name): [Area, Reading<Values[Name]>] | null {
  const area = field(state.areas, name);
  const found = state.values[name];
  return area && found && area.reason === "" && state.time - found.read_at < OLD ? [area, found as Reading<Values[Name]>] : null;
}

/**
 * Whether a value was accepted from the newest picture, the rule that the web pages use too. `visible` says only that it was read: an EXP can be read and refused, and a level accepted without
 * being read. It is what is left without a `picture_time`.
 */
export const isCurrent = ({ picture_time: picture }: State, { read_at, visible }: Reading<unknown>): boolean => (picture === null ? visible : read_at >= picture);

/** What is drawn of a whole value that was not read in the last picture: all that is known of it is remembered, each row with its age. What was not known stays red. */
function allRemembered(items: Item[], old: string): Item[] {
  return items.map((item) => {
    if (item.tone === "bad") return item;
    return isOutline(item) || isLabel(item) ? { ...item, tone: "remembered" } : row(`${item.pieces.map((piece) => (piece && "text" in piece ? piece.text : "")).join("")}, from ${old}`, "remembered");
  });
}

function itemsOf(state: State, name: ItemValue, area: Area, memory: Remembered, helpers: Helpers): Item[] {
  const { time, values } = state;
  // A value that was not read in the last picture, as during an identity check, leaves the memory as it is
  const isRead = values[name]?.visible === true;
  const readAt = values[name]?.read_at ?? time;
  if (name === "inventory" && values.inventory) {
    const part = values.inventory_part && isCurrent(state, values.inventory_part) ? values.inventory_part.value : null;
    const { value } = values.inventory;
    return inventory(area, value, isRead ? keptInventory(value, readAt, part, memory) : null, time, part);
  }
  if (name === "shop" && values.shop) return shop(area, values.shop.value, isRead ? keptShop(values.shop.value, readAt, memory) : null, time);
  // The last name read, also while the status bar is hidden: it changes only with the character, and LeafPeek forgets it then
  if (name === "player_shop" && values.player_shop) return playerShop(area, values.player_shop.value, values.character_name_folded?.value ?? null, isRead, time, memory, helpers);
  return values.descriptions ? descriptions(area, values.descriptions.value) : [];
}

/**
 * An outline around each item, and what is known about it in the panel, each kind in its group. A place that something covers is drawn as it was read before, as remembered and with its age: in a
 * player's shop as long as the shop shows its page, elsewhere while the list has surely not moved. There a value that is not drawn is forgotten.
 */
export function items(state: State, memory: Remembered, helpers: Helpers): Group[] {
  memory.follow(state);
  return ITEMS.flatMap((name): Group[] => {
    const found = drawn(state, name);
    if (!found) {
      memory.forget(name);
      return [];
    }
    const [area, { visible, read_at }] = found;
    const its = itemsOf(state, name, area, memory, helpers);
    return [{ name: groupOf(name), items: visible ? its : allRemembered(its, age(state.time, read_at)) }];
  });
}
