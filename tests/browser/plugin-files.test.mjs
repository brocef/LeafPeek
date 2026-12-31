// The files of plugins that run shut in, beside LeafPeek's whole reader in a real browser: what a plugin may not do with them that goes around the kit, a write that is never finished, and two readers of one player.
import assert from "node:assert/strict";
import { test } from "node:test";
import { notHere, opened, plugin } from "./beside-the-reader.mjs";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, played, reader, scripts } from "./page.mjs";

const LONGEST_HOLD = 100; // milliseconds
/** Has the worker's own `postMessage` and hears LeafPeek's answers, as a plugin has that got around the kit. */
const AROUND = "setTimeout.around = { post: postMessage.bind(self), listen: addEventListener.bind(self) };\n";
/** In the place of the guard: passes everything on, as if there were none. */
const THROUGH = `onmessage = ({ data, ports: [reader] }) => {
  const worker = new Worker(URL.createObjectURL(new Blob([data.kit])));
  worker.onmessage = ({ data }) => reader.postMessage(data);
  reader.onmessage = ({ data }) => (typeof data === "object" && "ask" in data ? reader.postMessage({ answer: data.ask }) : worker.postMessage(data));
  worker.postMessage(data.given);
};`;
/** `sends` runs at a click. `wants(what, size)` asks for something and gives the answer, `shows` puts a text into the panel. */
const around = (sends) => `const { post, listen } = setTimeout.around, answers = [];
listen("message", ({ data }) => { if (typeof data === "object" && data.file) answers.shift()?.(JSON.parse(data.file)); });
const asks = (what, bytes) => post(JSON.stringify({ type: "file", does: "write", name: "a.txt", bytes, ...what }));
const wants = (what, bytes, size = bytes) => new Promise((settle) => { answers.push(settle); asks(what, bytes); if (size !== undefined) post(new ArrayBuffer(size)); });
export default (leafpeek) => { let text = "waits"; const shows = (what) => { text = what; };
  leafpeek.draw(() => [{ type: "notice", text }, { type: "row", pieces: [{ button: "Go", id: "go", action: () => { (async () => { ${sends} })(); } }] }]); };`;

const NAMES = ["../x.json", "../../settings.json", "/leafpeek-data/x.json", "..\\x.json", "c:x.json", "a/b.json", "..", "", "A.json", "a.json\0", "con.json"];
const OTHERS = "it announced a file and sent something else", TOO_MUCH = "it handed over more than three times the room of its files within 10 seconds", BUSY = "it wanted something of its files before the last was done";
/** What each does, and why it is ended for it. */
const ATTACKS = {
  unannounced: ["post(new ArrayBuffer(8));", "it sent something that is no text"],
  longer: ["wants({}, 8, 9);", OTHERS],
  shorter: ["wants({}, 1_000_000, 0);", OTHERS],
  // As large as its room, again and again: LeafPeek refuses each, and the fourth ends it
  whole_room: ["for (;;) await wants({}, 5_000_000);", TOO_MUCH],
  largest: ["for (;;) await wants({}, 1_000_000);", TOO_MUCH],
  // 1,000 small ones, each after the last was taken, and all at once: into 20 files each, since all these plugins and the honest one have 200 together
  small: ["for (let n = 0; n < 1000; n += 1) await wants({ name: `${n % 20}.txt` }, 1);", TOO_MUCH],
  at_once: ["for (let n = 0; n < 1000; n += 1) wants({ name: `${n % 20}.txt` }, 1);", BUSY],
  reads: ["for (;;) await wants({ does: 'read' });", TOO_MUCH],
};
const REACHES = around(`await wants({}, 1); const came = []; for (const name of ${JSON.stringify(NAMES)}) for (const what of [{ does: "write", name }, { does: "read", name }, { does: "move", to: name }, { does: "remove", name }]) came.push((await wants(what, what.does === "write" ? 1 : undefined)).refused ?? "taken");
  const { files } = await wants({ does: "list" }); shows([...new Set(came)].sort().join() + "; " + files.map(({ name }) => name).join());`);
/** Writes so many small files, one after the other. */
const saves = (count) => `export default ({ draw, files }) => { let text = "waits"; draw(() => [{ type: "notice", text }, { type: "row", pieces: [{ button: "Go", id: "go", action: async () => {
  for (let n = 0; n < ${count}; n += 1) await files.write(\`\${n}.txt\`, "x".repeat(1000)); text = (await files.list()).length + " files"; } }] }]); };`;
/** Announces a new file and is ended before it hands it over: its next drawing is no file. */
const HALF = `const { post } = setTimeout.around; export default async ({ draw, files }) => { const had = await files.read("a.txt"); if (had === null) await files.write("a.txt", "the old one"); let text = had ?? "wrote it";
  draw(() => [{ type: "notice", text }, { type: "row", pieces: [{ button: "Go", id: "go", action: () => { post('{"type":"file","does":"write","name":"a.txt","bytes":1000000}'); text = "announced"; } }] }]); };`;

for (const guarded of [true, false]) {
  test(`a plugin that goes around the kit gets at no file but its own${guarded ? "" : ", also without a guard"}, is ended for handing over too much, and holds the reader up for ${LONGEST_HOLD} ms at most`, { skip: notHere() }, async (t) => {
    const files = { ...Object.fromEntries(Object.entries(ATTACKS).map(([name, [sends]]) => [name, around(sends)])), reaches: REACHES, ...(guarded && { saves: saves(50), half: HALF }) };
    const change = (its) => {
      its["plugin-kit.js"] = `${AROUND}${its["plugin-kit.js"]}`;
      if (!guarded) its["plugin-guard.js"] = THROUGH;
    };
    await opened(t, { ours: ["own_a"], files, change }, async ({ run, until, draws, state }) => {
      await draws();
      const held = {};
      const goes = async (name, does) => {
        await run("anew()");
        await run(`click("${name}")`);
        await does();
        held[name] = await run("held()");
      };
      for (const [name, [, why]] of Object.entries(ATTACKS)) {
        await goes(name, () => until((now) => now[name].problem !== "", 30));
        // The reader answers each before it hears the next, so without a guard what comes all at once is too much and not too early
        assert.equal(state()[name].problem, `Title of ${name} was ended: ${guarded || why !== BUSY ? why : TOO_MUCH}. It starts again 45 seconds after that.`);
      }
      await goes("reaches", () => run('shows("reaches", "name of Windows,no name; a.txt")'));
      if (guarded) {
        await goes("saves", () => run('shows("saves", "50 files")'));
        await goes("half", () => until((now) => now.half.problem.includes(OTHERS), 30));
        await run("forward(45)");
        await run('shows("half", "the old one")');
      }
      t.diagnostic(`held up at most, in ms: ${Object.entries(held).map(([name, time]) => `${name} ${time.toFixed(0)}`).join(", ")}`);
      assert.ok(Object.values(held).every((time) => time <= LONGEST_HOLD), JSON.stringify(held));
      for (const name of ["own_a", "reaches", ...(guarded ? ["saves"] : [])]) assert.deepEqual([state()[name].on, state()[name].again, state()[name].problem], [true, 0, ""], name);
    });
  });
}

// All plugins from files have 200 files together, and its settings are one of them. So this one is alone. With fewer it is beside the others above
test(`an honest plugin writes 199 small files one after the other, and holds the reader up for ${LONGEST_HOLD} ms at most`, { skip: notHere() }, async (t) => {
  await opened(t, { ours: ["own_a"], files: { saves: saves(199) } }, async ({ run, draws, state }) => {
    await draws();
    await run("anew()");
    await run('click("saves")');
    await run('shows("saves", "199 files")');
    const held = await run("held()");
    t.diagnostic(`held up at most: ${held.toFixed(0)} ms`);
    assert.ok(held <= LONGEST_HOLD, `${held} ms`);
    for (const name of ["own_a", "saves"]) assert.deepEqual([state()[name].on, state()[name].again, state()[name].problem], [true, 0, ""], name);
  });
});

/** Has saved as often as it may when it is ended, and saves once more. */
const OFTEN = `export default async ({ data, end, files }) => { const last = await files.read("last.txt"); let wrote = 0;
  void (async () => { for (; wrote < 210; wrote += 1) await files.write("a.txt", "x"); })(); data(() => ({ wrote, last })); end(() => files.write("last.txt", "saved")); };`;
/** The first time it writes two files of equal size. The next time both have the time at which they were put back, and it gives one the name of the other. */
const SWAPS = `export default async ({ data, files }) => { const old = await files.read("old.txt"), now = await files.read("now.txt");
  if (old === null) { await files.write("old.txt", "AAAA"); await files.write("now.txt", "BBBB"); } else if (now !== null) { await files.remove("old.txt"); await files.move("now.txt", "old.txt"); } data(() => ({ old, now })); };`;
/** Its end never comes. */
const NEVER_ENDS = 'export default ({ draw, end }) => { draw(() => [{ type: "notice", text: "here" }]); end(() => new Promise(() => {})); };';

/** Keeps how often it was clicked, and at its end what it knew last. */
const KEEPS = `export default async ({ data, draw, end, files }) => { let count = Number(await files.read("count.txt") ?? 0); const last = await files.read("last.txt");
  draw(() => [{ type: "row", pieces: [{ button: "Go", id: "go", action: () => { count += 1; return files.write("count.txt", String(count)); } }] }]); data(() => ({ count, last }));
  end(() => files.write("last.txt", "at " + count)); };`;

test("only the reader that has a player's data runs plugins, and the next one finds what they saved last, also at their end", { skip: noBrowser() || noLibrary() || noReader() }, async (t) => {
  const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "keeps.js": plugin("keeps", KEEPS), "often.js": plugin("often", OFTEN), "swaps.js": plugin("swaps", SWAPS), "plugins.json": '{"ours": ["keeps.js", "often.js", "swaps.js"], "files": []}' };
  const seen = await played(t, { "index.html": pageWith("/plugin-files.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-files.js"), ...filesOf("lib/"), ...Object.fromEntries(Object.entries(its).map(([name, data]) => [`reader/1-0/${name}`, data])) }, folderFor(t));
  assert.deepEqual(seen, { first: { count: 0, last: null }, clicked: 3, beside: ["waiting", 3, 0], second: { count: 3, last: "at 3" }, finished: null, third: { count: 4, last: "at 4" }, frames: 0,
    often: [null, "saved"], swaps: [{ old: null, now: null }, { old: "AAAA", now: "BBBB" }, { old: "BBBB", now: null }] });
});

test("a plugin that never ends does not put off what everybody else has to save, and its log says that it was ended", { skip: noBrowser() || noLibrary() || noReader() }, async (t) => {
  const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "keeps.js": plugin("keeps", KEEPS), "never.js": plugin("never", NEVER_ENDS), "plugins.json": '{"ours": ["keeps.js", "never.js"], "files": []}' };
  const { saved, took, log } = await played(t, { "index.html": pageWith("/plugin-slow-end.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-slow-end.js"), ...filesOf("lib/"), ...Object.fromEntries(Object.entries(its).map(([name, data]) => [`reader/1-0/${name}`, data])) }, folderFor(t));
  t.diagnostic(`saved after ${saved.toFixed(0)} ms, ended after ${took.toFixed(0)}`);
  assert.ok(took > 1900 && saved < took - 1000, `saved after ${saved} ms, ended after ${took}`);
  assert.deepEqual(log.map((line) => /the plugin (.*?) \(its log/.exec(line)[1]), ["never was ended forcibly: it did not end within 2 seconds"]);
});
