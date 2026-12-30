// From what a plugin gives to draw to what LeafPeek takes. Each function in it is taken out, and is known by the id of its element from then on.
//
// What is said of a mistake names its place, and never an id or a text of the drawing: it goes into the plugin's log, and may be another player's name (docs/plugins.md, "What a log may keep").
import type { Part, Shape } from "./elements.js";
import type { Told, Unread } from "./messages.js";
import { entryOf } from "./place.js";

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

/** The function of a field that has to hold one if it is there. */
function functionIn(fields: Fields, name: "action" | "page", place: string): Does | undefined {
  if (!(name in fields)) return undefined;
  const given = fields[name];
  if (typeof given === "function") return given as Does;
  const [is, example] = [given === undefined ? "undefined" : given === null ? "null" : "not a function", name === "page" ? "(offset) => show(offset)" : "() => remove(row)"];
  throw new TypeError(`${place}: its "${name}" is ${is}. Give the function itself, \`${name}: ${example}\`, and not \`${name}: ${example.split("=> ")[1]}\`, which calls it while the plugin draws`);
}

/** An element without its function, and with an id if it has one to call. Beside it where the functions inside of it go: nowhere for chips, whose choices are done here. */
function withoutFunction(given: Fields, place: string, uses: Uses): [Fields, Uses?] {
  const { action: _action, page: _page, ...rest } = given;
  const use = rest.type === "table" ? "page" : rest.type === "input" ? "input" : "click";
  const [name, other] = use === "page" ? (["page", "action"] as const) : (["action", "page"] as const);
  if (other in given) throw new TypeError(use === "page" ? `${place}: a table has a "page" to call, and its rows an "action"` : `${place}: only a table has a "page" to call`);
  const does = functionIn(given, name, place);
  if (rest.type === "chips") {
    for (const [at, choice] of (Array.isArray(rest.choices) ? rest.choices : []).entries()) add(uses, choice?.id, { use, does, ofChoice: true, place: `${place}, choice ${at + 1}` });
    return [rest];
  }
  if (does && rest.id === undefined) {
    const text = rest.button ?? rest.text;
    if (use !== "click" || typeof text !== "string") throw new TypeError(`${place} has a function to call, and needs an id for it`);
    rest.id = text;
  }
  add(uses, rest.id, { use, does, place });
  return [rest, uses];
}

const isList = (place: string): TypeError => new TypeError(`${place} is a list. Write ... before it, so that its entries stand here themselves: [...rows.map(row)]`);

/** A list of an element without its gaps. The places are counted as the plugin wrote them. */
function withoutGaps(given: unknown[], place: string, uses: Uses): unknown[] {
  return given.flatMap((one, at) => {
    if (!one) return [];
    if (Array.isArray(one)) throw isList(entryOf(place, at));
    return [plain(one, entryOf(place, at), uses)];
  });
}

/**
 * What JSON can hold, or an error that says where something else is. With `uses` it is a part of a drawing, whose functions go there.
 *
 * Without, it is a plugin's data. The names in those can be other players', so an error counts them and does not say them.
 */
export function plain(value: unknown, place: string, uses?: Uses, ofDrawing = uses !== undefined): unknown {
  if (value === null || typeof value === "string" || typeof value === "boolean") return value;
  // JSON would write null for it, and LeafPeek refuse the drawing for that
  if (typeof value === "number" && !Number.isFinite(value)) throw new TypeError(`${place} is ${value}`);
  if (typeof value === "number") return value;
  if (typeof value !== "object") throw new TypeError(`${place} is ${value === undefined ? "undefined" : `a ${typeof value}`}`);
  if (Array.isArray(value)) return Array.from(value, (one, at) => plain(one, entryOf(place, at), uses, ofDrawing));
  if (typeof (value as { then?: unknown }).then === "function") throw new TypeError(`${place} is a promise: a plugin has to give it at once`);
  const kind: unknown = Object.getPrototypeOf(value);
  if (kind !== null && Object.getPrototypeOf(kind) !== null) throw new TypeError(`${place} is a ${value.constructor?.name}, and not a plain object`);
  const [fields, inside] = uses ? withoutFunction(value as Fields, place, uses) : [value];
  const entries = Object.entries(fields).map(([name, one], at): [string, unknown] => {
    if (one === undefined) return [name, one];
    const its = `${place}, ${ofDrawing ? name : `field ${at + 1}`}`;
    return [name, inside && WITH_GAPS.includes(name) && Array.isArray(one) ? withoutGaps(one, its, inside) : plain(one, its, inside, ofDrawing)];
  });
  return Object.fromEntries(entries.filter(([, one]) => one !== undefined));
}

/** A list of parts and shapes as LeafPeek takes it. `from`: the function that gave it. */
export function collected(given: unknown, from: string): Collected {
  if (given instanceof Promise) throw new TypeError(`${from} gave a promise: it has to give its list at once`);
  if (!Array.isArray(given)) throw new TypeError(`${from} gave no list of parts and shapes`);
  const found: Collected = { shapes: [], parts: [], explains: [], uses: new Map() };
  for (const [at, item] of given.entries()) {
    if (!item) continue;
    const place = `item ${at + 1} of ${from}`;
    if (typeof item !== "object") throw new TypeError(`${place} is neither a part nor a shape`);
    if (Array.isArray(item)) throw isList(place);
    if (item.type === undefined && item.shape === undefined) throw new TypeError(`${place} has neither a "type", as a part has, nor a "shape"`);
    const { explains, ...rest } = item as { explains?: (Unread | Told)[] };
    const element = plain(rest, place, found.uses);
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
export function partsOf(given: unknown, from: string): Pick<Collected, "parts" | "uses"> {
  const { shapes, parts, explains, uses } = collected(given, from);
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
