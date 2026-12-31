// The types of the values are written by hand. Here they are held to those of the core, rust/types/src/, and to the list in docs/plugins.md. TypeScript holds them to answers/states.ts besides, messages that the core wrote.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "vitest";

const TREE = fileURLToPath(new URL("../../../", import.meta.url));
const TYPES = join(TREE, "rust", "types", "src");
const core = readdirSync(TYPES).filter((name) => name.endsWith(".rs")).map((name) => readFileSync(join(TYPES, name), "utf8").replaceAll("\r\n", "\n")).join("\n");
const read = (name: string): string => readFileSync(join(TREE, "web/plugin-kit/src", name), "utf8").replaceAll("\r\n", "\n");
/** Interfaces that another word would hide in Rust or in TypeScript. */
const CALLED: Record<string, string> = { GameMap: "Map" };

/** The fields of an interface, without what is said of them. Those of an object in a line stay as they are. */
const fieldsOf = (text: string): Record<string, string> => Object.fromEntries([...text.matchAll(/^ {2}(\w+)\??: (.*);$/gm)].map(([, name, type]) => [name, type]));
const interfaces = (file: string): Map<string, Record<string, string>> => new Map([...read(file).matchAll(/^export interface (\w+) \{\n([^]*?)^\}/gm)].map(([, name, body]) => [name, fieldsOf(body)]));

/** A type of Rust as TypeScript says it. "word" stands for a text of which the core knows all, or most. */
function inTypeScript(type: string): string {
  const inner = /^(\w+)<(.*)>$/.exec(type);
  if (inner?.[1] === "Option") return `${inTypeScript(inner[2])} | null`;
  if (inner?.[1] === "Vec" && inner[2] === "(String, i64)") return "pairs";
  if (inner?.[1] === "Vec") return inner[2].startsWith("Option") ? `(${inTypeScript(inner[2])})[]` : `${inTypeScript(inner[2])}[]`;
  if (inner?.[1] === "Known" || type === "Word") return "word";
  if (type.startsWith("(")) return `[${type.slice(1, -1).split(", ").map(inTypeScript).join(", ")}]`;
  return { i64: "number", f64: "number", bool: "boolean", String: "string", Fitting: "{ slot: number; picture: string }" }[type] ?? type;
}

/** The same type with its words, pairs and the names in a list of fixed length made alike. */
const alike = (type: string): string => type.replace(/"\w+"(?: \| "\w+")*/g, "word").replace(/\[\w+: string, \w+: number\]\[\]/g, "pairs").replace(/(?<=[[ ])\w+: (?=number[,\]])/g, "");

/** The fields of a record that the core sends, by the names that they have there. */
function record(name: string): Record<string, string> {
  const struct = new RegExp(`pub struct ${name} \\{\\n([^]*?)^\\}`, "m").exec(core)?.[1];
  const sent = new RegExp(`record!\\(${name} \\{([^}]*)\\}\\)`).exec(core)?.[1];
  if (struct === undefined || sent === undefined) throw new Error(`the core has no record ${name}`);
  const types = new Map([...struct.matchAll(/^ {4}pub (\w+): (.*),$/gm)].map(([, field, type]) => [field, type]));
  return Object.fromEntries(sent.split(",").map((one) => one.trim()).filter(Boolean).map((one) => {
    // `near or false`: what it is taken for where an older LeafPeek does not send it
    const [field, as] = one.split(" or ")[0].split(" = ");
    return [as ? JSON.parse(as) : field, inTypeScript(types.get(field) ?? "")];
  }));
}

test("each value has the fields of the core's", () => {
  const all = interfaces("values.ts");
  for (const own of ["Values", "MapTitle"]) all.delete(own); // no records there
  expect(all.size).toBe(15);
  for (const [name, fields] of all) {
    const its = record(CALLED[name] ?? name);
    // A word that can be any is a text here
    const found = Object.fromEntries(Object.entries(fields).map(([field, type]) => [field, its[field]?.startsWith("word") && type.startsWith("string") ? type.replace("string", "word") : alike(type)]));
    expect(found, name).toEqual(its);
  }
});

test("an event, a reading, an area and a part that does not read have the fields of the core's", () => {
  const all = interfaces("messages.ts");
  // Its own type is made for each kind
  const event = fieldsOf(/interface OneEvent<[^>]*> \{\n([^]*?)^\}/m.exec(read("messages.ts"))?.[1] ?? "");
  for (const [name, its] of [["Event", "Event"], ["Reading", "Current"], ["Area", "Area"]]) {
    const sent = [...core.matchAll(new RegExp(`record!\\(${its} \\{([^}]*)\\}\\)`, "g"))].map(([, fields]) => fields.split(",").map((one) => one.trim()).filter(Boolean));
    expect(sent.map((one) => one.sort()), name).toContainEqual(Object.keys(name === "Reading" ? fieldsOf(/interface Reading<T> \{\n([^]*?)^\}/m.exec(read("messages.ts"))?.[1] ?? "") : name === "Event" ? event : (all.get(name) ?? {})).sort());
  }
});

test("the values are those that the guide lists", () => {
  const guide = readFileSync(join(TREE, "docs/plugins.md"), "utf8");
  const table = /\| Panel \| Values \|[^]*?\n\n/.exec(guide.replaceAll("\r\n", "\n"))?.[0] ?? "";
  const listed = table.split("\n").slice(2).filter(Boolean).flatMap((line) => [...(line.split(" | ")[1] ?? "").matchAll(/`(\w+)`/g)].map(([, name]) => name));
  expect(Object.keys(interfaces("values.ts").get("Values") ?? {}).sort()).toEqual([...new Set(listed)].sort());
});
