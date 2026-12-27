// Every text about deleting that a player reads, in the profile and on /privacy, apart from the parts that draw them.
import { numberText } from "@leafpeek/web";
import type { DeletingState, What } from "./deleting.ts";

export const TITLE = "Your data";
export const OPEN: Record<What, string> = { account: "Delete my account", data: "Delete my data in this browser, and sign out" };
export const KEEP: Record<What, string> = { account: "Keep my account", data: "Keep my data" };
/** In its place when nobody knows whether the account is gone: then it cannot be promised. */
export const NOT_NOW = "Not now";
export const YES: Record<What, string> = { account: "Delete everything", data: "Delete my data here" };
export const ASKS: Record<What, string> = { account: "Delete your account?", data: "Delete your data in this browser?" };
export const TRY_AGAIN = "Try again";
export const LEAVE_THEM: Record<What, string> = { account: "Go on without that", data: "Sign out without that" };

const size = (bytes: number) => (bytes < 1e6 ? "less than 1 MB" : `${numberText(Math.round(bytes / 1e6))} MB`);

const OVERLAY_TOO = "If you use the overlay on the game, you join it to this browser anew afterwards.";

/** What the question says, each as a paragraph. */
export function questionWords(what: What, bytes: number | null): string[] {
  if (what === "data") return [`This deletes what LeafPeek keeps for you in this browser${bytes === null ? "" : ` (${size(bytes)})`}: settings, shop visits and sessions. It cannot be brought back.`, OVERLAY_TOO, "Your account stays."];
  return ["This deletes your account here with all that you sent us, and what LeafPeek keeps for you in this browser: settings, shop visits and sessions. It cannot be brought back.",
    "Your other devices are signed out. What LeafPeek keeps in browsers there stays, until you delete it there: our Privacy Policy has a button for that.", OVERLAY_TOO];
}

export const noAnswer = (account: string) => `LeafPeek got no answer, and does not know whether your account is deleted. Try again in a minute. What it keeps in this browser is untouched. Your account number is ${account}.`;

const ELSEWHERE = "Another tab of LeafPeek still uses the data. Close it.";
const withStop = (why: string) => (/[.!?]$/.test(why.trim()) ? why.trim() : `${why.trim()}.`);

/** What is being done now. */
export function doingWords(state: Extract<DeletingState, { step: "at the site" | "in this browser" }>): string {
  if (state.step === "at the site") return "Your account is being deleted.";
  const begins = state.what === "account" ? "Your account is deleted. " : "";
  return begins + (state.waits ? ELSEWHERE : "What LeafPeek keeps in this browser is being deleted.");
}

export const refusedWords = (what: What, why: string) =>
  `${what === "account" ? "Your account is deleted. " : ""}This browser did not delete LeafPeek's data: ${withStop(why)} You can also delete the data of this site in the browser's settings.`;

// On /privacy, for whoever sits at the browser.
export const NOTHING_HERE = "LeafPeek keeps nothing in this browser now.";
export const CANNOT_SAY = "This browser does not say what LeafPeek keeps in it.";
export const DELETE_ALL = "Delete all of it";
export const DELETE_ALL_ASKS = "Delete all of it? This is what LeafPeek keeps of every player who used it in this browser: settings, shop visits and sessions, and the key of the overlay on the game. It cannot be brought back. Accounts and sign-ins stay.";
export const KEEP_ALL = "Keep it";
export const DELETES_ALL = "It is being deleted.";
export const ELSEWHERE_ALL = ELSEWHERE;
export const ALL_DELETED = "It is deleted. LeafPeek keeps nothing in this browser now.";
export const allRefused = (why: string) => refusedWords("data", why);

export const KEY_HERE = "LeafPeek keeps the key of the overlay on the game in this browser.";

/** @param bytes of all; null when nobody can say */
export const hereWords = (players: number, bytes: number | null) =>
  `LeafPeek keeps data of ${players === 1 ? "1 player" : `${numberText(players)} players`} in this browser${bytes === null ? "" : `, ${size(bytes)}${players === 1 ? "" : " in all"}`}.`;
