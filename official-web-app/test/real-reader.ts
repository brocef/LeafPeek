// LeafPeek's real readers for the tests, made out of this clone by tools/build_reader.py: the one that the site gives players (shared/which-reader.ts), or the one that a test names. The one in Rust needs cargo, and the one in
// Python 20 MB of downloads, which no test fetches.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { findPython, makeReader } from "../scripts/reader.ts";
import { latestIn } from "../shared/reader-files.ts";
import { READER, type Which } from "../shared/which-reader.ts";

const LIST = new URL("../../tools/reader-packages.json", import.meta.url);
/** The folder that somebody named, for whom a missing download is then a mistake. */
const NAMED = process.env.LEAFPEEK_READER_DOWNLOADS;

/** Why the real reader cannot be made here, with what to do; null when every download is there and whole. */
function lacking(which: Which): string | null {
  if (which === "rust") {
    const places = [...(process.env.PATH ?? "").split(delimiter), join(homedir(), ".cargo", "bin")];
    return places.some((place) => existsSync(join(place, process.platform === "win32" ? "cargo.exe" : "cargo"))) ? null : "there is no cargo on this computer, which builds the reader in Rust. docs/browser-reader.md says how to get it";
  }
  const folder = NAMED || join(homedir(), ".cache", "leafpeek-reader-files"); // as in tools/build_reader.py
  const { downloads } = JSON.parse(readFileSync(LIST, "utf8")) as { downloads: { address: string; sha256: string }[] };
  const whole = downloads.every(({ address, sha256 }) => {
    const file = join(folder, address.split("/").at(-1)!);
    return existsSync(file) && createHash("sha256").update(readFileSync(file)).digest("hex") === sha256;
  });
  return whole ? null : `the reader's downloads are not in ${folder}. To fetch them once (20 MB): python tools/build_reader.py --download-only`;
}

/** Why the tests with this reader are skipped, or null. Where LEAFPEEK_READER_DOWNLOADS is set, they fail in place of that when the downloads are missing. */
export function whySkipped(which: Which = READER): string | null {
  const why = lacking(which);
  if (why && NAMED && which === "python") throw new Error(why);
  return why;
}

/** Makes the files of a reader in this folder, and gives their version.
 * @param made a folder where they are already, which is copied: `inject("readerInRust")` (build-reader.ts) */
export function makeRealReader(folder: string, which: Which = READER, made?: string): string {
  if (made && which === "rust") cpSync(made, folder, { recursive: true });
  else makeReader(folder, undefined, which);
  const version = latestIn(folder);
  if (!version) throw new Error("The reader could not be made. The reason stands above.");
  return version;
}

/** For the reader in Python: writes leafpeek.zip anew, with the Debugger on at first, and an endless loop at the beginning of its drawing. */
const HANG = `
import pathlib, sys, zipfile
path = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(path) as archive:
    files = {name: archive.read(name) for name in archive.namelist()}
name, = (name for name in files if name.endswith("plugins/debugger/main.py"))
before = b"def draw(state: State) -> list[When]:\\n"
assert files[name].count(before) == 1
files[name] = files[name].replace(before, before + b"    while True: pass\\n")
name, = (name for name in files if name.endswith("plugins/debugger/plugin.yaml"))
assert files[name].count(b"\\non: false") == 1
files[name] = files[name].replace(b"\\non: false", b"\\non: true")
with zipfile.ZipFile(path, "w") as archive:
    for name, data in files.items():
        archive.writestr(name, data)
`;

/** Put before the worker of the reader in Rust, does the same from outside, since its program cannot be changed. The settings, which the program has before anything that was kept is put there, turn the Debugger on; and
 * as soon as a view says that it runs, the call never returns. */
const HANG_IN_RUST = `{
  const { Instance } = WebAssembly;
  WebAssembly.Instance = class {
    constructor(module, imports) {
      const { exports } = new Instance(module, imports);
      const [path, content] = ["settings/plugins/debugger.yaml", "started: true\\n"].map((text) => new TextEncoder().encode(text));
      const room = exports.page_room(path.length + content.length) >>> 0; // first: the memory can grow by it, and its buffer is another one then
      new Uint8Array(exports.memory.buffer, room).set([...path, ...content]);
      exports.page_put_back(path.length);
      const looked = (call) => (...given) => {
        const length = call(...given), view = JSON.parse(new TextDecoder().decode(new Uint8Array(exports.memory.buffer, exports.page_answer() >>> 0, length)) || "null")?.view;
        while (view && JSON.parse(view).plugins.some(({ name, on }) => name === "debugger" && on));
        return length;
      };
      this.exports = { ...exports, page_call: looked(exports.page_call), page_picture: looked(exports.page_picture) };
    }
  };
}
`;

/** Copies the site's reader, which `makeRealReader` made, with the same version. In the copy the Debugger is on at first and hangs as soon as it draws. */
export function makeHangingReader(folder: string, from: string, version: string): void {
  cpSync(from, folder, { recursive: true });
  if (READER === "rust") return putBefore(join(folder, version, "worker.js"), HANG_IN_RUST);
  const [program, ...first] = findPython()!;
  execFileSync(program!, [...first, "-c", HANG, join(folder, version, "leafpeek.zip")]);
}

const putBefore = (file: string, code: string) => writeFileSync(file, code + readFileSync(file, "utf8"));

/** Put before the worker of the reader in Rust, breaks the program when the test's page says so on the channel "breaks": at the next "picture", or at the "close". While it works on that it asks JavaScript for something, such as the time, and is then called a second time, which
 * it does not allow. So it breaks off by a real fault of its own, as in tests/reader_page/breaks.mjs. */
const BREAK = `{
  const { Instance } = WebAssembly;
  let wanted = null, does = null;
  new BroadcastChannel("breaks").onmessage = ({ data }) => { wanted = data; };
  WebAssembly.Instance = class {
    constructor(module, imports) {
      const asked = (name, real) => (name === "broke" ? real : (...given) => {
        if (does !== null && does === wanted) {
          wanted = null;
          exports.page_call();
        }
        return real(...given);
      });
      const { exports } = new Instance(module, { ...imports, worker: Object.fromEntries(Object.entries(imports.worker).map(([name, real]) => [name, asked(name, real)])) });
      const working = (what, call) => (...given) => {
        does = what();
        try {
          return call(...given);
        } finally {
          does = null;
        }
      };
      let room = [0, 0];
      const page_room = (bytes) => (room = [exports.page_room(bytes), bytes])[0];
      const called = () => JSON.parse(new TextDecoder().decode(new Uint8Array(exports.memory.buffer, room[0] >>> 0, room[1])))[0];
      this.exports = { ...exports, page_room, page_call: working(called, exports.page_call), page_picture: working(() => "picture", exports.page_picture) };
    }
  };
}
`;

/** Copies a reader in Rust, with the same version, that a test's page can have broken. */
export function makeBreakingReader(folder: string, from: string, version: string): void {
  cpSync(from, folder, { recursive: true });
  putBefore(join(folder, version, "worker.js"), BREAK);
}
