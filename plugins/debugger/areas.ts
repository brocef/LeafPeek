// The areas in which LeafPeek reads something: a box around each, and above it what was read there.
import type { Area, State } from "@leafpeek/plugin-kit";
import { type Group, type Item, label, outline, row } from "./geometry.js";
import { groupOf, isCurrent, isItemValue, statLine, whose } from "./items.js";
import { drawable } from "./unread.js";
import { age, field, filled, fraction, shown } from "./words.js";

/** Readers whose area is another's, already outlined and labelled: not drawn again. The folded name is shown by the name's label. */
const SAME_PLACE = new Set(["name_folded_text", "inventory_part", "dragged_item"]);
/** What is printed above a reader's area: of which values, how far above in fixed pixels and in lines of text, and how it is made of them. */
interface AreaLabel {
  values: readonly (keyof State["values"])[];
  fixed?: number;
  lines?: number;
  text: (...values: any[]) => string;
}

/** The name is below the job in the game, so both are printed above the job. */
const LABELS = new Map<string, AreaLabel>(Object.entries({
  level_badge: { values: ["level"], text: shown },
  name_text: { values: ["character_name"], fixed: 14, text: shown },
  job_text: { values: ["job"], lines: 2, text: shown },
  hp_text: { values: ["hp", "hp_max"], text: (hp, most) => `${shown(hp)}/${shown(most)}` },
  mp_text: { values: ["mp", "mp_max"], text: (mp, most) => `${shown(mp)}/${shown(most)}` },
  exp_text: { values: ["exp", "exp_percent"], text: (exp, percent) => `${shown(exp)} ${fraction(percent)}%` },
  change_channel: { values: ["channel_window"], text: (found) => `channel ${shown(field(found, "channel"))}` },
  // Below the minimap, which is at the top of the picture
  minimap: { values: ["map"], fixed: -80, lines: 0, text: (map) => `${shown(field(map, "street"))}: ${shown(field(map, "name"))}${filled(field(map, "id")) ? ` #${shown(field(map, "id"))}` : ""}` },
} satisfies Record<string, AreaLabel>));

/** Whether a label of this state says this value. */
export const isLabelled = (state: State, value: string): boolean => Object.keys(state.areas).some((reader) => (LABELS.get(reader)?.values as readonly string[] | undefined)?.includes(value));

/** Whether the Debugger knows how to show what this reader reads: with a label, in a group of its own, or not at all, since it lies in another one's area. */
export const shows = (reader: string): boolean => LABELS.has(reader) || groupOf(reader) !== groupOf("") || SAME_PLACE.has(reader);

/** What the area's values say, and how old the oldest of them is; null where one was never read, or the area has no label. */
function said(state: State, { values, text }: AreaLabel): { words: string; readAt: number; isCurrent: boolean } | null {
  const found = values.map((name) => state.values[name]).filter((one) => one !== undefined);
  if (found.length < values.length) return null;
  return { words: text(...found.map(({ value }) => value)), readAt: Math.min(...found.map(({ read_at }) => read_at)), isCurrent: found.every((one) => isCurrent(state, one)) };
}

/** The gain messages, each beside its line in the game. */
function gains(state: State, area: Area): Item[] {
  return (state.values.gain_lines?.value ?? []).flatMap((line, at) => {
    if (!line || !filled(line)) return [];
    const item = field(line, "item");
    const size = Math.min(10 * state.text_size, 11) * area.scale; // beside the game's own lines, so these cannot grow much
    return [label(area.x - 4, area.y + area.height - (12 + 14 * at) * area.scale, `${shown(field(line, "kind"))} ${shown(field(line, "amount"))}${filled(item) ? ` ${shown(item)}` : ""}`, "good", size, true)];
  });
}

/**
 * One area's box and label. The label is the value that LeafPeek accepted last: when its area is not read now, or a value of it was not accepted from the newest picture, it is remembered and has
 * its age, and the reason where there is one. The box keeps its colour, which says whether the area was read now.
 */
function areaBox(state: State, name: string, area: Area): Item[] {
  const { x, y, width, height, reason, scale } = area;
  const its = LABELS.get(name);
  const known = its && said(state, its);
  const above = (text: string, tone: "good" | "bad" | "remembered"): Item => label(x, y - ((its?.fixed ?? 0) + 14 * (its?.lines ?? 1) * state.text_size) * scale, text, tone, 10 * state.text_size * scale);
  const box = outline(x, y, width, height, reason === "" ? "good" : "bad");
  if (known) {
    const old = `${known.words}, ${age(state.time, known.readAt)}`;
    return [box, reason !== "" ? above(`${old} (${reason})`, "remembered") : known.isCurrent ? above(known.words, "good") : above(old, "remembered")];
  }
  if (reason !== "") return [box, above(reason, "bad")];
  return name === "gain_lines" ? [box, ...gains(state, area)] : [box];
}

/** A box around each area that is read, and what was read there. */
export function boxes(state: State): Group[] {
  const named = new Set(state.unread.filter(({ reader, place }) => isItemValue(reader) && drawable(place)).map(({ reader }) => reader));
  // "not_needed": LeafPeek did not read it, only before the first picture after the Debugger was turned on. Each item, and each part that does not read, has an outline of its own
  const isOwn = ([name, { reason }]: [string, Area]): boolean => reason !== "not_needed" && !(isItemValue(name) && reason === "") && !SAME_PLACE.has(name) && !named.has(name);
  return Object.entries(state.areas).filter(isOwn).map(([name, area]) => ({ name: groupOf(name), items: areaBox(state, name, area) }));
}

/** The stats and slots of equipment that `descriptions` gives without them, since a name or a word did not read. Only what was read in the newest picture. */
export function numbers(state: State): Item[] {
  const { descriptions, equipment_numbers: numbers } = state.values;
  if (!numbers?.visible || !isCurrent(state, numbers)) return [];
  const told = descriptions?.visible && isCurrent(state, descriptions) ? descriptions.value : [];
  return numbers.value.flatMap((item, at) => {
    const stats = field(item, "stats");
    if (!stats || filled(field(told[at], "equipment"))) return [];
    return [row(`${whose(at)}: ${field(item, "name") || "name not read"}, ${field(item, "type") || "Type not read"}, ${shown(field(item, "enhancements"))} enhancements left`, "good"), ...stats.map(statLine)];
  });
}
