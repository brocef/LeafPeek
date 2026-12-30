// LeafPeek's reader as a worker of a page, with the program that rust.ts loads. It loads from the folder that the worker's file lies in, and nothing from anywhere else.
import { Broke, BROKE_AT_ITS_END } from "./broke.js";
import { cover } from "./covering.js";
import { Hold } from "./hold.js";
import { type Folder, Keeping, OPENING } from "./keeping.js";
import { tellLines } from "./lines.js";
import type { FromReader, Loading, ToReader } from "./messages.js";
import { Pair } from "./pair.js";
import { Channels } from "./plugins/channels.js";
import { type Core, Reading, type Recovery, type Step } from "./reading.js";
import { copiesOf } from "./store.js";

/** `BrowserReader` of rust/host/src/in_browser.rs. */
export interface Called {
  shared_from(browser: string, surface?: string): void;
  /** The pixels are red, green, blue and alpha, row by row. */
  picture(pixels: Uint8ClampedArray, width: number, height: number): string;
  again(): string;
  step(): string;
  handle(): string;
  share_over(): void;
  showable(): string;
  begin(): string;
  send(message: string): string;
  hand(plugin: string, data: string): boolean;
  close(): void;
}

/** LeafPeek, loaded and not started. */
export interface Program {
  /** The number of what it keeps in a browser (`KEPT_FORMAT`). */
  format: number;
  /** Its folder. What was kept is put there before `make`. */
  folder: Folder;
  make(checking: boolean): Called;
  /** For a program that can break off (broke.ts): another one takes its place, with a copy of its files. Then `make` makes LeafPeek anew. */
  anew?(): void;
}

const page = globalThis as unknown as { postMessage(message: FromReader, handedOver?: Transferable[]): void; onmessage: (event: MessageEvent<ToReader>) => void };
/** The pixels of a picture for the page are handed over and not copied, and so is a plugin's end of its channel. */
const tell = (message: FromReader): void => page.postMessage(message, message.type === "picture" && message.picture ? [message.picture.covered.buffer, message.picture.nearlyWhole.buffer]
  : message.type === "start_plugin" ? [message.port] : []);
/** The plugins that run shut in. None does yet: LeafPeek's own are still in the program. */
const plugins = new Channels({ start: (id, handed, port) => tell({ type: "start_plugin", id, handed, port }), end: (id) => tell({ type: "end_plugin", id }) });
const loading = (part: Loading): void => tell({ type: "loading", part });
let program: (loading: (part: Loading) => void) => Promise<Program>;
let take: () => void;
const asked = new Promise<void>((settle) => (take = settle)); // by the page, for a reader that waits
const reading = new Reading(tell, () => keeping?.look());
tellLines(console, tell); // before anything is loaded, so that LeafPeek's lines come through it too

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
    keeping = new Keeping(new Pair(copiesOf(keep), { marked: isMarked }), loaded.folder, loaded.format, (told) => tell({ type: "keeping", ...told }));
    await keeping.load();
  }
  anew = loaded.anew;
  return [coreOf(loaded.make(checking)), loaded.anew && {
    rescue() {
      plugins.endAll();
      loaded.anew!();
      keeping?.soon();
    },
    make: (checks) => coreOf(loaded.make(checks)),
    async last() {
      ended = true;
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

/** What is not saved yet is saved. A reader that still loads has nothing. When it fails, the lock stays, and the next call tries that again. */
async function lastSave(): Promise<string | null> {
  const end = reading.finish();
  plugins.endAll();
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

function coreOf(reader: Called): Core {
  const steps = (text: string): Step => JSON.parse(text);
  let canvas = new OffscreenCanvas(1, 1), pen: OffscreenCanvasRenderingContext2D | null = null;
  let same = false; // the canvas holds the very picture that LeafPeek has

  /** The picture's pixels, whole, with the window's title bar: the browser does not say how high that is, and the readers do not mind it. */
  function pixelsOf(picture: VideoFrame): ImageData {
    const { displayWidth: width, displayHeight: height } = picture;
    if (!pen || canvas.width !== width || canvas.height !== height) {
      canvas = new OffscreenCanvas(width, height);
      pen = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
    }
    pen!.drawImage(picture, 0, 0);
    return pen!.getImageData(0, 0, width, height);
  }

  return {
    sharedFrom: (browser, surface) => reader.shared_from(browser, surface),
    picture(picture) {
      same = false;
      const { data, width, height } = pixelsOf(picture), step = steps(reader.picture(data, width, height));
      same = true;
      return step;
    },
    again: () => steps(reader.again()),
    step: () => steps(reader.step()),
    handle: () => steps(reader.handle()),
    covered() {
      const places = same && pen ? JSON.parse(reader.showable()) : null;
      if (!places) return null;
      const { width, height } = canvas;
      return cover(pen!.getImageData(0, 0, width, height).data, width, height, places);
    },
    shareOver() {
      reader.share_over();
      same = false;
      pen = null; // and with it the last picture
      canvas = new OffscreenCanvas(1, 1);
    },
    begin: () => steps(reader.begin()),
    send: (message) => JSON.parse(reader.send(JSON.stringify(message))),
    hand: (plugin, data) => reader.hand(plugin, data),
    close: () => reader.close(),
  };
}

/** Begins to listen to the page. `gets` loads LeafPeek once the page asks for it. */
export function work(gets: typeof program): void {
  program = gets;
  page.onmessage = ({ data }) => {
    if (data.type === "load") load(data.checking, data.keep, data.waits).then(([core, recovery]) => reading.start(core, recovery, data.checking)).catch((error: unknown) => reading.fail(error));
    else if (data.type === "share") reading.follow(data.pictures, data.browser, data.surface);
    else if (data.type === "begin") reading.begin();
    else if (data.type === "marked") marked(data.is);
    else if (data.type === "go_on") keeping?.goOn(data.answer);
    else if (data.type === "take") take();
    else if (data.type === "finish") void finish();
    else if (data.type === "send") reading.send(data.ask, data.message);
    else if (data.type === "hand") reading.hand(data.plugin, data.data);
    else if (data.type === "picture") reading.picture(data.ask, data.seconds);
    else if (data.type === "no_picture") reading.noPicture(data.ask);
    else reading.setHidden(data.hidden);
  };
}
