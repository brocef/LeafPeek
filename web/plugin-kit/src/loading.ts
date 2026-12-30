// Loads a plugin's file in Node, for a test and for `leafpeek run`, as a web page does: anew for each start, without another file, and without what no plugin has.
import type { Plugin } from "./leafpeek.js";
import { PROMISED, consoleFor } from "./console.js";

/** Node, in which tests run. The kit is built without Node's types, so that no plugin rests on them. */
declare const process: { getBuiltinModule<Name extends keyof Modules>(name: Name): Modules[Name] };
interface Modules {
  "node:fs": { readFileSync(file: string, encoding: "utf8"): string; statSync(file: string): { size: number } };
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

const TIMERS = ["setTimeout", "setInterval"];

/** By this the first line of a plugin's file finds what it is given. */
const GIVEN = "leafpeek, given to a plugin's file";

/** What a plugin in TypeScript takes its types from. Where it writes `import { type LeafPeek }`, an import of nothing is left of it. */
const [TYPES, NOTHING] = ["@leafpeek/plugin-kit", "leafpeek:nothing"];

const MARK = "leafpeek-plays-";
/** The texts of the files that are being loaded, by their made-up addresses. */
const texts = new Map<string, string>();
let loaded = 0;

/** How Node reads a file. Of one in TypeScript it takes the types away, and refuses what is more than types, such as an `enum`. */
const formatOf = (address: string): string => (/\.m?ts$/.test(address) ? "module-typescript" : "module");

/** Has Node ask here for each file that a plugin's file imports. */
function watchImports(): void {
  if (loaded > 0) return;
  process.getBuiltinModule("node:module").registerHooks({
    resolve: (asked, from, next) => {
      if (texts.has(asked)) return { url: asked, format: formatOf(asked), shortCircuit: true };
      const isPlugin = from.parentURL?.includes(`/${MARK}`) === true;
      if (isPlugin && asked === TYPES && formatOf(from.parentURL ?? "") !== "module") return { url: NOTHING, format: "module", shortCircuit: true };
      if (isPlugin) throw new TypeError("a plugin's file imports nothing: LeafPeek hands it everything that it uses, and it is one file");
      return next(asked, from);
    },
    load: (address, from, next) => {
      const text = address === NOTHING ? "" : texts.get(address);
      return text === undefined ? next(address, from) : { format: formatOf(address), source: text, shortCircuit: true };
    },
  });
}

const pathOf = (address: string): string => process.getBuiltinModule("node:url").fileURLToPath(address);
export const textOf = (address: string): string => process.getBuiltinModule("node:fs").readFileSync(pathOf(address), "utf8");
export const bytesOf = (address: string): number => process.getBuiltinModule("node:fs").statSync(pathOf(address)).size;

/** The plugin's function from a new copy of its file, whose variables no other start has. `text`: what the file holds. */
export function loadedFrom(address: string, text: string, log: (line: string) => void): Plugin {
  watchImports();
  loaded += 1;
  const mark = `${MARK}${loaded}/`;
  const its = address.replace(/[^/]*$/, (file) => mark + file);
  const shared = globalThis as Record<string, unknown>;
  const own = Object.fromEntries([...LANGUAGE, ...PROMISED].filter((name) => name in shared).map((name) => [name, shared[name]]));
  own.console = consoleFor(log);
  // As a browser has them: a timer is a number, which Node takes too
  for (const name of TIMERS) {
    const starts = own[name] as (...given: unknown[]) => unknown;
    own[name] = (...given: unknown[]): number => Number(starts(...given));
  }
  own.globalThis = own;
  // Every name that Node has besides is one of the file's own, without a value. So nothing changes for the test, which has them still
  let names = ["console", "globalThis", ...TIMERS, ...Object.getOwnPropertyNames(shared).filter((name) => !(name in own) && /^[\p{ID_Start}$_][\p{ID_Continue}$]*$/u.test(name))];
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
      if (taken === undefined || !names.includes(taken)) throw (error as { code?: unknown }).code === "ERR_REQUIRE_ASYNC_MODULE" ? new TypeError("the plugin's file waits with await outside of a function, which the kit cannot run in Node") : error;
      names = names.filter((name) => name !== taken);
    } finally {
      delete shared[GIVEN];
      texts.delete(its);
    }
  }
}

/** A line of the log with the plugin's file named as it is called. */
export const withoutMark = (line: string): string => line.replace(new RegExp(`${MARK}\\d+/`, "g"), "");

/** Does this, and names the plugin's file as it is called in an error that comes of it. */
export function namedRightly<T>(does: () => T): T {
  try {
    return does();
  } catch (error) {
    if (error instanceof Error && error.stack) error.stack = withoutMark(error.stack);
    throw error;
  }
}
