// Plays the cases of tests/plugin-database.json, and makes the files that lie there before one begins.
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

/** The files of a case's `lies`, by their names.
 * @returns {Record<string, Buffer>} */
export function filesThatLie(lies = {}) {
  return Object.fromEntries(Object.entries(lies).map(([name, { text, sql, length, bytes = [] }]) => {
    if (text !== undefined) return [name, Buffer.from(text)];
    const folder = mkdtempSync(join(tmpdir(), "leafpeek-plugin-database-")), path = join(folder, "made.sqlite3");
    try {
      const database = new DatabaseSync(path);
      database.exec(sql);
      database.close();
      const file = readFileSync(path).subarray(0, length);
      for (const [place, hex] of bytes) {
        const its = Buffer.from(hex, "hex"), from = (after) => (typeof place === "number" ? (after === 0 ? place : -1) : file.indexOf(place, after));
        for (let at = from(0); at !== -1; at = from(at + its.length)) its.copy(file, at);
      }
      return [name, file];
    } finally {
      rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
    }
  }));
}

/** Gives one line for each step that did not go as the case says. It uses nothing from outside of itself, so that a plugin in a browser can hold it too.
 * @param database `leafpeek.database`
 * @param steps those of one case
 * @param outside what only the test can do: `read(name)`, the file's bytes; `somebody(name)`, by which somebody else changes the file; `fills(bytes)`, by which another file takes so much room; `breaks(times)`, by which the next hand-overs do not reach LeafPeek; and `breaksProgram()`, by which SQLite's program breaks the next time that it works. In a browser also `turn()`, which lets the plugin draw between two steps: one that owes a drawing for 10 seconds is ended */
export async function playCase(database, steps, outside) {
  const wrong = [], special = { NaN: NaN, infinity: Infinity, bytes: new Uint8Array([1]), date: new Date(0), object: {}, bigint: 5n, undefined };
  const given = (value) => (value !== null && typeof value === "object" ? special[value.is] : value);
  const same = (one, other) => Object.is(one, other) || (typeof one === "object" && typeof other === "object" && one !== null && other !== null && Object.keys(one).length === Object.keys(other).length && Object.keys(one).every((name) => Object.hasOwn(other, name) && same(one[name], other[name])));
  let db;
  const told = (place, step, error, got) => {
    const isRight = step.kind === undefined ? error === undefined : error?.kind === step.kind && error.message.includes(step.says ?? "");
    if (!isRight) wrong.push(`step ${place}: ${error === undefined ? "nothing failed" : `${error.kind}: ${error.message}`}`);
    else if (step.gives !== undefined && !same(got, step.gives)) wrong.push(`step ${place}: ${JSON.stringify(got)}`);
    else if (step.columns && !(got.length === step.count && got.every((row) => same(Object.keys(row), step.columns)))) wrong.push(`step ${place}: ${JSON.stringify(got.map(Object.keys))}`);
  };
  /** What answers at once. */
  function atOnce({ does, sql, values = [], steps: within, isAsync }, place) {
    if (does === "whole" && isAsync) return db.whole(async () => undefined);
    if (does === "whole") return db.whole(() => within.forEach((step, at) => {
      let error, got;
      try { got = atOnce(step, `${place}.${at + 1}`); } catch (thrown) { error = thrown; }
      if (error !== undefined && step.kind === undefined) throw error;
      told(`${place}.${at + 1}`, step, error, got);
    }));
    if (does === "sizes") return { size: db.size, fits: db.size <= db.most };
    return does === "run" ? db.run(sql) : db[does](sql, values.map(given));
  }
  for (const [at, step] of steps.entries()) {
    const { does, name = "made-up.sqlite3" } = step, staysAsItIs = ["damaged", "journal", "not usable"].includes(step.kind), before = staysAsItIs && (await outside.read(name));
    let error, got;
    try {
      if (does === "open") db = await database.open(name);
      else if (does === "saved" || does === "close") await db[does]();
      else if (does === "somebody") await outside.somebody(name);
      else if (does === "fills") await outside.fills(step.bytes);
      else if (does === "breaks") outside.breaks(step.times);
      else if (does === "breaksProgram") outside.breaksProgram();
      else got = atOnce(step, at + 1);
    } catch (thrown) {
      error = thrown;
    }
    told(at + 1, step, error, got);
    if (staysAsItIs && !(before?.length > 0 && same(before, await outside.read(name)))) wrong.push(`step ${at + 1}: the file was not there, or is not as it was`);
    await outside.turn?.();
  }
  return wrong;
}
