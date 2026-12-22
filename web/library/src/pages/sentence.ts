// One sentence for how the connection and reading go (the parent spec's "Connection states", word for word). The connection's
// own state comes first: a `reading` from a view that no longer arrives says nothing about now.
import type { Snapshot } from "../connection/connection.js";
import { numberText } from "../read/formats.js";
import type { Tone } from "../read/types.js";
import { USUAL_COMMAND, type Reading } from "../read/view.js";

export interface Sentence {
  text: string;
  tone: Tone;
  /** Whether it is one of the Reading sentences, which are not shown as a banner. */
  reading: boolean;
}

export const SHUTTING_DOWN = "LeafPeek is shutting down…";
export const CONNECTING = "Connecting to LeafPeek…";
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

/** What the page knows of LeafPeek besides the connection. */
export interface Program {
  /** Whether it is ending, or was shut down (`useStopping`). */
  stopping: boolean;
  /** The command it was started with. */
  command: string;
  /** Whether it runs on this page's own computer. */
  here: boolean;
}

export const UNKNOWN: Program = { stopping: false, command: USUAL_COMMAND, here: true };

/** What the page says once LeafPeek has not answered for a while. From another computer the network may be what failed. */
function lost({ stopping, command, here }: Program): Sentence {
  const start = here ? command : `${command} on the computer it runs on`;
  if (stopping) return { text: `LeafPeek was shut down. Start it again with ${start}, and this page comes back by itself.`, tone: "info", reading: false };
  return { text: here ? `LeafPeek is not running. Start it with ${start}.` : `LeafPeek does not answer. If it is not running, start it with ${start}.`,
    tone: "bad", reading: false };
}

export function connectionSentence(snapshot: Snapshot, hasLook: boolean, reading: Reading, program: Program = UNKNOWN): Sentence {
  if (snapshot.state === "lost") return lost(program);
  if (program.stopping) return { text: SHUTTING_DOWN, tone: "info", reading: false };
  if (snapshot.state === "reconnecting") return { text: `Reconnecting (${snapshot.failures})…`, tone: "warning", reading: false };
  if (snapshot.state === "connecting" || !hasLook) return { text: CONNECTING, tone: "warning", reading: false };
  if (reading.state === "reading") return { text: readingText(reading.per_second), tone: "good", reading: true };
  if (reading.state === "waiting") return { text: WAITING, tone: "warning", reading: false };
  const said = reading.reason !== null && Object.hasOwn(NO_PICTURE, reading.reason) ? NO_PICTURE[reading.reason] : NO_PICTURES;
  return { text: said, tone: "warning", reading: false };
}
