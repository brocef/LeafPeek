// Why each part does not read, on the game and in the panel.
import type { Helpers, State, Unread } from "@leafpeek/plugin-kit";
import { type Edges, type Group, type Item, edges, edgesOf, explaining, outline, textsOf } from "./geometry.js";
import { LEFT, PAST_THE_END, drawn, groupOf, items } from "./items.js";
import type { Remembered } from "./memory.js";
import { MOST_DRAWN, MOST_LETTERS, type ShopRow, beside, drawable, factNumber, openDetails, pictureEnd, rowWords, rowsBeside, said, within, withMargins } from "./unread.js";
import { age, field, listed } from "./words.js";

/** The row, from 0, and its place, if this is a row of the player's shop that can be drawn. Anything else that its reader says is told as the parts of other readers are. */
function aRow(one: Unread, rows: number): { row: number; place: Edges } | null {
  if (one.reader !== "player_shop" || one.part !== "row" || !drawable(one.place)) return null;
  const row = (factNumber(one, "row") ?? 0) - 1;
  return row >= 0 && row < rows ? { row, place: edges(one.place) } : null;
}

/** How old each row of the player's shop is that is drawn though it does not read now; null for the others. */
function shownSince(state: State, memory: Remembered): (string | null)[] {
  const found = drawn(state, "player_shop")?.[1];
  if (!found) return [];
  if (!found.visible) return (field(found.value, "rows") ?? []).map((row) => (row ? `from ${age(state.time, found.read_at)}` : null));
  return memory.shop.rows.map(({ remembered, readAt, left }) => (remembered && readAt !== null ? `from ${age(state.time, readAt)}${left ? LEFT : ""}` : null));
}

/** The rows that do not read for one reason. */
interface Together {
  words: string;
  code: string;
  numbers: string[];
  /** The rows by how old they are. */
  old: Map<string, string[]>;
  parts: Unread[];
}

/** In the panel one line for all rows with the same reason. */
function together({ words, code, numbers, old, parts }: Together): Item {
  const ages = [...old].map(([how, of]) => `; ${of.join("\n") === numbers.join("\n") ? "" : `${listed(of)} `}${how}`).join("");
  return explaining(`row${numbers.length > 1 ? "s" : ""} ${listed(numbers)}: ${words}${ages} [player_shop row ${code}]`, parts);
}

/**
 * Why each row of the player's shop that does not read does not: on the game a line for each row. A row that is remembered keeps its violet outline, and its line says how old it is. `taken`: where other texts
 * are, over which these may not lie.
 */
function unreadRows(state: State, memory: Remembered, taken: readonly Edges[], { shopWindow }: Helpers): Item[] {
  const since = shownSince(state, memory);
  const places = drawn(state, "player_shop")?.[1].visible ? Math.min(memory.shop.rows.length, shopWindow.rows) : shopWindow.rows;
  const [found, lines, all]: [Item[], ShopRow[], Map<string, Together>] = [[], [], new Map()];
  for (const one of state.unread) {
    const its = aRow(one, shopWindow.rows);
    if (!its) continue;
    const { row, place } = its;
    const [number, words, how, past] = [memory.slots.rowText(row), rowWords(one), since[row] ?? null, row >= places ? PAST_THE_END : null];
    const whole = past === null ? words : `${words}; ${past}`;
    const key = `${one.code}\n${whole}`;
    const alike = all.get(key) ?? { words: whole, code: one.code, numbers: [], old: new Map<string, string[]>(), parts: [] };
    all.set(key, alike);
    alike.numbers.push(number);
    alike.parts.push(one);
    if (how !== null) alike.old.set(how, [...(alike.old.get(how) ?? []), number]);
    else found.push(outline(place[0], place[1], place[2] - place[0], place[3] - place[1], "bad"));
    lines.push({ place, number, one, words, tone: how === null ? "bad" : "remembered", since: how, past });
  }
  if (lines.length === 0) return found;
  const area = field(state.areas, "player_shop");
  const others = [...withMargins(openDetails(state), state.scale), ...taken];
  return [...found, ...rowsBeside(lines, area ? edgesOf(area) : lines[0].place, state, others), ...[...all.values()].map(together)];
}

/** Why each other part does not read, each reader's in its group: LeafPeek's own item details first, and the others as far as there is room. `taken`: where other texts are, over which no line may lie. */
function unreadParts(state: State, taken: readonly Edges[], { shopWindow }: Helpers): Group[] {
  const readers = new Map<string, Unread[]>();
  for (const one of state.unread) {
    if (aRow(one, shopWindow.rows)) continue;
    const its = readers.get(one.reader);
    if (its) its.push(one);
    else readers.set(one.reader, [one]);
  }
  const sorted = [...readers].sort(([one], [other]) => Number(one !== "descriptions") - Number(other !== "descriptions"));
  const [around, end] = [openDetails(state), pictureEnd(state)];
  const [others, texts] = [withMargins(around, state.scale), [...taken]];
  let [letters, outlines] = [MOST_LETTERS, MOST_DRAWN];
  const found: Group[] = [];
  /** How many parts of each group have no room. */
  const left = new Map<string, number>();
  for (const [reader, its] of sorted) {
    const [every, name] = [said(its, outlines, end), groupOf(reader)];
    let rows: string[];
    [rows, letters] = within(every, letters);
    const [lines, rest] = [every.slice(0, rows.length), every.slice(rows.length)];
    for (const { places } of lines) outlines -= places.length;
    if (rest.length > 0) left.set(name, rest.reduce((many, { parts }) => many + parts.length, left.get(name) ?? 0));
    if (lines.length === 0) continue;
    const shapes = beside(lines, reader === "descriptions" ? around : [], state, others, texts);
    texts.push(...textsOf(shapes));
    found.push({ name, items: [...shapes, ...rows.map((text, at) => explaining(text, lines[at].parts))] });
  }
  return [...found, ...[...left].map(([name, many]): Group => ({ name, items: [explaining(`${many} more parts do not read: too many to show`, [])] }))];
}

/**
 * The items with the lines of the shop's rows that do not read, and the lines of all other parts that do not. The Debugger's own texts have their fixed places, so they come first; then the lines of the other
 * parts, clear of them; then those of the rows, clear of both. `taken`: where still other texts are.
 */
export function placed(state: State, memory: Remembered, taken: readonly Edges[], helpers: Helpers): [items: Group[], others: Group[]] {
  const found = items(state, memory, helpers);
  if (state.unread.length === 0) return [found, []];
  const texts = [...taken, ...found.flatMap((group) => textsOf(group.items))];
  const others = unreadParts(state, texts, helpers);
  const rows = unreadRows(state, memory, [...texts, ...others.flatMap((group) => textsOf(group.items))], helpers);
  if (rows.length > 0) {
    // In the panel they follow the shop's other rows
    const at = found.map(({ name }) => name).lastIndexOf("player_shops");
    found.splice(at < 0 ? found.length : at + 1, 0, { name: "player_shops", items: rows });
  }
  return [found, others];
}
