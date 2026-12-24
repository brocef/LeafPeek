// The way of the player from "Delete my account", or "Delete my data in this browser", to the sign-in page, as a state without React. The account goes first, and nothing in this browser is touched before
// the server has said that it is gone. Whoever leaves in between finds the browser's data still there, and a button on /privacy deletes them.
import type { SignOut, Way } from "./signing-out.ts";

export type What = "account" | "data";

export type DeletingState =
  | { step: "none" }
  /** The question. `noAnswer`: it was answered with yes before, and nobody knows whether the account is gone. `bytes`: how much is kept here, or null while that is not known. */
  | { step: "asks"; what: What; noAnswer: boolean; bytes: number | null }
  | { step: "at the site" }
  /** `waits`: another tab holds on to the data. */
  | { step: "in this browser"; what: What; waits: boolean }
  /** The browser did not delete the data. An account is gone by then. */
  | { step: "refused"; what: What; why: string };

type Given = {
  /** Asks the server to delete the account that this page shows, and gives the answer's status. It fails without an answer. */
  ask: (signal: AbortSignal) => Promise<number>;
  /** Tells the browser's other tabs that nobody is signed in. */
  tellTabs: () => void;
  /** Calls `differs` when another tab says that somebody else is signed in, or nobody; gives back what ends it. */
  hearTabs: (differs: () => void) => () => void;
  /** Ends LeafPeek on this page without a save. */
  drop: () => void;
  /** Deletes what is kept here (delete-part.ts). */
  deleteHere: (waits: () => void) => Promise<void>;
  /** How many bytes are kept here; null when nobody can say. */
  bytesHere: () => Promise<number | null>;
  goTo: (to: Way) => void;
};

const LIMIT = 30_000; // milliseconds for the server's answer; the server itself gives Supabase half of that

const NONE: DeletingState = { step: "none" };

export class Deleting {
  readonly #given: Given;
  readonly #listeners = new Set<() => void>();
  #state = NONE;
  #unsure = false;

  constructor(given: Given) {
    this.#given = given;
  }

  readonly current = (): DeletingState => this.#state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** The press of one of the two buttons: it only asks. */
  begin(what: What): void {
    if (this.#state.step !== "none") return;
    const asks: DeletingState = { step: "asks", what, noAnswer: false, bytes: null };
    this.#set(asks);
    if (what === "data") void this.#given.bytesHere().then((bytes) => { if (this.#state === asks) this.#set({ ...asks, bytes }); }, () => undefined);
  }

  /** The player keeps everything, or has left the profile without an answer. */
  keep(): void {
    if (this.#state.step === "asks") this.#set(NONE);
  }

  /** The player has said yes, also once more after no answer or after the browser refused. */
  async goOn(): Promise<void> {
    const state = this.#state;
    if (state.step === "refused" || (state.step === "asks" && state.what === "data")) return this.#here(state.what);
    if (state.step !== "asks") return; // a second press
    this.#set({ step: "at the site" });
    const status = await this.#asked();
    if (status === 204) {
      this.#given.tellTabs(); // first, so that no other tab begins to keep something anew
      return this.#here("account");
    }
    // Nobody is signed in any more, or another account. After a press without an answer nobody can say what became of this one.
    if (status === 401 || status === 409) {
      this.#set(NONE);
      return this.leave();
    }
    this.#unsure = true;
    this.#set({ step: "asks", what: "account", noAnswer: true, bytes: null });
  }

  /** After the browser refused: the player goes on, and the data stay. */
  leaveThem(): void {
    if (this.#state.step === "refused") this.#given.goTo(this.#state.what === "account" ? "/sign-in?problem=deleted_not_here" : "/sign-out");
  }

  /** The player signs out. LeafPeek may still save before the page goes, and a yes to a question that is open would delete in the middle of that. */
  signOut(to: SignOut): void {
    this.keep();
    this.#given.goTo(to);
  }

  /** Nobody is signed in any more, or another account, as the news said or the answer to the deletion. */
  leave(): void {
    this.keep();
    this.#given.goTo(this.#unsure ? "/sign-in?problem=perhaps_deleted" : "/sign-in");
  }

  async #asked(): Promise<number | null> {
    const over = new AbortController();
    // Somebody signs in or out in another tab: this page then speaks of an account that is not signed in here any more, and waits for no answer.
    const stop = this.#given.hearTabs(() => over.abort());
    try {
      return await this.#given.ask(AbortSignal.any([over.signal, AbortSignal.timeout(LIMIT)]));
    } catch {
      return null;
    } finally {
      stop();
    }
  }

  async #here(what: What): Promise<void> {
    this.#set({ step: "in this browser", what, waits: false });
    try {
      this.#given.drop();
      await this.#given.deleteHere(() => this.#set({ step: "in this browser", what, waits: true }));
    } catch (error) {
      return this.#set({ step: "refused", what, why: error instanceof Error && error.message ? error.message : String(error) });
    }
    this.#given.goTo(what === "account" ? "/sign-in?problem=deleted" : "/sign-out");
  }

  #set(state: DeletingState): void {
    this.#state = state;
    for (const listener of [...this.#listeners]) listener();
  }
}

/** Whether the player has said yes and it is not over yet. Then the page neither follows the news, which would send it away in the middle, nor signs out. */
export const isUnderWay = (state: DeletingState): boolean => state.step !== "none" && !(state.step === "asks" && !state.noAnswer);
