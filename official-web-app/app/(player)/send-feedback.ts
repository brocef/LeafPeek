// What a player writes to whoever runs the site, and what they sent before: the two requests, as a state without React. It lives as long as the page, so the words stay when the player looks at another part of it.
import { detailsOf, LIMITS, readDetails, readWords, type Details, type Kind, type Source, type State } from "../../shared/feedback.ts";

/** What the player sees of what they sent, as `/feedback/mine` answers. */
export type Sent = { day: string; kind: Kind; words: string; state: State };

export type FeedbackState = {
  kind: Kind;
  words: string;
  /** What goes along with a problem, as it stands on the page. An idea takes the site's version alone. */
  details: Details;
  /** `account` and `site`: over the limit of a day. `failed`: nobody knows whether it was saved. */
  step: "writes" | "sends" | "sent" | "account" | "site" | "failed";
  /** Why the words cannot be sent as they stand. */
  wrong: "empty" | "too long" | "odd" | null;
};

const LIMIT = 30_000; // milliseconds for an answer

function whatIsWrong(words: string): FeedbackState["wrong"] {
  if (readWords(words) !== undefined) return null;
  if (words.trim() === "") return "empty";
  return [...words.trim()].length > LIMITS.words ? "too long" : "odd";
}

const post = (path: string, form: Record<string, string>) => fetch(path, { method: "POST", body: new URLSearchParams(form), signal: AbortSignal.timeout(LIMIT) });

export class Feedback {
  readonly #account: string;
  readonly #listeners = new Set<() => void>();
  #state: FeedbackState;
  /** The last try that was not confirmed: its id, kind and words. The same words again are the same report, and have the same id, so that it is saved once; whatever the details are by then. */
  #tried: { id: string; said: string } | null = null;

  constructor(account: string) {
    this.#account = account;
    this.#state = { kind: "problem", words: "", details: readDetails({}), step: "writes", wrong: "empty" };
  }

  readonly current = (): FeedbackState => this.#state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** The player opens the page: the details are taken now, and not again while they write. */
  open(source: Source): void {
    if (this.#state.step === "sends") return;
    this.#set({ details: detailsOf(source), ...(this.#state.step === "sent" && { step: "writes" }) });
  }

  choose(kind: Kind): void {
    if (this.#state.step !== "sends") this.#set({ kind, step: "writes" });
  }

  write(words: string): void {
    if (this.#state.step !== "sends") this.#set({ words, step: "writes", wrong: whatIsWrong(words) });
  }

  async send(): Promise<void> {
    const { kind, words, step, wrong } = this.#state;
    if (step === "sends" || wrong !== null) return;
    const details = JSON.stringify(kind === "problem" ? this.#state.details : readDetails({ site: this.#state.details.site }));
    const said = JSON.stringify([kind, words]);
    if (this.#tried?.said !== said) this.#tried = { id: crypto.randomUUID(), said };
    this.#set({ step: "sends" });
    const outcome = await this.#answer({ account: this.#account, id: this.#tried.id, kind, words, details });
    if (outcome === "sent") {
      this.#tried = null;
      this.#set({ words: "", wrong: "empty", step: outcome });
    } else this.#set({ step: outcome });
  }

  async #answer(form: Record<string, string>): Promise<"sent" | "account" | "site" | "failed"> {
    try {
      const answer = await post("/feedback", form);
      if (answer.status === 204) return "sent";
      if (answer.status !== 429) return "failed";
      const { limit } = await answer.json() as { limit?: unknown };
      return limit === "account" || limit === "site" ? limit : "failed";
    } catch {
      return "failed";
    }
  }

  #set(change: Partial<FeedbackState>): void {
    this.#state = { ...this.#state, ...change };
    for (const listener of [...this.#listeners]) listener();
  }
}

/** What this player sent, newest first; null when it could not be loaded. */
export async function whatWasSent(account: string): Promise<Sent[] | null> {
  try {
    const answer = await post("/feedback/mine", { account });
    return answer.ok ? await answer.json() as Sent[] : null;
  } catch {
    return null;
  }
}
