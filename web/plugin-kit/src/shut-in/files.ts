// A plugin's files in a web page. LeafPeek has them, so each thing that the plugin wants of them goes to it as a text, and what is written as a message of its own right after it (docs/browser-reader.md, "A plugin's files").
import { FILES_COUNT_OVER, TIMES_ITS_ROOM, costOf } from "../../../library/src/reader/plugins/allowed.js";
import type { FileAnswer } from "../../../library/src/reader/plugins/handed.js";
import type { DatabasePlace } from "../database-place.js";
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
  /** Bytes that are kept back for the plugin's end, where it is another number than for small files. */
  keptBack?: number;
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
    const hears = this.#answer;
    this.#answer = undefined; // else the answer would stay until the next one, and it can hold a whole database
    hears?.(answer);
  }

  /** The plugin was told goodbye. */
  ends(): void {
    this.#ends = this.#way.now() + AT_ITS_END;
    this.#wake();
  }

  readonly folder: Folder = async (wanted) => {
    const came = await this.#asks(messageOf(wanted), "bytes" in wanted ? wanted.bytes.buffer : undefined);
    if (!came) {
      this.#way.log(`leafpeek.files.${wanted.does} was given up, and nothing has changed: LeafPeek ends, and the plugin has saved as much as LeafPeek takes in ${FILES_COUNT_OVER} seconds`); // also where the plugin does not look at the error
      return { refused: "at the end" };
    }
    const { refused, there, files } = came.told;
    return { refused: refused as Came["refused"], bytes: there === false || !came.read ? null : new Uint8Array(came.read), files };
  };

  /** Where the plugin's databases lie, which LeafPeek has too. The kit asks for one thing at a time, files included (`inTurn`).
   * @param program SQLite's */
  databases(program: ArrayBuffer): DatabasePlace {
    /** An error is for the kit alone, which says by itself what came of it. */
    const asks = async (message: OfFiles, bytes?: ArrayBuffer) => {
      const came = await this.#asks(message, bytes);
      if (!came) throw new Error("there is no time left for it");
      if (came.told.refused !== undefined) throw new Error(`LeafPeek refused it: ${came.told.refused}`);
      return came;
    };
    return {
      program: async () => new Uint8Array(program),
      async read(name) {
        const { told, read } = await asks({ type: "file", does: "read", name });
        return { bytes: told.there && read ? new Uint8Array(read) : null, version: told.version ?? null, mayBecome: told.may_become! };
      },
      change: async ({ bytes, ...piece }) => {
        const came = await this.#asks({ type: "file", does: "change", ...piece, bytes: bytes.length }, bytes.buffer);
        if (!came) return { refused: "at the end" };
        const { refused, version, may_become: mayBecome } = came.told;
        return { ...(refused !== undefined && { refused }), ...(version !== undefined && { version }), ...(mayBecome !== undefined && { mayBecome }) };
      },
      async stands(name, wants) {
        const { version = null, may_become: mayBecome, taken } = (await asks({ type: "file", does: "stands", name, ...(wants !== undefined && { wants }) })).told;
        return { version, mayBecome: mayBecome!, ...(taken && { taken }) };
      },
      gaveUp: async (name) => void (await asks({ type: "file", does: "gave_up", name })),
      startAnew: async (name) => (await asks({ type: "file", does: "start_anew", name })).told.will === true,
      after: (does, milliseconds) => this.#way.after(does, milliseconds),
    };
  }

  /** One thing that LeafPeek is asked for, and what it answers. The bytes are gone here afterwards. null where the plugin ends and there is no time left for it: then nothing was asked. */
  async #asks(message: OfFiles, bytes?: ArrayBuffer): Promise<{ told: FileCame; read?: ArrayBuffer } | null> {
    const cost = costOf(bytes?.byteLength ?? 0);
    if (!(await this.#hasRoomFor(cost))) return null;
    const { file, bytes: read } = await new Promise<FileAnswer>((settle) => {
      this.#answer = settle;
      this.#way.send(message, bytes);
    });
    this.#lately.push({ at: this.#way.now(), cost });
    return { told: JSON.parse(file) as FileCame, read };
  }

  /** A plugin that hands over too much in a while is ended. So that nobody is ended for saving often, the kit waits. False when the plugin ends before there is room. */
  async #hasRoomFor(cost: number): Promise<boolean> {
    const { now, after, room, keptBack = KEPT_BACK } = this.#way;
    for (;;) {
      this.#lately = this.#lately.filter(({ at }) => at > now() - FILES_COUNT_OVER * 1000 - MORE);
      const [first] = this.#lately, most = TIMES_ITS_ROOM * room - (this.#ends === Infinity ? keptBack : 0);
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
