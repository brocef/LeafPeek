// Every text of the picture that a player can add to a problem. How long it is kept stands in shared/feedback.ts, and is said in the Privacy Policy too (app/privacy/official.tsx).
import type { AfterReport } from "./send-feedback.ts";
import type { NoPicture } from "./report-picture.ts";

export const A_PICTURE = "A picture of the game";
export const ADD_A_PICTURE = "Add a picture";
export const TAKE_IT_IN = "Seconds until it is taken";
export const ABOUT_DESCRIPTIONS = "To show an item's description, hold the mouse on the item in your inventory, away from a player's shop. Over one, parts of it stay covered, and LeafPeek may miss names beside it.";
export const WITH_A_SOUND = "Play a sound when it is taken";
export const TAKE_IT = "Take the picture";
export const TAKEN_TITLE = "Picture taken";
export const CANCEL = "Cancel";
export const countdownWords = (left: number): string => (left > 0 ? `The picture is taken in ${left} ${left === 1 ? "second" : "seconds"}. ` : "The picture is being taken. ") + "Go to the game now, and open what does not read.";

export const THIS_IS_SENT = "This is what will be sent. LeafPeek has covered all that it does not know to be harmless. Is somebody's name still in it? Draw over it to cover it.";
export const DRAW_A_FRAME = "Draw a frame around what does not read. Only what is inside is added. Keep other players' names and chat out of it: LeafPeek does not know every name in this picture, so look for them yourself.";
export const NOTHING_SHOWN = "The covered picture shows nothing. Draw a frame yourself, or send the report without a picture.";
export const NOTHING_KNOWN = "LeafPeek has covered no names here, since it knows nothing in this picture. Look for them yourself.";
export const SHOW_MORE = "Show one more part";
export const ADD_NOTHING = "Add no part";
export const KEEP_THE_PART = "Keep the part that is there";
export const UNDO = "Take away the last cover";
export const LOOK_CLOSELY = "Before you send it, look all over it in its real size. Shrunk to the width of the page, a name in it is easily missed.";
export const REAL_SIZE = "Show it in its real size";
export const PAGE_WIDE = "Show it as wide as the page";
export const TAKE_ANOTHER = "Take another";
export const LEAVE_IT_OUT = "Leave the picture out";
export const WHO_SEES_IT = "Whoever runs LeafPeek looks at it. It is deleted when the report is dealt with, after 28 days at the latest. You can delete it yourself in your profile.";
export const MAY_TAKE_LONGER = "The Privacy Policy says when it can take longer.";
export const CHOOSE_FIRST = "Draw the frame, or add no part, before you send.";
export const KEEP_OR_DRAW = "Draw another in the place of the part that is there, or keep that one, before you send.";
export const STILL_GOES = "The picture is left out. The details above still go with your report, as LeafPeek read them when the picture was taken.";
export const TOO_LARGE = "This picture is too large. Draw a smaller frame.";

/** What became of the picture after its report was saved. */
export const AFTER: Record<Exclude<AfterReport, "sends">, string> = {
  failed: "Your report is saved. The picture may not have been.",
  "no room": "Your report is saved, without the picture: no more pictures can be taken at the moment.",
  "not taken": "Your report is saved, without the picture: the site did not take it.",
  "left out": "Your report is saved, without the picture.",
  unknown: "Your report is saved. The picture may have been too: your profile says so, and you can delete it there.",
};
export const PICTURE_SENDS = "Your report is saved. The picture is being sent.";
export const SEND_AGAIN = "Send the picture again";
export const LEAVE_OUT_NOW = "Leave it out";

export const WITH_A_PICTURE = "with a picture";
export const DELETE_IT = "Delete the picture";
export const ONE_FOR_EACH = "A report has one picture. Once that is deleted or left out, this report takes no other.";
export const DELETES_IT = "It is being deleted.";
export const NOT_DELETED = "The picture could not be deleted. Try again in a minute.";

export const WRONG: Record<NoPicture, string> = {
  "nothing shared": "To add a picture, share the game first. You can send the report without one.",
  "not a window": "A picture can be added only when you share the game's window alone. In what you share now, another program can lie over the game.",
  "share over": "Sharing has ended, so no picture was taken.",
  none: "There was no picture that could be taken. Try again, or send the report without one.",
  "no answer": "LeafPeek did not answer, so no picture was taken. Try again.",
};
