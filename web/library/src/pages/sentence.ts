// One sentence for how the connection and reading go (the parent spec's "Connection states", word for word). The connection's
// own state comes first: a `reading` from a view that no longer arrives says nothing about now.
import type { Snapshot } from "../connection/connection.js";
import { numberText } from "../read/formats.js";
import type { Tone } from "../read/types.js";
import type { Reading } from "../read/view.js";

export interface Sentence {
  text: string;
  tone: Tone;
  /** Whether it also stands as a banner over the page: not the Reading sentences, nor that no game is shared. */
  banner: boolean;
}

export const NOT_RUNNING = "LeafPeek is not running. Start it with leafpeek run.";
export const CONNECTING = "Connecting to LeafPeek…";
export const NOT_SHARED = "No game is shared";
export const WAITING = "Waiting for the first picture of the game";
export const NO_PICTURES = "No pictures of the game are arriving.";

/** What each capture reason says when no picture arrives (leafpeek/platform/base.py's reasons). */
export const NO_PICTURE: Readonly<Record<string, string>> = {
  window_gone: "No game window. Open the game, and LeafPeek finds it.",
  minimized: "The game is minimised or off the screen. Bring it back to read it.",
  off_screen: "The game is minimised or off the screen. Bring it back to read it.",
  permission_missing: "LeafPeek may not record the screen. Allow it in the system's settings, then start LeafPeek again.",
  stream_lost: "Sharing stopped. Share the game again on the share's page.",
  timed_out: NO_PICTURES,
  failed: NO_PICTURES,
};

function readingText(perSecond: number | null): string {
  if (perSecond === null) return "Reading";
  return perSecond === 0 ? "Reading · less than 1 a second" : `Reading · ${numberText(perSecond, 0)} a second`;
}

export function connectionSentence(snapshot: Snapshot, hasLook: boolean, reading: Reading): Sentence {
  if (snapshot.state === "lost") return { text: NOT_RUNNING, tone: "bad", banner: true };
  if (snapshot.state === "reconnecting") return { text: `Reconnecting (${snapshot.failures})…`, tone: "warning", banner: true };
  if (snapshot.state === "connecting" || !hasLook) return { text: CONNECTING, tone: "warning", banner: true };
  if (snapshot.state === "not_shared") return { text: NOT_SHARED, tone: "neutral", banner: false };
  if (reading.state === "reading") return { text: readingText(reading.per_second), tone: "good", banner: false };
  if (reading.state === "waiting") return { text: WAITING, tone: "warning", banner: true };
  const said = reading.reason !== null && Object.hasOwn(NO_PICTURE, reading.reason) ? NO_PICTURE[reading.reason] : NO_PICTURES;
  return { text: said, tone: "warning", banner: true };
}
