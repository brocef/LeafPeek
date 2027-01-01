// What gate.mjs changes in the files that it gives out, and how it counts.
import { strict as assert } from "node:assert";

/** Puts a clock around the kit in the plugin's worker. It notes how long the worker is busy with each message, from its arrival until nothing of it is left to do: reading the text, the plugin's own functions, the kit's check and
 * writing the answer. The kit takes the clock away from the plugin, so what is needed is taken before it, and nobody but this script asks for the times. */
export function withClock(kit) {
  return `{
const clock = performance.now.bind(performance), hears = addEventListener.bind(globalThis), post = postMessage.bind(globalThis);
const { parse, stringify } = JSON, noted = [];
let one = null;
const parts = (name, work) => (...given) => { const began = clock(); try { return work(...given); } finally { if (one) one[name] += clock() - began; } };
JSON.parse = parts("reads", parse);
JSON.stringify = parts("writes", stringify);
hears("message", (event) => {
  if (event.data === "MEASURE") { event.stopImmediatePropagation(); post("MEASURED" + stringify(noted.splice(0))); return; }
  const text = typeof event.data === "string" ? event.data : null;
  one = { kind: text === null ? "given" : /^\\{"type": ?"(\\w+)"/.exec(text)?.[1] ?? "another", letters: text?.length ?? 0, open: text !== null && /"inventory": ?\\{"value"/.test(text), took: 0, reads: 0, writes: 0, answer: 0 };
  one.began = clock();
});
globalThis.postMessage = (text) => { if (one && typeof text === "string") one.answer = Math.max(one.answer, text.length); post(text); };
${kit}
hears("message", () => { if (!one) return; one.took = clock() - one.began; delete one.began; noted.push(one); one = null; });
}`;
}

/** A plugin that does nothing and asks for no table: what it needs is the browser's, the guard's and the kit's. */
export const EMPTY = `/* leafpeek-plugin
name: empty
title: Empty
version: 1.0.0
kit: 1
reads: []
*/
export default (leafpeek) => { leafpeek.draw(() => []); leafpeek.data(() => ({ empty: true })); };`;

/** The button with which a plugin begins what it is there for, of those that do little before. It is pressed in each copy once it is drawn, and a run in which one of them does
 * not go on at the end does not count. What such a plugin reads is read in every run for the times, also in those without it, since the plugins of `asksFor` run beside it there: else the reading of the inventory and of the messages, some
 * 5 ms a picture, would count as the plugin's. They are left out where only the start is counted, which they would make longer without the plugin too, and in the runs for the memory: all plugins share one process, so they would be counted. */
export const BEGINS = { progression_tracker: { button: "Start session", goesOn: ["running", "waits"] } };

/** Two plugins that do nothing. Together they have LeafPeek read all that this plugin reads, and neither asks for the same as it. So LeafPeek still makes the text of each state for the plugin itself: one for two plugins that ask for the
 * same is made once (rust/host/src/plugins/running.rs), and then it would be missing from what the plugin costs. */
export function asksFor(file) {
  const reads = /^reads: \[(.+?)\]/m.exec(file)?.[1].split(",").map((name) => name.trim()) ?? [];
  assert.ok(reads.length >= 2, "a plugin that reads fewer than two panels by their names cannot be stood in for");
  const half = Math.ceil(reads.length / 2);
  return [reads.slice(0, half), reads.slice(half)].map((some, at) => ({ name: `asks_${at + 1}`, file: EMPTY.replace("name: empty", `name: asks_${at + 1}`).replace("title: Empty", `title: Asks ${at + 1}`).replace("reads: []", `reads: [${some.join(", ")}]`) }));
}

/** So many things are told to such a plugin for a long session, of so many kinds: one every 2.5 seconds for 7 hours. */
export const LONG = { many: 10_000, kinds: 100 };

/** So many kinds of items of the game's table, from all three tabs in which drops are counted. */
export function kindsOfItems(table, many = LONG.kinds) {
  const of = (category) => table.items.filter((item) => item.category === category && !item.cash), tabs = ["Equip", "Use", "Etc"].map(of);
  return Array.from({ length: many }, (_, at) => { const tab = tabs[at % tabs.length], { name, category, id } = tab[Math.floor((at / many) * tab.length)]; return { name, category, id }; });
}

/** A plugin's name and title, as its manifest has them. */
export const ofManifest = (file) => Object.fromEntries(["name", "title"].map((field) => [field, new RegExp(`^${field}: (.+)$`, "m").exec(file)[1]]));

/** The plugin's file under another name, as if it were another plugin, and turned on. The first one too, since LeafPeek's program can have one of its name. */
export function named(file, number) {
  const other = file.replace(/^name: (\w+)$/m, `name: $1_${number}`).replace(/^title: (.+)$/m, `title: $1 ${number}`).replace(/^on: false.*\n/m, "");
  assert.notEqual(other, file, "the plugin's file has no name to change");
  return other;
}

const BUSY = "const busy = (milliseconds) => { const end = Date.now() + milliseconds; while (Date.now() < end); };";
/** Faults to plant in the plugin, to see that the script finds them. Each says which limits it has to break. */
export const FAULTS = {
  slow: { breaks: ["own", "view"], at: "draw", code: "busy(30);" },
  large: { breaks: ["memory1", "memory4"], at: "start", code: "globalThis.held = new Uint8Array(20e6).fill(1);" },
  late: { breaks: ["first"], at: "start", code: "busy(800);" },
  heavy: { breaks: ["work"], at: "data", code: "found = { ...found, more: Array.from({ length: 9000 }, (_, at) => at + state.time) };" },
};

export function planted(file, fault) {
  if (!fault) return file;
  const { at, code } = FAULTS[fault], end = "export { plugin as default };";
  assert.ok(file.includes(end), "the plugin's file ends in another way than this script knows");
  const around = (name) => (at === name ? `(work) => leafpeek.${name}((state) => { let found = work(state); ${code} return found; })` : `(work) => leafpeek.${name}(work)`);
  return file.replace(end, `${BUSY}
export default (leafpeek) => {
  ${at === "start" ? code : ""}
  const its = { draw: ${around("draw")}, data: ${around("data")} };
  return plugin(new Proxy({}, { get: (_, name) => its[name] ?? (typeof leafpeek[name] === "function" ? leafpeek[name].bind(leafpeek) : leafpeek[name]) }));
};`);
}

/** The value below which so many of a hundred lie. */
export function of100(list, many) {
  if (list.length === 0) return NaN;
  const sorted = [...list].sort((one, other) => one - other);
  return sorted[Math.min(sorted.length - 1, Math.ceil((many / 100) * sorted.length) - 1)];
}
export const median = (list) => of100(list, 50);

/** For each picture the median over the runs, or what `takes` makes of them. Each run looked at every one to its end, else gate.mjs refused it. */
export function perPicture(runs, of, takes = median) {
  const all = new Map();
  for (const run of runs) for (const look of run.looks) all.set(look.number, [...(all.get(look.number) ?? []), of(look)]);
  return new Map([...all].map(([number, times]) => [number, takes(times)]));
}

/** How much more each picture took in `runs` than in `than`. */
export function added(runs, than, of, takes) {
  const [one, other] = [perPicture(runs, of, takes), perPicture(than, of, takes)];
  return [...one].flatMap(([number, time]) => (other.has(number) ? [time - other.get(number)] : []));
}

/** What the reader's own work consists of, as gate-worker.js tells it apart. */
export const KINDS = {
  reading: "The calls that read the picture. The work of the plugins inside the program is in them, and without a plugin that is shut in the view too",
  sent: "Handing messages for the plugins to the browser",
  heard: "The plugins' answers: taking and checking them, without the view",
  view: "The last answer that the view waited for, and making the view",
  lives: "Asking each guard once a second whether it lives, and its answers",
  texts: "Reading and writing JSON between LeafPeek's program and its worker",
  page: "Telling the page",
  other: "All other calls",
};

const mean = (list) => list.reduce((sum, one) => sum + one, 0) / list.length;

/** For each kind of work: its time and its calls for each picture, how much more it is than in `than`, and the same in the twentieth of the pictures to which the most was added. That is where the number at 95 of 100 comes from. */
export function kindsOf(runs, than) {
  const [work, usual] = [runs, than].map((some) => perPicture(some, (look) => look.work)), more = (number) => work.get(number) - usual.get(number);
  const all = [...work.keys()].sort((one, other) => more(other) - more(one)), most = all.slice(0, Math.ceil(all.length / 20));
  return Object.keys(KINDS).map((kind) => {
    const [took, before, calls] = [[runs, "took"], [than, "took"], [runs, "calls"]].map(([some, what]) => perPicture(some, (look) => look.kinds[kind]?.[what] ?? 0));
    const added = (numbers) => mean(numbers.map((number) => took.get(number) - before.get(number)));
    return { kind, took: mean([...took.values()]), calls: mean([...calls.values()]), added: added(all), most: added(most) };
  });
}
