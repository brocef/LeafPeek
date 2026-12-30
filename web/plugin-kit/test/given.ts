// What a plugin is given with these tables of the game, taken from where they lie (never a copy).
import { readFileSync } from "node:fs";
import { type LeafPeek, type TableName, tableTexts } from "../src/index.js";
import { play, state } from "../src/testing.js";

export function given(...names: TableName[]): LeafPeek {
  let found: LeafPeek | undefined;
  play((leafpeek) => { found = leafpeek; }, [state()], { tables: tableTexts(names, (file) => readFileSync(new URL(`../../../leafpeek/tables/${file}`, import.meta.url), "utf8")) });
  return found as LeafPeek;
}

/** The answers of the Rust version, by `cargo dev kit-answers`. */
export const answers = (name: string) => JSON.parse(readFileSync(new URL(`answers/${name}.json`, import.meta.url), "utf8"));
