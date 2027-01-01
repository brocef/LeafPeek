// LeafPeek's real reader for the tests, made out of this clone by its own tool, which needs cargo.
import { cpSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, join } from "node:path";
import { makeReader } from "../scripts/reader.ts";
import { latestIn } from "../shared/reader-files.ts";

/** Why the tests with the real reader are skipped, with what to do; or null. */
export function whySkipped(): string | null {
  const places = [...(process.env.PATH ?? "").split(delimiter), join(homedir(), ".cargo", "bin")];
  return places.some((place) => existsSync(join(place, process.platform === "win32" ? "cargo.exe" : "cargo"))) ? null : "there is no cargo on this computer, which builds the reader. docs/browser-reader.md says how to get it";
}

/** Makes the reader's files in this folder, and gives their version.
 * @param made a folder where they are already, which is copied: `inject("reader")` (build-reader.ts) */
export function makeRealReader(folder: string, made?: string): string {
  if (made) cpSync(made, folder, { recursive: true });
  else makeReader(folder, false);
  const version = latestIn(folder);
  if (!version) throw new Error("The reader could not be made. The reason stands above.");
  return version;
}

/** Put before the worker, since its program cannot be changed. The settings, which the program has before anything that was kept is put there, turn the Debugger on; and
 * as soon as a view says that it runs, the call never returns. */
const HANG = `{
  const { Instance } = WebAssembly;
  WebAssembly.Instance = class {
    constructor(module, imports) {
      const { exports } = new Instance(module, imports);
      const [path, content] = ["settings/plugins/debugger.yaml", "started: true\\n"].map((text) => new TextEncoder().encode(text));
      const room = exports.page_room(path.length + content.length) >>> 0; // first: the memory can grow by it, and its buffer is another one then
      new Uint8Array(exports.memory.buffer, room).set([...path, ...content]);
      exports.page_take(path.length, content.length, 0);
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
  putBefore(join(folder, version, "worker.js"), HANG);
}

const putBefore = (file: string, code: string) => writeFileSync(file, code + readFileSync(file, "utf8"));

/** Put before the worker, breaks the program when the test's page says so on the channel "breaks": at the next "picture", or at the "close". While it works on that it asks JavaScript for something, such as the time, and is then called a second time, which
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

/** Copies a reader, with the same version, that a test's page can have broken. */
export function makeBreakingReader(folder: string, from: string, version: string): void {
  cpSync(from, folder, { recursive: true });
  putBefore(join(folder, version, "worker.js"), BREAK);
}
