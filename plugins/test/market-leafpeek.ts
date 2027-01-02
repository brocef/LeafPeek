// What the kit hands a plugin, for tests of single parts of the Market Analyzer that need the game's tables or the kit's helpers.
import { readFileSync } from "node:fs";
import type { LeafPeek } from "@leafpeek/plugin-kit";
import { play, tableTexts } from "@leafpeek/plugin-kit/testing";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

/** The plugin's manifest without the field that the kit refuses, since it is for LeafPeek's own plugins alone: the core reads it, and no test with the kit can show it. */
export const MANIFEST = read("plugins/market_analyzer/plugin.waiting.yaml").replace(/^without_game: .*\n/m, "");

/** The game's tables that the manifest names. */
export const TABLES = tableTexts(["items", "equipment"], (file) => read(`leafpeek/tables/${file}`));

function handed(): LeafPeek {
  let found: LeafPeek | undefined;
  play((leafpeek) => { found = leafpeek; }, [], { tables: TABLES });
  return found!;
}

export const LEAFPEEK = handed();
