// What the function for tests knows of a plugin: its function, and its manifest where there is one.
import { type Known, declared } from "./declared.js";
import type { Plugin } from "./leafpeek.js";
import { bytesOf, loadedFrom, textOf } from "./loading.js";
import { LONGEST_FILE, manifestOf } from "./manifest.js";

/** A plugin's file, by its address: `new URL("./kill-counter.js", import.meta.url)`. */
export interface PluginFile {
  readonly href: string;
}

/** @internal */
export interface Tested {
  /** The plugin's function for one start. That of a file comes from a new copy of it each time, as in LeafPeek. */
  plugin(): Plugin;
  manifest?: Known;
}

/** `manifest`: its text, for a plugin that is given as a function. `log`: where the `console` of a file writes. @internal */
export function testedOf(given: Plugin | PluginFile, manifest: string | undefined, log: (line: string) => void): Tested {
  if (typeof given === "function") return { plugin: () => given, ...(manifest !== undefined && { manifest: declared(manifest) }) };
  if (typeof given?.href !== "string") throw new TypeError(`play takes a plugin's file, as new URL("./kill-counter.js", import.meta.url), or its function`);
  if (bytesOf(given.href) > LONGEST_FILE) throw new Error(`the plugin's file has more than ${LONGEST_FILE / 1_000_000} MB`);
  const text = textOf(given.href);
  const own = manifest ?? manifestOf(text);
  if (own === null) throw new Error("the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin");
  const known = declared(own);
  let first: Plugin | undefined = loadedFrom(given.href, text, log);
  return {
    plugin: () => {
      const plugin = first ?? loadedFrom(given.href, text, log);
      first = undefined;
      return plugin;
    },
    manifest: known,
  };
}
