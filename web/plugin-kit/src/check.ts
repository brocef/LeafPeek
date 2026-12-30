// Whether LeafPeek would take a drawing, for the kit's function for tests. The judge is LeafPeek itself (rust/types/src/ui/check.rs), and the shared cases in tests/ui_parts/ hold the two together.
//
// What each field may hold comes from rust/types/src/ui/elements.json, by described.ts. The rules between fields are written here, as they are there: each has a case in tests/ui_parts/refused.json.
import { DESCRIBED } from "./described.js";
import { LIMITS } from "./limits.js";
import type { Draw } from "./protocol.js";
import { entryOf } from "./place.js";
import { roomOf } from "./room.js";
import { kindOf } from "./words.js";
import { bytes, isFields, written } from "./written.js";

export interface Field {
  holds: string;
  /** Of which words, of which object, or of what the entries of a list are. */
  of?: string;
  count?: number;
  least?: number;
  most?: number;
  above?: number;
  or_null?: boolean;
  needed?: boolean;
  /** One of those of which a value has one. */
  figure?: boolean;
}

export interface Element {
  fields?: Readonly<Record<string, Field>>;
  either?: readonly string[];
  numbers?: readonly string[];
}

export interface Described {
  parts: Readonly<Record<string, Element>>;
  objects: Readonly<Record<string, Element>>;
  shapes: Readonly<Record<string, Element>>;
  words: Readonly<Record<string, readonly string[]>>;
  old: Readonly<Record<string, string>>;
}

type Fields = Record<string, unknown>;

/** Bytes of a whole message: `LONGEST` in rust/host/src/plugins/mod.rs. */
const LONGEST_MESSAGE = 1_000_000;

/** Why a drawing is refused. */
class Wrong extends Error {}

function wrong(place: string, what: string): never {
  throw new Wrong(place ? `${place}: ${what}` : what);
}

const has = (fields: Fields, name: string): boolean => Object.hasOwn(fields, name);
const list = (names: Iterable<string>): string => [...names].join(", ");

function text(value: unknown, place: string, name: string, longest: number = LIMITS.one_text): string {
  if (typeof value !== "string") return wrong(place, `${name} is ${kindOf(value)}, not text${typeof value === "number" ? ". Write String(…) around it" : ""}`);
  if (/\p{Surrogate}/u.test(value)) wrong(place, `${name} has half a letter in it, as when an emoji is cut in two`);
  if ([...value].length > longest) wrong(place, `${name} has more than ${longest} letters`);
  return value;
}

function number(value: unknown, place: string, name: string, { least = -Infinity, most = Infinity, above = -Infinity }: Partial<Field> = {}, farthest: number = LIMITS.biggest): number {
  if (typeof value !== "number") return wrong(place, `${name} is ${kindOf(value)}, not a number`);
  if (!(Math.abs(value) <= farthest)) wrong(place, `${name} is farther than ${farthest} from 0`);
  if (value < least || value > most) wrong(place, `${name} is not ${least === -Infinity ? `at most ${most}` : most === Infinity ? `at least ${least}` : `from ${least} to ${most}`}`);
  if (value <= above) wrong(place, `${name} is not above ${above}`);
  return value;
}

function whole(value: unknown, place: string, name: string, limits: Partial<Field>): number {
  if (!Number.isInteger(number(value, place, name, limits))) wrong(place, `${name} is not a whole number`);
  return value as number;
}

const entriesOf = (value: unknown, place: string, name: string): unknown[] => (Array.isArray(value) ? value : wrong(place, `${name} is ${kindOf(value)}, not a list`));

/** The fields of an object that has what it needs and nothing unknown. */
function known(value: unknown, element: Element, place: string, own: string[] = []): Fields {
  if (!isFields(value)) return wrong(place, `it is ${kindOf(value)}, not an object`);
  const fields = element.fields ?? {};
  const all = [...own, ...Object.keys(fields)];
  const strange = Object.keys(value).find((name) => !all.includes(name));
  if (strange !== undefined) wrong(place, `it has a field "${strange}", which is not known here. Known are ${list(all)}`);
  const missing = Object.keys(fields).find((name) => fields[name].needed && !has(value, name));
  if (missing !== undefined) wrong(place, `it has no ${missing}. A field that is undefined counts as missing, such as one from a value that was not read yet`);
  return value;
}

/** A list of numbers of fixed length, such as a point of a chart. */
function numbers(value: unknown, place: string, count: number): number[] {
  if (!Array.isArray(value) || value.length !== count) return wrong(place, `it is not a list of ${count} numbers`);
  return value.map((one) => number(one, place, "a number in it"));
}

function field(value: unknown, its: Field, place: string, name: string, depth: number): void {
  if (its.or_null && value === null) return;
  const inside = `${place}, ${name}`;
  switch (its.holds) {
    case "text": return void text(value, place, name);
    case "button text": return void text(value, place, name, LIMITS.button_text);
    case "id": return void text(value, place, name, LIMITS.one_id);
    case "truth": return void (typeof value === "boolean" || wrong(place, `${name} is ${kindOf(value)}, not true or false`));
    case "number": return void number(value, place, name, its);
    case "place": return void number(value, place, name, its, LIMITS.farthest);
    case "whole": return void whole(value, place, name, its);
    case "word": {
      const words = DESCRIBED.words[its.of ?? ""];
      return void (words.includes(value as string) || wrong(place, `${name} is none of ${list(words)}`));
    }
    case "exactly": return void (value === its.of || wrong(place, `${name} is not "${its.of}"`));
    case "colour": return void ((typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value)) || wrong(place, `${name} does not look like #00ff00`));
    case "numbers": return void numbers(value, inside, its.count ?? 0);
    case "object": return void object(value, its.of ?? "", inside, depth);
    case "value": return valueOf(value, inside, false);
    case "item": return void (typeof value === "string" ? text(value, place, name) : whole(value, place, name, { least: 1 }));
    case "list": {
      const all = entriesOf(value, place, name);
      const { least = 0, most = Infinity } = its;
      if (all.length < least || all.length > most) wrong(place, `${name} has ${all.length} entries, and not ${least} to ${most}`);
      for (const [at, one] of all.entries()) entry(one, its.of ?? "", entryOf(inside, at), depth);
      return;
    }
    default: throw new Error(`the kit's check does not know the kind "${its.holds}" of rust/types/src/ui/elements.json`);
  }
}

function entry(one: unknown, of: string, place: string, depth: number): void {
  if (of === "text") text(one, place, "it");
  else if (of === "number") number(one, place, "it");
  else if (of === "cell") valueOf(one, place, true);
  else if (of === "part") part(one, place, depth + 1);
  else object(one, of, place, depth);
}

function fieldsOf(value: Fields, element: Element, place: string, depth: number): void {
  for (const [name, its] of Object.entries(element.fields ?? {})) if (has(value, name)) field(value[name], its, place, name, depth);
  if (has(value, "strength") && !DESCRIBED.words.with_strength.includes(value.tone as string)) wrong(place, "a strength is only for the tones good and bad");
}

function object(value: unknown, of: string, place: string, depth: number): void {
  let element = DESCRIBED.objects[of];
  if (element.numbers) {
    const [, low, high] = numbers(value, place, element.numbers.length);
    if (low > high) wrong(place, "its low is above its high");
    return;
  }
  if (element.either) {
    if (!isFields(value)) wrong(place, `it is ${kindOf(value)}, not an object`);
    element = DESCRIBED.objects[formOf(of, element.either, value as Fields, place)];
  }
  const fields = known(value, element, place);
  fieldsOf(fields, element, place, depth);
  if (of === "clip" && (fields.low as number) > (fields.high as number)) wrong(place, "low is above high");
}

/** Which of two forms of the same thing it is. */
function formOf(of: string, either: readonly string[], value: Fields, place: string): string {
  if (of === "piece") return has(value, "button") ? "button_piece" : "text_piece";
  return either.find((form) => DESCRIBED.objects[form].fields?.panel?.of === value.panel) ?? wrong(place, "a shape cannot follow this panel");
}

/** A table's cell, a pair's right side or a stat's figure. */
function valueOf(value: unknown, place: string, inCell: boolean): void {
  if (typeof value === "string") return void text(value, place, "it");
  const element = DESCRIBED.objects.value;
  if (!isFields(value)) wrong(place, `it is ${kindOf(value)}. A value is a text, or an object such as { number: 5 }`);
  const fields = known(value, element, place);
  const figures = Object.entries(element.fields ?? {}).filter(([, its]) => its.figure).map(([name]) => name);
  const its = figures.filter((name) => has(fields, name));
  if (its.length > 1) wrong(place, `it has ${its.join(" and ")}, and can have only one of ${list(figures)}`);
  if (its.length === 0 && !has(fields, "spark")) wrong(place, `it has none of ${list(figures)} and spark. A field that is undefined counts as missing, such as one from a value that was not read yet`);
  fieldsOf(fields, element, place, 0);
  const beside = (name: string, others: string[]): void => { if (has(fields, name) && !others.some((other) => has(fields, other))) wrong(place, `${name} stands only beside ${others.join(" or ")}`); };
  beside("decimals", ["number"]);
  beside("approx", ["price", "price_range"]);
  beside("time_form", ["time"]);
  beside("item", ["text", "button"]);
  if (has(fields, "item") && !inCell) wrong(place, "an item stands only in a table's cell");
  if (has(fields, "price_range")) {
    const [low, high] = fields.price_range as number[];
    if (low < 0 || low > high) wrong(place, "price_range is not 0 ≤ low ≤ high");
  }
}

function part(value: unknown, place: string, depth: number): void {
  if (!isFields(value)) return wrong(place, `it is ${kindOf(value)}, not a part`);
  if (!has(value, "type")) wrong(place, `it has no type, which is one of ${list(Object.keys(DESCRIBED.parts))}`);
  const kind = value.type as string;
  if (typeof kind !== "string" || !Object.hasOwn(DESCRIBED.parts, kind)) wrong(place, `its type is none of ${list(Object.keys(DESCRIBED.parts))}`);
  const here = `${place}, ${kind}`;
  if (depth > LIMITS.deepest) wrong(here, `parts stand more than ${LIMITS.deepest} deep in each other`);
  const element = DESCRIBED.parts[kind];
  fieldsOf(known(value, element, here, ["type"]), element, here, depth);
  if (kind === "table") table(value, here);
  if (kind === "chart" && has(value, "range")) {
    const last = Math.max(0, ((value.ranges as unknown[] | undefined)?.length ?? 0) - 1);
    if ((value.range as number) > last) wrong(here, `range is not from 0 to ${last}, the number of one of its ranges`);
  }
  if (kind === "chips" && has(value, "chosen") && !(value.choices as Fields[]).some(({ id }) => id === value.chosen)) wrong(here, "chosen is not one of the choices' ids");
}

function table(fields: Fields, place: string): void {
  const [columns, rows] = [fields.columns as unknown[], fields.rows as { cells: unknown[] }[]];
  for (const [at, { cells }] of rows.entries()) if (cells.length !== columns.length) wrong(`${place}, row ${at + 1}`, `it has ${cells.length} cells, and the table ${columns.length} columns`);
  if (has(fields, "sort") && (fields.sort as { column: number }).column >= columns.length) wrong(`${place}, sort`, "column is none of the table's, which are counted from 0");
  const paged = ["id", "total", "offset"].filter((name) => has(fields, name));
  if (paged.length > 0 && paged.length < 3) wrong(place, `it has ${paged.join(" and ")}: a paged table needs id, total and offset together`);
  if (paged.length === 3 && (fields.offset as number) + rows.length > (fields.total as number)) wrong(place, "its offset and the rows sent are together more than its total");
}

function shape(value: unknown, place: string): void {
  if (!isFields(value)) return wrong(place, `it is ${kindOf(value)}, not a shape`);
  const kind = value.shape as string;
  const all = Object.keys(DESCRIBED.shapes);
  if (typeof kind === "string" && Object.hasOwn(DESCRIBED.old, kind)) wrong(place, `it is of a form from before there were parts, which the kit does not have. Draw "${DESCRIBED.old[kind]}"`);
  if (typeof kind !== "string" || !all.includes(kind)) wrong(place, `its shape is none of ${list(all)}`);
  const here = `${place}, ${kind}`;
  const element = DESCRIBED.shapes[kind];
  fieldsOf(known(value, element, here, ["shape"]), element, here, 0);
  if (has(value, "tone") && (has(value, "colour") || has(value, "background"))) wrong(here, "it has both a tone and a colour: give one");
  if (has(value, "background") && value.style !== "chip") wrong(here, `a background is only for a label with the style "chip"`);
}

/** What stands at the top of the list, without the groups that it belongs to. */
function withoutGroups(value: unknown, place: string, groups: readonly string[] | undefined): unknown {
  if (!isFields(value) || !has(value, "when")) return value;
  const { when, ...rest } = value;
  if (!isFields(when) || Object.keys(when).length === 0) return wrong(place, "its when does not name a group");
  for (const [name, shown] of Object.entries(when)) {
    if (groups && !groups.includes(name)) wrong(place, `its when names a group that the manifest does not declare under "groups"`);
    if (typeof shown !== "boolean") wrong(place, "a group in its when is neither true nor false");
  }
  return rest;
}

function explained(all: NonNullable<Draw["explains"]>, parts: number): void {
  for (const [at, { at: part, of }] of all.entries()) {
    const place = `explains ${at + 1}`;
    if (part >= parts) wrong(place, "its part is not there");
    for (const one of entriesOf(of, place, "its list")) {
      if (!Array.isArray(one) || (one.length !== 3 && one.length !== 4)) return wrong(place, "an entry is neither one of state.unread nor [reader, part, code]");
      for (const word of one.slice(0, 3)) text(word, place, "a reader, part or code");
      if (one.length < 4) continue;
      if (!isFields(one[3])) return wrong(place, "the facts of an entry are not an object");
      for (const [name, fact] of Object.entries(one[3])) {
        text(name, place, "a fact's name");
        if (typeof fact === "string") text(fact, place, "a fact");
        else if (!Number.isInteger(fact)) wrong(place, "a fact is neither a text nor a whole number");
      }
    }
  }
}

/** What a plugin gives as it likes, held to what LeafPeek takes of it. */
function given(value: unknown, called: string, tooMuch: string): void {
  // JSON.stringify writes half a letter as \udXXX, and another half beside it would be a whole one
  if (/(?:^|[^\\])(?:\\\\)*\\ud[89a-f]/.test(JSON.stringify(value))) wrong("", `its ${called} has half a letter in it, as when an emoji is cut in two`);
  if (bytes(written(value, ", ", ": ", true)) > LIMITS.data) wrong("", `${tooMuch}: more than ${LIMITS.data} bytes`);
}

function limits({ shapes, panel, web_panel, overview, explains, data, report }: Draw): void {
  const pages = [web_panel, overview].map((parts) => ({ shapes: [], parts: parts ?? [], explains: [] }));
  const rooms = [{ shapes, parts: panel, explains: explains ?? [] }, ...pages].map(roomOf);
  const called = { shapes: "shapes", entries: "panel entries", points: "chart points", letters: "letters", ids: "ids", buttons: "buttons in rows" };
  for (const [name, what] of Object.entries(called) as [keyof typeof called, string][]) {
    const found = rooms.reduce((sum, room) => sum + room[name], 0);
    if (found > LIMITS[name]) wrong("", `too much to draw: ${found} ${what}, and at most ${LIMITS[name]} are allowed. leafpeek.room says how many a list has`);
  }
  given(data ?? null, "data", "too much data");
  given(report ?? null, "report", "too large a report");
}

/** Why LeafPeek would refuse this drawing, or undefined. `groups`: those that the manifest declares; undefined where it is not known. */
export function refusalOf(drawing: Draw, groups?: readonly string[]): string | undefined {
  try {
    if (bytes(JSON.stringify(drawing)) >= LONGEST_MESSAGE) wrong("", "the drawing was too long: with its data it is more than 1 MB");
    for (const [at, one] of entriesOf(drawing.shapes, "", "the shapes").entries()) shape(withoutGroups(one, `shape ${at + 1}`, groups), `shape ${at + 1}`);
    for (const [at, one] of entriesOf(drawing.panel, "", "the panel").entries()) part(withoutGroups(one, `panel ${at + 1}`, groups), `panel ${at + 1}`, 1);
    explained(entriesOf(drawing.explains ?? [], "", "explains") as NonNullable<Draw["explains"]>, drawing.panel.length);
    for (const [name, all] of [["web panel", drawing.web_panel], ["overview", drawing.overview]] as const) for (const [at, one] of entriesOf(all ?? [], "", `the ${name}`).entries()) part(one, `${name} ${at + 1}`, 1);
    limits(drawing);
  } catch (error) {
    if (error instanceof Wrong) return error.message;
    throw error;
  }
  return undefined;
}
