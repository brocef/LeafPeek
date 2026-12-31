// The names that a plugin has. Nothing is imported here, since a test in a real browser loads this file as it is (tests/browser/plugin-ways-out.test.mjs).

/** The language's own names, which every plugin has. */
export const LANGUAGE: ReadonlySet<string> = new Set([
  "globalThis", "Infinity", "NaN", "undefined", "eval", "isFinite", "isNaN", "parseFloat", "parseInt", "decodeURI", "decodeURIComponent", "encodeURI", "encodeURIComponent", "escape", "unescape",
  "Object", "Function", "Boolean", "Symbol", "Error", "AggregateError", "EvalError", "RangeError", "ReferenceError", "SyntaxError", "TypeError", "URIError", "SuppressedError", "Number", "BigInt", "Math",
  "Date", "Temporal", "String", "RegExp", "Array", "Int8Array", "Uint8Array", "Uint8ClampedArray", "Int16Array", "Uint16Array", "Int32Array", "Uint32Array", "BigInt64Array", "BigUint64Array", "Float16Array",
  "Float32Array", "Float64Array", "Map", "Set", "WeakMap", "WeakSet", "WeakRef", "FinalizationRegistry", "ArrayBuffer", "SharedArrayBuffer", "Atomics", "DataView", "JSON", "Iterator", "Promise",
  "Proxy", "Reflect", "Intl", "DisposableStack", "AsyncDisposableStack",
]);

/** The names of what a plugin has besides the language: whatever runs it takes away the rest. */
export const PROMISED: readonly string[] = ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "structuredClone", "console"];
