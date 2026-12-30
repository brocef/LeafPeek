// Every plugin in examples/plugins/, and every example of the plugin kit in docs/plugins.md, "With the kit", runs with the kit as it is built (npm run build:kit).
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { manifestOf, tableTexts } from "@leafpeek/plugin-kit";
import { event, play, state } from "@leafpeek/plugin-kit/testing";

const TREE = join(import.meta.dirname, "..", "..");
const EXAMPLES = join(TREE, "examples", "plugins");
const read = (file) => readFileSync(file, "utf8").replaceAll("\r\n", "\n");

const guide = /\n## With the kit\n([^]*?)\n## /.exec(read(join(TREE, "docs", "plugins.md")))[1];
const blocks = [...guide.matchAll(/```js\n([^]*?)```/g)].map(([, code]) => code);
const plugins = blocks.filter((code) => manifestOf(code) !== null);
const tests = blocks.filter((code) => code.includes('from "node:test"'));

/** A manifest's lines `name: value`. LeafPeek itself reads the whole of it. */
const said = (code) => Object.fromEntries([...manifestOf(code).matchAll(/^(\w+): *(.*)$/gm)].map(([, name, value]) => [name, value]));
/** The tables that a manifest names, as LeafPeek hands them over. */
const tablesOf = (code) => tableTexts((said(code).tables ?? "[]").slice(1, -1).split(", ").filter(Boolean), (file) => readFileSync(join(TREE, "leafpeek", "tables", file), "utf8"));
const fileOf = (code) => `${said(code).name.replaceAll("_", "-")}.js`;

/** What each example shows after three kills at level 12 and what it was told besides, and what it is given for that. */
const SHOWN = {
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
  "npc-value.js": {
    settings: {},
    told: [["Brown Skullcap", 3], ["Leaf", 1200], ["Zelya's Golden Statue", 0]].map(([item, count]) => event("item_gained", { item, count })),
    check: ({ panel }) => assert.deepEqual(panel, [{ type: "stat", label: "An NPC pays", value: { price: 900 } }, { type: "notice", text: "and 1,200 without a known price" }]),
  },
};
const EVENING = [30, 40, 50].map((amount) => event("exp_received", { amount }));
const NOW = state({ level: 12 }, { areas: { exp_text: { x: 1, y: 2, width: 3, height: 4, reason: "", scale: 1 } } });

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
  const { default: plugin } = await import(pathToFileURL(file));
  const { last, log } = play(plugin, [...EVENING, ...(SHOWN[name].told ?? []), NOW], { settings: SHOWN[name].settings, tables: tablesOf(read(file)) });
  assert.deepEqual(log, []);
  SHOWN[name].check(last);
  return plugin;
}

test("each plugin in examples/plugins/ draws", async () => {
  const files = readdirSync(EXAMPLES).filter((name) => name.endsWith(".js"));
  assert.ok(files.length > 0);
  for (const name of files) {
    await runs(join(EXAMPLES, name));
    assert.ok(read(join(EXAMPLES, "README.md")).includes(`\`${name}\``), `the README does not name ${name}`);
  }
});

test("each plugin in the guide draws", async (t) => {
  assert.equal(plugins.length, 3);
  const folder = folderFor(t);
  for (const code of plugins) await runs(join(folder, fileOf(code)));
  assert.equal(`${plugins[0].trimEnd()}\n`, read(join(EXAMPLES, "kill-counter.js")), "the guide shows the file as it is");
});

test("what the player can use in the guide's second plugin does what it says", async (t) => {
  const { default: plugin } = await import(pathToFileURL(join(folderFor(t), "kill-list.js")));
  const { drawings } = play(plugin, [...EVENING, NOW, { type: "page", id: "kills", offset: 1 }, { type: "input", id: "note", text: "slimes" }, { type: "click", id: "Reset" }], { settings: { goal: 9 } });
  const [paged, noted, reset] = drawings.slice(-3).map(({ panel }) => panel);
  assert.deepEqual([paged[3].offset, paged[3].rows.length], [1, 2]);
  assert.deepEqual(noted.at(-1), { type: "notice", text: "slimes" });
  assert.deepEqual([reset[0].value, reset[0].tone], [{ number: 0 }, "neutral"]);
});

test("the guide's tests run, and its line for types is one", (t) => {
  assert.equal(tests.length, 2);
  const folder = folderFor(t);
  const kit = join(TREE, "web", "plugin-kit", "dist");
  const built = (name) => JSON.stringify(pathToFileURL(join(kit, name)).href);
  const files = tests.map((code, at) => {
    const file = join(folder, `guide-${at}.test.js`);
    writeFileSync(file, code.replace('"@leafpeek/plugin-kit/testing"', built("testing.js")).replace('"@leafpeek/plugin-kit"', built("index.js")));
    return file;
  });
  const { NODE_TEST_CONTEXT: _, ...env } = process.env; // this test's own, which would have the other tell its results to this one
  const done = spawnSync(process.execPath, ["--test", ...files], { cwd: TREE, encoding: "utf8", env }); // the tables lie below the repository's folder
  assert.equal(done.status, 0, done.stdout + done.stderr);
  assert.match(done.stdout, /pass 2/);

  const typed = blocks.filter((code) => !plugins.includes(code) && !tests.includes(code));
  assert.equal(typed.length, 1);
  writeFileSync(join(folder, "plugin-kit.d.ts"), read(join(kit, "plugin-kit.d.ts")));
  const wrong = typed[0].replace("{}", "{ leafpeek.paint(); }");
  const tsc = (code) => {
    writeFileSync(join(folder, "typed.js"), code);
    return spawnSync(process.execPath, [join(TREE, "node_modules", "typescript", "bin", "tsc"), "--ignoreConfig", "--allowJs", "--checkJs", "--strict", "--noEmit", "--types", "", "--lib", "es2022", "--module", "nodenext", join(folder, "typed.js")], { encoding: "utf8" });
  };
  assert.equal(tsc(typed[0]).status, 0, tsc(typed[0]).stdout);
  assert.match(tsc(wrong).stdout, /'paint' does not exist/);
});
