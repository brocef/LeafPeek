// What only LeafPeek for development holds, and nothing that is given out: the words of the Development plugin and of what saves its reports and captures. So a build that took them in by mistake is noticed in the
// finished files, whatever let them in. It looks into every file below the folders that it is given, and fails when one stands there:
//
//     node tools/development-words.mjs FOLDER ...
//
// tools/build-reader.mjs and tools/what-it-holds.mjs ask it before a reader and the overlay are given out, web/library/scripts/import-check.mjs for the npm package, and `npm run site -- deploy` for the site.
// It needs nothing but Node.
//
// **What this cannot see:** a word that is written in another form, such as with escapes, compressed, or put together while the program runs. Nothing of ours writes files so; if something ever does, this has to look into them.
import { readFileSync, readdirSync } from "node:fs";
import { join, relative } from "node:path";

/** Stands in the version's name of a reader for development, before the checksum, and so in its folder and its address. */
export const KIND = "development";

/** The name in a reader's folder under which the local site takes what is to be saved. An unusual one, so that it can be looked for as well. */
export const ADDRESS = "development-results";

/** A name of the program that hands requests over, which no other has. The worker of every reader asks for it, so it is no word to look for in one. */
export const HANDS_OUT = "page_handed_out";

/** Texts of the plugin and of the collector, each with the source that writes it. They have to stand there whole, so that the finished program holds them whole too. */
export const SOURCES = {
  "Unrecognized element": "rust/development/src/menu.rs",
  "Discard Last": "rust/development/src/panel.rs",
  "events.jsonl": "rust/host/src/collecting/mod.rs",
  "readings.json": "rust/host/src/collecting/report.rs",
};

export const WORDS = [...Object.keys(SOURCES), ADDRESS];

/** Those of the words that stand in a file, in one byte for each letter or in two as Windows has them. */
export const wordsIn = (data) => WORDS.filter((word) => data.includes(Buffer.from(word)) || data.includes(Buffer.from(word, "utf16le")));

/** What a file holds that it may not, in words for a message; nothing when all is well. */
export const heldBy = (name, data) => wordsIn(data).map((word) => `${name} holds ${JSON.stringify(word)}`);

/** The same for every file below a folder. A folder without any file is an error: to find nothing there would say nothing. */
export function heldBelow(folder) {
  const files = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile()).map((entry) => join(entry.parentPath, entry.name));
  if (!files.length) throw new Error(`There is no file in ${folder}.`);
  return files.flatMap((file) => heldBy(relative(folder, file), readFileSync(file)));
}

if (import.meta.main) {
  const folders = process.argv.slice(2), found = folders.flatMap(heldBelow);
  if (!folders.length) found.push("No folder was named");
  for (const one of found) process.stderr.write(`${one}. That belongs to LeafPeek for development, which is never given out.\n`);
  process.exitCode = found.length ? 1 : 0;
}
