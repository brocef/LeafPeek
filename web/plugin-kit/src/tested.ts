// What the function for tests knows of a plugin: its function, and its manifest where there is one.
import type { Plugin } from "./leafpeek.js";
import { type Manifest, manifestOf } from "./manifest.js";
import type { Settings } from "./messages.js";
import { PANELS } from "./panels.js";
import { readYaml } from "./yaml.js";

/** A plugin's file, by its address: `new URL("./kill-counter.js", import.meta.url)`. */
export interface PluginFile {
  readonly href: string;
}

/** @internal */
export interface Known extends Manifest {
  groups: readonly string[];
  tables: readonly string[];
  /** The settings that the manifest declares, as they are before the player changes one. */
  settings: Settings;
}

/** @internal */
export interface Tested {
  plugin: Plugin;
  manifest?: Known;
}

/** Node, in which tests run. The kit is built without Node's types, so that no plugin rests on them. */
declare const process: {
  getBuiltinModule(name: "node:fs"): { readFileSync(file: string, encoding: "utf8"): string };
  getBuiltinModule(name: "node:module"): { createRequire(from: string): (file: string) => { default?: Plugin } };
  getBuiltinModule(name: "node:url"): { fileURLToPath(address: string): string };
};

/** What a manifest's text says of what a test has to know. LeafPeek alone checks the rest of it. @internal */
export function read(text: string): Known {
  const { events = [], reads, groups, settings, tables = [] } = readYaml(text);
  const words = (given: unknown): given is string[] => Array.isArray(given) && given.every((one) => typeof one === "string");
  if (!words(events)) throw new Error("the manifest's events are not a list of names, such as [exp_received]");
  if (reads !== "all" && !words(reads)) throw new Error(`the manifest needs "reads": a list of the panels that the plugin reads, if only as [], or all`);
  if (!words(tables)) throw new Error("the manifest's tables are not a list of names, such as [items]");
  const strange = reads === "all" ? undefined : reads.find((panel) => !PANELS.includes(panel));
  if (strange !== undefined) throw new Error(`the manifest's reads name "${strange}", which is no panel. The panels are ${PANELS.join(", ")}`);
  const defaults = Object.entries(settings ?? {}).flatMap(([name, its]) => {
    const { default: usual } = (its ?? {}) as { default?: unknown };
    return typeof usual === "string" || typeof usual === "number" || typeof usual === "boolean" ? [[name, usual] as const] : [];
  });
  return { events, reads, tables, groups: Object.keys(groups ?? {}), settings: Object.fromEntries(defaults) };
}

/** `manifest`: its text, for a plugin that is given as a function. @internal */
export function testedOf(given: Plugin | PluginFile, manifest?: string): Tested {
  if (typeof given === "function") return { plugin: given, ...(manifest !== undefined && { manifest: read(manifest) }) };
  if (typeof given?.href !== "string") throw new TypeError(`play takes a plugin's file, as new URL("./kill-counter.js", import.meta.url), or its function`);
  const path = process.getBuiltinModule("node:url").fileURLToPath(given.href);
  const text = manifest ?? manifestOf(process.getBuiltinModule("node:fs").readFileSync(path, "utf8"));
  if (text === null) throw new Error("the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin");
  const { default: plugin } = process.getBuiltinModule("node:module").createRequire(given.href)(path);
  if (typeof plugin !== "function") throw new TypeError("the plugin's file gives no function as its default");
  return { plugin, manifest: read(text) };
}
