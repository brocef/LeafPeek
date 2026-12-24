// A time limit for what is asked of the browser's storage. It can stay without an answer for ever, as while a deletion waits for a connection that somebody holds.

/** Milliseconds for the answer to one question: an opening, a list, the paths. */
export const PATIENCE = 10_000;

/** The browser gave no answer to a question. Whether it still will is not known. */
export class Silent extends Error {
  constructor(milliseconds = PATIENCE) {
    super(`the browser gave no answer for ${milliseconds / 1000} seconds`);
  }
}

/** Calls once so many milliseconds are over, and gives what stops that. */
export type After = (milliseconds: number, call: () => void) => () => void;
export const timer: After = (milliseconds, call) => {
  const id = setTimeout(call, milliseconds);
  return () => clearTimeout(id);
};

/** What was asked, or `Silent` after the time limit. `late` gets an answer that comes after that. */
export function answered<T>(asked: Promise<T>, after: After, limit = PATIENCE, late: (what: T) => void = () => undefined): Promise<T> {
  return new Promise((done, fail) => {
    let over = false;
    const stop = after(limit, () => {
      over = true;
      fail(new Silent(limit));
    });
    asked.then((what) => {
      if (over) return late(what);
      stop();
      done(what);
    }, (error: unknown) => {
      stop();
      fail(error);
    });
  });
}

/** For a file that cannot be read: it counts as not there. But when the browser says nothing any more, nobody knows what is there. */
export function unlessSilent(error: unknown): undefined {
  if (error instanceof Silent) throw error;
}
