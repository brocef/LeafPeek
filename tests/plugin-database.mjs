// Plays the cases of tests/plugin-database.json. The function uses nothing from outside of itself, so that a plugin in a browser can hold it too.

/** Gives one line for each step that did not go as the case says.
 * @param database `leafpeek.database`
 * @param steps those of one case
 * @param outside what only the test can do: `write(name, text)` and `read(name)` as somebody else, and `breaks(times)`, by which the next hand-overs do not reach LeafPeek. In a browser also `turn()`, which lets the plugin draw between two steps: one that owes a drawing for 10 seconds is ended */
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
  function atOnce({ does, sql, values = [], steps: within }, place) {
    if (does === "whole") return db.whole(() => within.forEach((step, at) => {
      let error, got;
      try { got = atOnce(step, `${place}.${at + 1}`); } catch (thrown) { error = thrown; }
      if (error !== undefined && step.kind === undefined) throw error;
      told(`${place}.${at + 1}`, step, error, got);
    }));
    return does === "run" ? db.run(sql) : db[does](sql, values.map(given));
  }
  for (const [at, step] of steps.entries()) {
    const { does, name = "made-up.sqlite3" } = step;
    let error, got;
    try {
      if (does === "open") db = await database.open(name);
      else if (does === "saved" || does === "close") await db[does]();
      else if (does === "somebody") await outside.write(name, step.writes);
      else if (does === "left") [got, step.gives] = [await outside.read(name), step.is];
      else if (does === "breaks") outside.breaks(step.times);
      else got = atOnce(step, at + 1);
    } catch (thrown) {
      error = thrown;
    }
    told(at + 1, step, error, got);
    await outside.turn?.();
  }
  return wrong;
}
