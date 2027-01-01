// Files as large as LeafPeek keeps at most, with the real program's folder and the storage of a real browser (tests/reader_page/large-worker.js). LeafPeek itself runs in the last test alone, which breaks it while a shop is open.
// The database is made up, once for all tests here. Where a test needs less, it takes the beginning of it.
import assert from "node:assert/strict";
import { join } from "node:path";
import { after, test } from "node:test";
import { madeDatabase, PAGE } from "../made-database.mjs";
import { program } from "../../tools/browser.mjs";
import { debugged, forDebugging } from "./debugged.mjs";
import { filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, script, scripts } from "./page.mjs";
import { rowsOf } from "./records.mjs";
import { noVersion04, version04 } from "./version-04.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const RECORDS = 180_000_000, MOST = 220_000_000; // bytes in all up to which records may grow, and all that LeafPeek keeps (room.ts)
const AT_ONCE = 1_048_576; // bytes of a file that may be handed over at once
const LARGE = "plugin-data/market_analyzer/scans.sqlite3", OTHER = "plugin-data/a_plugin/other.bin", SMALL = "settings/core.yaml";
const TWICE = (one) => [one, one];
const pages = (bytes) => Math.floor(bytes / PAGE);

let made;
const database = () => (made ??= madeDatabase(pages(RECORDS)));
after(() => { made = undefined; });

const PAGE_SCRIPT = `const tell = (to, what) => fetch(to, { method: "POST", body: JSON.stringify(what) });
let worker;
globalThis.answers = () => worker.postMessage("done");
const [name] = await (await fetch("/case.json")).json();
worker = new Worker("/reader/1-0/large-worker.js", { type: "module", name });
worker.onmessage = ({ data: { told, asks, failed } }) => tell(told !== undefined ? "/told" : asks ? "/asks" : "/failed", told ?? asks ?? failed ?? null);
worker.onerror = ({ message }) => tell("/failed", message);`;

/** A page for these cases, always with the same profile. Gives a function that has a browser play one, and says what the worker told. */
async function aPage(t) {
  const profile = join(folderFor(t), "profile"), inside = { "leafpeek.wasm": reader().files["leafpeek.wasm"], database: database(), ...scripts("large-worker.js", "counted.js", "visits.js", "whole-files.mjs"), ...filesOf("lib/"), ...(!noVersion04() && version04()) };
  const files = { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": PAGE_SCRIPT, ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])) };
  const page = await givenOut(t, files);
  return async (name, given = {}) => {
    files["case.json"] = JSON.stringify([JSON.stringify([name, given])]);
    let tools;
    try {
      return await page.visit(profile, async () => {
        for (;;) {
          const { where, what } = await page.get();
          if (where === "/told") return what;
          assert.equal(where, "/asks", JSON.stringify(what));
          tools ??= await debugged(profile, page.address);
          await tools.room(what.room);
          await tools.run("answers()");
        }
      }, { gently: true, start: forDebugging(program(), 4000) });
    } finally {
      tools?.close();
    }
  };
}

test("records are kept until all has exactly 180,000,000 bytes, and other files until 220,000,000, in both copies; a setting changed at the next visit leaves the records as they lie", { skip }, async (t) => {
  const plays = await aPage(t), given = { records: RECORDS, all: MOST }, large = pages(RECORDS) * PAGE, small = RECORDS - large, listed = { [OTHER]: MOST - RECORDS, [LARGE]: large, [SMALL]: small };
  const { most, ...seen } = await plays("saves the most", given), on = { state: "on", why: null, lost: [], other: null, empty: false, heldBack: [], files: 3, bytes: MOST };
  assert.deepEqual(seen, {
    held: { ...on, heldBack: [{ what: "databases", plugin: "market_analyzer" }], files: 1, bytes: small + 1 }, alone: TWICE({ format: 2, listed: { [SMALL]: small + 1 }, wrong: [], one: [SMALL] }),
    records: { ...on, files: 2, bytes: RECORDS }, first: on, copies: TWICE({ format: 2, listed, wrong: [], one: [SMALL] }),
    more: { ...on, state: "full", why: "it holds as much as LeafPeek keeps in a browser", bytes: MOST + 1 }, putThen: [0, 0], stay: true,
    again: on, after: [[], []], // with as many as before it goes on
  });
  const next = await plays("opens the most", given);
  assert.deepEqual([next.told, next.wrong], [on, []]);
  assert.deepEqual([next.then, next.puts, next.after], [on, TWICE({ [SMALL]: "one" }), [[], []]]);
  for (const [where, bytes] of [...Object.entries(most), ...Object.entries(next.most).filter(([way]) => way !== "put")]) assert.ok(bytes > 0 && bytes <= AT_ONCE, `${where}: ${bytes}`);
});

test("the most that there can be, 270,000,000 bytes in 2,400 files with those of plugins from files, is saved, opens whole at the next visit, and a setting is still saved then", { skip }, async (t) => {
  const own = { bytes: MOST, files: 2200 }, on = { state: "on", why: null, lost: [], other: null, empty: false, heldBack: [], ...own };
  for (const theirs of [{ bytes: 50_000_000, files: 200 }, ...(process.env.LEAFPEEK_MEASURE ? [{ bytes: 0, files: 0 }] : [])]) {
    const plays = await aPage(t), given = { records: RECORDS, own, theirs }, all = [own.files + theirs.files, own.bytes + theirs.bytes, []];
    const { took, memory, ...filled } = await plays("fills every row", given);
    assert.deepEqual(filled, { told: on, copies: TWICE(all), more: theirs.files ? [{ what: "from files", plugin: "a" }] : [] });
    const { opened, took: again, memory: its, ...next } = await plays("opens every row", given);
    assert.deepEqual(next, { told: on, wrong: [], puts: TWICE({ "settings/0.yaml": "one" }), after: [[], []] });
    const MB = (bytes) => `${(bytes / 1e6).toFixed(0)} MB`;
    t.diagnostic(`${MB(all[1])} in ${all[0]} files: written and saved in ${took.toFixed(0)} ms, opened with the program in ${opened.toFixed(0)} ms, one setting saved in ${again.toFixed(1)} ms; the program's memory ${MB(memory)}, after the opening ${MB(its)}`);
  }
});

test("of 110 MB in which 40 parts have changed, a save puts these 40 and the list into each copy, and reads nothing", { skip }, async (t) => {
  const count = pages(110_000_000), numbers = [0, ...Array.from({ length: 38 }, (_, n) => 331 + 677 * n), count - 1];
  const seen = await (await aPage(t))("changes some parts", { bytes: count * PAGE, numbers });
  assert.deepEqual(seen, { puts: TWICE({ [LARGE]: numbers }), lists: 2, wider: 0, asked: [], most: PAGE, copies: TWICE({ wrong: [], one: [SMALL] }) });
});

test("when the browser has no more room, what was kept stays, the page says why in plain words, and once there is room again everything is saved", { skip }, async (t) => {
  const plays = await aPage(t), given = { bytes: pages(5_000_000) * PAGE };
  assert.equal(await plays("saves some", given), null);
  const { refused: { state, why }, ...seen } = await plays("no room", given);
  assert.deepEqual([state, why], ["failing", "there is no more room for this site: the disk is nearly full, or the browser allows no more"]);
  assert.deepEqual(seen, { before: [[], []], tried: 2, stays: true, state: "on", after: [[], []] });
});

for (const [size, copies] of [[5_000_000, 2], [5_000_000, 1], [130_000_000, 2]]) {
  test(`${size / 1e6} MB that version 0.4 kept as one value${copies === 1 ? " in a browser with one copy" : ""} open, and lie in parts after one change, for which no old value is read`, { skip: skip || noVersion04() }, async (t) => {
    const count = pages(size), bytes = count * PAGE, seen = await (await aPage(t))("from version 0.4", { bytes, copies }), each = (one) => Array(copies).fill(one), listed = { [LARGE]: bytes, [SMALL]: 300 };
    assert.deepEqual(seen, {
      before: each({ format: 1, listed, wrong: [], one: [LARGE, SMALL] }), opened: { state: "on", wrong: [] },
      save: { asked: [], lists: copies, wider: 0, puts: each({ files: [LARGE], parts: count }) },
      after: each({ format: 2, listed, wrong: [], one: [SMALL] }), next: each([count >> 1]),
      old: { says: ["newer", "off"], changed: false, wrong: each([]) },
    });
  });
}

test("a file whose last part has a wrong length in both copies is named alone, and the player decides", { skip }, async (t) => {
  const seen = await (await aPage(t))("a damaged last part", { bytes: 3_000_000 }), asked = { state: "damaged", lost: [LARGE] }, good = [OTHER, SMALL];
  assert.deepEqual(seen, {
    "keep nothing": { asked, state: "off", why: "you chose so", put: 0, stays: true, folder: [] },
    "without the lost files": { asked, state: "on", why: null, put: 0, stays: true, wrong: [], copies: TWICE({ listed: good, wrong: [] }) },
  });
});

test("LeafPeek breaks while a shop is open, and again while a save is under way: the saves after it hold all files, and a new reader gets them", { skip }, async (t) => {
  // A file of 4 MB lies beside LeafPeek's own, so all of it is written anew after each fault. The save that waits is one of the program that breaks then
  const inside = { ...reader().files, ...scripts("breaks.mjs", "breaking-worker.js", "counted.js", "shop-breaks-worker.js"), ...filesOf("lib/") };
  const { most, kept, keptAgain, ...seen } = await played(t, { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), ...scripts("held-store.js", "reader-that-breaks.js"), "page.js": script("shop-breaks.js"), "picture.png": picture("shop.png"), ...filesOf("lib/"),
    ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])) }, folderFor(t));
  const going = { stage: "ready", sharing: true, restarted: true, keeping: "on", state: "connected" };
  for (const [when, days] of [["inTheShop", null], ["overASave", 21]]) {
    const { notices, days: its, ...rest } = seen[when];
    assert.deepEqual([rest, notices.length], [going, 1], when);
    if (days) assert.equal(its, days);
  }
  assert.deepEqual([seen.finished, seen.nextFinished, seen.next], [[null, "ended"], null, { state: "on", lost: [], empty: false, days: 28 }]);
  for (const its of [kept, keptAgain]) {
    const { records, files, ...rest } = its, { visits, listings } = rowsOf(Buffer.from(records, "base64"));
    assert.deepEqual(rest, { same: true, large: true, days: 28 });
    assert.ok(files >= 4 && visits.length && listings.length, `${files} files, ${visits.length} visits, ${listings.length} listings`);
  }
  for (const [where, bytes] of Object.entries(most)) assert.ok(bytes > 0 && bytes <= AT_ONCE, `${where}: ${bytes}`);
});
