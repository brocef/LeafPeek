// Starts plugins that do as they should and plugins that go around the kit, and tells the test's server what the reader heard of each.
import { readerForPlugins, tell, text } from "/plugins.js";

/** A plugin in the place of the kit, which sends what it likes. */
const around = (script) => ({ file: "", kit: `const ready = '{"type":"ready"}', x = (letters) => "x".repeat(letters);\n${script}` });
/** In the place of the guard: passes everything on, as if there were none. */
const THROUGH = `onmessage = ({ data, ports: [reader] }) => {
  const worker = new Worker(URL.createObjectURL(new Blob([data.kit])));
  worker.onmessage = ({ data, ports }) => reader.postMessage(data, data instanceof OffscreenCanvas ? [data] : ports);
  worker.postMessage(data.given);
};`;
const [GETTER, FLOOD] = [`postMessage(ready); postMessage({ get type() { return "ready"; }, answer: "1" });`, `postMessage(ready); for (;;) postMessage("x");`];
const HOSTILE = {
  "an object": `postMessage(ready); postMessage({ type: "draw" });`,
  "an object with a getter": GETTER,
  "a list": `postMessage(ready); postMessage([ready]);`,
  "a number": `postMessage(ready); postMessage(5);`,
  "nothing": `postMessage(ready); postMessage(null);`,
  "a text as an object": `postMessage(new String(ready));`,
  "the guard's own words": `postMessage(ready); postMessage({ ended: "made up" });`,
  "bytes": `postMessage(ready); const bytes = new ArrayBuffer(8); postMessage(bytes, [bytes]);`,
  "bytes that can grow": `postMessage(ready); postMessage(new ArrayBuffer(8, { maxByteLength: 1e9 }));`,
  "a picture": `postMessage(ready); const picture = new OffscreenCanvas(9, 9); postMessage(picture, [picture]);`,
  "a text with a channel": `postMessage(ready); postMessage("x", [new MessageChannel().port1]);`,
  "an object with a channel": `postMessage(ready); const { port1 } = new MessageChannel(); postMessage({ port1 }, [port1]);`,
  "a text of 1,000,001 letters": `postMessage(ready); postMessage(x(1_000_001));`,
  "something before it is ready": `postMessage('{"type":"draw"}'); postMessage(ready);`,
  "ready twice": `postMessage(ready); postMessage(ready);`,
  "something after it failed": `postMessage('{"type":"failed","why":"made up"}'); postMessage(ready); postMessage("x");`,
};
const ALONE = { // the browser would hand all of these to the reader without the guard
  "small texts without a pause": FLOOD,
  "small texts without a pause, before it is ready": `for (;;) postMessage("x");`,
  "a text of 500,000,000 letters": `postMessage(ready); postMessage(x(500_000_000));`,
  "large texts": `postMessage(ready); for (;;) postMessage(x(900_000));`,
  "an error": `postMessage(ready); throw new Error("a made-up error");`,
};

try {
  const { reader, told, next, does } = readerForPlugins();
  /** What the reader heard of a plugin up to its end, or up to here. */
  const endOf = async (name) => {
    const heard = [];
    for (;;) {
      const how = await next(name, "ready", "said", "ended", "failed").then((how) => how);
      heard.push(how);
      if (typeof how === "string" ? how.startsWith("it ") || how.startsWith("its ") : how?.why) return { heard: heard.length - 1, how };
    }
  };

  await step("runs an example");
  does("start", { name: "counter", file: await text("/kill-counter.js"), events: ["exp_received"] });
  await next("counter", "ready");
  const state = JSON.stringify({ type: "state", time: 5, values: {}, unread: [], areas: {} });
  does("send", { name: "counter", text: JSON.stringify({ type: "event", event: { kind: "exp_received", time: 4, data: { amount: 5 } } }) });
  does("send", { name: "counter", text: state });
  const counter = JSON.parse(await next("counter", "said"));

  await step("runs one with a table");
  does("start", { name: "table", tables: ["items"], file: `export default (leafpeek) => { leafpeek.draw(() => [{ type: "notice", text: leafpeek.items.named("Red Potion") ? "known" : "unknown" }]); leafpeek.end(() => leafpeek.log("ends")); setTimeout(() => { throw new Error("nobody caught this"); }); }` });
  await next("table", "ready");
  const uncaught = JSON.parse(await next("table", "said"));
  does("send", { name: "table", text: state });
  const table = [];
  while (table.at(-1)?.type !== "draw") table.push(JSON.parse(await next("table", "said"))); // the lines of the trace come before
  does("send", { name: "table", text: '{"type":"goodbye"}' });
  const goodbye = [JSON.parse(await next("table", "said")), JSON.parse(await next("table", "said"))];

  // The kit and the table are handed over and not copied, so what one plugin got is gone for all others
  await step("runs two more with a table at once, and one again after its end");
  const tables = [], knows = (name) => does("start", { name, tables: ["items"], file: 'export default (leafpeek) => leafpeek.draw(() => [{ type: "notice", text: leafpeek.items.named("Red Potion")?.name }]);' });
  const draws = async (name) => { await next(name, "ready"); does("send", { name, text: state }); tables.push(JSON.parse(await next(name, "said")).panel[0].text); };
  knows("second");
  knows("third");
  await draws("second");
  await draws("third");
  does("end", { name: "second" });
  knows("second again");
  await draws("second again");
  for (const name of ["third", "second again"]) does("end", { name });

  await step("starts some that cannot start");
  const failures = {};
  for (const [name, file] of Object.entries({
    "no function": "export default 5;", "no default": "", "no JavaScript": "export default (", "an error": `console.log("a line"); export default () => { throw new Error("made up"); };`,
    "a function that is async and fails": "export default async () => { await null; throw new Error('made up later'); };", "an import": 'import "/x.js"; export default () => {};',
  })) {
    does("start", { name, file });
    failures[name] = (await endOf(name)).how;
  }

  await step("lets one write many lines");
  does("start", { name: "lines", file: "export default (leafpeek) => { const write = () => { for (let n = 0; n < 5000; n += 1) leafpeek.log(String(n)); }; write(); leafpeek.draw(() => { write(); return []; }); };" });
  await next("lines", "ready");
  does("send", { name: "lines", text: state });
  let lines = 0;
  while (JSON.parse(await next("lines", "said")).type !== "draw") lines += 1;

  await step("asks a guard whose plugin never comes to an end, and one without a plugin");
  does("start", { name: "loop", ...around("postMessage(ready); for (;;);") });
  await next("loop", "ready");
  does("start", { name: "guard" });
  const answers = [];
  for (const name of ["loop", "guard"]) { does("ask", { name, question: 7 }); answers.push(await next(name, "answered")); }
  does("send", { name: "counter", text: state });
  answers.push(JSON.parse(await next("counter", "said")).type); // another plugin goes on

  await step("starts hostile ones behind the guard");
  const guarded = {}, unguarded = {};
  for (const [name, script] of Object.entries({ ...HOSTILE, ...ALONE })) {
    does("start", { name, ...around(script) });
    guarded[name] = await endOf(name);
  }
  await step("starts hostile ones without a guard");
  for (const [name, script] of Object.entries({ ...HOSTILE, "4,001 texts": `postMessage(ready); for (let n = 0; n < 4000; n += 1) postMessage("x");` })) {
    does("start", { name: `${name}, bare`, guard: THROUGH, ...around(script) });
    unguarded[name] = await endOf(`${name}, bare`);
  }

  await step("ends all");
  const frames = () => document.querySelectorAll("iframe").length;
  const open = frames(); // counter, table, lines, loop, guard: every other is gone
  does("end", { name: "loop" });
  does("sync", { name: "x" });
  await next("x", "sync");
  const oneLess = frames();
  reader.end();
  await tell("/told", { counter, uncaught, table: table.at(-1), tables, goodbye, failures, lines, answers, guarded, unguarded, frames: [open, oneLess, frames()], left: told.filter(({ what }) => what !== "said") });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
