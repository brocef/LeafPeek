// What a manifest says, checked for the function for tests. LeafPeek's core is the judge (rust/host/src/plugins/package.rs), and these are its rules, in the same
// words: tests/plugin-manifests.json holds both to that. A change here is made there too.
import { noKind } from "./events.js";
import { KIT, type Manifest, OF_WINDOWS } from "./manifest.js";
import type { Settings } from "./messages.js";
import { PANELS } from "./panels.js";
import { TABLES } from "./tables.js";
import { kindOf, noSuch } from "./words.js";
import { readYaml } from "./yaml.js";

/** A setting as the manifest declares it. @internal */
export interface Declared {
  type: "text" | "integer" | "number" | "boolean";
  default: string | number | boolean;
  minimum?: number;
  maximum?: number;
  /** Only on the player's own computer. */
  local: boolean;
}

/** @internal */
export interface Known extends Manifest {
  groups: readonly string[];
  tables: readonly string[];
  settings: ReadonlyMap<string, Declared>;
  /** It keeps a database. */
  database: boolean;
}

type Fields = Record<string, unknown>;

/** @internal */
export const FIELDS = ["name", "title", "short_title", "version", "kit", "events", "reads", "tables", "on", "settings", "groups", "every_picture", "database"];
const OF_A_SETTING = ["type", "default", "description", "minimum", "maximum", "local"];
const TYPES = ["text", "integer", "number", "boolean"];
const CORE = "core"; // whose settings lie beside the plugins'
/** YAML reads these as true, false or nothing. */
const YAML_WORDS = ["y", "n", "yes", "no", "on", "off", "true", "false", "null"];
/** Letters, and how many groups and settings there can be: rust/types/src/ui/check/words.rs, and rust/host/src/plugins/package.rs for the settings. */
const [LONGEST_NAME, LONGEST_TITLE, SHORT_TITLE, LONGEST_GROUP, LONGEST_DESCRIPTION, MOST_GROUPS, MOST_SETTINGS, LONGEST_DEFAULT] = [40, 40, 16, 120, 200, 8, 200, 10_000];

const wrong = (what: string): Error => new Error(`the manifest: ${what}`);
const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);
const lettersOf = (text: string): number => [...text].length;

/** A list of names under this field, each looked at by `why`, which says what is wrong with it. */
function names(field: string, given: unknown, example: string, why: (name: string) => string | undefined): string[] {
  if (!Array.isArray(given) || !given.every((one) => typeof one === "string")) throw wrong(`its "${field}" has to be a list of names, such as ${example}`);
  for (const name of given as string[]) {
    const said = why(name);
    if (said !== undefined) throw wrong(`its "${field}": ${said}`);
  }
  return given as string[];
}

function knownFields(given: Fields, known: readonly string[], where: string): void {
  const strange = Object.keys(given).find((name) => !known.includes(name));
  if (strange !== undefined) throw wrong(`${where}${noSuch("field", strange, known, true)}`);
}

function truth(value: unknown, field: string, usual: boolean, where: string): boolean {
  if (value === undefined) return usual;
  if (typeof value !== "boolean") throw wrong(`${where}"${field}" has to be true or false`);
  return value;
}

/** The entries of `settings` or `groups`, each with what the core asks of all of them. */
function declarations(given: unknown, field: "settings" | "groups", known: readonly string[], longest: number): [name: string, its: Fields, where: string][] {
  if (given === undefined || given === null) return [];
  if (!isFields(given)) throw wrong(`its "${field}" has to be names, each with its declaration`);
  return Object.entries(given).map(([name, its]) => {
    const where = `under "${field}", ${name}: `;
    if (YAML_WORDS.includes(name.toLowerCase())) throw wrong(`${where}YAML reads this name as true, false or nothing`);
    if (!/^[a-z][a-z0-9_]*$/.test(name) || name.length > LONGEST_NAME) throw wrong(`${where}a name has lowercase letters, digits and _, starts with a letter, and has at most ${LONGEST_NAME} letters`);
    if (!isFields(its)) throw wrong(`${where}its declaration has to be names and values, as in {description: "…"}`);
    knownFields(its, known, where);
    const { description } = its;
    if (typeof description !== "string" || description.trim() === "") throw wrong(`${where}it needs a "description"`);
    if (description.trim().includes("\n") || lettersOf(description.trim()) > longest) throw wrong(`${where}its description has to be one line of at most ${longest} letters`);
    return [name, its, where];
  });
}

/** What a setting takes, in words. */
function takes({ type, minimum, maximum }: Omit<Declared, "default" | "local">): string {
  if (type === "text" || type === "boolean") return type === "text" ? "a text" : "true or false";
  const kind = type === "integer" ? "a whole number" : "a number";
  if (minimum !== undefined && maximum !== undefined) return `${kind} from ${minimum} to ${maximum}`;
  return minimum !== undefined ? `${kind} of at least ${minimum}` : maximum !== undefined ? `${kind} of at most ${maximum}` : kind;
}

function fits(value: unknown, { type, minimum = -Infinity, maximum = Infinity }: Omit<Declared, "default" | "local">): boolean {
  if (type === "text" || type === "boolean") return typeof value === (type === "text" ? "string" : "boolean");
  return typeof value === "number" && Number.isFinite(value) && (type === "number" || Number.isInteger(value)) && minimum <= value && value <= maximum;
}

function setting(name: string, its: Fields, where: string): Declared {
  if (name === "started" || name === "shown") throw wrong(`${where}LeafPeek keeps this name for itself`);
  const { type, default: usual, minimum, maximum } = its;
  if (typeof type !== "string" || !TYPES.includes(type)) throw wrong(`${where}its "type" has to be one of ${TYPES.join(", ")}${typeof type === "string" ? `, and not ${type}` : ""}`);
  const isKind = (value: unknown): boolean => (typeof value === "bigint" || (type === "number" && typeof value === "number")) && Number.isFinite(Number(value));
  for (const [limit, value] of Object.entries({ minimum, maximum })) {
    if (value === undefined) continue;
    if (type !== "integer" && type !== "number") throw wrong(`${where}only an integer or a number has a "${limit}"`);
    if (!isKind(value)) throw wrong(`${where}its "${limit}" has to be ${type === "integer" ? "a whole number" : "a number"}`);
  }
  // Compared as they are written, since a number of JavaScript holds no whole one of 17 digits exactly
  const written = { minimum: minimum as bigint | undefined, maximum: maximum as bigint | undefined, usual: usual as bigint };
  const limits = { type: type as Declared["type"], ...(minimum !== undefined && { minimum: Number(minimum) }), ...(maximum !== undefined && { maximum: Number(maximum) }) };
  if ((written.minimum ?? -Infinity) > (written.maximum ?? Infinity)) throw wrong(`${where}its "minimum" is above its "maximum"`);
  if (usual === undefined) throw wrong(`${where}it needs a "default"`);
  const isNumber = type === "integer" || type === "number";
  const isWithin = !isNumber || (isKind(usual) && (written.minimum ?? -Infinity) <= written.usual && written.usual <= (written.maximum ?? Infinity));
  const plain = isNumber && isWithin ? Number(usual) : usual;
  if (!isWithin || !fits(plain, limits)) throw wrong(`${where}its "default" has to be ${takes(limits)}`);
  if (typeof plain === "string" && lettersOf(plain) > LONGEST_DEFAULT) throw wrong(`${where}its "default" has to have at most ${LONGEST_DEFAULT} letters`);
  return { ...limits, default: plain as Declared["default"], local: truth(its.local, "local", false, where) };
}

/** Letters that leave nothing on the screen, as `LEAVE_NOTHING` in rust/types/src/ui/check/titles.rs. */
const LEAVES_NOTHING = /[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\u{1d159}\u{e0100}-\u{e01ef}]/gu;

/** Whether something of a title is seen, and nothing in it breaks the line or steers the writing: `is_title` there. */
const isTitle = (text: string): boolean => /^(?:[^\p{C}\p{Z}]| )*$/u.test(text) && text.replace(LEAVES_NOTHING, "").trim() !== "";
const unseen = (field: string): Error => wrong(`its "${field}" has to have letters that can be seen, and no line break or hidden sign, such as one that turns the writing direction`);

/** What a manifest's text says, or an error for what LeafPeek would not take. @internal */
export function declared(text: string): Known {
  const given: Fields = readYaml(text);
  if ("command" in given) throw wrong(`it has a "command", and LeafPeek starts a plugin with the kit itself`);
  knownFields(given, FIELDS, "");
  const { name, title, short_title, version, kit, events = [], reads, tables = [], every_picture, database } = given;
  if (typeof name !== "string" || !/^[a-z0-9_-]{1,40}$/.test(name)) throw wrong(`it needs a "name", of 1 to ${LONGEST_NAME} of the letters a to z, digits, _ and -`);
  if (name === CORE) throw wrong(`its "name" cannot be ${CORE}, which names the settings of LeafPeek's core`);
  // A plugin's settings, log and folder have its name
  if (OF_WINDOWS.test(name)) throw wrong(`its "name" cannot be ${name}, which Windows keeps for itself`);
  if (title === undefined || title === null || typeof title === "object" || String(title) === "" || lettersOf(String(title)) > LONGEST_TITLE) throw wrong(`it needs a "title", of 1 to ${LONGEST_TITLE} letters`);
  if (!isTitle(String(title))) throw unseen("title");
  if (short_title !== undefined && short_title !== null && (typeof short_title !== "string" || lettersOf(short_title) > SHORT_TITLE)) throw wrong(`its "short_title" has to be a text of at most ${SHORT_TITLE} letters`);
  if (typeof short_title === "string" && short_title !== "" && !isTitle(short_title)) throw unseen("short_title");
  if (typeof version !== "string" || !/^\d+\.\d+\.\d+$/.test(version)) throw wrong(`it needs a "version" of three numbers, such as 1.0.0`);
  if (typeof kit !== "bigint" || kit < 1) throw wrong(`it needs the number of the kit that the plugin is written for: "kit: ${KIT}"`);
  if (kit > KIT) throw wrong(`the plugin needs a newer LeafPeek: it says "kit: ${kit}", and this one has ${KIT}`);
  truth(given.on ?? undefined, "on", true, "its ");
  truth(every_picture ?? undefined, "every_picture", false, "its ");
  const keepsOne = truth(database ?? undefined, "database", false, "its ");
  if (reads === undefined) throw wrong(`it needs "reads": a list of the panels that the plugin reads, if only as [], or all`);
  const groups = declarations(given.groups, "groups", ["description", "shown"], LONGEST_GROUP);
  if (groups.length > MOST_GROUPS) throw wrong(`it has more than ${MOST_GROUPS} "groups"`);
  for (const [, its, where] of groups) truth(its.shown, "shown", true, where);
  if (isFields(given.settings) && Object.keys(given.settings).length > MOST_SETTINGS) throw wrong(`it has more than ${MOST_SETTINGS} "settings"`);
  const settings = new Map(declarations(given.settings, "settings", OF_A_SETTING, LONGEST_DESCRIPTION).map(([one, its, where]) => [one, setting(one, its, where)]));
  return {
    events: names("events", events, "[exp_received]", (kind) => noKind(kind, { toDeveloper: true })),
    reads: reads === "all" ? "all" : names("reads", reads, "[player_shop]", (panel) => (PANELS.includes(panel) ? undefined : noSuch("panel", panel, PANELS, true))),
    tables: names("tables", tables, "[items]", (table) => (TABLES.includes(table) ? undefined : noSuch("table", table, TABLES, true))),
    groups: groups.map(([group]) => group),
    settings,
    database: keepsOne,
    localSettings: [...settings].filter(([, { local }]) => local).map(([one]) => one),
  };
}

/** Why these are no settings that LeafPeek could send, as an error. @internal */
export function lookAtSettings(given: Settings, known: ReadonlyMap<string, Declared>): void {
  for (const [name, value] of Object.entries(given)) {
    const its = known.get(name);
    if (!its) throw new TypeError(`the test's settings: ${noSuch("setting", name, [...known.keys()], true)}`);
    if (!fits(value, its)) throw new TypeError(`the test's settings: ${name} has to be ${takes(its)}${typeof value === "number" ? "" : `, and not ${kindOf(value)}`}`);
  }
}
