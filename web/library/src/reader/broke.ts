// What the reader does when LeafPeek itself breaks off in the middle of a call. Only the one in Rust can: in a browser such a fault ends the call at once, and what stands in the program's memory may be
// half done. So that program is asked for nothing more but its files, and another one takes its place. In Python an error ends only what it happened in.

/** LeafPeek broke off. Its words name the place in the code and nothing else: what the program itself says of a fault can hold a piece of what it read, such as a player's name. */
export class Broke extends Error {
  /** @param place a file of the code, with line and column; "" when the program could not say it
   * @param browser what the browser said, such as "unreachable" */
  constructor(place: string, browser: string) {
    super(place ? `LeafPeek broke at ${place}.` : `LeafPeek broke (${browser}).`);
  }
}

/** So many times LeafPeek is started again within so many milliseconds. A fault after that ends it: the same thing seems to break it each time. */
export const RESTARTS = { most: 3, within: 300_000 };

/** What the player is told for as long as a fault counts. */
export const RESTARTED = "LeafPeek had a fault and has started again by itself: what it noted in the last seconds can be missing, and a session that was running has to be resumed.";

/** What `finish()` answers once when LeafPeek broke while it closed: all that it had written is saved then. */
export const BROKE_AT_ITS_END = "LeafPeek had a fault while it closed: what it noted in the last seconds can be missing. Everything before that is saved.";
