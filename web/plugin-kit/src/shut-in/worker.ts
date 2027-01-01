// The plugin's own worker: the kit, which loads the plugin's file and passes LeafPeek's messages on to it.
//
// The plugin shares this worker with the kit and can change all of it. So nothing here is a protection; the guard and the reader check what comes out (guard.ts, web/library/src/reader/plugins/channels.ts).
import { FAILED, LONGEST, READY } from "../../../library/src/reader/plugins/allowed.js";
import type { FileAnswer, Given } from "../../../library/src/reader/plugins/handed.js";
import { oneLine } from "../../../library/src/reader/plugins/one-line.js";
import { COMPUTERS_CLOCK } from "../computers-clock.js";
import { consoleFor } from "../console.js";
import { errorRow } from "../errors.js";
import { cut, textOr, traceOf } from "../in-words.js";
import { Running } from "../kit.js";
import { LANGUAGE, PROMISED } from "../language.js";
import type { Plugin } from "../leafpeek.js";
import type { Draw, FromPlugin, Hello, ToPlugin } from "../protocol.js";
import type { TableTexts } from "../tables.js";
import type { DatabaseScript } from "./database-script.js";
import type { Browser, Mishap, Port } from "./browser.js";
import { FilesOfLeafPeek } from "./files.js";
import { Log } from "./log.js";
import { takeAway } from "./take-away.js";

export type Scope = Browser & { TextDecoder: new () => { decode(bytes: ArrayBuffer): string } } & Pick<Port, "onmessage" | "postMessage"> & { addEventListener(kind: "error" | "unhandledrejection", hears: (event: Mishap) => void): void; console: { log(...said: string[]): void; error(...said: string[]): void } };

/** What the script of the databases has laid there, which comes before the kit's for a plugin that keeps one. It is gone before the plugin's file is loaded. */
function databasesIn(scope: object): DatabaseScript | undefined {
  const { leafpeekDatabases: made } = scope as { leafpeekDatabases?: DatabaseScript };
  Reflect.deleteProperty(scope, "leafpeekDatabases");
  return made;
}

/** The error, and below it where it happened: some browsers leave the first out of the second. */
const whole = (error: unknown): string => textOr(() => {
  if (!(error instanceof Error)) return String(error);
  const text = `${error.name}: ${cut(String(error.message))}`, trace = traceOf(error);
  return trace.includes(error.message) ? trace : `${text}\n${trace}`;
});

/** @param load imports a module of this address. Only a script itself can say `import()` */
export function pluginIn(scope: Scope, load: (address: string) => Promise<{ default?: unknown }>): void {
  // All that is used later is taken from the scope here, before the names go
  const { Blob, TextDecoder, URL, performance, setTimeout, console: browsers } = scope;
  const post = scope.postMessage.bind(scope), now = performance.now.bind(performance), databases = databasesIn(scope);
  const send = (message: FromPlugin): void => post(JSON.stringify(message));
  const waiting: string[] = [];
  let name = "", plugin: Plugin | undefined, running: Running | undefined, manifest: Given["manifest"], tables: TableTexts, files: FilesOfLeafPeek | undefined, store: ArrayBuffer | undefined, over = false;
  /** A page shows a plugin's log nowhere. So whoever writes the plugin finds it in the browser's own tools too. With `%s` no sign in a line counts as one of the console's.
   * The plugin goes on, or is ended, whether the console takes it or not. */
  const shows = (line: string, to: "log" | "error" = "log"): void => {
    try {
      browsers[to]("%s: %s", name, line.split("\n").map(oneLine).join("\n    ")); // moved in, so that no line of it looks like another's
    } catch {
      // nothing else could tell of it
    }
  };
  const log = new Log((line) => { send({ type: "log", line }); shows(line); }, now);
  /** Whether the plugin's function is over, which may be async. Until then every message waits. */
  let ready = false;

  const fail = (error: unknown): void => {
    if (over) return;
    over = true;
    log.early().forEach((line) => shows(line));
    shows(whole(error).slice(0, 2000), "error");
    const { type, ...rest } = { type: "failed", why: whole(error).slice(0, 2000), log: log.early() } satisfies FromPlugin;
    post(`${FAILED}${JSON.stringify(rest).slice(1)}`); // by these letters the guard knows it
  };
  /** An error that nobody caught, such as one in a function of `setTimeout`. */
  const uncaught = (event: Mishap): void => {
    event.preventDefault();
    whole(event.error ?? event.reason ?? event.message).split("\n").forEach(log.write);
  };

  function draw(drawing: Draw): void {
    const text = JSON.stringify(drawing);
    if (text.length <= LONGEST) return post(text);
    const row = errorRow(new RangeError(`the drawing has ${text.length} letters as LeafPeek sends it, and at most ${LONGEST} are taken`));
    send({ type: "draw", shapes: [], panel: [row as Draw["panel"][number]], data: null });
  }

  function take(text: string): void {
    const message = JSON.parse(text) as ToPlugin;
    if (!running) {
      running = new Running(plugin!, message as Hello, { where: "page", clock: COMPUTERS_CLOCK, manifest, tables, files: files!.folder, databases: databases && store && databases(files!.databases(store)), log: log.write });
      if (running.starting) void running.starting.then(() => { begins(); takeAll(); }, fail);
      else begins();
      return;
    }
    // For whoever writes the plugin and has the browser's own tools open. The plugin's log says it too
    if (message.type === "refused") return void browsers.error(message.why);
    if (message.type === "goodbye") files!.ends();
    const answer = running.receive(message);
    if (answer instanceof Promise) void answer.then(() => send({ type: "bye" }));
    else if (answer) draw(answer);
    log.tellLeft();
  }

  function begins(): void {
    if (over) return;
    ready = true;
    post(READY);
    log.begin();
  }

  function takeAll(): void {
    while (!over && waiting.length > 0 && (ready || !running)) {
      const begun = ready;
      try {
        take(waiting.shift()!);
      } catch (error) {
        if (!begun) return fail(error);
        whole(error).split("\n").forEach(log.write);
      }
    }
  }

  scope.onmessage = ({ data }) => {
    if (typeof data === "string") {
      waiting.push(data);
      if (plugin) takeAll();
      return;
    }
    if (files) return files.answered(data as FileAnswer);
    const given = data as Given;
    name = given.name;
    ({ manifest, store } = given);
    tables = Object.fromEntries(Object.entries(given.tables).map(([file, bytes]) => [file, new TextDecoder().decode(bytes)]));
    files = new FilesOfLeafPeek({
      send(message, bytes) {
        post(JSON.stringify(message));
        if (bytes) post(bytes, [bytes]);
      },
      now, after: (does, milliseconds) => void setTimeout.call(scope, does, milliseconds), room: given.room, log: log.write,
      ...(store && { keptBack: given.room }), // the last changes of a database can be all of it
    });
    // The browser names the file so in the trace of an error, and not by an address that says nothing
    const address = URL.createObjectURL(new Blob([given.file, `\n//# sourceURL=${given.name}.js`], { type: "text/javascript" }));
    load(address).then((file) => {
      URL.revokeObjectURL(address);
      if (typeof file.default !== "function") throw new TypeError("the plugin's file gives no function as its default");
      plugin = file.default as Plugin;
      takeAll();
    }).catch(fail);
  };
  scope.addEventListener("error", uncaught);
  scope.addEventListener("unhandledrejection", uncaught);
  takeAway(scope, new Set([...LANGUAGE, ...PROMISED]));
  (scope as { console: unknown }).console = consoleFor(log.write);
}
