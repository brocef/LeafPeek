// Runs LeafPeek in this worker, one call after the other, for tests/browser/as-python.test.mjs. The clock stands still but for what a step says, so it gets the very same times as
// the one in Python got, and all that both say can be compared.
//
// LeafPeek's own plugins that are files would each run shut in, and draw a moment later. Here the kit runs them in this worker, and what they say is heard at once, so that the view after a step has what they draw of it, as Python's had. What they want of their files is done in the same step too.
import { rust } from "./lib/reader/rust.js";
import { READY } from "./lib/reader/plugins/allowed.js";
import { fileOf, OWN } from "./lib/reader/plugins/own.js";
import { filesOf } from "./lib/reader/plugins/tables.js";
import { Running } from "./kit/running.js";
import { readWhole, writeWhole } from "./whole-files.mjs";

let now = 1000, reader, program;
const lines = [], real = performance.now.bind(performance);
for (const how of ["log", "warn", "error"]) console[how] = (...what) => lines.push([how, what.map(String).join(" ")]);

async function pixelsOf(address) {
  // The page gives them, since this worker may load only what lies beside it
  const picture = await createImageBitmap(new Blob([address], { type: "image/png" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const pen = new OffscreenCanvas(picture.width, picture.height).getContext("2d", { willReadFrequently: true });
  pen.drawImage(picture, 0, 0);
  return pen.getImageData(0, 0, picture.width, picture.height);
}

/** The time of this worker's own clock, also for the plugins, in the zone of the computer. */
const CLOCK = { seconds: () => Date.now() / 1000, date: () => { const ahead = -new Date(Date.now()).getTimezoneOffset(), two = (number) => String(number).padStart(2, "0"); return `${new Date(Date.now() + ahead * 60_000).toISOString().slice(0, 19)}${ahead < 0 ? "-" : "+"}${two(Math.floor(Math.abs(ahead) / 60))}:${two(Math.abs(ahead) % 60)}`; } };

/** The plugins that run, by the numbers of their channels. */
const runs = new Map();
const load = async (names, how) => Object.fromEntries(await Promise.all(names.map(async (name) => [name, await how(name)])));
let plugins, tables;
/** Not before the first message is heard: one that comes while a module waits can be lost. */
async function open() {
  plugins = await load(OWN, async (name) => (await import(`./${fileOf(name)}`)).default);
  tables = await load(filesOf(["items", "equipment", "maps"]), async (name) => (await fetch(new URL(`table-${name}`, location.href))).text());
}

/** What LeafPeek said and nobody has looked at yet. */
const told = [];
/** A plugin's files, which LeafPeek has: what it wants of them goes there as from a plugin that is shut in (web/plugin-kit/src/shut-in/files.ts), and `answers` of LeafPeek's list settles it. */
const settles = new Map();
const theFilesOf = (channel) => ({ bytes, ...wanted }) => new Promise((settle) => {
  settles.set(channel, settle);
  told.push(reader.file_heard(channel, JSON.stringify({ type: "file", ...wanted, ...(bytes && { bytes: bytes.length }) }), bytes?.buffer ?? null));
});
/** Settles once all has run that waits for nothing from outside. */
const turn = () => new Promise((settle) => { const { port1, port2 } = new MessageChannel(); port1.onmessage = () => { port1.close(); settle(); }; port2.postMessage(0); });

/** What LeafPeek has the page do for its plugins, done at once. Gives the step's answer as one without such plugins has it: with the last view that follows from it. */
async function withPlugins(answer) {
  let last = null, unseen = false; // whether a plugin has drawn for the first time since the last view
  const lines = (channel) => (line) => told.push(reader.heard(channel, JSON.stringify({ type: "log", line })));
  told.push(answer);
  for (let one; ;) {
    if (!told.length) await turn();
    if ((one = told.shift()) === undefined && !unseen) break;
    if (one === undefined) { // LeafPeek makes one more view for the first drawing, and has the others in its next step. Here they are to be in this one
      unseen = false;
      one = reader.view();
    }
    if (!one) continue;
    const { plugins: toDo = [], waits: _, ...rest } = JSON.parse(one);
    last = { ...last, ...Object.fromEntries(Object.entries(rest).filter(([name, value]) => last === null || value !== null || last[name] === undefined)) };
    for (const { start, name, manifest, to, text, end, answers, read, size } of toDo) {
      if (start !== undefined) runs.set(start, { name, manifest });
      if (end !== undefined) runs.delete(end);
      if (answers !== undefined) {
        const { refused, there, files: list } = JSON.parse(text);
        settles.get(answers)({ refused, bytes: there === false || read === undefined ? null : new Uint8Array(reader.file(read, size)), files: list });
      }
      const run = runs.get(to);
      if (!run) continue;
      const message = JSON.parse(text);
      if (!run.runs) {
        run.runs = new Running(plugins[run.name], message, { where: "page", clock: CLOCK, manifest: run.manifest, tables, files: theFilesOf(to), log: lines(to) });
        const begins = () => told.push(reader.heard(to, READY));
        if (run.runs.starting) {
          run.waiting = []; // until its function is over, as in its worker (web/plugin-kit/src/shut-in/worker.ts)
          void run.runs.starting.then(() => { begins(); told.push(JSON.stringify({ plugins: run.waiting })); delete run.waiting; });
        } else {
          begins();
        }
        continue;
      }
      if (run.waiting) {
        run.waiting.push({ to, text });
        continue;
      }
      const said = run.runs.receive(message);
      if (said instanceof Promise) void said.then(() => told.push(reader.heard(to, JSON.stringify({ type: "bye" }))));
      else if (said) {
        const gave = reader.heard(to, JSON.stringify(said));
        unseen = (unseen || !run.drew) && !(gave && JSON.parse(gave).view);
        run.drew = true;
        told.push(gave);
      }
    }
  }
  return JSON.stringify(last);
}

const base64 = (bytes) => { let text = ""; for (const byte of bytes) text += String.fromCharCode(byte); return btoa(text); };
const files = (withBytes) => Object.fromEntries(program.folder.walk().files.map(({ path, size, changed }) => [path, { size, changed, ...(withBytes && { bytes: base64(readWhole(program.folder, path, size)) }) }]));

async function made({ kept, checking, start }) {
  const began = real();
  [program] = await Promise.all([rust(() => {}), open()]);
  const loaded = real() - began;
  [performance.now, Date.now] = [() => now, () => 1_798_400_000_000 + now];
  now = start ?? now;
  for (const [path, bytes] of Object.entries(kept ?? {})) writeWhole(program.folder, path, Uint8Array.from(atob(bytes), (one) => one.charCodeAt(0)));
  reader = program.make(checking ?? false);
  return { format: program.format, loaded, started: real() - began };
}

async function step({ later = 250, call, given = [], picture, withBytes = false }) {
  now += later;
  const pixels = picture && (await pixelsOf(picture)), began = real();
  let answer;
  try {
    if (call === "close") await withPlugins(reader.goodbye()); // as work.ts, which then waits for the plugins. Here each answers at once
    answer = picture ? reader.picture(pixels.data, pixels.width, pixels.height) : call === "nothing" ? null : reader[call](...given);
  } catch (error) {
    answer = { failed: String(error?.message ?? error).trim().split("\n").at(-1) };
  }
  const took = real() - began;
  if (picture || ["step", "again", "handle", "begin"].includes(call)) answer = typeof answer === "string" ? await withPlugins(answer) : answer;
  return { answer: answer ?? null, took, lines: lines.splice(0), files: files(withBytes) };
}

onmessage = async ({ data }) => {
  try {
    postMessage({ told: data.who ? await made(data) : await step(data) });
  } catch (error) {
    postMessage({ failed: String(error?.stack ?? error), lines });
  }
};
