// From what a plugin gives to draw to what LeafPeek takes. Each function in it is taken out, and is known by the id of its element from then on.
//
// What is said of a mistake names its place, and never an id or a text of the drawing: it goes into the plugin's log, and may be another player's name (docs/plugins.md, "What a log may keep").
import { DESCRIBED } from "./described.js";
import type { Part, Shape } from "./elements.js";
import type { Told, Unread } from "./messages.js";
import { isBehind } from "./missing.js";
import { entryOf } from "./place.js";
import { kindOf } from "./words.js";

type Fields = Record<string, unknown>;
type Does = (given: string | number | undefined) => unknown;

/** What the player can do with an element: the name of the message that then comes. */
export type Use = "click" | "input" | "page";

interface Used {
  use: Use;
  /** Missing where the plugin gave only an id. */
  does?: Does;
  ofChoice?: boolean;
  /** Where the element stands, for an error. */
  place: string;
}

/** By an element's id. */
export type Uses = Map<string, Used>;

/** What has to be known of the plugin that draws. */
export interface Drawer {
  /** Whether it takes a click on what has an id and no function. */
  clicked: boolean;
  /** The list is only counted, for `room`. So nothing in it needs a function yet. */
  counts?: boolean;
  /** Why a time cannot be one in seconds since 1970, or undefined. */
  noDate(time: number): string | undefined;
}
const ANYBODY: Drawer = { clicked: true, counts: true, noDate: () => undefined };

export interface Collected {
  shapes: Shape[];
  parts: Part[];
  explains: { at: number; of: Told[] }[];
  uses: Uses;
}

/** The facts by which LeafPeek's own sentences tell one part from another, by the reader (docs/plugins.md, "In another language"). */
const NAMED: Readonly<Record<string, readonly string[]>> = { descriptions: ["box", "stat", "need"], player_shop: ["row"] };

/** The lists inside of an element in which an entry can be left out, as at the top: `shop && { … }`. */
const WITH_GAPS = ["pieces", "parts", "detail"];

function told(one: Unread | Told): Told {
  if (Array.isArray(one)) return one;
  const facts = Object.fromEntries(Object.entries(one.facts).filter(([name]) => NAMED[one.reader]?.includes(name)));
  return Object.keys(facts).length > 0 ? [one.reader, one.part, one.code, facts] : [one.reader, one.part, one.code];
}

const twice = (one: string, other: string): Error =>
  new Error(`${one} and ${other} have the same id. Give each an "id" of its own; a button without one has its text as its id`);

function add(uses: Uses, id: unknown, how: Used): void {
  if (typeof id !== "string") return; // LeafPeek refuses it, and says where
  const other = uses.get(id);
  if (other) throw twice(other.place, how.place);
  uses.set(id, how);
}

/** Where in a drawing a value stands. */
interface Inside {
  /** Where the functions in it go. Nowhere for chips, whose choices are done with them. */
  uses?: Uses;
  /** The field that holds it. */
  field: string;
  drawer: Drawer;
}

/** The function of a field that has to hold one if it is there. */
function functionIn(fields: Fields, name: "action" | "page", place: string): Does | undefined {
  if (!(name in fields)) return undefined;
  const given = fields[name];
  if (typeof given === "function") return given as Does;
  const [is, example] = [given === undefined ? "undefined" : given === null ? "null" : "not a function", name === "page" ? "(offset) => show(offset)" : "() => remove(row)"];
  throw new TypeError(`${place}: its "${name}" is ${is}. Give the function itself, \`${name}: ${example}\`, and not \`${name}: ${example.split("=> ")[1]}\`, which calls it while the plugin draws`);
}

/** What the player can do with an element, or undefined. */
function useOf(element: Fields, field: string): Use | undefined {
  if (element.type === "table") return "page";
  if (element.type === "input") return "input";
  if (element.type !== undefined || element.shape !== undefined) return element.type === "chips" ? "click" : undefined;
  return field === "button" || field === "rows" || (field === "pieces" && "button" in element) ? "click" : undefined;
}

/** An element in words, for an error. What it says it is counts only where it is something: any other text can be a name. */
function nameOf({ type, shape }: Fields, field: string): string {
  if (typeof type === "string" && Object.hasOwn(DESCRIBED.parts, type)) return `a ${type}`;
  if (typeof shape === "string" && Object.hasOwn(DESCRIBED.shapes, shape)) return shape === "outline" ? "an outline" : `a ${shape}`;
  return field === "pieces" ? "a text" : "this";
}

/** An element without its function, and with an id if it has one to call. Beside it where the functions inside of it go. */
function withoutFunction(given: Fields, place: string, { uses, field, drawer }: Inside & { uses: Uses }): [Fields, Uses?] {
  const { action: _action, page: _page, ...rest } = given;
  const use = useOf(rest, field);
  if (use === "page" && "action" in given) throw new TypeError(`${place}: a table has a "page" to call, and its rows an "action"`);
  if (use !== "page" && "page" in given) throw new TypeError(`${place}: only a table has a "page" to call`);
  if (use === undefined) {
    if ("action" in given) throw new TypeError(`${place}: ${nameOf(rest, field)} cannot be clicked. An "action" stands beside the text of a button, in a table's row, or in chips or an input`);
    return [rest, uses];
  }
  const does = functionIn(given, use === "page" ? "page" : "action", place);
  // Typed text and the page of a table come to these functions alone
  if (use === "input" && !does && !drawer.counts) throw new TypeError(`${place}: an input needs an "action", which gets what was typed: \`action: (text) => search(text)\``);
  if (use === "page" && !does && !drawer.counts && rest.id !== undefined) throw new TypeError(`${place}: a table with an id needs a "page", which gets the row from which the player wants to see it: \`page: (offset) => show(offset)\``);
  if (rest.type === "chips") {
    const choices: unknown[] = Array.isArray(rest.choices) ? rest.choices : [];
    if (!does && choices.length > 0 && !drawer.clicked) throw new TypeError(`${place}: ${UNHEARD}`);
    for (const [at, choice] of choices.entries()) add(uses, (choice as Fields | null | undefined)?.id, { use, does, ofChoice: true, place: `${place}, choice ${at + 1}` });
    return [rest];
  }
  if (does && rest.id === undefined) {
    const text = rest.button ?? rest.text;
    if (use !== "click" || typeof text !== "string") throw new TypeError(`${place} has a function to call, and needs an id for it`);
    rest.id = text;
  }
  // A row that opens its details can have an id for that alone
  if (!does && use === "click" && rest.id !== undefined && rest.detail === undefined && !drawer.clicked) throw new TypeError(`${place}: ${UNHEARD}`);
  add(uses, rest.id, { use, does, place });
  return [rest, uses];
}

const UNHEARD = `a click on it would go nowhere. Give it an "action", or the plugin a function for all clicks, with leafpeek.clicked`;

/** The times of an element have to be in seconds since 1970: LeafPeek writes them as dates. */
function lookAtTimes(element: Fields, place: string, noDate: Drawer["noDate"]): void {
  const look = (time: unknown, where: string): void => {
    const why = typeof time === "number" && Number.isFinite(time) ? noDate(time) : undefined;
    if (why !== undefined) throw new RangeError(`${where} ${why}`);
  };
  look(element.time, `${place}, time`);
  if (element.type !== "chart") return;
  look(element.end, `${place}, end`);
  const listOf = (given: unknown): unknown[] => (Array.isArray(given) ? given : []);
  const points = (of: unknown, where: string): void => {
    for (const [at, point] of listOf((of as Fields | null | undefined)?.points).entries()) if (Array.isArray(point)) look(point[0], entryOf(`${where}, points`, at));
  };
  for (const [at, series] of listOf(element.series).entries()) points(series, `${place}, ${entryOf("series", at)}`);
  points(element.band, `${place}, band`);
}

const isList = (place: string): TypeError => new TypeError(`${place} is a list. Write ... before it, so that its entries stand here themselves: [...rows.map(row)]`);

/** A list of an element without its gaps. The places are counted as the plugin wrote them. */
function withoutGaps(given: unknown[], place: string, inside: Inside): unknown[] {
  return given.flatMap((one, at) => {
    if (!one) return [];
    if (Array.isArray(one)) throw isList(entryOf(place, at));
    return [plain(one, entryOf(place, at), inside)];
  });
}

/** All that LeafPeek's elements call a field. */
const FIELD_NAMES = new Set([...Object.values(DESCRIBED.parts), ...Object.values(DESCRIBED.objects), ...Object.values(DESCRIBED.shapes)].flatMap(({ fields = {} }) => Object.keys(fields)).concat("type", "shape", "when", "explains"));

/**
 * What JSON can hold, or an error that says where something else is. With `inside` it is a part of a drawing.
 *
 * Without, it is a plugin's data. A name in those can be another player's, so an error counts the fields and does not say their names. It is the same with the groups in a drawing's `when`, and with a field of a
 * drawing that no element of LeafPeek's has.
 */
export function plain(value: unknown, place: string, inside?: Inside): unknown {
  if (value === null || typeof value === "string" || typeof value === "boolean") return value;
  // JSON would write null for it, and LeafPeek refuse the drawing for that
  if (typeof value === "number" && !Number.isFinite(value)) throw new TypeError(`${place} is ${value}`);
  if (typeof value === "number") return value;
  if (typeof value !== "object") throw new TypeError(`${place} is ${kindOf(value)}`);
  if (Array.isArray(value)) return Array.from(value, (one, at) => plain(one, entryOf(place, at), inside));
  if (typeof (value as { then?: unknown }).then === "function") throw new TypeError(`${place} is a promise: a plugin has to give it at once`);
  const kind: unknown = Object.getPrototypeOf(value);
  if (kind !== null && !isBehind(kind as object) && Object.getPrototypeOf(kind) !== null) throw new TypeError(`${place} is a ${(kind as object).constructor?.name}, and not a plain object`);
  const uses = inside?.field === "when" ? undefined : inside?.uses;
  const [fields, within] = inside && uses ? withoutFunction({ ...value } as Fields, place, { ...inside, uses }) : [value as Fields];
  if (inside) lookAtTimes(fields, place, inside.drawer.noDate);
  const entries = Object.entries(fields).map(([name, one], at): [string, unknown] => {
    if (one === undefined) return [name, one];
    const its = `${place}, ${!inside ? `field ${at + 1}` : inside.field === "when" ? `group ${at + 1}` : FIELD_NAMES.has(name) ? name : `field ${Object.keys(value).indexOf(name) + 1}`}`;
    const deeper = inside && { uses: within, field: name, drawer: inside.drawer };
    return [name, deeper?.uses && WITH_GAPS.includes(name) && Array.isArray(one) ? withoutGaps(one, its, deeper) : plain(one, its, deeper)];
  });
  return Object.fromEntries(entries.filter(([, one]) => one !== undefined));
}

/** A list of parts and shapes as LeafPeek takes it. `from`: the function that gave it. */
export function collected(given: unknown, from: string, drawer = ANYBODY): Collected {
  if (given instanceof Promise) throw new TypeError(`${from} gave a promise: it has to give its list at once`);
  if (!Array.isArray(given)) throw new TypeError(`${from} gave no list of parts and shapes`);
  const found: Collected = { shapes: [], parts: [], explains: [], uses: new Map() };
  for (const [at, item] of given.entries()) {
    if (!item) continue;
    const place = `item ${at + 1} of ${from}`;
    if (typeof item !== "object") throw new TypeError(`${place} is neither a part nor a shape`);
    if (Array.isArray(item)) throw isList(place);
    const { explains, ...rest } = item as Fields & { explains?: (Unread | Told)[] };
    if (rest.type === undefined && rest.shape === undefined) throw new TypeError(`${place} has neither a "type", as a part has, nor a "shape"`);
    const element = plain(rest, place, { uses: found.uses, field: "", drawer });
    if ("shape" in rest) {
      if (explains) throw new TypeError(`${place}: a shape has no "explains"`);
      found.shapes.push(element as Shape);
      continue;
    }
    if (explains && explains.length > 0) {
      const once = new Map(explains.map((one) => [JSON.stringify(told(one)), told(one)]));
      found.explains.push({ at: found.parts.length, of: [...once.values()] });
    }
    found.parts.push(element as Part);
  }
  return found;
}

/** The parts of a list for web pages, which holds nothing else. */
export function partsOf(given: unknown, from: string, drawer: Drawer): Pick<Collected, "parts" | "uses"> {
  const { shapes, parts, explains, uses } = collected(given, from, drawer);
  if (shapes.length > 0) throw new TypeError(`${from} gave a shape, and only draw can`);
  if (explains.length > 0) throw new TypeError(`${from} gave a part with "explains", and only draw can`);
  return { parts, uses };
}

/** Both together. An id may be in both only where `repeats` says so and it does the same there: what the player uses comes back with the id alone. */
export function joined(uses: Uses, more: Uses, repeats: boolean): Uses {
  const all = new Map(uses);
  for (const [id, how] of more) {
    const other = uses.get(id);
    if (other && !repeats) throw twice(other.place, how.place);
    if (other && (other.use !== how.use || other.does !== how.does || other.ofChoice !== how.ofChoice)) {
      throw new Error(`${how.place} does something else than ${other.place}, which has the same id. Give both the same function, made once, or each an "id" of its own`);
    }
    all.set(id, how);
  }
  return all;
}
