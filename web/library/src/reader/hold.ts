// Which reader of a browser holds the data of one player: a Web Lock, which the browser gives to one holder at a time, and frees when that one is gone in any way.
// The reader's worker holds it (worker.ts); a page asks here whether another one does. Nobody takes it by force: the holder is asked, and lets it go itself.

/** How long a reader waits for the lock before it says that another one has it. A worker that was ended in the middle of an endless loop frees its lock only after 2 seconds. */
const PATIENCE = 5000; // milliseconds

/** How long one that asks for the lock waits before it says that the other one does not answer. */
const ANSWER = 10_000;

/** The name of the lock, and of the channel on which the tabs speak about it. */
const nameOf = (part: string): string => `leafpeek:${part}`;

/** What is needed of `navigator.locks`. */
export type Locks = Pick<LockManager, "request" | "query">;
/** What is needed of a `BroadcastChannel`. */
export type Channel = Pick<BroadcastChannel, "postMessage" | "close" | "onmessage">;

function browsersLocks(): Locks {
  const { locks } = navigator as { locks?: LockManager };
  if (!locks) throw new Error("This browser cannot keep two tabs apart: it has no Web Locks, or the page is not at https.");
  return locks;
}
const browsersChannel = (name: string): Channel => new BroadcastChannel(name);

/** What a reader is told while it waits for its part, and once it has it. */
export interface Told {
  /** Another reader has the part and is not asked for it. This one stays in line. */
  elsewhere(): void;
  /** The one that has it was asked, and has kept it for 10 seconds. This one stays in line. */
  unanswered(): void;
  /** Another reader asks for the part. It gets it only when `free` is called, so save first. */
  letGo(): void;
}

/** The lock, for the one that holds it. The readers say two words to each other: "let go" by one that wants the part, and "mine" by one that has got it. */
export class Hold {
  private release: (() => void) | null = null;

  constructor(private readonly part: string, private readonly told: Told, private readonly locks = browsersLocks(), private readonly channel = browsersChannel) {}

  /** Settled as soon as it holds the lock, however long that takes. With `asking`, whoever has it is asked to let it go. */
  async take(asking = false): Promise<void> {
    const enough = asking ? await this.alone() : null; // a second one that asks only waits
    const late = enough ? this.told.unanswered : this.told.elsewhere;
    if (asking && !enough) this.told.elsewhere();
    const channel = this.channel(nameOf(this.part));
    let mine = false, timer: ReturnType<typeof setTimeout> | undefined;
    try {
      await new Promise<void>((got, fail) => {
        // The lock can have come free in this very moment. So the browser is asked once more before anybody is told.
        const tell = () => void heldElsewhere(this.part, this.locks).then((held) => { if (held && !mine) late(); }, () => undefined);
        if (enough || !asking) timer = setTimeout(tell, enough ? ANSWER : PATIENCE);
        channel.onmessage = ({ data }) => {
          if (mine && data === "let go") this.told.letGo();
          if (!mine && enough && data === "mine") channel.postMessage("let go"); // one that stood in line before got it, and did not hear the first asking
        };
        this.locks.request(nameOf(this.part), () => {
          mine = true;
          channel.postMessage("mine"); // after it can hear: so whoever asked too early to be heard hears this, and asks again
          const until = new Promise<void>((release) => {
            this.release = () => {
              channel.close();
              release();
            };
          });
          got();
          return until;
        }).catch(fail);
        if (enough) channel.postMessage("let go");
      });
    } catch (error) {
      channel.close();
      throw error;
    } finally {
      clearTimeout(timer);
      enough?.();
    }
  }

  /** Lets the lock go. */
  free(): void {
    this.release?.();
    this.release = null;
  }

  /** Whether no other reader asks for the part now: gives what ends the asking, or null. A lock of its own decides, since two that ask each other over the channel could both give way, or both go on. */
  private alone(): Promise<(() => void) | null> {
    return new Promise((is, fail) => {
      this.locks.request(`leafpeek-asks:${this.part}`, { ifAvailable: true }, (lock) => {
        if (lock) return new Promise<void>((over) => is(over));
        is(null);
      }).catch(fail);
    });
  }
}

/** Whether a reader of this browser holds this part now, this page's own too. */
export async function heldElsewhere(part: string, locks = browsersLocks()): Promise<boolean> {
  const { held = [] } = await locks.query();
  return held.some(({ name, mode }) => name === nameOf(part) && mode === "exclusive"); // pages that wait share it for a moment (whenFree)
}

/** Settled as soon as no reader holds this part. The next one can have it a moment later, so look again. When `signal` ends the waiting, it fails. */
export async function whenFree(part: string, signal?: AbortSignal, locks = browsersLocks()): Promise<void> {
  await locks.request(nameOf(part), { mode: "shared", ...(signal && { signal }) }, () => undefined);
}

/** Calls `listener` each time a reader of this browser has got this part, this page's own too; gives back a function that stops it. */
export function onTaken(part: string, listener: () => void, channel = browsersChannel): () => void {
  const heard = channel(nameOf(part));
  heard.onmessage = ({ data }) => {
    if (data === "mine") listener();
  };
  return () => heard.close();
}
