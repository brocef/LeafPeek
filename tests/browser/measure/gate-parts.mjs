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
  if (event.data === "MEASURE") { event.stopImmediatePropagation(); post("MEASURED" + stringify(noted)); return; }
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

/** The plugin's file under another name, as if it were another plugin. */
export function named(file, number) {
  if (number === 1) return file;
  const other = file.replace(/^name: (\w+)$/m, `name: $1_${number}`).replace(/^title: (.+)$/m, `title: $1 ${number}`);
  assert.notEqual(other, file, "the plugin's file has no name to change");
  return other;
}

const BUSY = "const busy = (milliseconds) => { const end = Date.now() + milliseconds; while (Date.now() < end); };";
/** Faults to plant in the plugin, to see that the script finds them. Each says which limits it has to break. */
export const FAULTS = {
  slow: { breaks: ["own", "view"], at: "draw", code: "busy(30);" },
  large: { breaks: ["memory1", "memory4"], at: "start", code: "globalThis.held = new Uint8Array(150e6).fill(1);" },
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

/** For each picture the median over the runs, or what `takes` makes of them. A picture that one run did not look at to its end counts in none. */
export function perPicture(runs, of, takes = median) {
  const all = new Map();
  for (const run of runs) for (const look of run.looks) if (look.whole !== null) all.set(look.number, [...(all.get(look.number) ?? []), of(look)]);
  return new Map([...all].filter(([, times]) => times.length === runs.length).map(([number, times]) => [number, takes(times)]));
}

/** How much more each picture took in `runs` than in `than`. */
export function added(runs, than, of, takes) {
  const [one, other] = [perPicture(runs, of, takes), perPicture(than, of, takes)];
  return [...one].flatMap(([number, time]) => (other.has(number) ? [time - other.get(number)] : []));
}
