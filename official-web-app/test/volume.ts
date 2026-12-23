// A made-up volume of the reader (container/reader.ts) and the images that starts bring their versions from, in a temporary folder.
import { createHash, randomBytes } from "node:crypto";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, truncateSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { withReader } from "../container/reader.ts";
import { runFile, type Program } from "./program.ts";
import { makeVersion } from "./reader.ts";
import type { Watched } from "./watch-reader.ts";

const NAMES = ["a.wasm", "b.data", "c.py", "c.py.br", "worker.js"];

export class Volume {
  readonly #home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  readonly path = join(this.#home, "volume");
  readonly #before = join(this.#home, "before");

  /** Makes the volume as it is after version A and then B have started, and images of A, B, C, D and one with no version. */
  static async open(): Promise<Volume> {
    const volume = new Volume();
    for (const version of ["A", "B", "C", "D"]) {
      makeVersion(volume.image(version), version, Object.fromEntries(NAMES.map((name) => [name, randomBytes(150_000)])));
    }
    for (const folder of [volume.path, volume.image("none")]) makeVersion(folder, ".", {});
    await volume.start("A");
    await volume.start("B");
    volume.keep();
    return volume;
  }

  image = (version: string) => join(this.#home, "images", version);

  /** Puts the volume back as it was at the last keep(). */
  reset(): void {
    rmSync(this.path, { recursive: true, force: true });
    cpSync(this.#before, this.path, { recursive: true });
  }

  keep(): void {
    rmSync(this.#before, { recursive: true, force: true });
    cpSync(this.path, this.#before, { recursive: true });
  }

  /** A whole start of this version, in the test's own process. */
  start = (version: string, change = async (): Promise<void> => undefined) => withReader(this.image(version), this.path, change, { limit: 1000 });

  /** A start in a process of its own, which can be stopped at a step (start-reader.ts). */
  run = (version: string, address: string, ...stop: [] | [number, "kill" | "hold"]): Program =>
    runFile("test/start-reader.ts", {}, this.image(version), this.path, address, ...stop.map(String));

  /** The versions that started last, by the volume's own list. */
  get listed(): string[] {
    return JSON.parse(readFileSync(join(this.path, ".started"), "utf8"));
  }

  /** The versions that are there, whole or not. */
  get there(): string[] {
    return readdirSync(this.path).filter((name) => !name.startsWith(".")).sort();
  }

  /** Whether a version is there with each of its files as the image has it, and with nothing else. */
  isWhole(version: string): boolean {
    const [ours, good] = [join(this.path, version), join(this.image(version), version)];
    return existsSync(ours) && readdirSync(ours).sort().join() === NAMES.join() && NAMES.every((name) => readFileSync(join(ours, name)).equals(readFileSync(join(good, name))));
  }

  /** Damages B as a power cut may: one file cut short, one with another byte, one gone; and a file that does not belong there. */
  damage(): void {
    const file = (name: string) => join(this.path, "B", name);
    truncateSync(file("a.wasm"), 70_000);
    const code = readFileSync(file("c.py"));
    code[9]! ^= 1;
    writeFileSync(file("c.py"), code);
    rmSync(file("b.data"));
    writeFileSync(file("strange.js"), "x");
  }

  /** All files of these versions, for watch-reader.ts. */
  files = (versions: string[]): Watched[] => versions.flatMap((version) => NAMES.map((name) =>
    ({ path: join(this.path, version, name), good: createHash("sha256").update(readFileSync(join(this.image(version), version, name))).digest("hex") })));

  [Symbol.dispose](): void {
    rmSync(this.#home, { recursive: true, force: true });
  }
}

/** The three kinds of start that are stopped at each step: what is wrong before, how many steps there are, whose files a player may read all the
 * while, and the list after. */
export const STARTS = [
  { name: "a new version", version: "C", damaged: false, steps: 21, read: ["B"], after: ["C", "B"] },
  { name: "the same version, damaged", version: "B", damaged: true, steps: 11, read: ["B", "A"], after: ["B", "A"] },
  { name: "going back", version: "A", damaged: false, steps: 4, read: ["A", "B"], after: ["A", "B"] },
];
