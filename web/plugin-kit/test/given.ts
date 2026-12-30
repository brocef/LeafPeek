// What a plugin is given with these tables of the game, taken from where they lie (never a copy).
import { readFileSync } from "node:fs";
import type { LeafPeek } from "../src/index.js";
import { type TableName, play, state, tableTexts } from "../src/testing.js";

/** A manifest with all that every one needs, and these lines. */
export const manifest = (...more: string[]): string => ["name: a", "title: A", "version: 1.0.0", "kit: 1", ...more].join("\n");

export function given(...names: TableName[]): LeafPeek {
  let found: LeafPeek | undefined;
  play((leafpeek) => { found = leafpeek; }, [state()], { tables: tableTexts(names, (file) => readFileSync(new URL(`../../../leafpeek/tables/${file}`, import.meta.url), "utf8")) });
  return found as LeafPeek;
}

/** The answers of the Rust version, by `cargo dev kit-answers`. */
export const answers = (name: string) => JSON.parse(readFileSync(new URL(`answers/${name}.json`, import.meta.url), "utf8"));
