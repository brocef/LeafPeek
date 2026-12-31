// A player's files in the browser's own database (web/library/src/reader/store.ts), in a real browser that is killed in the middle of its saves: a save is whole, or it did not happen, and what was confirmed is there
// afterwards. With one copy that holds unless the browser itself says that it found its database damaged and deleted it. Chromium did so after about one of twenty such kills (2026-12-23). With the two copies that LeafPeek's
// reader has (pair.ts) it holds always, since the browser deletes one of them only. No LeafPeek runs here, and no picture is read.
import assert from "node:assert/strict";
import { globSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { BUILT, filesOf, folderFor, givenOut, hasEnded, noBrowser, noLibrary, pageWith, played, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary();
const LIBRARY = filesOf("lib/", join(BUILT, "reader"));
const KILLS = 100; // with two copies
const LIMIT = 60; // seconds for one word of the browser
const DELETED = "corrupted (and deleted) database"; // what Chromium writes when it has done that
const WHOLE = ["a", "folder/b", "folder/c"].map((path) => [path, true, true]);

/** The page that saves, always with the same profile. `how` is said in the worker's file. Gives a function that has a browser open it, and the page. */
async function aPageThatSaves(t, how, worker = "store-worker.js") {
  const folder = folderFor(t), profile = join(folder, "profile");
  const page = await givenOut(t, { "index.html": pageWith("/start.js"), "start.js": `new Worker("/${worker}", { type: "module", name: "${how}" });`, ...scripts(worker, "first-version.js"), ...LIBRARY });
  return { folder, profile, page, started: (log, does, more) => page.visit(profile, does, { log: join(folder, log), ...more }) };
}

/** Numbers by chance, the same in each run: whole ones from 1 to `most`. */
function chances(seed) {
  let state = seed;
  return (most) => {
    state = (Math.imul(state, 1_103_515_245) + 12_345) >>> 0;
    return 1 + ((state >>> 16) % most);
  };
}

/** Kills a browser that saves without a pause, each time after a few saves and at any moment of one. `check` gets what each start found, the last save that was confirmed before it, and whether the browser says that it deleted a
 * database, and gives the save that counts as confirmed from there on. */
async function killedAgainAndAgain(t, how, kills, check) {
  const { folder, page, started } = await aPageThatSaves(t, how), chance = chances(9);
  let confirmed = 0, most = 0;
  for (let start = 0; start <= kills; start += 1) {
    await started(`${start}.log`, async () => {
      let word = await page.get(LIMIT);
      for (; word.where === "/saved" || word.where === "/moment"; word = await page.get(LIMIT)) { // still of the browser before
        if (word.where === "/saved") confirmed = Math.max(confirmed, word.what);
      }
      assert.equal(word.where, "/left");
      confirmed = check(start, word.what, confirmed, readFileSync(join(folder, `${start}.log`), "latin1").includes(DELETED));
      for (let saves = chance(12); saves > 0 || word.where !== "/moment";) {
        word = await page.get(LIMIT);
        assert.ok(word.where === "/saved" || word.where === "/moment", word.where);
        if (word.where === "/saved") [confirmed, saves] = [Math.max(confirmed, word.what), saves - 1];
      }
      most = Math.max(most, confirmed);
    });
  }
  assert.ok(most > kills / 2, "it did save");
  return most;
}

test("a browser killed while it saves holds the last confirmed save whole, or says that it deleted all", { skip }, async (t) => {
  const refusals = [];
  await killedAgainAndAgain(t, "one copy", 20, (start, left, confirmed, deleted) => {
    const counts = deleted ? 0 : confirmed;
    if (deleted || !start) assert.deepEqual([left.number, left.files], [0, []], `start ${start}, deleted ${deleted}`); // nothing at all: a list without its files would be a fault of ours
    else {
      assert.ok(left.number >= counts, `start ${start}: ${left.number} was left, and ${counts} had been confirmed`);
      assert.deepEqual(left.files, WHOLE, `start ${start}`);
    }
    if (!start) refusals.push(left.refusals);
    return counts;
  });
  const first = { savedAt: 1, files: [["a", "one"], ["b", "two"]] };
  assert.deepEqual(refusals, [{ before: first, why: "DataCloneError", after: first, later: { savedAt: 3, files: [["b", "two"], ["c", "three"]] }, heldBefore: null, found: 3, lost: "deleted", closed: "InvalidStateError", none: null, made: false }]);
});

test("with two copies nothing that was confirmed is lost, though the browser deletes one of them", { skip }, async (t) => {
  const lost = [0, 0];
  const saves = await killedAgainAndAgain(t, "two copies", KILLS, (start, left, confirmed, deleted) => {
    if (!start) assert.deepEqual([left.number, left.files], [0, []]);
    else {
      assert.ok(left.number >= confirmed, `start ${start}: ${left.number} was left, and ${confirmed} had been confirmed; copies ${JSON.stringify(left.copies)}, deleted ${deleted}`);
      assert.deepEqual(left.files, WHOLE, `start ${start}`);
      left.copies.forEach((number, n) => { lost[n] += number === null; });
    }
    return confirmed;
  });
  t.diagnostic(`${KILLS} kills, ${saves} saves. The browser deleted the first copy ${lost[0]} times and the second one ${lost[1]} times.`);
});

test("when one copy's files are damaged the other one is taken, and makes it good", { skip }, async (t) => {
  // The damage is done by hand here, since a kill does it only once in about 70 times
  const { folder, profile, page, started } = await aPageThatSaves(t, "two copies, 3 saves");
  for (const [start, damaged] of [null, "IndexedDB/*.leveldb", "WebStorage/*/IndexedDB/*.leveldb", "IndexedDB/*.leveldb"].entries()) {
    if (damaged) {
      const logs = globSync(`${damaged}/*.log`, { cwd: join(profile, "Default") });
      assert.ok(logs.length, `no files in ${damaged}, but in ${globSync("**/*.leveldb", { cwd: profile })}`);
      for (const path of logs.map((name) => join(profile, "Default", name))) {
        const data = readFileSync(path);
        data[data.length >> 1] ^= 0xff;
        writeFileSync(path, data);
      }
    }
    await started(`${start}.log`, async (browser) => {
      const { where, what: left } = await page.get(LIMIT), kept = Array(2).fill(3 * start || null);
      if (damaged) kept[Number(damaged.startsWith("Web"))] = null;
      assert.equal(where, "/left");
      assert.deepEqual([left.number, left.files, left.copies], [3 * start, start ? WHOLE : [], kept], readFileSync(join(folder, `${start}.log`), "utf8").slice(-2000));
      for (const n of [1, 2, 3]) assert.deepEqual(await page.get(LIMIT), { where: "/saved", what: 3 * start + n });
      browser.kill(); // asked to end, and not killed, which could damage the other one too
      assert.ok(await hasEnded(browser));
    });
  }
});

test("files above 64 KB lie in parts, and a save writes only what it is given", { skip }, async (t) => {
  const seen = await played(t, { "index.html": pageWith("/parts.js", '<script src="/tells.js"></script>'), ...scripts("parts.js", "first-version.js"), ...LIBRARY }, folderFor(t));
  const PATH = "plugin-data/scans.sqlite3", PARTS = `${PATH} in parts`, both = [PATH, "small"];

  await t.test("a file goes from one value to parts and back, and 65,536 bytes are the most in one value", () => {
    const { seen: steps, full: [large, edge] } = seen["from one value to parts and back"], small = 65_536;
    assert.deepEqual(steps, [
      [{ [PATH]: 100_000, small }, both, true, both], [{ [PARTS]: large, small }, ["small"], true, both], [{ [PATH]: small, small }, both, true, both], [{ [PARTS]: edge, small }, ["small"], true, both],
    ]);
    assert.deepEqual([large.length, edge.length, edge.at(-1)], [25, 17, 1]);
  });

  await t.test("a file that gets shorter loses the parts behind its end, also when it is cut at the end of a part and none is given", () => {
    const { seen: steps, full } = seen["shorter, and cut at the end of a part"];
    assert.deepEqual(steps, full.map((parts) => [{ [PARTS]: parts }, true]));
  });

  for (const [harm, { whole, pieces, state, lost }] of Object.entries(seen.damaged)) {
    await t.test(`a file in parts of which ${harm === "nothing" ? "nothing is wrong" : harm}`, () => {
      assert.deepEqual({ whole, state, lost }, harm === "nothing" ? { whole: true, state: "on", lost: [] } : { whole: false, state: "damaged", lost: [PATH] });
      const all = [[0, 1_048_576], [1_048_576, 1_048_576], [2_097_152, 902_848]];
      if (whole) assert.deepEqual(pieces, all);
      else assert.ok(!pieces.some(([at]) => at === all.at(-1)[0]), "its last piece never comes");
    });
  }

  for (const [harm, { whole, state, lost }] of Object.entries(seen["one value of another size"])) {
    await t.test(`one value that has another size than its list says: ${harm}`, () => assert.deepEqual({ whole, state, lost }, { whole: null, state: "damaged", lost: [PATH] }));
  }

  for (const [mistake, { why, puts, both: copies }] of Object.entries(seen["a mistake of the caller"].told)) {
    await t.test(`a save that would damage a file is refused in both copies before anything is put: ${mistake}`, () => {
      assert.match(why, /was not given|than was given|than it has|is to go/);
      assert.deepEqual([puts, copies], [0, Array(2).fill([1, 2, true, true])]);
    });
  }

  await t.test("the first save after an opening may give parts alone, leave a value of version 0.4 as it is, and follow data without a list", () => {
    assert.deepEqual(seen["a mistake of the caller"].right, Array(3).fill([true, false]));
    const { full, ...left } = seen["saves over an old value, and without a list"];
    assert.deepEqual(left, { lies: { [PATH]: 100_000, small: 3 }, one: [PATH, "small"], "no list": { [PARTS]: full }, "a list that is none": { [PARTS]: full } });
  });

  await t.test("a file that is gone loses its value and all its parts, and no other file does", () => {
    const { before, after, lies, one, full } = seen["deleted in both forms"];
    assert.deepEqual([before.sort(), after.sort()], [["old", PATH, `${PATH}-2`, "small"], [`${PATH}-2`, "small"]]);
    assert.deepEqual([lies, one], [{ small: 3, [`${PATH}-2 in parts`]: full }, ["small"]]);
  });

  for (const [name, { why, puts, ...left }] of Object.entries(seen["what is refused"])) {
    await t.test(`a refused save changes nothing: ${name}`, () => {
      assert.deepEqual(left, { lies: { [PATH]: 100_000 }, one: [PATH], same: true, savedAt: 1 });
      if (name === "the browser refuses the list") assert.match(why, /could not be cloned/);
      else assert.deepEqual([puts, /was not given|does not fit/.test(why)], [0, true], why);
    });
  }

  await t.test("a save puts the changed parts and the list into each copy, with no more memory behind them, and reads nothing", () => {
    const { numbers, parts, small, same } = seen["what is put"], once = [...numbers.map((number) => [[PATH, number], 4096, 4096]), ["/list", null, null]];
    assert.deepEqual(parts, { puts: [...once, ...once], asked: 0 });
    const little = [["small", 6, 6], ["/list", null, null]]; // as version 0.4 did
    assert.deepEqual([small, same], [{ puts: [...little, ...little], asked: 0 }, [true, true]]);
  });

  await t.test("a new file, and a copy that is behind, get all parts, each with memory of its own", () => {
    assert.deepEqual(seen["a copy that is behind"], { puts: [489 + 1, 489 + 1 + 1 + 1], larger: 0, same: true });
  });

  await t.test("a file is read in pieces of at most 1 MB, and one value counts before parts that lie beside it", () => {
    const { parts, empty, none, other, beside, one, after, full } = seen["how it is read"], got = [[0, 1_048_576], [1_048_576, 1_048_576], [2_097_152, 402_848]];
    assert.deepEqual({ parts, empty, none, other }, { parts: { got, whole: true }, empty: { got: [[0, 0]], whole: true }, none: { got: [], whole: false }, other: { got: got.slice(0, 2), whole: false } });
    assert.deepEqual([beside, one], [{ got, whole: true, value: true, paths: ["empty", PATH] }, ["empty", PATH]]);
    assert.deepEqual(after, [{ empty: 0, [PARTS]: full }, true]);
  });
});

test("a page that goes on saving never gets stuck", { skip }, async (t) => {
  // 30 saves of 6 MB. When the bucket's object is not held (`held` in store.ts), the tenth save into it is never settled
  const { page, started } = await aPageThatSaves(t, "two copies, 30 saves");
  await started("log", async () => {
    assert.equal((await page.get(LIMIT)).where, "/left");
    for (let n = 1; n <= 30; n += 1) assert.deepEqual(await page.get(LIMIT), { where: "/saved", what: n });
  });
});

test("what the first version kept in one copy is taken over whole, and also what a tab with it saves later", { skip }, async (t) => {
  const seen = await played(t, { "index.html": pageWith("/one-copy.js"), ...scripts("one-copy.js", "first-version.js"), ...LIBRARY }, folderFor(t));
  const [old, later] = [["rows", "font: auto"], ["more rows", "font: mac"]].map(([rows, font]) => ({ "plugin-data/scans.sqlite3": rows, "settings/core.yaml": font }));
  const twice = (count, files) => [{ count, files }, { count, files }];
  assert.deepEqual(seen.before, [{ count: null, files: old }, null]);
  assert.deepEqual(seen.update, { taken: { count: null, files: old }, behind: true, copies: twice(1, old) });
  assert.deepEqual(seen.quiet, { taken: { count: 1, files: old }, behind: false, copies: twice(2, old) });
  assert.deepEqual(seen.back, { taken: { count: null, files: later }, behind: true, copies: twice(3, later) });
  // Then a page of that version deletes what is kept: the first copy, and the page's mark
  const kept = { count: 3, files: later }, empty = { count: null, files: {} }, taken = { taken: 2, copies: [empty, kept], remembered: true };
  assert.deepEqual(seen.deleted, { left: [null, kept], marked: taken, unknown: taken, gone: { taken: null, copies: [empty, empty], remembered: false } });
  assert.deepEqual(seen.damaged, { taken: 0, copies: [empty, { count: 1, files: {} }], remembered: false });
});

for (const moment of ["before the second", "during the second", "before the first", "during the first"]) { // the second copy is written first, so "before the first" is the moment between the two
  test(`a browser killed ${moment} copy of the very first save after the update loses nothing of the one copy`, { skip }, async (t) => {
    const { page, started } = await aPageThatSaves(t, moment, "first-save-worker.js");
    await started("log", async () => assert.deepEqual(await page.get(LIMIT), { where: "/kill", what: moment.split(" ").at(-1) }));
    const { where, what: left } = await started("later.log", async () => {
      let word = await page.get(LIMIT);
      while (word.where === "/saved") word = await page.get(LIMIT); // the kill came a moment after its end
      return word;
    });
    assert.equal(where, "/left");
    assert.deepEqual(left.listed, ["a", "folder/b"]);
    assert.ok(moment === "before the second" ? `${left.files}` === "1,1" : ["1,1", "2,1"].includes(`${left.files}`), `the old save whole, or the new one whole, and not ${JSON.stringify(left)}`);
  });
}
