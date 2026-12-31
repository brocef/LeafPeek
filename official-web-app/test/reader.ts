// Made-up versions of the reader's files, and every kind of address under which none of them may be given out.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { FRAME } from "../shared/reader-files.ts";

/** The smallest WebAssembly module: 8 bytes, with nothing in it. */
export const WASM = Buffer.from([0, 0x61, 0x73, 0x6d, 1, 0, 0, 0]);

/** Writes a version into a folder that holds versions. */
export function makeVersion(folder: string, version: string, files: Record<string, string | Buffer>): void {
  mkdirSync(join(folder, version), { recursive: true });
  for (const [name, content] of Object.entries(files)) writeFileSync(join(folder, version, name), content);
}

/** One file of each type that shared/reader-files.ts knows, and some of which nobody knows a type. Each holds text of its own, long enough to
 * become smaller when it is compressed. */
export const oneOfEach = (version: string): Record<string, string | Buffer> => ({
  ...Object.fromEntries(["worker.js", "part.mjs", "list.json", "look.css", "page.html", "LICENSE.txt", "library.zip", "part.tar", "part.gz", "part.so", "picture.png",
    "python.data", "code.py", "numpy-2.0-cp313.whl", "worker.js.map", "NOTICE", "_begins-otherwise", "-so.does_this", "my.worker.js", "a.constructor", "UP.JS", FRAME, `my-${FRAME}`]
    .map((name) => [name, `${name} of ${version}. `.repeat(100)])),
  "code.wasm": WASM,
});

/** Addresses that get a 404 of the proxy, though all but the first few would lead to a file or to a page of the app if they were read loosely.
 * `v1` and `v2` are there, each with a worker.js. */
export const REFUSED = [
  "/reader/", "/reader/v1", "/reader/v1/", "/reader/v1/nothing.js", "/reader/v1/development-results", `/reader/v1/${"a".repeat(300)}.js`, `/reader/${"a".repeat(300)}/worker.js`, "/reader/v3/worker.js", "/reader/x/y", "/reader/README.md",
  "/reader/v1/worker.js/", "/reader/v1/sub/worker.js", "/reader/.started", "/reader/.lock", "/reader/v1/.hidden", "/reader/.hidden/worker.js", "/reader/_v/worker.js",
  "/reader/v1/worker.js.br", "/reader/v1/worker.js.br?x", "/reader/v1/worker.js.b%72", "/reader/v1/worker.js%2ebr",
  "/reader/v1/w%6frker.js", "/reader/%76%31/worker.js", "/%72eader/v1/worker.js", "/reader/v1/b+c.whl", "/reader/v1/b%20c.whl", "/reader/v1/caf%C3%A9.js", "/reader/v1/%FF",
  "/reader/v1/../v2/worker.js", "/reader/v1/./worker.js", "/reader/v1/%2e%2e/v2/worker.js", "/reader/v1/%2E./v2/worker.js", "/x/../reader/v1/worker.js",
  "/reader/v1//worker.js", "//reader/v1/worker.js", "/reader//v1/worker.js", "/READER/v1/worker.js", "/reader/../", "/reader/../sign-out", "/reader/v1/../../sign-out",
  "/reader/v1/..%2fv2/worker.js", "/reader/v1/..%2Fv2/worker.js", "/reader/v1/..%5cv2/worker.js", "/reader/v1/..%5Cv2/worker.js", "/reader%2fv1/worker.js", "/reader/v1/a%2fb", "/reader/v1/a%5cb",
  "/reader/v1/..%2f..%2fsign-out", "/%72eader/v1/..%2fv2/worker.js", "/%72eader/v1/..%2f..%2fsign-out", "/sign-out%2feverywhere", "/a%5cb",
];

/** Addresses that are none of the reader's: Next.js answers them. */
export const NOT_THE_READERS = ["/", "/sign-in", "/reader", "/reader?x=/reader/v1/", "/readers/v1/worker.js", "/x/reader/v1/worker.js", "/caf%C3%A9", "/%E0%A4%A",
  "/sign-in/end?code=a%2fb%5cc"];
