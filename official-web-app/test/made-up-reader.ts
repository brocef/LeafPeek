// A made-up reader and share, for the tests of what the page does with them (app/(player)/sharing.ts, overlay.ts).
import type { Connection, Snapshot } from "@leafpeek/web";
import type { Keeping, Slow } from "@leafpeek/web/reader";
import type { Share } from "@leafpeek/web/share";
import { vi } from "vitest";
import type { Reader } from "../app/(player)/sharing.ts";

export const OPENING: Keeping = { state: "opening", why: null, lost: [], other: null, empty: false, heldBack: [], files: 0, bytes: 0, savedAt: null };

/** Does what the library's `BrowserReader` does, in the order in which it does it. */
export class MadeUpReader implements Reader {
  state: ReturnType<Reader["current"]> & { sharing: boolean } = { stage: "loading", why: null, keeping: OPENING, leaving: false, look: null, sharing: false };
  view: unknown = null;
  #shared = false;
  #over: ((error: string | null) => void) | undefined;
  #share: Share | undefined;
  /** Whether a share that was stopped is read on until the test calls `shareOver`, as the real reader does for a moment. */
  lingers = false;
  readonly #changes = new Set<() => void>();
  readonly #views = new Set<() => void>();
  /** @param looking whether it only looks at what is kept, and so takes no share */
  constructor(looking = false) { this.looking = looking; }
  readonly looking: boolean;
  readonly begin = vi.fn();
  readonly take = vi.fn();
  readonly #snapshots = new Map<unknown, Snapshot>();
  readonly connection: Connection = {
    current: () => {
      if (this.looking) return this.#looked();
      const view = this.#shared ? this.view : null;
      if (!this.#snapshots.has(view)) this.#snapshots.set(view, { view, state: view === null ? "connecting" : "connected", failures: 0 });
      return this.#snapshots.get(view)!;
    },
    subscribe: (listener) => { this.#views.add(listener); return () => void this.#views.delete(listener); },
    send: async () => ({ taken: true }),
    close: () => this.end(),
  };
  /** One that looks goes on saying that no game is shared, with the view beside it until it ends. */
  #looked(): Snapshot {
    const { stage } = this.state, runs = stage === "loading" || stage === "ready", view = stage === "ready" ? this.view : null;
    if (this.#lookedAt.view !== view || (this.#lookedAt.state === "lost") === runs) this.#lookedAt = { view, state: runs ? "not_shared" : "lost", failures: 0 };
    return this.#lookedAt;
  }
  #lookedAt: Snapshot = { view: null, state: "not_shared", failures: 0 };
  current = () => this.state;
  subscribe = (listener: () => void) => { this.#changes.add(listener); return () => void this.#changes.delete(listener); };
  lines = () => ["a line of the reader"];
  hand = vi.fn((_plugin: string, _data: unknown) => true);
  takePicture = vi.fn(async () => ({ taken: false, why: "none" }) as const);
  /** Since when it hangs. */
  hangs: number | null = null;
  silent = () => (this.hangs === null ? 0 : Date.now() - this.hangs);
  /** It hangs from now on, and so never hears that its share has ended. */
  hang(): void {
    [this.hangs, this.lingers] = [Date.now(), true];
  }

  set(change: Partial<MadeUpReader["state"]>): void {
    this.state = { ...this.state, ...change };
    for (const listener of this.#changes) listener();
  }

  async read(share: Share): Promise<string | null> {
    if (this.looking) throw new Error("This LeafPeek only looks at what is kept.");
    if (this.state.sharing || !["loading", "ready"].includes(this.state.stage)) throw new Error("LeafPeek already reads a share.");
    this.#shared = true;
    this.#share = share;
    const over = new Promise<string | null>((settle) => { this.#over = settle; });
    void share.ended.then(() => { if (!this.lingers) this.shareOver(null); }); // the worker hears of it a moment later
    this.set({ sharing: true, look: null });
    const error = await over;
    share.stop();
    return error;
  }

  /** What is told of what the browser keeps. */
  keeps(change: Partial<Keeping>): void {
    this.set({ keeping: { ...this.state.keeping!, ...change } });
  }
  goOn = vi.fn();
  /** The last save: null, or why it failed. A test can let it wait. */
  saves: () => Promise<string | null> = async () => null;
  finish = vi.fn(async () => {
    this.shareOver(null);
    const why = await this.saves();
    if (why === null) this.stopAs("ended", null);
    return why;
  });

  /** The reader of a share on this page asks for the data, while this one already saves for `finish`. It says so as the real one does, and the page hears of it. */
  isAsked(): void {
    if (["loading", "ready"].includes(this.state.stage)) this.set({ leaving: true });
  }

  /** Another tab asks for the data: the worker ends the share and saves by itself, and the page hears of it. */
  letGo(saves: Promise<string | null>): void {
    this.saves = () => saves;
    this.set({ leaving: true });
    this.shareOver(null);
    void saves.then((why) => { if (why === null) this.stopAs("ended", null); });
  }

  shareOver(error: string | null): void {
    if (!this.state.sharing) return;
    this.#over!(error);
    this.set({ sharing: false });
  }

  stopAs(stage: "failed" | "ended", why: string | null): void {
    if (!["loading", "ready"].includes(this.state.stage)) return;
    this.set({ stage, why });
    this.shareOver(why);
  }

  end = vi.fn(() => this.stopAs("ended", null));

  sees(view: unknown): void {
    this.view = view;
    for (const listener of this.#views) listener();
  }

  /** One picture: the view first, and then the look. */
  looks(view: unknown = this.view, problem: string | null = null, slow: Slow | null = null): void {
    this.sees(view);
    this.set({ look: { problem, slow } });
  }

  get reads(): Share | undefined {
    return this.state.sharing ? this.#share : undefined;
  }
}

export const value = (what: unknown, age: number | null = null) => ({ value: what, age });
/** A view of the game, as far as `Sharing` looks at it. */
export const GAME = { status_bar: 700, scale: 2, areas: { minimap: [0, 0, 9, 9] }, values: { level: value(41), hp: value(1381), hp_max: value(1381), map: value("Kerning City") } };
export const NOTHING = { status_bar: null, scale: 1, areas: {}, values: {} };

export function madeUpShare(): Share {
  let end: (by: "page" | "browser") => void = () => undefined;
  const ended = new Promise<"page" | "browser">((settle) => { end = settle; });
  return { pictures: new ReadableStream(), browser: "A browser on MacIntel", source: () => ({ surface: "window", scale: 2 }), ended, stop: vi.fn(() => end("page")) };
}
