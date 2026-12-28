// LeafPeek in Python, for the reader's worker: loads Python for the browser and LeafPeek from the folder that the worker lies in.
import type { Found } from "./keeping.js";
import type { Loading } from "./messages.js";
import type { Called, Program } from "./work.js";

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

const FOLDER = "/leafpeek-data"; // where LeafPeek writes everything, in Python's own files, which are only in memory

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

function folderOf(files: Files): Program["folder"] {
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

export async function python(loading: (part: Loading) => void): Promise<Program> {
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
  return {
    format: python.runPython("from leafpeek.host.in_browser import KEPT_FORMAT; KEPT_FORMAT") as number,
    folder: folderOf(python.FS),
    make: (checking) => made(python, checking),
  };
}

type InPython = Omit<Called, "picture">;

function made(python: Python, checking: boolean): Called {
  const make = python.runPython(`from leafpeek.host.in_browser import BrowserReader; lambda say, checking: BrowserReader('${FOLDER}', say, checking)`) as (say: unknown, checking: boolean) => InPython;
  const read = python.runPython("lambda reader, pixels, width, height: reader.picture(pixels.to_bytes(), width, height)") as (...given: unknown[]) => string;
  const reader = make((how: "log" | "warn" | "error", line: string) => console[how](line), checking);
  return {
    shared_from: (browser, surface) => reader.shared_from(browser, surface), // Python gets None for undefined
    picture: (pixels, width, height) => read(reader, pixels, width, height),
    again: () => reader.again(),
    step: () => reader.step(),
    handle: () => reader.handle(),
    share_over: () => reader.share_over(),
    showable: () => reader.showable(),
    begin: () => reader.begin(),
    send: (message) => reader.send(message),
    hand: (plugin, data) => reader.hand(plugin, data),
    close: () => reader.close(),
  };
}
