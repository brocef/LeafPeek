// Every text about sharing the game that a player reads, apart from the parts that draw them.
import { numberText, type Sentence } from "@leafpeek/web";
import type { Loading, Seen, SharingState, Trouble } from "./sharing.ts";

export const NO_PICTURE_LEAVES = "Your browser reads the game itself, on this computer. No picture of the game is sent to the site.";
export const NOTHING_IS_KEPT = "So far the site gets nothing of what is read, and nothing is kept: when you reload or close this page, it is gone, and so are changes in Settings.";

export const SHARE = "Share the game";
export const BEFORE_THE_PRESS = "You choose the game's window, and this page stays in front. The first time, about 20 MB are loaded.";
export const START = "Start";
export const ANOTHER_WINDOW = "Choose another window";
export const STOP = "Stop sharing";
export const AGAIN = "Share again";
export const SAVE_THE_LOG = "Save the log";
export const ABOUT_THE_LOG = "It can hold names from the game. It is saved on your computer and sent nowhere.";
export const WHAT_IT_SEES = "What LeafPeek sees in this window";
export const HAS_ENDED = "Sharing has ended. The last values stay.";
/** Beside the profile's buttons, while something is read. */
export const SIGNING_OUT_ENDS_IT = "Reading the game ends too, and what was read is gone.";

/** What stands in the button's place where no game can be shared. */
export const CANNOT: Record<"browser" | "site", string> = {
  browser: "LeafPeek reads the game in Chrome or Edge on a computer.",
  site: "This site was set up without LeafPeek's reader, so no game can be shared here.",
};

/** In the button's place while LeafPeek runs in another tab. */
export const ELSEWHERE = "LeafPeek runs in another tab of this browser. Close that tab, and you can share the game here.";

const LOADS: Record<Loading, string> = { python: "Python (1 of 3)", packages: "its packages (2 of 3)", leafpeek: "LeafPeek itself (3 of 3)" };
export const loadingWords = (loading: Loading): string => `LeafPeek is loading: ${LOADS[loading]}`;

/** What the side bar says in place of the library's own sentence; null where that one is right. */
export function sideBarSays({ stage }: Pick<SharingState, "stage">): Sentence | null {
  switch (stage) {
    case "loading": return { text: "LeafPeek is loading", tone: "info", banner: false };
    case "checking": return { text: "Checking the window", tone: "info", banner: false };
    case "ended": return { text: "Sharing has ended", tone: "warning", banner: false }; // the strip says more
    default: return null;
  }
}

const withStop = (why: string) => (/[.!?]$/.test(why.trim()) ? why.trim() : `${why.trim()}.`);

/** What went wrong, with what to do. More than one text only where the browser does not say which of two things it was.
 * @param onMac whether this computer is a Mac */
export function troubleWords(trouble: Trouble, onMac: boolean): string[] {
  switch (trouble.what) {
    case "no window": return ["No window was shared. Press the button to choose one.", ...(onMac ? ["Did no list of windows open? Then macOS does not let this browser record the screen. "
      + "Allow it in System Settings, under Privacy & Security, Screen & System Audio Recording, and open the browser again."] : [])];
    case "ended before Start": return ["Sharing has ended. Share the game again."];
    case "not shared": return [`The browser could not share the window: ${withStop(trouble.why)}`];
    case "not loaded": return [`LeafPeek could not be loaded: ${withStop(trouble.why)} Reload the page and try again.`];
    case "reader stopped": return [`LeafPeek's reader has stopped, and what it held is gone: ${withStop(trouble.why)} Share the game to start it again.`];
  }
}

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
