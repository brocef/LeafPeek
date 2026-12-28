// The local connection: asks the Python host for the view over and over, and sends with POST.
import type { Connection, ConnectionState, SendAnswer, Snapshot } from "./connection.js";

/** The clock a PollingConnection uses; tests give a fake one. */
export interface Clock {
  now(): number;
  setTimeout(run: () => void, ms: number): unknown;
  clearTimeout(timer: unknown): void;
}

export interface PollingOptions {
  /** Where the view is asked for (by default /view). */
  view?: string;
  /** Where messages are sent (by default /send). */
  send?: string;
  fetch?: typeof fetch;
  clock?: Clock;
}

/** Milliseconds: the wait after an answer, after a failed try, before a try counts as failed, and until the state is lost. */
export const AFTER_SUCCESS = 50;
export const AFTER_FAILURE = 1000;
export const NO_ANSWER = 2000;
export const LOST_AFTER = 10_000;
export const LOST_AT_START = 3000;
/** Bytes of UTF-8: while the last view's text is longer, the wait after an answer is AFTER_LARGE. A view near the limits of a
 * drawing (about 1 MB) was read and drawn again in about 20 ms in Chromium on a fast computer; the longer wait keeps a slow
 * one from spending most of its time on it. A usual view is a few kilobytes. */
export const LARGE_VIEW = 300_000;
export const AFTER_LARGE = 1000;
/** Once every answer was the same for CALM_AFTER, as while no game is there, the wait is AFTER_CALM until the next one that differs. While somebody plays, the
 * view changes at least each second. */
export const CALM_AFTER = 2000;
export const AFTER_CALM = 200;
export const REFUSED = "LeafPeek refused this.";
export const NO_REPLY = "LeafPeek did not answer.";

class Failed extends Error {}

/** Whether the text is more than `most` bytes in UTF-8, encoding it only when its length cannot tell (1 to 3 bytes a unit). */
function longer(text: string, most: number): boolean {
  if (text.length > most) return true;
  return text.length * 3 > most && new TextEncoder().encode(text).length > most;
}

export class PollingConnection implements Connection {
  private readonly viewAddress: string;
  private readonly sendAddress: string;
  private readonly fetcher: typeof fetch;
  private readonly clock: Clock;
  private readonly listeners = new Set<() => void>();
  private snapshot: Snapshot = { view: null, state: "connecting", failures: 0 };
  private lastText: string | null = null;
  private large = false; // whether lastText is over LARGE_VIEW
  private changedAt = 0; // when an answer last differed from the one before
  private hadAnswer = false;
  private closed = false;
  private next: unknown = null;
  private lostTimer: unknown = null;
  private asking: AbortController | null = null;

  constructor(options: PollingOptions = {}) {
    this.viewAddress = options.view ?? "/view";
    this.sendAddress = options.send ?? "/send";
    this.fetcher = options.fetch ?? globalThis.fetch.bind(globalThis);
    this.clock = options.clock ?? {
      now: () => Date.now(),
      setTimeout: (run, ms) => globalThis.setTimeout(run, ms),
      clearTimeout: (timer) => globalThis.clearTimeout(timer as ReturnType<typeof setTimeout>),
    };
    this.loseAfter(LOST_AT_START);
    void this.ask();
  }

  current(): Snapshot {
    return this.snapshot;
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  async send(message: unknown): Promise<SendAnswer> {
    try {
      const response = await this.within(NO_ANSWER, (signal) => this.fetcher(this.sendAddress, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(message), signal,
      }).then(async (answer) => ({ status: answer.status, text: answer.status === 400 ? await answer.text() : "" })));
      if (response.status >= 200 && response.status <= 299) return { taken: true }; // the host answers 204 (docs/displays.md)
      if (response.status === 400) return { taken: false, reason: response.text || REFUSED };
    } catch {
      // no answer in time, or a network error
    }
    return { taken: false, reason: NO_REPLY };
  }

  close(): void {
    this.closed = true;
    this.clock.clearTimeout(this.next);
    this.clock.clearTimeout(this.lostTimer);
    this.asking?.abort();
    this.listeners.clear();
  }

  /** Runs `work` with a signal that is aborted, and the promise rejected, when `ms` pass first. */
  private async within<T>(ms: number, work: (signal: AbortSignal) => Promise<T>, controller = new AbortController()): Promise<T> {
    let timer: unknown = null;
    const late = new Promise<never>((_, reject) => {
      timer = this.clock.setTimeout(() => {
        controller.abort();
        reject(new Failed("no answer in time"));
      }, ms);
    });
    try {
      return await Promise.race([work(controller.signal), late]);
    } finally {
      this.clock.clearTimeout(timer);
    }
  }

  private async ask(): Promise<void> {
    if (this.closed) return;
    let text: string | null = null;
    this.asking = new AbortController();
    try {
      text = await this.within(NO_ANSWER, async (signal) => {
        const answer = await this.fetcher(this.viewAddress, { cache: "no-store", signal });
        if (answer.status !== 200) throw new Failed(`status ${answer.status}`);
        return await answer.text();
      }, this.asking);
    } catch {
      text = null; // no answer in time, a network error, or a status other than 200
    }
    this.asking = null;
    if (this.closed) return;
    let view: unknown = this.snapshot.view;
    let ok = text !== null;
    if (ok && text !== this.lastText) {
      try {
        view = JSON.parse(text as string);
      } catch {
        ok = false;
      }
      if (ok && (typeof view !== "object" || view === null || Array.isArray(view))) ok = false;
      if (!ok) view = this.snapshot.view;
    }
    if (ok) {
      if (text !== this.lastText) {
        this.large = longer(text as string, LARGE_VIEW);
        this.changedAt = this.clock.now();
      }
      this.lastText = text;
      this.hadAnswer = true;
      this.loseAfter(LOST_AFTER);
      this.change({ view, state: "connected", failures: 0 });
    } else {
      const state: ConnectionState = this.snapshot.state === "lost" ? "lost" : this.hadAnswer ? "reconnecting" : "connecting";
      this.change({ view: this.snapshot.view, state, failures: this.snapshot.failures + 1 });
    }
    this.next = this.clock.setTimeout(() => void this.ask(), ok ? this.rest() : AFTER_FAILURE);
  }

  /** The wait after an answer. */
  private rest(): number {
    if (this.large) return AFTER_LARGE;
    return this.clock.now() - this.changedAt < CALM_AFTER ? AFTER_SUCCESS : AFTER_CALM;
  }

  /** The state becomes lost `ms` from now, unless an answer comes first. */
  private loseAfter(ms: number): void {
    this.clock.clearTimeout(this.lostTimer);
    this.lostTimer = this.clock.setTimeout(() => {
      if (!this.closed) this.change({ ...this.snapshot, state: "lost" });
    }, ms);
  }

  private change(next: Snapshot): void {
    const now = this.snapshot;
    if (next.view === now.view && next.state === now.state && next.failures === now.failures) return;
    this.snapshot = next;
    for (const listener of [...this.listeners]) listener();
  }
}
