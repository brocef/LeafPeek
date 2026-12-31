// The reader's side of the plugins that run shut in: one channel for each, whose other end goes by the page to the plugin's guard (docs/browser-reader.md, "How a plugin is shut in"). It checks all once more that the
// guard has checked. Nothing here knows a plugin's name: a message belongs to the channel on which it came.
import { Allowed, FAILED, FILE, isBytes, READER_COUNTS_OVER, READY, ROOM, WHY, type Why } from "./allowed.js";
import type { OfFrame } from "./frames.js";
import type { FileAnswer, HandOver, Handed, OfGuard, Question } from "./handed.js";
import { oneLine } from "./one-line.js";
import { type Asked, type Clock, Watch } from "./watch.js";

/** What comes of a plugin. After `failed`, `notLoaded`, `ended` and `silent` nothing more does. */
export interface Hears {
  /** It runs. */
  ready(): void;
  /** One of its texts, which nobody has looked into yet. */
  said(text: string): void;
  /** It wants something of its files, and hands these bytes over for it. It gets nothing more of them before `Channel.answer` was called. Nobody has looked into the text but for the number of the bytes. */
  file?(text: string, bytes: ArrayBuffer | null): void;
  /** It wants to write, and there may be no room. The bytes are not here yet: `Channel.handOver` lets them come, and `Channel.answer` refuses them. */
  asksForRoom?(text: string): void;
  /** It could not start, in its own words, which can be anything, each on one line. `log`: the lines that it had written. */
  failed(why: string, log: string[]): void;
  /** LeafPeek's own files for it could not be loaded, or neither its guard nor a new one ever answered. That is no fault of the plugin's. */
  notLoaded(why: string): void;
  /** It was ended for what it sent. */
  ended(why: Why): void;
  /** Its guard answered the question with this number. */
  answered?(question: number): void;
  /** Its guard has answered since it was last asked. Told once a second at most, and only where `silent` is there too. */
  lives?(): void;
  /** The browser does not seem to start its frame, or does so after all. It ends nothing. Told only where `silent` is there too. */
  unstarted?(is: boolean): void;
  /** Neither it nor its guard has answered for so many seconds, and a new guard does. Without this nobody asks whether it lives. */
  silent?(seconds: number): void;
}

/** The page makes and removes the frames: a worker cannot. */
export interface Page {
  start(id: number, handed: Handed, port: MessagePort): void;
  end(id: number): void;
}

/** What a page of an older version reads, say, once the site has a new one and the frame's file is gone. */
const NOBODY_ANSWERS = "the browser does not start what it runs in, or that does not answer.";
const [LONGEST_WHY, MOST_LINES] = [2000, 100];

/** A plugin's reason for not starting, whatever it wrote there. */
function failure(text: string): [string, string[]] {
  const cut = (one: string): string => oneLine(one.slice(0, LONGEST_WHY));
  try {
    const { why, log } = JSON.parse(text) as { why?: unknown; log?: unknown };
    if (typeof why === "string") return [cut(why), Array.isArray(log) ? log.slice(0, MOST_LINES).filter((line) => typeof line === "string").map(cut) : []];
  } catch {
    // no JSON, or nested too deep
  }
  return ["the plugin could not start, and did not say why", []];
}

/** What the guard itself said, or null when it is nothing that it says. */
function ofGuard(data: unknown): OfGuard | null {
  if (typeof data !== "object" || data === null) return null;
  if (Object.hasOwn(data, "answer")) {
    const { answer } = data as { answer: unknown };
    return Number.isSafeInteger(answer) ? { answer: answer as number } : null;
  }
  if (Object.hasOwn(data, "holds")) {
    const { holds } = data as { holds: unknown };
    return typeof holds === "string" && holds.startsWith(FILE) ? { holds } : null;
  }
  if (Object.hasOwn(data, "held")) {
    const { held } = data as { held: unknown };
    return isBytes(held) ? { held } : null;
  }
  if (!Object.hasOwn(data, "ended")) return null;
  const ended = WHY.find((why) => why === (data as { ended: unknown }).ended);
  return ended === undefined ? null : { ended };
}

export class Channel {
  readonly #port: MessagePort;
  readonly #allowed: Allowed;
  readonly #hears: Hears;
  readonly #answered: (question: number) => void;
  readonly #ended: () => void;
  #over = false;
  /** The numbers of the questions, and how often anything was answered. */
  #asked = 0;
  #answers = 0;
  /** The text that announced the bytes that come next. */
  #announced = "";
  /** How many bytes the guard holds back, and whether they may come. */
  #holds: { bytes: number; may: boolean } | null = null;

  constructor(port: MessagePort, hears: Hears, now: () => number, room: number, answered: (question: number) => void, ended: () => void) {
    [this.#port, this.#hears, this.#answered, this.#ended] = [port, hears, answered, ended];
    this.#allowed = new Allowed(READER_COUNTS_OVER, now, room);
    port.onmessage = ({ data, ports }) => this.#hear(data, ports.length);
    port.onmessageerror = () => this.#stop("it sent something that is no text");
  }

  /** Sends the plugin a message. It waits in the browser until the plugin takes it. */
  send(text: string): void {
    if (!this.#over) this.#port.postMessage(text);
  }

  /** Tells the plugin what came of the last thing that it wanted of its files. `bytes` are gone here afterwards.
   * @param most the most bytes with which its next write may have room. The guard asks before it hands over more */
  answer(text: string, bytes?: ArrayBuffer, most?: number): void {
    if (this.#over) return;
    this.#holds = null;
    this.#allowed.answered();
    this.#port.postMessage({ file: text, ...(bytes && { bytes }), ...(most !== undefined && { most }) } satisfies FileAnswer, bytes ? [bytes] : []);
  }

  /** There is room for what the guard holds back. */
  handOver(): void {
    if (this.#over || !this.#holds) return;
    this.#holds.may = true;
    this.#port.postMessage({ hand_over: true } satisfies HandOver);
  }

  /** Asks the guard, and not the plugin, for an answer. */
  ask(question: number): void {
    if (this.#over) return;
    this.#asked += 1;
    this.#port.postMessage({ ask: question } satisfies Question);
  }

  /** Ends the plugin with its guard and its frame, at once. Nothing more is heard of it, also not what was on its way. */
  end(): void {
    if (this.#over) return;
    this.#over = true;
    this.#port.onmessage = this.#port.onmessageerror = null;
    this.#port.close();
    this.#ended();
  }

  #stop(why: Why): void {
    if (this.#over) return;
    this.end();
    this.#hears.ended(why);
  }

  /** The text counts as if the bytes had come with it. Whatever else the plugin says meanwhile comes between, so the bytes are not waited for as the next message. */
  #asks(text: string): void {
    const why = this.#allowed.refuses(text, 0), bytes = this.#allowed.awaits;
    if (why !== null || bytes === null) return this.#stop(why ?? "it announced a file and sent something else");
    this.#allowed.awaits = null;
    [this.#announced, this.#holds] = [text, { bytes, may: false }];
    this.#hears.asksForRoom?.(text);
  }

  #comes(bytes: ArrayBuffer): void {
    if (!this.#holds?.may || this.#holds.bytes !== bytes.byteLength) return this.#stop("it announced a file and sent something else");
    this.#holds = null;
    this.#hears.file?.(this.#announced, bytes);
  }

  #hear(data: unknown, ports: number): void {
    if (this.#over) return;
    if (typeof data !== "string" && ports === 0 && !(data instanceof ArrayBuffer)) { // the guard's own words can also come between a file's text and its bytes
      const said = ofGuard(data);
      if (said === null) this.#stop("it sent something that is no text");
      else if ("ended" in said) this.#stop(said.ended);
      else if ("holds" in said) this.#asks(said.holds);
      else if ("held" in said) this.#comes(said.held);
      // A guard answers what it was asked, and the one that tries a browser once unasked (keeps-apart.ts). Only a plugin without a guard could send more, and without end
      else if ((this.#answers += 1) > this.#asked + 1) this.#stop("it sent something that is no text");
      else this.#answered(said.answer);
      return;
    }
    const why = this.#allowed.refuses(data, ports);
    if (why !== null) return this.#stop(why);
    if (typeof data !== "string") return this.#hears.file?.(this.#announced, data as ArrayBuffer);
    const text = data;
    if (text.startsWith(FILE)) {
      this.#announced = text;
      if (this.#allowed.awaits === null) this.#hears.file?.(text, null);
    } else if (text === READY) this.#hears.ready();
    else if (this.#allowed.ready === "failed" && text.startsWith(FAILED)) {
      this.end();
      this.#hears.failed(...failure(text));
    } else this.#hears.said(text);
  }
}

const COMPUTERS: Clock = {
  now: () => performance.now(),
  after(milliseconds, does) {
    const timer = setTimeout(does, milliseconds);
    return () => clearTimeout(timer);
  },
};

interface Watched extends Asked {
  channel: Channel;
  hears: Hears;
}

/** All plugins of one reader. */
export class Channels {
  readonly #page: Page;
  readonly #clock: Clock;
  readonly #open = new Map<number, Watched>();
  readonly #watch: Watch<Watched>;
  #last = 0;
  #closed = false;

  /** @param guardAlone what the frame of a guard without a plugin gets. It is asked for only when a guard is silent */
  constructor(page: Page, guardAlone: () => Promise<Handed>, clock: Clock = COMPUTERS) {
    [this.#page, this.#clock] = [page, clock];
    this.#watch = new Watch(clock, (answers, fails) => {
      const broken = (): void => fails("");
      const guard = this.start(guardAlone(), { answered: answers, ready: broken, said: broken, failed: broken, notLoaded: fails, ended: broken });
      let question = 0;
      return { ask: () => guard.ask((question += 1)), lives: () => undefined, end: () => guard.end() };
    }, (silent) => {
      for (const { one } of silent) one.channel.end(); // all of them first, since anything can follow from the words below
      for (const { one, since } of silent) one.hears.silent?.(since / 1000);
    }, (ones, why) => {
      for (const { channel } of ones) channel.end();
      for (const { hears } of ones) hears.notLoaded(why || NOBODY_ANSWERS);
    });
  }

  /** Starts a plugin, or a guard alone, in a frame of its own. The first text that is sent has to be LeafPeek's `hello`: the plugin starts with it, and is ready after it.
   * @param handed may still be loading. The channel is there at once, so what ends all plugins meanwhile ends this one too, and no frame is ever made for it
   * @param room bytes that the plugin's files may have */
  start(handed: Promise<Handed>, hears: Hears, room = ROOM): Channel {
    const id = (this.#last += 1), { port1, port2 } = new MessageChannel();
    let begun = false, question = 0;
    const channel: Channel = new Channel(port1, hears, () => this.#clock.now(), room, (which) => {
      this.#watch.answered(watched, which === question);
      hears.answered?.(which);
    }, () => {
      this.#open.delete(id);
      this.#watch.remove(watched);
      if (begun) this.#page.end(id);
    });
    const watched: Watched = { channel, hears, ask: () => channel.ask((question += 1)), lives: () => hears.lives?.(), unstarted: (is) => hears.unstarted?.(is) };
    this.#open.set(id, watched);
    handed.then((all) => {
      if (!this.#open.has(id)) return;
      begun = true;
      this.#page.start(id, all, port2);
      if (hears.silent) this.#watch.add(watched);
    }, (error: unknown) => {
      if (!this.#open.has(id)) return;
      channel.end();
      hears.notLoaded(error instanceof Error ? error.message : String(error));
    });
    if (this.#closed) channel.end();
    return channel;
  }

  /** What the page says of the frame with this number. One that is over is no longer known. */
  frame(id: number, is: OfFrame): void {
    const watched = this.#open.get(id);
    if (!watched) return;
    if (is === "ready") this.#watch.runs(watched);
    else this.#watch.loaded(watched);
  }

  /** Ends every plugin, also one that still waits for its files. Also when LeafPeek starts anew after a fault: its clock then begins near 0 again, and a plugin that went on would mix the times of two clocks. */
  endAll(): void {
    for (const { channel } of [...this.#open.values()]) channel.end();
  }

  /** LeafPeek ends for good: ends every plugin, and starts none from now on. */
  close(): void {
    this.#closed = true;
    this.endAll();
  }
}
