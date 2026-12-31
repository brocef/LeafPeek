// A player's files in the browser's own database (web/library/src/reader/store.ts), in a real browser that is killed in the middle of its saves: a save is whole, or it did not happen, and what was confirmed is there
// afterwards. With one copy that holds unless the browser itself says that it found its database damaged and deleted it. Chromium did so after about one of twenty such kills (2026-12-23). With the two copies that LeafPeek's
// reader has (pair.ts) it holds always, since the browser deletes one of them only. No LeafPeek runs here, and no picture is read.
import assert from "node:assert/strict";
import { globSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { BUILT, filesOf, folderFor, givenOut, hasEnded, noBrowser, noLibrary, pageWith, played, scripts } from "./page.mjs";
import { noVersion04, version04 } from "./version-04.mjs";

const skip = noBrowser() || noLibrary();
const LIBRARY = filesOf("lib/", join(BUILT, "reader"));
const KILLS = 100; // with two copies
const LIMIT = 60; // seconds for one word of the browser
const DELETED = "corrupted (and deleted) database"; // what Chromium writes when it has done that
const WHOLE = ["a", "folder/b", "folder/c"].map((path) => [path, true, true]);
const LARGE = "plugin-data/scans.sqlite3"; // of states.js

/** The page that saves, always with the same profile. `how` is said in the worker's file. Gives a function that has a browser open it, and the page. */
async function aPageThatSaves(t, how, worker = "store-worker.js", more = {}) {
  const folder = folderFor(t), profile = join(folder, "profile");
  const page = await givenOut(t, { "index.html": pageWith("/start.js"), "start.js": `new Worker("/${worker}", { type: "module", name: "${how}" });`, ...scripts(worker, "states.js", "first-version.js"), ...LIBRARY, ...more });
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
async function killedAgainAndAgain(t, how, worker, kills, check) {
  const { folder, page, started } = await aPageThatSaves(t, how, worker), chance = chances(9);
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
  await killedAgainAndAgain(t, "one copy", "store-worker.js", 20, (start, left, confirmed, deleted) => {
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

/** Of copies that are right: their numbers. */
function numbersOf(copies, where) {
  assert.deepEqual(copies.map(({ wrong }) => wrong), [[], []], `${where}: ${JSON.stringify(copies)}`);
  return copies.map(({ number }) => number);
}

const DAMAGED = "when one copy's files are damaged the other one is taken, and makes it good";

test("with two copies nothing that was confirmed is lost, though the browser deletes one of them", { skip }, async (t) => {
  // Large files in parts, of which each save writes only what has changed, cuts and deletions too. Each copy is compared with the state of the number in its own list
  const lost = [0, 0];
  let apart = 0;
  const saves = await killedAgainAndAgain(t, "", "states-worker.js", KILLS, (start, left, confirmed, deleted) => {
    const where = `start ${start}, ${confirmed} confirmed, deleted ${deleted}`, numbers = numbersOf(left.copies, where), there = numbers.filter((number) => number !== null);
    if (!start) assert.deepEqual([left.number, numbers], [0, [null, null]]);
    else {
      assert.ok(left.number >= confirmed && left.number === Math.max(...there), `${where}: ${left.number} was left, of ${numbers}`);
      assert.ok(left.number - Math.min(...there) <= 1, `${where}: a save is in both copies before the next one begins, and not ${numbers}`);
      apart += there.length === 2 && numbers[0] !== numbers[1];
      numbers.forEach((number, n) => { lost[n] += number === null; });
    }
    return confirmed;
  });
  t.diagnostic(`${KILLS} kills, ${saves} saves. After ${apart} kills one copy was a save behind the other. ${lost.some(Boolean) ? `The browser deleted the first copy ${lost[0]} times and the second one ${lost[1]} times.`
    : `The browser deleted none, so this run shows only that kills do no harm. What happens when a copy goes is tried in "${DAMAGED}".`}`);
});

test(DAMAGED, { skip }, async (t) => {
  // The damage is done by hand here, since a kill does it only once in about 70 times
  const { folder, profile, page, started } = await aPageThatSaves(t, "3 saves", "states-worker.js");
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
      const log = readFileSync(join(folder, `${start}.log`), "utf8").slice(-2000);
      assert.deepEqual([left.number, numbersOf(left.copies, log)], [3 * start, kept], log);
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

/** What is saved while the browser is killed (first-save-worker.js): the numbers in the copies before it, which copy is written first, and how many files above 64 KB each copy has as one value before it. */
const SAVED = {
  "a file of version 0.4": { before: [2, 2], first: 0, large: [1, 1], skip: noVersion04() },
  "one copy of the first version": { before: [2, null], first: 1, large: [1, 0] },
  "a cut and a deletion": { before: [1, 1], first: 0, large: [0, 0] },
  "a copy that was behind": { before: [2, 1], first: 1, large: [0, 0] },
};
/** Which of the two saves, the one before or this one, the copy that is written first can have after the kill, and the other one. */
const [OLD, NEW, EITHER] = [[0], [1], [0, 1]];
const MOMENTS = { "before the first write": [OLD, OLD], "during the first write": [EITHER, OLD], "between the two copies": [NEW, OLD], "during the second write": [NEW, EITHER] };

/** Has the browser killed at that moment, and gives a function that starts it again and says what it finds. */
async function killedAt(t, what, moment, more = {}) {
  const { page, started } = await aPageThatSaves(t, `${what}, ${moment}`, "first-save-worker.js", { ...(what.includes("0.4") && version04()), ...more });
  await started("log", async () => assert.deepEqual(await page.get(LIMIT), { where: "/kill", what: moment }));
  return () => started("later.log", async () => {
    let word = await page.get(LIMIT);
    while (word.where !== "/left") word = await page.get(LIMIT); // the kill came a moment after the save's end
    return [word.what, (await page.get(LIMIT)).what];
  });
}

for (const [what, { before, first, large, skip: why }] of Object.entries(SAVED)) {
  for (const [moment, may] of Object.entries(MOMENTS)) {
    test(`a browser killed ${moment} of a save: ${what}`, { skip: skip || why }, async (t) => {
      const [left, again] = await (await killedAt(t, what, moment))(), numbers = numbersOf(left, "after the kill"), next = Math.max(...before) + 1;
      for (const n of [0, 1]) {
        const allowed = may[n === first ? 0 : 1].map((isNew) => (isNew ? next : before[n]));
        assert.ok(allowed.includes(numbers[n]), `copy ${n} has ${numbers[n]} and not ${allowed}`);
        assert.equal(left[n].large.length, numbers[n] === before[n] ? large[n] : 0, `copy ${n}: ${left[n].large}`); // the form changes with the save
      }
      t.diagnostic(`left: ${numbers}`);
      // The next visit takes the newer one, and its first save makes both alike
      const newest = Math.max(...numbers);
      assert.deepEqual([again.taken, numbersOf(again.copies, "after the next save"), again.copies.map((copy) => copy.large)], [newest, [newest + 1, newest + 1], [[], []]]);
    });
  }
}

/** The library with a fault in its store, which begins with the save that counts (first-save-worker.js). */
function faulty(right, wrong) {
  const script = String(LIBRARY["lib/store.js"]);
  assert.equal(script.split(right).length, 2, `store.js has this once: ${right}`);
  return { "lib/store.js": script.replace(right, wrong) };
}

for (const what of Object.keys(SAVED)) {
  test(`the control: a list in a transaction of its own is noticed: ${what}`, { skip: skip || SAVED[what].skip }, async (t) => {
    // The first transaction ends without the list, and the second one is never begun
    const { first, before } = SAVED[what], kill = 'fetch("/kill", { method: "POST", body: JSON.stringify("in the middle") })';
    const { page, started } = await aPageThatSaves(t, `${what}, never`, "first-save-worker.js", { ...(what.includes("0.4") && version04()),
      ...faulty("files.put(list, LIST);", `if (self.itCounts) change.oncomplete = () => void ${kill}; else files.put(list, LIST);`) });
    await started("log", async () => assert.deepEqual(await page.get(LIMIT), { where: "/kill", what: "in the middle" }));
    const { where, what: left } = await started("later.log", () => page.get(LIMIT));
    assert.equal(where, "/left");
    assert.ok(left[first].wrong.length > 0, JSON.stringify(left));
    if (before[first] === null) assert.ok(left[first].wrong.every((one) => one.endsWith(" is there without a list")), JSON.stringify(left));
    assert.deepEqual(left[1 - first].wrong, []);
  });
}

test("the control: a part that is left out is noticed", { skip: skip || noVersion04() }, async (t) => {
  const [left] = await (await killedAt(t, "a file of version 0.4", "between the two copies",
    faulty("for (const [number, part] of file.parts)", "for (const [number, part] of [...file.parts].slice(self.itCounts ? 1 : 0))")))();
  assert.deepEqual(left.map(({ wrong }) => wrong.some((one) => one.startsWith(LARGE))), [true, false], JSON.stringify(left));
});

for (const old of [false, true]) {
  test(`a copy that refused a part, a cut and a deletion is whole with the next save that it takes${old ? ", over files of version 0.4" : ""}`, { skip: skip || old && noVersion04() }, async (t) => {
    const seen = await played(t, { "index.html": pageWith("/refused.js", '<script src="/how.js"></script>'), "how.js": `self.old = ${old};`, ...scripts("refused.js", "states.js"), ...LIBRARY, ...(old && version04()) }, folderFor(t));
    for (const [which, { seen: steps, behind }] of seen.entries()) {
      const pair = (its, others) => (which === 0 ? [its, others] : [others, its]);
      assert.deepEqual(steps.map((copies) => numbersOf(copies, `copy ${which} refuses`)), [pair(1, 2), pair(1, 3), [4, 4]]);
      assert.deepEqual(steps.map((copies) => copies.map(({ large }) => large.length)), [pair(old ? 2 : 0, 0), pair(old ? 2 : 0, 0), [0, 0]]);
      assert.deepEqual(behind, [false, true, false]);
    }
  });
}
