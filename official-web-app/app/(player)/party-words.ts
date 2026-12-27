// Every text about a party that a player reads, apart from the parts that draw them. What of it stands on the game goes there through Party Quester, so it is short (SHORT).
import type { PartyNews, PartyRefusal } from "./party.ts";

export const PARTY_TITLE = "Party";
/** Above both buttons. */
export const WHAT_THEY_SEE = "Your party sees this name and how many of the quest's items you hold, until you leave or the party ends.";
export const NAME = "Your name for the party";
export const MAKE = "Make a party";
export const CODE = "The party's code";
export const JOIN = "Join";
export const LEAVE = "Leave the party";
export const CLOSE = "Close joining";
export const WHAT_CLOSING_DOES = "Then the code lets nobody in any more, also nobody who was in the party before.";
export const IS_CLOSED = "Joining is closed.";
export const TELL_THE_CODE = "Tell this code to your party. Whoever has it can come in until joining is closed, so rather not in the public chat.";
/** Where the code is not known: after a reload, in another tab, or when the answer with it was lost, and then nobody has it.
 * @param members how many are in the party */
export const noCode = (members: number): string => `This page does not know the party's code${members === 1 ? ", and nobody else is in the party. If you have not told the code to anybody, leave the party and make a new one."
  : ". Ask the others: it stands on their pages, unless those were loaded anew too."}`;
/** Until Start: the page knows no more of it. */
export const WAS_IN_A_PARTY = "You were in a party when this page was loaded. Share the game to see it, or leave it.";
export const IS_OFF = "Party Quester is off, so your party gets no numbers of you. Turn it on below.";
export const WAITS = "Waiting for the site";
export const OK = "OK";
export const TRY_AGAIN = "Try again";

/** @param members how many
 * @param minutes until it ends */
export const inAParty = (members: number, minutes: number): string => `In a party of ${members}. It ends in ${minutes} ${minutes === 1 ? "minute" : "minutes"}.`;

/** Beside the form that was refused. */
export const REFUSED: Record<PartyRefusal, string> = {
  name: "A name has 1 to 20 letters.",
  code: "A code has 8 letters and digits, such as K7QM-3XWD.",
  unknown: "No party can be joined with this code. Check it, or ask for a new one",
  full: "This party is full: it has 4 players",
};

export const PARTY_NEWS: Record<PartyNews, string> = {
  over: "This party is over. Make a new one for the next run",
  silent: "You were taken out, since your page was silent for 15 minutes. Join again with the code, or ask for a new party",
  elsewhere: "You are not in this party any more: you left it, or joined another one, on another page",
  unshared: "Your party gets no new numbers. Share again within 15 minutes, or you are taken out",
  "no answer": "The party does not answer",
  account: "You have used up party sharing for today. Your own count goes on. Try again after midnight, UTC",
  site: "Party sharing has used up what this free site can give in 30 days. Your own count goes on. It can take days until there is room again",
  agree: "Agree to the Terms of Service first. Reload this page, and it asks you",
  failed: "The site did not answer. Try again in a minute",
  "not left": "The site did not answer, so you may still be in the party. Try again, or you are taken out after 15 silent minutes",
};

/** The same on the game. */
export const SHORT: Record<PartyNews, string | null> = {
  over: "This party is over",
  silent: "You were taken out of the party after 15 silent minutes",
  elsewhere: "You are not in this party any more",
  unshared: "Your party gets no new numbers",
  "no answer": "The party does not answer",
  account: "Party sharing is used up for today",
  site: "Party sharing is used up for now",
  agree: null,
  failed: null,
  "not left": null,
};
