// Loads a plugin's file for a test as LeafPeek does: anew for each start, without another file, and without what no plugin has.
import type { Plugin } from "./leafpeek.js";
import { PROMISED, consoleFor } from "./console.js";

/** Node, in which tests run. The kit is built without Node's types, so that no plugin rests on them. */
declare const process: { getBuiltinModule<Name extends keyof Modules>(name: Name): Modules[Name] };
interface Modules {
  "node:fs": { readFileSync(file: string, encoding: "utf8"): string };
  "node:module": {
    createRequire(from: string): (file: string) => { default?: Plugin };
    registerHooks(hooks: {
      resolve(asked: string, from: { parentURL?: string }, next: (asked: string, from: object) => object): object;
      load(address: string, from: object, next: (address: string, from: object) => object): object;
    }): void;
  };
  "node:url": { fileURLToPath(address: string): string };
}

/** The language's own names, which every plugin has. */
const LANGUAGE = new Set([
  "globalThis", "Infinity", "NaN", "undefined", "eval", "isFinite", "isNaN", "parseFloat", "parseInt", "decodeURI", "decodeURIComponent", "encodeURI", "encodeURIComponent", "escape", "unescape",
  "Object", "Function", "Boolean", "Symbol", "Error", "AggregateError", "EvalError", "RangeError", "ReferenceError", "SyntaxError", "TypeError", "URIError", "SuppressedError", "Number", "BigInt", "Math",
  "Date", "Temporal", "String", "RegExp", "Array", "Int8Array", "Uint8Array", "Uint8ClampedArray", "Int16Array", "Uint16Array", "Int32Array", "Uint32Array", "BigInt64Array", "BigUint64Array", "Float16Array",
  "Float32Array", "Float64Array", "Map", "Set", "WeakMap", "WeakSet", "WeakRef", "FinalizationRegistry", "ArrayBuffer", "SharedArrayBuffer", "Atomics", "DataView", "JSON", "Iterator", "Promise",
  "Proxy", "Reflect", "Intl", "DisposableStack", "AsyncDisposableStack",
]);

/** By this the first line of a plugin's file finds what it is given. */
const GIVEN = "leafpeek, given to a plugin's file";

const MARK = "leafpeek-plays-";
/** The texts of the files that are being loaded, by their made-up addresses. */
const texts = new Map<string, string>();
let loaded = 0;

/** Has Node ask here for each file that a plugin's file imports. */
function watchImports(): void {
  if (loaded > 0) return;
  process.getBuiltinModule("node:module").registerHooks({
    resolve: (asked, from, next) => {
      if (texts.has(asked)) return { url: asked, format: "module", shortCircuit: true };
      if (from.parentURL?.includes(`/${MARK}`)) throw new TypeError("a plugin's file imports nothing: LeafPeek hands it everything that it uses, and it is one file");
      return next(asked, from);
    },
    load: (address, from, next) => {
      const text = texts.get(address);
      return text === undefined ? next(address, from) : { format: "module", source: text, shortCircuit: true };
    },
  });
}

export const textOf = (address: string): string => process.getBuiltinModule("node:fs").readFileSync(process.getBuiltinModule("node:url").fileURLToPath(address), "utf8");

/** The plugin's function from a new copy of its file, whose variables no other start has. `text`: what the file holds. */
export function loadedFrom(address: string, text: string, log: (line: string) => void): Plugin {
  watchImports();
  loaded += 1;
  const mark = `${MARK}${loaded}/`;
  const its = address.replace(/[^/]*$/, (file) => mark + file);
  const shared = globalThis as Record<string, unknown>;
  const own = Object.fromEntries([...LANGUAGE, ...PROMISED].filter((name) => name in shared).map((name) => [name, shared[name]]));
  own.console = consoleFor(log);
  own.globalThis = own;
  // Every name that Node has besides is one of the file's own, without a value. So nothing changes for the test, which has them still
  let names = ["console", "globalThis", ...Object.getOwnPropertyNames(shared).filter((name) => !(name in own) && /^[\p{ID_Start}$_][\p{ID_Continue}$]*$/u.test(name))];
  for (;;) {
    texts.set(its, `const { ${names.join(", ")} } = Function("return this")()[${JSON.stringify(GIVEN)}];${text}`);
    shared[GIVEN] = own;
    try {
      const { default: plugin } = process.getBuiltinModule("node:module").createRequire(address)(its);
      if (typeof plugin !== "function") throw new TypeError("the plugin's file gives no function as its default");
      return plugin;
    } catch (error) {
      // The file may use such a name for something of its own
      const [, taken] = /^Identifier '(.+)' has already been declared$/.exec(error instanceof SyntaxError ? error.message : "") ?? [];
      if (taken === undefined || !names.includes(taken)) throw (error as { code?: unknown }).code === "ERR_REQUIRE_ASYNC_MODULE" ? new TypeError("the plugin's file waits with await outside of a function: play cannot run it") : error;
      names = names.filter((name) => name !== taken);
    } finally {
      delete shared[GIVEN];
      texts.delete(its);
    }
  }
}

/** A line of the log with the plugin's file named as it is called. */
export const withoutMark = (line: string): string => line.replace(new RegExp(`${MARK}\\d+/`, "g"), "");
