// Every text about the overlay on the game that a player reads on the site, apart from the parts that draw them. What went wrong is mostly told in the library's own words (`SAYS`).
import { SAYS, type OverlayState, type Why } from "@leafpeek/web/overlay";
import type { OverlayNow } from "./overlay.ts";
import { LEAFPEEK_ITSELF } from "./sharing-words.ts";

export const TO_THE_OVERLAY = "Overlay on the game";
export const TITLE = "Overlay";
export const WHAT_IT_IS = "The overlay is a LeafPeek program on your computer. It draws on top of the game what this page reads, so that you see it while you play.";
export const WHERE_IT_GOES = "Your browser hands it to the overlay on this computer. It does not go over the internet.";
export const startIt = (onMac: boolean): string => `To start the overlay, open ${onMac ? "Terminal" : "PowerShell"} in the folder where you installed LeafPeek, and type this line:`;
export const UPDATE_IT = "To update LeafPeek, stop it and close the overlay. Type these lines in the same folder, and then start the overlay again:";
export const HOW_TO_INSTALL = "How to install LeafPeek";
export const INSTALL = `${LEAFPEEK_ITSELF}#install`;
export const CONNECT = "Connect the overlay";
export const NOT_NOW = "Not now";
export const FORGET = "Forget the overlay";
/** In place of all that follows, where no game can be shared. */
export const NOT_HERE = "The overlay works together with Chrome and Edge. If it has opened this page, open the address that it printed in one of them.";

/** The line that starts the overlay for this site. It names the program by its place in LeafPeek's folder: a new window does not know `leafpeek` alone, and Windows can refuse the script that would make it known.
 * @param joins whether the two have to be joined anew: only so does an overlay that still has a key of its own make a new code */
export const startLine = (site: string, joins: boolean, onMac: boolean): string => `${onMac ? ".venv/bin/" : ".venv\\Scripts\\"}leafpeek overlay --page ${site}${joins ? " --join" : ""}`;

/** What brings LeafPeek up to date on this computer, as its README says under "Updating". */
export const updateLines = (onMac: boolean): string[] => ["git pull", onMac ? ".venv/bin/pip install -e '.[mac]'" : '.venv\\Scripts\\python -m pip install -e ".[windows]"'];

const ASKS = "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself.";
const ALLOW = "If your browser asks whether this site may access other apps on this device, choose Allow.";
const NOT_JOINED = "This browser and the overlay are not joined. Start the overlay with the line above. It opens this page once more, and you join the two there.";
const RUNS_ALREADY = "If the overlay runs already, close it first: press Ctrl+C where you started it.";
const WAITS = "This browser and the overlay know each other. They connect by themselves while the overlay runs and this page reads the game.";
const TAKE_IT_BACK = "To have it here, share the game here again.";
/** The usual end of a joining: the tab that reads the game has got the key and the overlay. */
const JOINED_ELSEWHERE = "Joined. Another tab or browser has the overlay now, so you can close this one.";
const OR_HERE = "Or share the game here, to have the overlay here.";
/** Where a press by the key would take the overlay from the tab that reads. */
const SHARE_FIRST = "This page is not connected to the overlay. Share the game here first: the page then connects, or says what to do.";
const CODE_FAILED = "The code in the address that you opened did not work.";
const NOT_NEEDED = `${CODE_FAILED} You do not need it, since the two are joined.`;
const NOT_READING = "Share the game, and it draws. If LeafPeek is open in another tab already, you can close this one.";

/** Only with a new code do the two find together again. */
const JOINS_ANEW: readonly Why[] = ["stranger", "not taken"];
/** Here a press can help. After a refusal too: the player has changed it in the browser meanwhile. */
const PRESS_HELPS: readonly Why[] = ["ask", "blocked", "unanswered", "none", "stranger", "lost"];
/** Here nothing but a press can help, or the player's word in the browser. */
const ONLY_A_PRESS: readonly Why[] = ["ask", "blocked", "unanswered"];
/** What is wrong and can be mended by the player, when this browser is joined. An overlay that does not run is nothing wrong. */
const MENDED_BY_THE_PLAYER: readonly Why[] = ["ask", "blocked", "unanswered", "stranger", "not taken", "overlay too old", "page too old"];

export type Said = {
  says: string[];
  /** What is wrong. */
  warns: string | null;
  /** Whether the button that connects stands there. */
  press: boolean;
  /** Whether it was pressed, and the two are connecting. It stays, so that the keyboard keeps its place, and does nothing. */
  busy: boolean;
  /** Whether the button that puts the code away stands there. */
  drops: boolean;
  /** Whether the line to start the overlay ends in `--join`. */
  joins: boolean;
  /** Whether the lines that update LeafPeek stand there. */
  updates: boolean;
};

/** What the page about the overlay says now. What a code brings stands beside a connection that works, and never in its place.
 * @param reading whether this page reads the game */
export function overlaySays({ known, link, fresh }: OverlayNow, reading: boolean): Said {
  const said = (says: string[], more: Partial<Said> = {}): Said => ({ says, warns: null, press: false, busy: false, drops: false, joins: !known, updates: false, ...more });
  const warned = (why: Why, more: Partial<Said>): Said => said([], { warns: why === "overlay too old" ? "This overlay is too old for this site." : SAYS[why], joins: !known || JOINS_ANEW.includes(why), updates: why === "overlay too old", ...more });
  const joined = link?.stage === "joined" ? [`Joined. The overlay is connected${link.overlay === null ? "" : `, LeafPeek ${link.overlay}`}.`] : [];
  const one: OverlayState | null = fresh ?? link;
  if (one === null) return said([NOT_JOINED, RUNS_ALREADY]);
  const { stage, why } = one;
  if (stage === "connecting") return said([...joined, "Connecting.", ALLOW], { press: true, busy: true });
  if (fresh) {
    if (why === null) return said([...joined, ASKS, ALLOW], { press: true, drops: true });
    if (joined.length > 0) return said([...joined, NOT_NEEDED], { drops: true });
    // A code works once. Whoever opens its address again needs no new one while the key is good.
    if (known && JOINS_ANEW.includes(why) && !(link?.why && JOINS_ANEW.includes(link.why))) return said([CODE_FAILED, WAITS], { drops: true });
    return warned(why, { press: PRESS_HELPS.includes(why), drops: true });
  }
  if (stage === "joined") return said([...joined, ...(reading ? [] : [NOT_READING])]);
  if (why === null) return said([WAITS]);
  if (why === "replaced") return said(reading ? [SAYS.replaced, TAKE_IT_BACK] : [JOINED_ELSEWHERE, OR_HERE]);
  if (why === "none" || why === "lost") return said([SAYS[why], ...(why === "none" ? [WAITS] : [])]);
  if (!reading && ONLY_A_PRESS.includes(why)) return said([SHARE_FIRST]);
  return warned(why, { press: reading && PRESS_HELPS.includes(why) });
}

/** The strip's one line, or null: only when this browser is joined, and something is wrong that the player can mend. The page about the overlay says what. */
export const stripSays = ({ link }: OverlayNow): string | null => (link?.why && MENDED_BY_THE_PLAYER.includes(link.why) ? "The overlay on the game is not connected." : null);
export const WHAT_TO_DO = "What to do";
