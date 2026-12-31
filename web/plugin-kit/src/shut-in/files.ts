// A plugin's files in a web page. LeafPeek has them, so each thing that the plugin wants of them goes to it as a text, and what is written as a message of its own right after it (docs/browser-reader.md, "A plugin's files").
import { FILES_COUNT_OVER, TIMES_ITS_ROOM, costOf } from "../../../library/src/reader/plugins/allowed.js";
import type { FileAnswer } from "../../../library/src/reader/plugins/handed.js";
import type { Came, Folder, Wanted } from "../files.js";
import type { FileCame, OfFiles } from "../protocol.js";

/** Milliseconds more than the guard counts over: two workers can be a little apart in what they take for the same moment. */
const MORE = 200;
/** Bytes that are kept back until the plugin is told goodbye: one more file as large as any, or 15 small ones. What a plugin saves at its end would otherwise wait for longer than it has. */
const KEPT_BACK = 1_000_000;
/** Milliseconds after the goodbye until which waiting for room makes sense. The plugin has 2 seconds in all. */
const AT_ITS_END = 1500;

export interface Way {
  /** Sends the text, and right after it the bytes, which are gone here afterwards. */
  send(message: OfFiles, bytes?: ArrayBuffer): void;
  now(): number;
  after(does: () => void, milliseconds: number): void;
  /** Bytes that the plugin's files may have together. */
  room: number;
  /** Writes a line into the plugin's log. */
  log(line: string): void;
}

export class FilesOfLeafPeek {
  readonly #way: Way;
  /** What went over lately, each from the moment of its answer on. The guard saw it before that, so what fits here fits there. */
  #lately: { at: number; cost: number }[] = [];
  #answer: ((answer: FileAnswer) => void) | undefined;
  /** Until when there is time, once the plugin was told goodbye. */
  #ends = Infinity;
  #wake: () => void = () => undefined;

  constructor(way: Way) {
    this.#way = way;
  }

  /** What LeafPeek answered. */
  answered(answer: FileAnswer): void {
    this.#answer?.(answer);
  }

  /** The plugin was told goodbye. */
  ends(): void {
    this.#ends = this.#way.now() + AT_ITS_END;
    this.#wake();
  }

  readonly folder: Folder = async (wanted) => {
    const bytes = "bytes" in wanted ? wanted.bytes.buffer : undefined, cost = costOf(bytes?.byteLength ?? 0);
    if (!(await this.#hasRoomFor(cost))) {
      this.#way.log(`leafpeek.files.${wanted.does} was given up, and nothing has changed: LeafPeek ends, and the plugin has saved as much as LeafPeek takes in ${FILES_COUNT_OVER} seconds`); // also where the plugin does not look at the error
      return { refused: "at the end" };
    }
    const { file, bytes: read } = await new Promise<FileAnswer>((settle) => {
      this.#answer = settle;
      this.#way.send(messageOf(wanted), bytes);
    });
    this.#lately.push({ at: this.#way.now(), cost });
    const { refused, there, files } = JSON.parse(file) as FileCame;
    return { refused: refused as Came["refused"], bytes: there === false || !read ? null : new Uint8Array(read), files };
  };

  /** A plugin that hands over too much in a while is ended. So that nobody is ended for saving often, the kit waits. False when the plugin ends before there is room. */
  async #hasRoomFor(cost: number): Promise<boolean> {
    const { now, after, room } = this.#way;
    for (;;) {
      this.#lately = this.#lately.filter(({ at }) => at > now() - FILES_COUNT_OVER * 1000 - MORE);
      const [first] = this.#lately, most = TIMES_ITS_ROOM * room - (this.#ends === Infinity ? KEPT_BACK : 0);
      if (!first || this.#lately.reduce((sum, one) => sum + one.cost, cost) <= most) return true;
      const next = first.at + FILES_COUNT_OVER * 1000 + MORE + 1;
      if (next > this.#ends) return false;
      await new Promise<void>((over) => { this.#wake = over; after(over, next - now()); });
    }
  }
}

/** The kind comes first: by the letters at the beginning the guard knows it. */
function messageOf(wanted: Wanted): OfFiles {
  if (wanted.does === "list") return { type: "file", does: wanted.does };
  const { does, name } = wanted;
  return { type: "file", does, name, ...(does === "move" && { to: wanted.to }), ...("bytes" in wanted && { bytes: wanted.bytes.length }) };
}
