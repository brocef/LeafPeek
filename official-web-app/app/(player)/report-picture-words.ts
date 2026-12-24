// Every text of the picture that a player can add to a problem. What becomes of the picture once it is sent is not said here yet: that comes with the address for it and the notice.
import type { NoPicture } from "./report-picture.ts";

export const A_PICTURE = "A picture of the game";
export const ADD_A_PICTURE = "Add a picture";
export const TAKE_IT_IN = "Seconds until it is taken";
export const ABOUT_DESCRIPTIONS = "To show an item's description, hold the mouse on the item in your inventory. Over a player's shop it stays covered.";
export const TAKE_IT = "Take the picture";
export const CANCEL = "Cancel";
export const countdownWords = (left: number): string => (left > 0 ? `The picture is taken in ${left} ${left === 1 ? "second" : "seconds"}. ` : "The picture is being taken. ") + "Go to the game now, and open what does not read.";

export const THIS_IS_SENT = "This is what will be sent. LeafPeek has covered all that it does not know to be harmless. Is somebody's name still in it? Draw over it to cover it.";
export const DRAW_A_FRAME = "Draw a frame around what does not read. Only what is inside is added. Keep other players' names and chat out of it: LeafPeek does not know every name in this picture, so look for them yourself.";
export const NOTHING_KNOWN = "LeafPeek has covered no names here, since it knows nothing in this picture. Look for them yourself.";
export const SHOW_MORE = "Show one more part";
export const ADD_NOTHING = "Add no part";
export const UNDO = "Take away the last cover";
export const REAL_SIZE = "Show it in its real size";
export const PAGE_WIDE = "Show it as wide as the page";
export const TAKE_ANOTHER = "Take another";
export const LEAVE_IT_OUT = "Leave the picture out";

export const WRONG: Record<NoPicture, string> = {
  "nothing shared": "To add a picture, share the game first. You can send the report without one.",
  "not a window": "A picture can be added only when you share the game's window alone. In what you share now, another program can lie over the game.",
  "share over": "Sharing has ended, so no picture was taken.",
  none: "There was no picture that could be taken. Try again, or send the report without one.",
  "no answer": "LeafPeek did not answer, so no picture was taken. Try again.",
};
