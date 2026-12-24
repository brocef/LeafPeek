// LeafPeek's reader as a worker of a page: loads Python and LeafPeek from the folder that this file lies in, and nothing from anywhere else.
import { Hold } from "./hold.js";
import { tellLines } from "./lines.js";
import type { FromReader, Loading, ToReader } from "./messages.js";
import { type Core, Reading, type Step } from "./reading.js";

/** What is used of Pyodide, which is Python for the browser. */
interface Python {
  loadPackage(names: string[], how: { messageCallback(text: string): void; errorCallback(text: string): void }): Promise<unknown>;
  unpackArchive(data: ArrayBuffer, format: string, how: { extractDir: string }): void;
  runPython(code: string): unknown;
}

/** `BrowserReader` of leafpeek/host/in_browser.py. */
interface InPython {
  shared_from(browser: string): void;
  again(): string;
  step(): string;
  handle(): string;
  share_over(): void;
  begin(): string;
  send(message: string): string;
}

const page = globalThis as unknown as { postMessage(message: FromReader): void; onmessage: (event: MessageEvent<ToReader>) => void };
const tell = (message: FromReader): void => page.postMessage(message);
const loading = (part: Loading): void => tell({ type: "loading", part });
const reading = new Reading(tell);
tellLines(console, tell); // before anything is loaded, so that Python's lines come through it too

/** Settled when no other reader of this browser has the part, and none can get it while this worker lives. */
async function hold(part: string): Promise<void> {
  await new Hold(part, () => tell({ type: "keeping", state: "elsewhere" })).take();
  tell({ type: "keeping", state: "on" });
}

/** Nothing is loaded before the part is held, which takes no time when it is free. Else two tabs that share at once would load the same files at once, and the browser can break off one of
 * two downloads of a large file (net::ERR_CACHE_WRITE_FAILURE, where the file is too large for its cache), also that of the reader that has the part. */
async function load(checking: boolean, keep?: string): Promise<Core> {
  if (keep !== undefined) await hold(keep);
  return coreOf(await loadPython(), checking);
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
  const make = python.runPython("from leafpeek.host.in_browser import BrowserReader; lambda say, checking: BrowserReader('/leafpeek-data', say, checking)") as (say: unknown, checking: boolean) => InPython;
  const read = python.runPython("lambda reader, pixels, width, height: reader.picture(pixels.to_bytes(), width, height)") as (...given: unknown[]) => string;
  const reader = make((how: "log" | "warn" | "error", line: string) => console[how](line), checking);
  const steps = (text: string): Step => JSON.parse(text);
  let canvas = new OffscreenCanvas(1, 1), pen: OffscreenCanvasRenderingContext2D | null = null;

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
    sharedFrom: (browser) => reader.shared_from(browser),
    picture(picture) {
      const { data, width, height } = pixelsOf(picture);
      return steps(read(reader, data, width, height));
    },
    again: () => steps(reader.again()),
    step: () => steps(reader.step()),
    handle: () => steps(reader.handle()),
    shareOver() {
      reader.share_over();
      pen = null; // and with it the last picture
      canvas = new OffscreenCanvas(1, 1);
    },
    begin: () => steps(reader.begin()),
    send: (message) => JSON.parse(reader.send(JSON.stringify(message))),
  };
}

page.onmessage = ({ data }) => {
  if (data.type === "load") load(data.checking, data.keep).then((core) => reading.start(core)).catch((error: unknown) => reading.fail(error));
  else if (data.type === "share") reading.follow(data.pictures, data.browser);
  else if (data.type === "begin") reading.begin();
  else if (data.type === "send") reading.send(data.ask, data.message);
  else reading.setHidden(data.hidden);
};
