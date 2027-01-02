// Every plugin in examples/plugins/, and every example of the plugin kit in docs/plugins.md, "With the kit", runs with the kit as it is built (npm run build:kit).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { DatabaseSync } from "node:sqlite";
import { pathToFileURL } from "node:url";
import { manifestOf } from "@leafpeek/plugin-kit/running";
import { event, play, playInTurn, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { notForTests } from "../../tools/build-store.mjs";

const TREE = join(import.meta.dirname, "..", "..");
const EXAMPLES = join(TREE, "examples", "plugins");
const read = (file) => readFileSync(file, "utf8").replaceAll("\r\n", "\n");

const guide = /\n## With the kit\n([^]*?)\n## /.exec(read(join(TREE, "docs", "plugins.md")))[1];
const blocks = [...guide.matchAll(/```js\n([^]*?)```/g)].map(([, code]) => code);
const plugins = blocks.filter((code) => manifestOf(code) !== null);
const tests = blocks.filter((code) => code.includes('from "node:test"'));
/** The lines in which a plugin looks at why a file was refused. They stand inside of a plugin's function. */
const refused = blocks.filter((code) => code.includes("error.reason"));

/** A manifest's lines `name: value`. LeafPeek itself reads the whole of it. */
const said = (code) => Object.fromEntries([...manifestOf(code).matchAll(/^(\w+): *(.*)$/gm)].map(([, name, value]) => [name, value]));
/** The tables that a manifest names, as LeafPeek hands them over. */
const tablesOf = (code) => tableTexts((said(code).tables ?? "[]").slice(1, -1).split(", ").filter(Boolean), (file) => readFileSync(join(TREE, "leafpeek", "tables", file), "utf8"));
const fileOf = (code) => `${said(code).name.replaceAll("_", "-")}.js`;

const row = (name, price, y, more = {}) => ({ name, id: null, category: null, count: 1, per_bundle: 1, price, sold: false, place: [10, y, 100, 20], ...more });
const SHOP = { title: null, seller: null, rows: [row("Red Potion", 90, 5), null, row("Opal", 9000, 25), row("Leaf", 500, 45, { per_bundle: 100, place: null }), row("Red Potion", 1, 65, { sold: true })] };

/** Why a plugin with a database cannot be played here, or null. */
const noStore = notForTests();
const isLeftOut = (code, t) => { const is = said(code).database === "true" && noStore !== null; if (is) t.diagnostic(`${said(code).name} is LEFT OUT. ${noStore}`); return is; };

/** What each example shows after three kills at level 12 beside an open shop and what it was told besides, and the settings that it is given for that. */
const SHOWN = {
  "price-watch.js": {
    settings: {},
    check: ({ panel, shapes }) => {
      assert.deepEqual(shapes, [{ shape: "outline", x: 320, y: 210, width: 200, height: 40, tone: "good" }]);
      assert.deepEqual(panel.map(({ rows }) => rows.map(({ cells }) => cells.slice(0, 2))), [[["Red Potion", { price: 90 }], ["Leaf", { price: 5 }]]]);
    },
  },
  "shopping-list.js": {
    settings: { count: 1500 },
    files: { "list.json": '[{"name":"Leaf","left":2000},{"name":"Red Potion","left":7}]' },
    told: [["Leaf", 1200], ["Red Potion", 9], ["Opal", 1]].map(([item, count]) => event("item_gained", { item, count })),
    check: ({ panel }, files) => {
      assert.deepEqual(panel[1].rows.map(({ cells }) => cells.slice(0, 2)), [["Leaf", "800"], ["Red Potion", "done"]]);
      assert.deepEqual(files, { "list.json": '[{"name":"Leaf","left":800},{"name":"Red Potion","left":0}]' });
    },
  },
  "boss-log.js": {
    settings: {},
    told: ["Made-up King", " Made-up Queen", "Made-up King", " "].map((text) => ({ type: "input", id: "add", text })),
    check: ({ panel }, files) => {
      const at = Date.parse("2026-01-01T12:00:00Z") / 1000;
      assert.deepEqual(panel.at(-1).rows.map(({ cells }) => cells).sort(), [["Made-up King", { number: 2 }, { time: at }], ["Made-up Queen", { number: 1 }, { time: at }]]);
      assert.ok(files["bosses.sqlite3"] instanceof Uint8Array);
    },
  },
  "npc-value.js": {
    settings: {},
    told: [["Brown Skullcap", 3], ["Leaf", 1200], ["Zelya's Golden Statue", 0]].map(([item, count]) => event("item_gained", { item, count })),
    check: ({ panel }) => assert.deepEqual(panel, [{ type: "stat", label: "An NPC pays", value: { price: 900 } }, { type: "notice", text: "and 1,200 without a known price" }]),
  },
  "kill-counter.js": { settings: {}, check: ({ panel }) => assert.deepEqual(panel, [{ type: "stat", label: "Kills", value: { number: 3 } }]) },
  "kill-list.js": {
    settings: { goal: 3 },
    check: ({ panel, shapes }) => {
      assert.deepEqual(panel[0], { type: "stat", label: "Kills", value: { number: 3 }, tone: "good" });
      assert.deepEqual(panel[1], { type: "row", pieces: [{ text: "at level 12" }] });
      assert.deepEqual(panel[3].rows[0], { cells: [{ number: 3 }, { number: 50 }] });
      assert.deepEqual(shapes, [{ shape: "outline", x: 1, y: 2, width: 3, height: 4, tone: "good" }]);
    },
  },
};
const EVENING = [30, 40, 50].map((amount) => event("exp_received", { amount }));
const area = (x, y, scale) => ({ x, y, width: 3, height: 4, reason: "", scale });
const NOW = state({ level: 12, player_shop: SHOP }, { areas: { exp_text: area(1, 2, 1), player_shop: area(300, 200, 2) } });

function folderFor(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-examples-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  writeFileSync(join(folder, "package.json"), '{"type": "module"}');
  for (const code of plugins) writeFileSync(join(folder, fileOf(code)), code);
  return folder;
}

async function runs(file) {
  const name = file.split(/[/\\]/).at(-1);
  assert.ok(SHOWN[name], `${name} is new: say in SHOWN what it has to show`);
  const manifest = said(read(file));
  for (const needed of ["name", "title", "version", "kit", "reads"]) assert.ok(needed in manifest, `${name} has no ${needed}`);
  const { last, log, files } = await playInTurn(pathToFileURL(file), [...EVENING, NOW, ...(SHOWN[name].told ?? []), NOW], { settings: SHOWN[name].settings, files: SHOWN[name].files, tables: tablesOf(read(file)) });
  assert.deepEqual(log, []);
  SHOWN[name].check(last, files);
}

test("each plugin in examples/plugins/ draws", async (t) => {
  const files = readdirSync(EXAMPLES).filter((name) => name.endsWith(".js"));
  assert.ok(files.length > 0);
  for (const name of files) {
    if (!isLeftOut(read(join(EXAMPLES, name)), t)) await runs(join(EXAMPLES, name));
    assert.ok(read(join(EXAMPLES, "README.md")).includes(`\`${name}\``), `the README does not name ${name}`);
  }
});

test("each plugin in the guide draws", async (t) => {
  assert.equal(plugins.length, 6);
  const folder = folderFor(t);
  for (const code of plugins) if (!isLeftOut(code, t)) await runs(join(folder, fileOf(code)));
  for (const name of readdirSync(EXAMPLES).filter((name) => name.endsWith(".js"))) assert.equal(`${plugins.find((code) => fileOf(code) === name)?.trimEnd()}\n`, read(join(EXAMPLES, name)), "the guide shows the file as it is");
});

test("what the player can use in the guide's second plugin does what it says", async (t) => {
  const { default: plugin } = await import(pathToFileURL(join(folderFor(t), "kill-list.js")));
  const { drawings } = play(plugin, [...EVENING, NOW, { type: "page", id: "kills", offset: 1 }, { type: "input", id: "note", text: "slimes" }, { type: "click", id: "Reset" }], { settings: { goal: 9 } });
  const [paged, noted, reset] = drawings.slice(-3).map(({ panel }) => panel);
  assert.deepEqual([paged[3].offset, paged[3].rows.length], [1, 2]);
  assert.deepEqual(noted.at(-1), { type: "notice", text: "slimes" });
  assert.deepEqual([reset[0].value, reset[0].tone], [{ number: 0 }, "neutral"]);
});

test("what the price watch found stays after the shop has closed, and its marks do not", () => {
  const closed = structuredClone(NOW);
  closed.values.player_shop.visible = false;
  const { drawings, last, log } = play(pathToFileURL(join(EXAMPLES, "price-watch.js")), [NOW, closed, { type: "click", id: "delete Red Potion" }]);
  assert.deepEqual([log, drawings[1].shapes, drawings[1].panel[0].rows.length], [[], [], 2]);
  assert.deepEqual(last.panel[0].rows.map(({ cells }) => cells[0]), ["Leaf"]);
});

test("what the player puts on the shopping list is there the next time, and what is no item is not", async () => {
  const file = join(EXAMPLES, "shopping-list.js"), given = { tables: tablesOf(read(file)) }, types = (text) => ({ type: "input", id: "add", text });
  const { last, files, log } = await playInTurn(pathToFileURL(file), [NOW, types(" Brown Skullcap "), types("Brown Skullcap"), types("Red Potion"), types("Made Up")], given);
  assert.deepEqual([last.panel[1], log], [{ type: "notice", text: "No item has this name" }, []]);
  assert.deepEqual(files, { "list.json": '[{"name":"Brown Skullcap","left":100},{"name":"Red Potion","left":100}]' });
  const next = await playInTurn(pathToFileURL(file), [NOW, { type: "click", id: "delete Brown Skullcap" }], { ...given, files });
  assert.deepEqual([next.drawings[0].panel[1].rows.length, next.files], [2, { "list.json": '[{"name":"Red Potion","left":100}]' }]);
});

test("the boss log has its kills the next time, sums up the old ones, and leaves alone what a newer one wrote", { skip: noStore ?? false }, async () => {
  const file = pathToFileURL(join(EXAMPLES, "boss-log.js")), name = "bosses.sqlite3", killed = (text) => ({ type: "input", id: "add", text }), rowsOf = ({ panel }) => panel.at(-1).rows.map(({ cells }) => cells);
  const at = (date) => ({ date: `${date}T12:00:00+00:00` }), time = (date) => ({ time: Date.parse(`${date}T12:00:00Z`) / 1000 });
  const first = await playInTurn(file, [NOW, killed("King"), killed("Queen"), { type: "click", id: "back" }], at("2026-01-01"));
  assert.deepEqual([rowsOf(first.last), first.log], [[["King", { number: 1 }, time("2026-01-01")]], []]);
  const second = await playInTurn(file, [NOW, killed("King")], { ...at("2026-12-01"), files: first.files });
  assert.deepEqual(rowsOf(second.drawings[0]), [["King", { number: 1 }, time("2026-01-01")]]);
  assert.deepEqual(rowsOf(second.last), [["King", { number: 2 }, time("2026-12-01")]]);
  const third = await playInTurn(file, [NOW], { ...at("2027-06-01"), files: second.files });
  assert.deepEqual(rowsOf(third.last), [["King", { number: 2 }, time("2026-12-01")]]);
  const last = await playInTurn(file, [NOW], { ...at("2028-06-01"), files: third.files });
  assert.deepEqual([rowsOf(last.last), last.log], [[["King", { number: 2 }, "long ago"]], []]);
  // What a later version wrote
  const { files } = await playInTurn(async ({ database }) => { const db = await database.open(name); db.run("pragma user_version = 2"); await db.close(); }, [], { files: last.files });
  const old = await playInTurn(file, [NOW], { files });
  assert.match(old.last.panel[0].text, /A newer Boss Log/);
  assert.deepEqual(old.files[name], files[name]);
  // Without room the player is told, and the log stays empty
  const full = await playInTurn(file, [NOW, ...Array.from({ length: 400 }, (_, number) => killed(`Made-up boss ${number}`.padEnd(40, "x")))], { room: 40_000 });
  assert.equal(full.last.panel[1].text, "There is no room for more kills");
});

test("the boss log tells the player of a change that could not be saved, and goes on once it can be", async (t) => {
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const settled = async () => { for (let turn = 0; turn < 5; turn += 1) await new Promise((goes) => { setImmediate(goes); }); };
  /** What `saved` and `close` fail with, one after the other; nothing for one that goes well. */
  const fails = [], opened = [], does = async (from) => { const kind = fails.shift(); assert.ok(kind === undefined || kind[0] === from, from); if (kind?.[1]) throw Object.assign(new Error("made up"), { kind: kind[1] }); };
  /** From the second time on there is what LeafPeek had: one kill of somebody else's. */
  const open = async () => {
    const made = new DatabaseSync(":memory:"), of = (sql, values = []) => [made.prepare(sql), values];
    if (opened.push(made) > 1) made.exec("create table kills (id integer primary key, boss text, at real); create table older (boss text primary key, kills integer); insert into kills values (1, 'King', 5)");
    return {
      ask: (sql, its) => { const [asks, values] = of(sql, its); return asks.all(...values).map((row) => ({ ...row })); },
      change: (sql, its) => { const [changes, values] = of(sql, its); return { last: changes.run(...values).lastInsertRowid }; },
      run: (sql) => made.exec(sql),
      whole: (does) => does(),
      saved: () => does("saved"),
      close: () => does("close"),
    };
  };
  let shows;
  const { default: plugin } = await import(pathToFileURL(join(EXAMPLES, "boss-log.js")));
  await plugin({ clock: { seconds: () => 1_000_000_000 }, database: { open }, settings: { days: 365 }, draw: (drawn) => { shows = drawn; } });
  const shown = () => { const all = shows().filter(Boolean); return [all.find(({ type }) => type === "notice")?.text ?? null, all.find(({ type }) => type === "table")?.rows.map(({ cells }) => cells[0]) ?? [], all.some(({ pieces }) => pieces)]; }, killed = (boss) => shows()[0].action(boss);

  // The kit saves it by itself after a while. The notice goes then, and not only with the next kill
  fails.push(["saved", "not saved"], ["saved", "not saved"]);
  await killed("Queen");
  assert.deepEqual(shown(), ["The last change is not saved yet", ["Queen"], true]);
  for (const notice of ["The last change is not saved yet", null]) {
    t.mock.timers.tick(10_000);
    await settled();
    assert.deepEqual(shown(), [notice, ["Queen"], true]);
  }

  // Others took the room: back to what LeafPeek has, where kills can be added and taken back again. Two that fail at once do so once
  fails.push(["saved", "full"], ["saved", "full"], ["close", "full"]);
  await Promise.all([killed("Duke"), killed("Duchess")]);
  assert.deepEqual([shown(), opened.length, fails], [["There is no room for more kills", ["King"], false], 2, []]);
  await killed("Queen");
  assert.deepEqual(shown()[0], null);
  // And when there is room by the time of the close nothing is lost, so nothing is said
  fails.push(["saved", "full"]);
  await killed("Duke");
  assert.deepEqual([shown()[0], opened.length], [null, 3]);
  fails.push(["saved", "over"], ["close", "over"]);
  await killed("Duke");
  assert.deepEqual([shown()[0], opened.length, fails], ["The last change could not be saved", 4, []]);
  for (const one of opened) one.close();
});

test("the guide's lines for a file that is refused tell the player why", async () => {
  assert.equal(refused.length, 1);
  const saves = new Function("files", "wanted", `return (async () => { let notice;\n${refused[0]}\nreturn notice; })();`);
  const notice = async (kept, wanted) => {
    let found;
    await playInTurn(async ({ files }) => { found = await saves(files, wanted); }, [], { files: kept });
    return found;
  };
  const full = Object.fromEntries([1, 2, 3, 4, 5].map((number) => [`${number}.txt`, "x".repeat(1_000_000)]));
  assert.deepEqual([await notice({}, []), await notice(full, []), await notice({}, ["x".repeat(1_000_000)])], [null, "There is no room to save your list", "Your list could not be saved"]);
});

test("the guide's tests run, and its line for types is one", (t) => {
  assert.equal(tests.length, 2);
  const folder = folderFor(t);
  const kit = join(TREE, "web", "plugin-kit", "dist");
  const files = tests.map((code, at) => {
    const file = join(folder, `guide-${at}.test.js`);
    writeFileSync(file, code.replace("@leafpeek/plugin-kit/testing", pathToFileURL(join(kit, "testing.js")).href));
    return file;
  });
  const { NODE_TEST_CONTEXT: _, ...env } = process.env; // this test's own, which would have the other tell its results to this one
  const done = spawnSync(process.execPath, ["--test", ...files], { cwd: TREE, encoding: "utf8", env }); // the tables lie below the repository's folder
  assert.equal(done.status, 0, done.stdout + done.stderr);
  assert.match(done.stdout, /pass 2/);

  const typed = blocks.filter((code) => !plugins.includes(code) && !tests.includes(code) && !refused.includes(code));
  assert.equal(typed.length, 1);
  writeFileSync(join(folder, "plugin-kit.d.ts"), read(join(kit, "plugin-kit.d.ts")));
  const wrong = typed[0].replace("{}", "{ leafpeek.paint(); }");
  const tsc = (code) => {
    writeFileSync(join(folder, "typed.js"), code);
    return spawnSync(process.execPath, [join(TREE, "node_modules", "typescript", "bin", "tsc"), "--ignoreConfig", "--allowJs", "--checkJs", "--strict", "--noEmit", "--types", "", "--lib", "es2022", "--module", "nodenext", join(folder, "typed.js")], { encoding: "utf8" });
  };
  assert.equal(tsc(typed[0]).status, 0, tsc(typed[0]).stdout);
  assert.match(tsc(wrong).stdout, /'paint' does not exist/);
  // The helpers' classes are types here: a plugin takes them from `leafpeek.helpers`, since there is nothing to import
  const made = (rate) => `/** @type {import("./plugin-kit.js").RateTracker | undefined} */\nlet rate;\n/** @type {import("./plugin-kit.js").Plugin} */\nexport default (leafpeek) => { rate = ${rate}; };\n`;
  assert.equal(tsc(made("new leafpeek.helpers.RateTracker()")).stdout, "");
  assert.match(tsc(`import { RateTracker } from "./plugin-kit.js";\n${made("new RateTracker()")}`).stdout, /cannot be used as a value because it was exported using 'export type'/);
});
