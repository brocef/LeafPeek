// LeafPeek's reader as a worker of a page, with the program that rust.ts loads. It loads from the folder that the worker's file lies in, and nothing from anywhere else.
import { Broke, BROKE_AT_ITS_END } from "./broke.js";
import { cover } from "./covering.js";
import { Hold } from "./hold.js";
import { type Folder, Keeping, OPENING } from "./keeping.js";
import { tellLines } from "./lines.js";
import type { FromReader, Loading, ToReader } from "./messages.js";
import { Pair } from "./pair.js";
import { Pixels, type Reads } from "./pixels.js";
import { BetweenSteps } from "./plugins/between-steps.js";
import { READY } from "./plugins/allowed.js";
import { type Channel, Channels } from "./plugins/channels.js";
import { PluginFiles } from "./plugins/files.js";
import { type Given, bytesOf } from "./plugins/handed.js";
import { keepsPluginsApart } from "./plugins/keeps-apart.js";
import { Loading as LoadsFromFiles, type LoadsPlugins } from "./plugins/loading.js";
import type { TableName } from "./plugins/tables.js";
import { type Core, Reading, type Recovery, type Step } from "./reading.js";
import { copiesOf } from "./store.js";

/** `BrowserReader` of rust/host/src/in_browser.rs. */
export interface Called extends Reads, LoadsPlugins {
  shared_from(browser: string, surface?: string): void;
  /** The pixels of the picture that was read last: red, green, blue and alpha. An error when there is none. */
  last_picture(): Uint8ClampedArray<ArrayBuffer>;
  again(): string;
  step(): string;
  handle(): string;
  share_over(): void;
  showable(): string;
  begin(): string;
  /** In the place of `begin`, for a page without a shared game: only the plugins start that are of use without one. */
  look(): string;
  send(message: string): string;
  hand(plugin: string, data: string): boolean;
  /** Whether a plugin of this name gets anything at all from a page. */
  may_be_handed(plugin: string): boolean;
  /** The view as it is now, for which a step waited that said so. */
  view(): string;
  /** What LeafPeek hands out beside the view, one after another, or null when nothing is left. Asked only for a worker that takes it (`More`). */
  handed_out(): ArrayBuffer | null;
  /** The answer to something that was handed out. The answer here is a step's. */
  handed_in(text: string): string;
  /** What a plugin that runs shut in said. The answer is a step's, or empty when nothing follows from it. */
  heard(channel: number, text: string): string;
  /** What such a plugin wants of its files, with what it writes. The answer is as that of `heard`. */
  file_heard(channel: number, text: string, bytes: ArrayBuffer | null): string;
  /** A copy of a file of LeafPeek's, which has so many bytes. */
  file(path: string, size: number): ArrayBuffer;
  /** Such a plugin wants to write, and there may be no room for the bytes. The answer is as that of `heard`. */
  room_asked(channel: number, text: string): string;
  /** Tells such plugins that they end. The answer is a step's. */
  goodbye(): string;
  /** The guard of such a plugin has answered since it was last asked, a second ago. */
  guard_answered(channel: number): void;
  /** The browser does not seem to start the frame of such a plugin, or does so after all. */
  plugin_unstarted(channel: number, is: boolean): void;
  /** Such a plugin does not run any more. `log`: what it had written before it was ready. `seconds`: for how long nobody had answered, when it is silent. */
  plugin_gone(channel: number, how: "could not start" | "not loaded" | "ended" | "silent", why: string, log: readonly string[], seconds: number): string;
  close(): void;
}

/** What LeafPeek has the worker do for the plugins that run shut in (`rust/web/src/shut_in.rs`). The number is that of the plugin's channel. A plugin that starts is one of the page's files, or one that the player loaded, which
 * lies in LeafPeek's folder. */
type ToDo = { start: number; name: string; manifest: Given["manifest"]; tables: TableName[]; room: number; most: number } & ({ file: number } | { kept: string; size: number }) | { to: number; text: string } | { end: number }
  /** What came of the last thing that the plugin wanted of its files. `read`: the file whose bytes go with it. */
  | { answers: number; text: string; read?: string; size?: number; most: number }
  /** There is room for the bytes that its guard holds back. */
  | { hand_over: number };

/** Takes what LeafPeek hands out beside the view, during a step: so it may not wait. It can answer at any time later. The players' worker has none, and then nothing is asked for and no answer can come in. */
export type More = (handedOut: ArrayBuffer, answer: (text: string) => void) => void;

/** LeafPeek, loaded and not started. */
export interface Program {
  /** The number of what it keeps in a browser (`KEPT_FORMAT`). */
  format: number;
  /** Its folder. What was kept is put there before `make`. */
  folder: Folder;
  /** @param anew it takes the place of one that broke */
  make(checking: boolean, anew?: boolean): Called;
  /** The files of the plugins that are not in the program. LeafPeek names each by its number here. */
  plugins?: readonly string[];
  /** For a program that can break off (broke.ts): another one takes its place, with a copy of its files. Then `make` makes LeafPeek anew. */
  anew?(): void;
}

const page = globalThis as unknown as { postMessage(message: FromReader, handedOver?: Transferable[]): void; onmessage: (event: MessageEvent<ToReader>) => void };
/** The pixels of a picture for the page are handed over and not copied, and so are a plugin's end of its channel, its tables and the kit. */
const tell = (message: FromReader): void => page.postMessage(message, message.type === "picture" && message.picture ? [message.picture.covered.buffer, message.picture.nearlyWhole.buffer]
  : message.type === "start_plugin" ? [message.port, ...bytesOf(message.handed.plugin)] : []);
/** The plugins that run shut in: those of LeafPeek's own that have a file (plugins/own.ts). The others are in the program. */
const plugins = new Channels({ start: (id, handed, port) => tell({ type: "start_plugin", id, handed, port }), end: (id) => tell({ type: "end_plugin", id }) }, () => pluginFiles().forGuard());
/** Those that the player loads. */
const fromFiles = new LoadsFromFiles(() => keepsPluginsApart(plugins), () => keeping?.soon());
const loading = (part: Loading): void => tell({ type: "loading", part });
let program: (loading: (part: Loading) => void) => Promise<Program>;
let more: More | undefined;
/** Hands an answer to the LeafPeek that runs now, which may be another one than the one that asked. */
let answered: (text: string) => void = () => undefined;
let take: () => void;
const asked = new Promise<void>((settle) => (take = settle)); // by the page, for a reader that waits
const reading = new Reading(tell, () => keeping?.look());
tellLines(console, tell); // before anything is loaded, so that LeafPeek's lines come through it too

/** What goes to the plugins' frames. It lies beside this worker's own file. */
let files: PluginFiles | undefined;
const pluginFiles = (): PluginFiles => (files ??= new PluginFiles(new URL("./", location.href).href));

let hold: Hold | undefined;
let keeping: Keeping | undefined;

/** Settled when no other reader of this browser has the part, and none can get it while this worker lives. */
async function taken(part: string, asking = false): Promise<void> {
  const says = (state: "asking" | "elsewhere" | "unanswered") => () => tell({ type: "keeping", ...OPENING, state });
  hold = new Hold(part, { elsewhere: says("elsewhere"), unanswered: says("unanswered"), letGo });
  if (asking) says("asking")();
  await hold.take(asking);
  tell({ type: "keeping", ...OPENING });
}

/** Another reader asks for the part. The lock is free only when the last save is confirmed. */
function letGo(): void {
  tell({ type: "leaving" });
  void finish();
}

/** Asks the page whether its mark is there now. */
const isMarked = () => new Promise<boolean | undefined>((said) => {
  marked = said;
  tell({ type: "marked" });
});
let marked: (is: boolean | undefined) => void = () => undefined;

/** Nothing is loaded before the part is held, which takes no time when it is free. Else two tabs that share at once would load the same files at once, and the browser can break off one of
 * two downloads of a large file (net::ERR_CACHE_WRITE_FAILURE, where the file is too large for its cache), also that of the reader that has the part.
 * One that waits to take over loads first: the other one has long done so, and goes on reading until this one needs only the part.
 * The core is made only once what lies there was loaded: it reads and writes there from its first moment on. */
async function load(checking: boolean, keep?: string, waits = false): Promise<[Core, Recovery | undefined]> {
  const early = waits ? await program(loading) : null;
  if (waits) await asked;
  if (keep !== undefined) await taken(keep, waits);
  const loaded = early ?? await program(loading);
  if (keep !== undefined) {
    keeping = new Keeping(new Pair(copiesOf(keep), { marked: isMarked, format: loaded.format }), loaded.folder, loaded.format, (told) => tell({ type: "keeping", ...told }));
    await keeping.load();
  }
  anew = loaded.anew;
  return [coreOf(loaded.make(checking), loaded.plugins), loaded.anew && {
    rescue() {
      plugins.endAll();
      pixels?.end(); // a copy that is still under way draws nothing afterwards
      loaded.anew!();
      keeping?.soon();
    },
    make: (checks) => coreOf(loaded.make(checks, true), loaded.plugins),
    async last() {
      ended = true;
      plugins.close(); // LeafPeek failed for good: no plugin goes on while the last save is made
      pixels?.end();
      return keeping ? await saved(keeping) : null;
    },
  }];
}

let anew: Program["anew"];

/** The last save. Whoever asks for it while one is under way gets that one: two at a time would mix. When the program breaks over it, another one with its files takes its place, and it is tried once more. */
function saved(keeping: Keeping): Promise<string | null> {
  return (saving ??= keeping.last().catch((error: unknown) => {
    if (!(error instanceof Broke) || !anew) throw error;
    console.error(error);
    anew();
    return keeping.last();
  }).finally(() => (saving = null)));
}
let saving: Promise<string | null> | null = null;

/** LeafPeek ends for its page or for another reader, and the page is told how that went. One answer is for both when they ask at once, since two last saves at a time would mix. */
async function finish(): Promise<void> {
  if (finishing) return;
  finishing = true;
  const why = await lastSave().catch((error: Error) => error.message);
  finishing = false;
  tell({ type: "finished", why });
  if (why === null) self.close(); // a reader that still loads holds the lock until its worker has ended, and a page that sleeps would not end it
}
let finishing = false;

/** Milliseconds that plugins which run shut in have to save when LeafPeek ends, as when one is turned off (`PATIENCE` in rust/host/src/plugins/running.rs). */
const PATIENCE = 2000;

/** What is not saved yet is saved. A reader that still loads has nothing. When it fails, the lock stays, and the next call tries that again. */
async function lastSave(): Promise<string | null> {
  const end = await reading.finish();
  plugins.close();
  try {
    pixels?.end();
  } catch (error) {
    console.error(error); // the files can be saved all the same
  }
  brokeAtItsEnd ||= end === "broke";
  if ((end === "did not run" && !ended) || !keeping) return null;
  ended = true;
  const why = await saved(keeping);
  if (why !== null) return why;
  const tells = brokeAtItsEnd && keeping.on;
  brokeAtItsEnd = false;
  keeping.close();
  hold!.free(); // also then: another tab can go on with what is saved
  return tells ? BROKE_AT_ITS_END : null;
}
let ended = false;
let brokeAtItsEnd = false; // and the page has not been told

/** How the program that runs gets its pictures. */
let pixels: Pixels | undefined;

function coreOf(reader: Called, texts: readonly string[] = []): Core {
  /** The plugins of this LeafPeek that run, by the numbers that it gave them. Another one, made anew, counts from the beginning and has its own. */
  const open = new Map<number, Channel>();
  /** What each of them says, by the same numbers. */
  const says = new Map<number, BetweenSteps>();
  const steps = (text: string): Step => {
    const { plugins: list, ...step } = JSON.parse(text) as Step & { plugins?: ToDo[] };
    list?.forEach(does);
    if (more) for (let out = reader.handed_out(); out; out = reader.handed_out()) more(out, (text) => answered(text));
    return step;
  };

  /** A step begins. Before it come the drawings that waited for it; the view is the step's. */
  const begins = (asks: () => string): Step => {
    for (const [id, its] of says) {
      const drawing = its.next(), said = drawing === null ? "" : reader.heard(id, drawing);
      if (said !== "") steps(said);
    }
    return steps(asks());
  };

  /** While LeafPeek ends: settles the wait for the plugins, or fails it with what LeafPeek broke over. */
  let ending: { over(): void; fails(error: unknown): void } | null = null;

  /** Something came from outside of LeafPeek's program. */
  const comes = (asks: () => string): void => {
    const does = (): Step | null => {
      const said = asks();
      return said === "" ? null : steps(said);
    };
    if (!ending) return reading.heard(core, does);
    try {
      does(); // no page is shown a view any more, and what the plugins save still counts
      if (open.size === 0) ending.over();
      else keeping?.look();
    } catch (error) {
      ending.fails(error);
    }
  };

  function does(one: ToDo): void {
    if ("to" in one) open.get(one.to)?.send(one.text);
    else if ("answers" in one) open.get(one.answers)?.answer(one.text, one.read === undefined ? undefined : reader.file(one.read, one.size!), one.most);
    else if ("hand_over" in one) open.get(one.hand_over)?.handOver();
    else if ("end" in one) {
      open.get(one.end)?.end();
      open.delete(one.end);
      says.delete(one.end);
    } else {
      const { start: id, name, manifest, tables, room, most } = one;
      const gone = (how: Parameters<Called["plugin_gone"]>[1], why: string, log: string[] = [], seconds = 0): void => {
        open.delete(id);
        says.delete(id);
        comes(() => reader.plugin_gone(id, how, why, log, seconds));
      };
      const its = new BetweenSteps();
      says.set(id, its);
      open.set(id, plugins.start(pluginFiles().forPlugin({ name, file: "kept" in one ? new TextDecoder().decode(reader.file(one.kept, one.size)) : texts[one.file]!, manifest, room, most }, tables), {
        ready: () => comes(() => reader.heard(id, READY)),
        said(text) {
          const now = its.takes(text);
          if (now !== null) comes(() => reader.heard(id, now));
        },
        file: (text, bytes) => comes(() => reader.file_heard(id, text, bytes)),
        asksForRoom: (text) => comes(() => reader.room_asked(id, text)),
        failed: (why, log) => gone("could not start", why, log),
        notLoaded: (why) => gone("not loaded", why),
        ended: (why) => gone("ended", why),
        lives: () => { if (!its.waits) comes(() => (reader.guard_answered(id), "")); },
        unstarted: (is) => comes(() => (reader.plugin_unstarted(id, is), "")),
        silent: (seconds) => gone("silent", "", [], seconds),
      }, room));
    }
  }

  if (more) answered = (text) => comes(() => reader.handed_in(text));
  const its = pixels = new Pixels(reader);
  let size: [number, number] | null = null; // of the picture that LeafPeek has

  const core: Core = {
    sharedFrom: (browser, surface) => reader.shared_from(browser, surface),
    async picture(picture) {
      const { displayWidth, displayHeight } = picture, read = await its.of(picture);
      return () => {
        size = null;
        const step = begins(read);
        size = [displayWidth, displayHeight];
        return step;
      };
    },
    again: () => begins(() => reader.again()),
    step: () => begins(() => reader.step()),
    handle: () => steps(reader.handle()),
    covered() {
      const places = size && JSON.parse(reader.showable());
      return places ? cover(reader.last_picture(), ...size!, places) : null;
    },
    shareOver() {
      reader.share_over();
      size = null;
      its.end();
    },
    begin: () => steps(reader.begin()),
    look: () => steps(reader.look()),
    send: (message) => JSON.parse(reader.send(JSON.stringify(message))),
    hand: (plugin, data) => (reader.hand(plugin, data) ? null : reader.may_be_handed(plugin) ? "not running" : "names"),
    view: () => steps(reader.view()),
    goodbye() {
      if (open.size === 0) return null;
      let late: ReturnType<typeof setTimeout> | undefined;
      return new Promise<void>((settle, fail) => {
        ending = { over: settle, fails: fail };
        comes(() => reader.goodbye());
        late = setTimeout(settle, PATIENCE);
        // What there is to save by now does not wait for a plugin that is slow to end: the browser may end this worker meanwhile
        keeping?.soon();
      }).finally(() => clearTimeout(late));
    },
    close: () => reader.close(),
  };
  fromFiles.is(reader, (asks) => {
    if (ending || !reading.runs(core)) return false;
    comes(asks);
    return true;
  });
  return core;
}

/** Begins to listen to the page. `gets` loads LeafPeek once the page asks for it. `takes` is only for a program that hands something out: it is given here, in the worker's own code, and no message can bring it. */
export function work(gets: typeof program, takes?: More): void {
  [program, more] = [gets, takes];
  page.onmessage = ({ data }) => {
    if (data.type === "load") load(data.checking || data.looking === true, data.keep, data.waits).then(([core, recovery]) => reading.start(core, recovery, data.checking, data.looking)).catch((error: unknown) => reading.fail(error));
    else if (data.type === "share") reading.follow(data.pictures, data.browser, data.surface);
    else if (data.type === "begin") reading.begin();
    else if (data.type === "marked") marked(data.is);
    else if (data.type === "go_on") keeping?.goOn(data.answer);
    else if (data.type === "take") take();
    else if (data.type === "finish") void finish();
    else if (data.type === "send") reading.send(data.ask, data.message);
    else if (data.type === "hand") reading.hand(data.ask, data.plugin, data.data);
    else if (data.type === "plugins") void fromFiles.ask(data.asks, (answer) => tell({ type: "plugins", ask: data.ask, answer }));
    else if (data.type === "plugin_frame") plugins.frame(data.id, data.is);
    else if (data.type === "picture") reading.picture(data.ask, data.seconds);
    else if (data.type === "no_picture") reading.noPicture(data.ask);
    else reading.setHidden(data.hidden);
  };
}
