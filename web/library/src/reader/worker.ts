// LeafPeek's reader as a worker of a page: loads Python and LeafPeek from the folder that this file lies in, and nothing from anywhere else.
import { cover } from "./covering.js";
import { Hold } from "./hold.js";
import { type Folder, type Found, Keeping, OPENING } from "./keeping.js";
import { tellLines } from "./lines.js";
import type { FromReader, Loading, ToReader } from "./messages.js";
import { Pair } from "./pair.js";
import { type Core, Reading, type Step } from "./reading.js";
import { copiesOf } from "./store.js";

/** What is used of Pyodide, which is Python for the browser. */
interface Python {
  loadPackage(names: string[], how: { messageCallback(text: string): void; errorCallback(text: string): void }): Promise<unknown>;
  unpackArchive(data: ArrayBuffer, format: string, how: { extractDir: string }): void;
  runPython(code: string): unknown;
  FS: Files;
}

/** What is used of Python's own files. */
interface Files {
  analyzePath(path: string): { exists: boolean };
  readdir(path: string): string[];
  stat(path: string): { mode: number; size: number; mtime: Date };
  isDir(mode: number): boolean;
  readFile(path: string): Uint8Array;
  writeFile(path: string, bytes: Uint8Array): void;
  mkdirTree(path: string): void;
}

/** `BrowserReader` of leafpeek/host/in_browser.py. */
interface InPython {
  shared_from(browser: string, surface?: string): void;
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

const page = globalThis as unknown as { postMessage(message: FromReader, handedOver?: Transferable[]): void; onmessage: (event: MessageEvent<ToReader>) => void };
/** The pixels of a picture for the page are handed over and not copied. */
const tell = (message: FromReader): void => page.postMessage(message, message.type === "picture" && message.picture ? [message.picture.covered.buffer, message.picture.nearlyWhole.buffer] : []);
const loading = (part: Loading): void => tell({ type: "loading", part });
let take: () => void;
const asked = new Promise<void>((settle) => (take = settle)); // by the page, for a reader that waits
const reading = new Reading(tell, () => keeping?.look());
tellLines(console, tell); // before anything is loaded, so that Python's lines come through it too

const FOLDER = "/leafpeek-data"; // where LeafPeek writes everything, in Python's own files, which are only in memory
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
async function load(checking: boolean, keep?: string, waits = false): Promise<Core> {
  const early = waits ? await loadPython() : null;
  if (waits) await asked;
  if (keep !== undefined) await taken(keep, waits);
  const python = early ?? await loadPython();
  if (keep !== undefined) {
    const format = python.runPython("from leafpeek.host.in_browser import KEPT_FORMAT; KEPT_FORMAT") as number;
    keeping = new Keeping(new Pair(copiesOf(keep), { marked: isMarked }), folderOf(python.FS), format, (told) => tell({ type: "keeping", ...told }));
    await keeping.load();
  }
  return coreOf(python, checking);
}

/** Pyodide's `loadPyodide`, but that it fails when the WebAssembly cannot be loaded. Pyodide itself only writes that into the console, and is then never settled. */
function start(loadPyodide: (how: object) => Promise<Python>, how: object): Promise<Python> {
  const { instantiateStreaming } = WebAssembly;
  return new Promise<Python>((got, fail) => {
    const watched: typeof instantiateStreaming = (...given) => {
      const made = instantiateStreaming(...given);
      made.catch(fail);
      return made;
    };
    Object.assign(WebAssembly, { instantiateStreaming: watched });
    loadPyodide(how).then(got, fail);
  }).finally(() => Object.assign(WebAssembly, { instantiateStreaming }));
}

/** LeafPeek ends for its page or for another reader, and the page is told how that went. One answer is for both when they ask at once, since two last saves at a time would mix. */
async function finish(): Promise<void> {
  if (finishing) return;
  finishing = true;
  const why = await lastSave().catch(String);
  finishing = false;
  tell({ type: "finished", why });
  if (why === null) self.close(); // a reader that still loads holds the lock until its worker has ended, and a page that sleeps would not end it
}
let finishing = false;

/** What is not saved yet is saved. A reader that still loads has nothing. When it fails, the lock stays, and the next call tries that again. */
async function lastSave(): Promise<string | null> {
  const ran = reading.finish() || ended;
  if (!ran || !keeping) return null;
  ended = true;
  const why = await keeping.last();
  if (why !== null) return why;
  keeping.close();
  hold!.free();
  return null;
}
let ended = false;

function folderOf(files: Files): Folder {
  function* below(folder: string): Generator<Found> {
    for (const name of files.readdir(`${FOLDER}${folder}`)) {
      if (name === "." || name === "..") continue;
      const path = `${folder}/${name}`, { mode, size, mtime } = files.stat(`${FOLDER}${path}`);
      if (files.isDir(mode)) yield* below(path);
      else yield { path: path.slice(1), size, changed: mtime.getTime() };
    }
  }
  return {
    walk: () => (files.analyzePath(FOLDER).exists ? [...below("")] : []),
    read: (path) => files.readFile(`${FOLDER}/${path}`),
    write(path, bytes) {
      files.mkdirTree(`${FOLDER}/${path}`.replace(/\/[^/]*$/, ""));
      files.writeFile(`${FOLDER}/${path}`, bytes);
    },
  };
}

async function loadPython(): Promise<Python> {
  const here = new URL(".", location.href).href;
  loading("python");
  const { loadPyodide } = await import(/* @vite-ignore */ `${here}pyodide.mjs`);
  const python = await start(loadPyodide, { indexURL: here, packageBaseUrl: here, stdout: (line: string) => console.log(line), stderr: (line: string) => console.warn(line) });
  loading("packages");
  await python.loadPackage(["numpy", "opencv-python", "pyyaml"], {
    messageCallback() {},
    errorCallback(text) {
      throw new Error(text);
    },
  });
  loading("leafpeek");
  const answer = await fetch(`${here}leafpeek.zip`);
  if (!answer.ok) throw new Error(`leafpeek.zip could not be loaded (${answer.status}).`);
  python.unpackArchive(await answer.arrayBuffer(), "zip", { extractDir: "/leafpeek" });
  python.runPython("import sys; sys.path.insert(0, '/leafpeek')");
  return python;
}

function coreOf(python: Python, checking: boolean): Core {
  const make = python.runPython(`from leafpeek.host.in_browser import BrowserReader; lambda say, checking: BrowserReader('${FOLDER}', say, checking)`) as (say: unknown, checking: boolean) => InPython;
  const read = python.runPython("lambda reader, pixels, width, height: reader.picture(pixels.to_bytes(), width, height)") as (...given: unknown[]) => string;
  const reader = make((how: "log" | "warn" | "error", line: string) => console[how](line), checking);
  const steps = (text: string): Step => JSON.parse(text);
  let canvas = new OffscreenCanvas(1, 1), pen: OffscreenCanvasRenderingContext2D | null = null;
  let same = false; // the canvas holds the very picture that Python has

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
    sharedFrom: (browser, surface) => reader.shared_from(browser, surface), // Python gets None for undefined
    picture(picture) {
      same = false;
      const { data, width, height } = pixelsOf(picture), step = steps(read(reader, data, width, height));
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

page.onmessage = ({ data }) => {
  if (data.type === "load") load(data.checking, data.keep, data.waits).then((core) => reading.start(core)).catch((error: unknown) => reading.fail(error));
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
