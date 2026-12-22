// The look (the spec's section 2): again and again, which of the open sessions are still good? It is how a sign-out at Next.js, an
// expiry and the deletion of an account reach an open WebSocket.
import type pg from "pg";
import { openConnection } from "../shared/database.ts";
import { log } from "../shared/log.ts";

// In milliseconds. Two looks fit into the 4 seconds, so one missed answer closes nobody; with the 0.9 seconds in which a browser must
// confirm a close, a WebSocket lives at most 5 seconds after its session ended, also when a timer is a little late.
const EVERY = 2000; // from the beginning of one look to that of the next
const LIMIT = 1000; // for an answer, with making a connection
const AGAIN = 250; // after a look that failed
/** How long a session, and a good look, count as good after the look's beginning. */
export const GOOD_FOR = 4000;

/** Gives those of the sessions that are good. Once the limit is over nobody waits for the answer. */
export type WhichAreGood = (sessions: string[], limit: AbortSignal) => Promise<string[]>;

/** Asks Postgres, on a connection of its own. It is kept from look to look, and given up when a look on it fails. */
export function askPostgres(address: string): WhichAreGood {
  let kept: pg.Client | undefined;
  return async (sessions, limit) => {
    const isNew = !kept;
    const connection = kept ??= openConnection(address, LIMIT);
    const giveUp = () => {
      kept = undefined;
      void connection.end();
    };
    limit.addEventListener("abort", giveUp);
    try {
      if (isNew) await connection.connect();
      const { rows } = await connection.query(`select s.id from sign_in_sessions s join accounts a on a.id = s.account_id
        where s.id = any($1::uuid[]) and s.expires_at > now() and a.deleting_since is null`, [sessions]);
      return rows.map(({ id }) => id);
    } catch (error) {
      if (!limit.aborted) giveUp();
      throw error;
    } finally {
      limit.removeEventListener("abort", giveUp);
    }
  };
}

class NoAnswer extends Error {
  override name = "NoAnswer";
}

export class Look {
  readonly #whichAreGood: WhichAreGood;
  readonly #sessions: () => string[];
  readonly #tell: (asked: string[], good: Set<string>, began: number) => void;
  #lastGood = -Infinity; // when the last good look began
  #failing = false;
  #next: NodeJS.Timeout | undefined;
  #stopped = false;

  /** @param sessions the open sessions
   * @param tell takes what a good look asked about, which of those are good, and when it began */
  constructor(whichAreGood: WhichAreGood, sessions: () => string[], tell: (asked: string[], good: Set<string>, began: number) => void) {
    this.#whichAreGood = whichAreGood;
    this.#sessions = sessions;
    this.#tell = tell;
  }

  /** Whether the last good look began less than 4 seconds ago. */
  get isFresh(): boolean {
    return performance.now() - this.#lastGood < GOOD_FOR;
  }

  /** Looks once, and fails when that fails; then goes on until `stop`. */
  async start(): Promise<void> {
    this.#after(await this.#once());
  }

  stop(): void {
    this.#stopped = true;
    clearTimeout(this.#next);
  }

  #after(delay: number): void {
    if (!this.#stopped) this.#next = setTimeout(async () => this.#after(await this.#again()), delay);
  }

  /** One look after the first. Gives how long to wait for the next. */
  async #again(): Promise<number> {
    try {
      const delay = await this.#once();
      if (this.#failing) log("the look at the sessions is good again");
      this.#failing = false;
      return delay;
    } catch (error) {
      if (!this.#failing) log("a look at the sessions failed", { error }); // said once, not four times a second
      this.#failing = true;
      return AGAIN;
    }
  }

  async #once(): Promise<number> {
    const began = performance.now();
    const asked = this.#sessions();
    const limit = new AbortController();
    const noAnswer = new Promise<never>((_, reject) => limit.signal.addEventListener("abort", () => reject(new NoAnswer())));
    const timer = setTimeout(() => limit.abort(), LIMIT);
    const good = await Promise.race([noAnswer, this.#whichAreGood(asked, limit.signal)]).finally(() => clearTimeout(timer));
    this.#lastGood = began;
    this.#tell(asked, new Set(good), began);
    return began + EVERY - performance.now();
  }
}
