// From what a plugin gives to draw to what LeafPeek takes. Each function in it is taken out, and is known by the id of its element from then on.
import type { Part, Shape } from "./elements.js";
import type { Told, Unread } from "./messages.js";

type Fields = Record<string, unknown>;
type Does = (given: string | number | undefined) => unknown;

/** What the player can do with an element: the name of the message that then comes. */
export type Use = "click" | "input" | "page";

/** By an element's id. `does` is missing where the plugin gave only an id. */
export type Uses = Map<string, { use: Use; does?: Does; ofChoice?: boolean }>;

export interface Collected {
  shapes: Shape[];
  parts: Part[];
  explains: { at: number; of: Told[] }[];
  uses: Uses;
}

/** The facts by which LeafPeek's own sentences tell one part from another, by the reader (docs/plugins.md, "In another language"). */
const NAMED: Readonly<Record<string, readonly string[]>> = { descriptions: ["box", "stat", "need"], player_shop: ["row"] };

function told(one: Unread | Told): Told {
  if (Array.isArray(one)) return one;
  const facts = Object.fromEntries(Object.entries(one.facts).filter(([name]) => NAMED[one.reader]?.includes(name)));
  return Object.keys(facts).length > 0 ? [one.reader, one.part, one.code, facts] : [one.reader, one.part, one.code];
}

function add(uses: Uses, id: unknown, how: { use: Use; does?: Does; ofChoice?: boolean }): void {
  if (typeof id !== "string") return; // LeafPeek refuses it, and says where
  if (uses.has(id)) throw new Error(`two things have the id "${id}"`);
  uses.set(id, how);
}

/** An element without its function, and with an id if it has one to call. Beside it where the functions inside of it go: nowhere for chips, whose choices are done here. */
function withoutFunction({ action, page, ...rest }: Fields, place: string, uses: Uses): [Fields, Uses?] {
  const use = rest.type === "table" ? "page" : rest.type === "input" ? "input" : "click";
  const [given, other] = use === "page" ? [page, action] : [action, page];
  if (other !== undefined) throw new TypeError(use === "page" ? `${place}: a table has a "page" to call, and its rows an "action"` : `${place}: only a table has a "page" to call`);
  if (given !== undefined && given !== null && typeof given !== "function") throw new TypeError(`${place}: what it has to call is not a function`);
  const does = (given ?? undefined) as Does | undefined;
  if (rest.type === "chips") {
    for (const choice of Array.isArray(rest.choices) ? rest.choices : []) add(uses, choice?.id, { use, does, ofChoice: true });
    return [rest];
  }
  if (does && rest.id === undefined) {
    const text = rest.button ?? rest.text;
    if (use !== "click" || typeof text !== "string") throw new TypeError(`${place} has a function to call, and needs an id for it`);
    rest.id = text;
  }
  add(uses, rest.id, { use, does });
  return [rest, uses];
}

/** What JSON can hold, or an error that says where something else is. With `uses` it is a part of a drawing, whose functions go there. */
export function plain(value: unknown, place: string, uses?: Uses): unknown {
  if (value === null || typeof value === "string" || typeof value === "boolean") return value;
  // JSON would write null for it, and LeafPeek refuse the drawing for that
  if (typeof value === "number" && !Number.isFinite(value)) throw new TypeError(`${place} is ${value}`);
  if (typeof value === "number") return value;
  if (typeof value !== "object") throw new TypeError(`${place} is ${value === undefined ? "undefined" : `a ${typeof value}`}`);
  if (Array.isArray(value)) return Array.from(value, (one, at) => plain(one, `${place} ${at + 1}`, uses));
  const kind: unknown = Object.getPrototypeOf(value);
  if (kind !== null && Object.getPrototypeOf(kind) !== null) throw new TypeError(`${place} is a ${value.constructor?.name}, and not a plain object`);
  const [fields, inside] = uses ? withoutFunction(value as Fields, place, uses) : [value];
  return Object.fromEntries(Object.entries(fields).flatMap(([name, one]) => (one === undefined ? [] : [[name, plain(one, `${place}, ${name}`, inside)]])));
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
    if (other && !repeats) throw new Error(`two things have the id "${id}"`);
    if (other && (other.use !== how.use || other.does !== how.does || other.ofChoice !== how.ofChoice)) {
      throw new Error(`the id "${id}" would do something else here than elsewhere in the plugin: give both the same function, made once`);
    }
    all.set(id, how);
  }
  return all;
}
