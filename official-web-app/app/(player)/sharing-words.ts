// Every text about sharing the game that a player reads, apart from the parts that draw them.
import { numberText, type Sentence } from "@leafpeek/web";
import { BROKE_AT_ITS_END, FILE_TOO_LARGE, heldBackWords, MOST_FOR_RECORDS, MOST_KEPT } from "@leafpeek/web/reader";
import type { Seen, SharingState, Trouble } from "./sharing.ts";

export const NO_PICTURE_LEAVES = "Your browser reads the game itself, on this computer. No picture of the game is sent to the site, unless you add one to a problem report.";
export const WHAT_IS_KEPT = "The site gets nothing of what is read, unless you report a problem or join a party. Settings, shop visits and sessions are kept in this browser, for this account. A private window forgets them when it is closed.";

export const SHARE = "Share the game";
/** How well a site compresses the reader differs, so the megabytes are a little more than the best (docs/development.md, "What a player's browser loads"). */
export const BEFORE_THE_PRESS = "You choose the game's window, and this page stays in front. The first time, about 3 MB are loaded.";
/** Opens the Market Analyzer's page with what this browser keeps. */
export const LOOK_UP = "Look up prices without the game";
export const START = "Start";
export const ANOTHER_WINDOW = "Choose another window";
export const STOP = "Stop sharing";
export const AGAIN = "Share again";
export const SAVE_THE_LOG = "Save the log";
export const ABOUT_THE_LOG = "It can hold names from the game. It is saved on your computer and sent nowhere.";
export const WHAT_IT_SEES = "What LeafPeek sees in this window";
export const HAS_ENDED = "Sharing has ended. The last values stay.";
/** Beside the profile's buttons, while something is read. */
export const SIGNING_OUT_ENDS_IT = "Reading the game ends too.";
/** Said always: on a computer that several people use it matters most to those who do not read the game now. */
export const DATA_STAY = "What LeafPeek keeps for you stays in this browser.";

/** What stands in the button's place where no game can be shared. */
export const CANNOT: Record<"browser" | "site", string> = {
  browser: "LeafPeek reads the game in Chrome or Edge on a computer.",
  site: "This site was set up without LeafPeek's reader, so no game can be shared here.",
};

/** Above the button, while LeafPeek runs in another tab, or was let go here for one in which it does not run: that tab was closed, or its share ended. */
export function elsewhereWords({ elsewhere, tookOver }: Pick<SharingState, "elsewhere" | "tookOver">): string | null {
  if (elsewhere) return `LeafPeek runs in another tab of this browser${tookOver ? " now" : ""}.`;
  return tookOver ? "LeafPeek stopped here to go on in another tab of this browser, but it does not run there now." : null;
}
export const USE_IT_HERE = "Use it here";
export const BEFORE_TAKING_OVER = "You choose the game's window again. Then the other tab saves and stops, and LeafPeek goes on here.";
export const WAITS_FOR_THE_SAVE = "The other tab saves what it has read. Then LeafPeek goes on here.";
export const NO_ANSWER = "The other tab does not answer. It may not be able to save; look there first. Close it, and LeafPeek goes on here by itself.";
/** In the other tab, which could not save yet. It does not know whether the tab that asked is still there, so both are true in either case. */
export const HANDS_OVER = "Another tab of this browser has asked for LeafPeek, so it has stopped here.";
export const LET_GO_UNSAVED = "End it here without saving";

export const LOADING = "LeafPeek is loading.";

/** What the side bar says in place of the library's own sentence; null where that one is right. */
export function sideBarSays({ stage, leaving, waitsFor, looks }: Pick<SharingState, "stage" | "leaving" | "waitsFor" | "looks">): Sentence | null {
  if (leaving) return { text: SAVING, tone: "info", banner: false };
  if (waitsFor === "the player") return { text: "The other tab does not answer", tone: "warning", banner: false };
  if (looks === "loading") return { text: "LeafPeek is loading", tone: "info", banner: false };
  switch (stage) {
    case "loading": return { text: "LeafPeek is loading", tone: "info", banner: false };
    case "checking": return { text: "Checking the window", tone: "info", banner: false };
    case "ended": return { text: "Sharing has ended", tone: "warning", banner: false }; // the strip says more
    default: return null;
  }
}

const withStop = (why: string) => (/[.!?]$/.test(why.trim()) ? why.trim() : `${why.trim()}.`);

/** What went wrong, with what to do. More than one text only where the browser does not say which of two things it was.
 * @param onMac whether this computer is a Mac
 * @param checks whether a window is being checked: then another reader runs already, and no button has to start one */
export function troubleWords(trouble: Trouble, onMac: boolean, checks = false): string[] {
  switch (trouble.what) {
    case "no window": return ["No window was shared. Press the button to choose one.", ...(onMac ? ["Did no list of windows open? Then macOS does not let this browser record the screen. "
      + "Allow it in System Settings, under Privacy & Security, Screen & System Audio Recording, and open the browser again."] : [])];
    case "ended before Start": return ["Sharing has ended. Share the game again."];
    case "not shared": return [`The browser could not share the window: ${withStop(trouble.why)}`];
    case "not loaded": return [`LeafPeek could not be loaded: ${withStop(trouble.why)} Reload the page and try again.`];
    case "reader stopped": return [`LeafPeek's reader has stopped: ${withStop(trouble.why)} What it had saved is kept. ${checks ? "It has started again for this check." : "Press a button to start it again."}`];
  }
}

export const SAVING = "LeafPeek is saving";
export const TRY_AGAIN = "Try again";
export const LEAVE_UNSAVED = "Leave without saving";
/** Where a game is to be shared after the player has looked at what is kept. It stays true when that share has ended meanwhile. */
export const SHARE_UNSAVED = "Go on without saving";
export const RELOAD = "Reload";
export const KEEP_NOTHING = "Go on, and keep nothing";
export const GO_ON_WITHOUT = "Go on without them";
export const USE_OLDER = "Use the older copy";
export const SEEN = "OK";
export const DELETED = "This browser has deleted what LeafPeek kept here. It begins with nothing.";

/** Before the page is left, when the last save did not work. The library's own sentence about a fault while LeafPeek closed stands as it is: then all is saved that can be. */
export function notSaved(why: string | null): string {
  if (why === null) return "LeafPeek has not finished saving. A plugin may be stuck.";
  return why === BROKE_AT_ITS_END ? why : `LeafPeek could not save what is new: ${withStop(why)}`;
}
export const GO_ON = "Go on";

/** What the player has to decide about what is kept, before LeafPeek runs; null when there is nothing to. */
export function keptQuestion(keeping: SharingState["keeping"]): string | null {
  if (keeping?.state === "newer") return "What is kept here is from a newer LeafPeek. Reload this page.";
  if (keeping?.state !== "damaged") return null;
  const { lost, files } = keeping, more = lost.length - 5;
  return `LeafPeek cannot read ${numberText(lost.length)} of the ${numberText(files)} files that it keeps here: ${lost.slice(0, 5).join(", ")}${more > 0 ? ` and ${numberText(more)} more` : ""}.`;
}

/** What is wrong with what LeafPeek keeps in this browser. */
export function keepingWords(keeping: SharingState["keeping"]): string[] {
  if (!keeping) return [];
  const { state, why, files, bytes, heldBack } = keeping;
  // Whichever is nearer to its limit is told.
  const byFiles = files / MOST_KEPT.files > bytes / MOST_KEPT.bytes;
  const much = byFiles ? `${numberText(files)} files` : `${numberText(Math.round(bytes / 1e6))} MB`, most = numberText(byFiles ? MOST_KEPT.files : MOST_KEPT.bytes / 1e6);
  switch (state) {
    case "failing": return [`LeafPeek cannot save: ${withStop(why ?? "")} What is new is lost when this page closes.${why === FILE_TOO_LARGE ? "" : " Free some space on the disk."}`];
    case "full":
      // Only a fault can bring this about: LeafPeek's own are within their room, and yet everything together is not
      if (files <= MOST_KEPT.files && bytes <= MOST_KEPT.bytes) return ["LeafPeek has as much in this browser as it may keep. Nothing new is kept."];
      return [`LeafPeek keeps at most ${most}${byFiles ? " files" : " MB"} in this browser, and there are ${much} now. Nothing new is kept.`];
    case "off": return [`LeafPeek keeps nothing in this browser now: ${withStop(why ?? "")}`];
    case "on":
      if (heldBack.length > 0) return heldBackWords(heldBack, undefined, "The button for that is in your profile.");
      // The records stop first, long before nothing at all can be saved
      if (bytes >= 0.75 * MOST_FOR_RECORDS) return [`LeafPeek keeps ${numberText(Math.round(bytes / 1e6))} MB in this browser. At ${numberText(MOST_FOR_RECORDS / 1e6)} it can save no new shop visits.`];
      return files >= 0.75 * MOST_KEPT.files ? [`LeafPeek keeps ${numberText(files)} files in this browser. At ${numberText(MOST_KEPT.files)} it can save no more.`] : [];
    default: return [];
  }
}

/** While the reader says nothing. In the check no plugin runs yet. */
export const silentWords = (seconds: number, plugins: boolean): string => `LeafPeek has not answered for ${numberText(seconds)} seconds.${plugins ? " A plugin may be stuck." : ""}`;
export const LOST_BY_IT = "What was read in the last seconds is lost.";
export const START_AGAIN = "Start the reader again";
export const START_WITHOUT = "Start it without plugins";
export const WITHOUT_PLUGINS = "LeafPeek runs without plugins. Turn the one that hung off in Settings, then start the others.";
export const START_PLUGINS = "Start the plugins";

export const CANNOT_SEE = "LeafPeek cannot see the game. Choose the game's own window, not a tab or the whole screen. It must not be minimised, and your character must be in the game.";
export const NORMAL_SIZE = "The game draws its interface at normal size. From a browser, LeafPeek then reads only the status bar: no map, inventory, shops or descriptions. "
  + "For double size, choose UI Size \"Ideal\" and a game window of 2560 × 1440. On a Mac's Retina screen the size is double already.";

/** What is wrong with the shared window now, for the check and the strip. */
export const windowWords = ({ blind, seen, problem }: Pick<SharingState, "blind" | "seen" | "problem">): string[] =>
  [...(blind ? [CANNOT_SEE] : []), ...(seen.double === false ? [NORMAL_SIZE] : []), ...(problem === null ? [] : [`The newest picture could not be read: ${withStop(problem)}`])];

/** The three lines of the check: what each is about, and what was seen of it. */
export function seenWords({ bar, map, double }: Seen): [string, string][] {
  const parts = bar && [bar.level !== null && `Level ${numberText(bar.level)}`, bar.hp !== null && bar.most !== null && `HP ${numberText(bar.hp)} of ${numberText(bar.most)}`].filter(Boolean);
  return [
    ["Status bar", !parts ? "Not seen" : parts.length > 0 ? parts.join(" · ") : "Seen"],
    ["Map", map === null ? "Not seen. The minimap may be closed; LeafPeek works without it." : map || "Seen, without a name"],
    ["Interface", double === null ? "Not seen" : double ? "Double size: everything can be read" : "Normal size"],
  ];
}
