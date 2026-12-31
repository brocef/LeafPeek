// The `console` of a plugin, which writes into the plugin's log. What runs a plugin puts it in the place of the browser's.
import type { PluginConsole } from "./globals.js";
import { textOr } from "./in-words.js";

/** The names of what a plugin has besides the language: whatever runs it takes away the rest. */
export const PROMISED: readonly string[] = ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "structuredClone", "console"];

function inWords(value: unknown): string {
  if (typeof value === "string") return value;
  return textOr(() => {
    if (value instanceof Error) return value.stack || String(value);
    try {
      return JSON.stringify(value) ?? String(value);
    } catch {
      return Object.prototype.toString.call(value); // it holds itself, or a number that JSON cannot write
    }
  });
}

export function consoleFor(log: (line: string) => void): PluginConsole {
  const write = (...said: unknown[]): void => said.map(inWords).join(" ").split("\n").forEach(log);
  return Object.freeze({ log: write, info: write, warn: write, error: write, debug: write });
}
