// Which reader of a browser holds the data of one player: a Web Lock, which the browser gives to one holder at a time, and frees when that one is gone in any way.
// The reader's worker holds it (worker.ts); a page asks here whether another one does.

/** How long a reader waits for the lock before it says that another one has it. A worker that was ended in the middle of an endless loop frees its lock only after 2 seconds. */
const PATIENCE = 5000; // milliseconds

/** The name of the lock, and of the channel on which whoever has got it says so to the other tabs. */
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

/** The lock, for the one that holds it. */
export class Hold {
  private release: (() => void) | null = null;

  /** `elsewhere` is called when another reader has the lock and does not let it go. This one stays in line for it. */
  constructor(private readonly part: string, private readonly elsewhere: () => void, private readonly locks = browsersLocks(), private readonly channel = browsersChannel) {}

  /** Settled as soon as it holds the lock, however long that takes. */
  take(): Promise<void> {
    return new Promise((got, fail) => {
      let mine = false;
      // The lock can have come free while this worker was busy loading. So the browser is asked once more before anybody is told.
      const late = setTimeout(() => void heldElsewhere(this.part, this.locks).then((held) => { if (held && !mine) this.elsewhere(); }, () => undefined), PATIENCE);
      const asked = this.locks.request(nameOf(this.part), () => {
        mine = true;
        clearTimeout(late);
        const channel = this.channel(nameOf(this.part));
        channel.postMessage("mine");
        channel.close();
        const until = new Promise<void>((release) => (this.release = release));
        got();
        return until;
      });
      asked.catch((error: unknown) => {
        clearTimeout(late);
        fail(error);
      });
    });
  }

  /** Lets the lock go. */
  free(): void {
    this.release?.();
    this.release = null;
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
