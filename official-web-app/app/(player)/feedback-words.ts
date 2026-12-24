// Every text of the page for problems and suggestions that a player reads, and of the profile's list of them.
import { numberText } from "@leafpeek/web";
import { LIMITS, type Kind, type State } from "../../shared/feedback.ts";
import type { FeedbackState } from "./send-feedback.ts";

export const TO_IT = "Report a problem or suggest something";
export const TITLE = TO_IT;
export const WHAT = "What is it about?";
export const KIND: Record<Kind, string> = { problem: "Something does not work", idea: "I have an idea" };
export const ASKS: Record<Kind, string> = { problem: "What happened, and what did you expect?", idea: "What should LeafPeek be able to do?" };
export const GOES_ALONG: Record<Kind, string> = { problem: "This goes with it. It holds no character's name.", idea: "The site's version goes with it, and nothing of the game." };
export const WHO_READS: Record<Kind, string> = {
  problem: "Your report is saved with your account, so that you can see what becomes of it. Whoever runs LeafPeek reads it. What you write and its details stay until your account is deleted. A picture goes earlier.",
  idea: "It is saved with your account, so that you can see what becomes of it. Whoever runs LeafPeek reads it. It stays until your account is deleted.",
};
export const AI_READS = "An AI assistant from Anthropic may read it too, and see the picture if you add one, to help find the fault.";
export const AI_NOTICE = "Our privacy notice says what it gets.";
export const DETAILS = "What goes with it";
export const SEND = "Send";

const WRONG = {
  "too long": `This is too long. At most ${numberText(LIMITS.words)} letters can be sent.`,
  odd: "This holds a character that cannot be sent. If you pasted it, type it in place of that.",
};
/** Why "Send" cannot be pressed; nothing about an empty field, which says it by itself. */
export const wrongWords = (wrong: FeedbackState["wrong"]) => (wrong === null || wrong === "empty" ? null : WRONG[wrong]);

export const SENT = "Thank you. You can see in your profile what becomes of it.";
export const SENDS = "It is being sent.";
export const NOT_SENT: Record<"account" | "site" | "failed", string> = {
  account: "You have sent as much as you can in one day. Try again tomorrow.",
  site: "So much has come in today that no more can be taken. Try again tomorrow.",
  failed: "No answer came, so it may have been sent or not. What you wrote is still here. Send it again in a minute: the same words are kept only once.",
};

export const WHAT_YOU_SENT = "What you sent";
export const SHOW_IT = "Show it";
export const LOADS = "It is being loaded.";
export const NOTHING_YET = "Nothing yet.";
export const NOT_LOADED = "It could not be loaded. Try again in a minute.";
export const SENT_KIND: Record<Kind, string> = { problem: "Problem", idea: "Idea" };
export const STATE: Record<State, string> = { new: "Received", planned: "Planned", done: "Done", declined: "Not planned" };
/** In the time of the player's own clock. */
export const dayText = (day: string) => new Date(day).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" });

/** The details as they are sent, as JSON, with whatever is short on one line. */
export function detailsText(value: unknown, margin = ""): string {
  if (typeof value !== "object" || value === null) return JSON.stringify(value);
  const isList = Array.isArray(value), further = `${margin}  `;
  const parts = Object.entries(value).filter(([, one]) => one !== undefined).map(([name, one]) => (isList ? "" : `${JSON.stringify(name)}: `) + detailsText(one, further));
  const [open, close] = isList ? "[]" : "{}";
  const line = `${open}${parts.join(", ")}${close}`;
  return margin !== "" && line.length <= 80 && !line.includes("\n") ? line : `${open}\n${parts.map((part) => further + part).join(",\n")}\n${margin}${close}`;
}
