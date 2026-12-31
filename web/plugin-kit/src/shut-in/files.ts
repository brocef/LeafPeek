// A plugin's files in a web page. LeafPeek has them, so each thing that the plugin wants of them goes to it as a text, and what is written as a message of its own right after it (docs/browser-reader.md, "A plugin's files").
import { FILES_COUNT_OVER, TIMES_ITS_ROOM, costOf } from "../../../library/src/reader/plugins/allowed.js";
import type { FileAnswer } from "../../../library/src/reader/plugins/handed.js";
import type { Came, Folder, Wanted } from "../files.js";
import type { FileCame, OfFiles } from "../protocol.js";

/** Milliseconds more than the guard counts over: two workers can be a little apart in what they take for the same moment. */
const MORE = 200;

export interface Way {
  /** Sends the text, and right after it the bytes, which are gone here afterwards. */
  send(message: OfFiles, bytes?: ArrayBuffer): void;
  now(): number;
  after(does: () => void, milliseconds: number): void;
  /** Bytes that the plugin's files may have together. */
  room: number;
}

export class FilesOfLeafPeek {
  readonly #way: Way;
  /** What went over lately, each from the moment of its answer on. The guard saw it before that, so what fits here fits there. */
  #lately: { at: number; cost: number }[] = [];
  #answer: ((answer: FileAnswer) => void) | undefined;

  constructor(way: Way) {
    this.#way = way;
  }

  /** What LeafPeek answered. */
  answered(answer: FileAnswer): void {
    this.#answer?.(answer);
  }

  readonly folder: Folder = async (wanted) => {
    const bytes = "bytes" in wanted ? wanted.bytes.buffer : undefined, cost = costOf(bytes?.byteLength ?? 0);
    await this.#hasRoomFor(cost);
    const { file, bytes: read } = await new Promise<FileAnswer>((settle) => {
      this.#answer = settle;
      this.#way.send(messageOf(wanted), bytes);
    });
    this.#lately.push({ at: this.#way.now(), cost });
    const { refused, there, files } = JSON.parse(file) as FileCame;
    return { refused: refused as Came["refused"], bytes: there === false || !read ? null : new Uint8Array(read), files };
  };

  /** A plugin that hands over too much in a while is ended. So that nobody is ended for saving often, the kit waits. */
  async #hasRoomFor(cost: number): Promise<void> {
    const { now, after, room } = this.#way;
    for (;;) {
      this.#lately = this.#lately.filter(({ at }) => at > now() - FILES_COUNT_OVER * 1000 - MORE);
      const [first] = this.#lately;
      if (!first || this.#lately.reduce((sum, one) => sum + one.cost, cost) <= TIMES_ITS_ROOM * room) return;
      await new Promise<void>((over) => after(over, first.at + FILES_COUNT_OVER * 1000 + MORE - now() + 1));
    }
  }
}

/** The kind comes first: by the letters at the beginning the guard knows it. */
function messageOf(wanted: Wanted): OfFiles {
  if (wanted.does === "list") return { type: "file", does: wanted.does };
  const { does, name } = wanted;
  return { type: "file", does, name, ...(does === "move" && { to: wanted.to }), ...("bytes" in wanted && { bytes: wanted.bytes.length }) };
}
