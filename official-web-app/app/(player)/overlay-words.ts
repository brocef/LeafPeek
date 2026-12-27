// Every text about the overlay on the game that a player reads on the site, apart from the parts that draw them. What went wrong is mostly told in the library's own words (`SAYS`).
import { SAYS, type OverlayState, type Why } from "@leafpeek/web/overlay";
import { JOINS_ANEW, type OverlayNow, type Refusal } from "./overlay.ts";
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
export const CONNECT_WITH = "Connect with this address";
export const NOT_NOW = "Not now";
export const FORGET = "Forget the overlay";
/** In place of all that follows, where no game can be shared. */
export const NOT_HERE = "The overlay works together with Chrome and Edge. If it has opened this page, open the address that it printed in one of them.";

/** Above the field for the address that the overlay printed. */
export const PASTE_IT = "Did the overlay open another browser, or did you close the new tab? Paste the address here that it printed where you started it. It works once, and for 10 minutes.";
/** On Windows. PowerShell copies what is marked with Ctrl+C, and without a mark that closes the overlay. */
export const HOW_TO_COPY = "To copy it, mark it and press the right mouse button. Ctrl+C can close the overlay.";
export const ADDRESS = "Address from the overlay";
/** What is said of a pasted text with which nothing was done.
 * @param site this site's own address */
export const REFUSED: Readonly<Record<Refusal, (site: string) => string>> = {
  "no address": (site) => `This is not the address that the overlay printed. It begins with ${site}/#/overlay/ and is followed by 43 letters, digits and signs.`,
  "another site": () => "This address is for another site. Start the overlay with the line above, and paste the address that it prints then.",
};

/** The line that starts the overlay for this site. It names the program by its place in LeafPeek's folder: a new window does not know `leafpeek` alone, and Windows can refuse the script that would make it known.
 * @param joins whether the two have to be joined anew: only so does an overlay that still has a key of its own make a new code */
export const startLine = (site: string, joins: boolean, onMac: boolean): string => `${onMac ? ".venv/bin/" : ".venv\\Scripts\\"}leafpeek overlay --page ${site}${joins ? " --join" : ""}`;

/** What brings LeafPeek up to date on this computer, as its README says under "Updating". */
export const updateLines = (onMac: boolean): string[] => ["git pull", onMac ? ".venv/bin/pip install -e '.[mac]'" : '.venv\\Scripts\\python -m pip install -e ".[windows]"'];

const ASKS = "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself.";
const ALLOW = "If your browser asks whether this site may access other apps on this device, choose Allow.";
const NOT_JOINED = "This browser and the overlay are not joined. Start the overlay with the line above. It opens this site in a new tab: press Connect the overlay there. If you share the game in this tab, this tab then connects by itself.";
/** Whoever has an address to paste must not read this as "close it": the address works only while that overlay runs. */
const RUNS_ALREADY = "Does an overlay run already that printed no address? Close it first: press Ctrl+C where you started it.";
const WAITS = "This browser and the overlay know each other. They connect by themselves while the overlay runs and this page reads the game.";
const TAKE_IT_BACK = "To have it here, share the game here again.";
/** The usual end of a joining: the tab that reads the game has got the key and the overlay. */
const JOINED_ELSEWHERE = "Joined. Another tab or browser has the overlay now, so you can close this one.";
const OR_HERE = "Or share the game here, to have the overlay here.";
/** Where a press by the key would take the overlay from the tab that reads. */
const SHARE_FIRST = "This page is not connected to the overlay. Share the game here first: the page then connects, or says what to do.";
const CODE_FAILED = "The code in the address did not work.";
const NOT_NEEDED = `${CODE_FAILED} You do not need it, since the two are joined.`;
const NOT_READING = "Share the game, and it draws. If LeafPeek is open in another tab already, you can close this one.";

/** The overlay opens the computer's usual browser, which need not be the one that shares the game. Told only where this page does not read it: before the press, and after it. */
const DO_NOT_PRESS = "If you share the game in another browser, do not press here. Paste the address there, under Overlay on the game.";
const WRONG_BROWSER = "If you share the game in another browser, close the overlay and start it again with --join at the end of the line. Then paste the new address there, under Overlay on the game.";
const NOTHING_TO_DO = "If the overlay works with another browser already, you need nothing here.";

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
  /** Whether the field for the overlay's address stands there. */
  field: boolean;
  /** Whether the line to start the overlay ends in `--join`. */
  joins: boolean;
  /** Whether the lines that update LeafPeek stand there. */
  updates: boolean;
};

/** What the page about the overlay says now. What a code brings stands beside a connection that works, and never in its place.
 * @param reading whether this page reads the game */
export function overlaySays({ known, refused, link, fresh }: OverlayNow, reading: boolean): Said {
  const said = (says: string[], more: Partial<Said> = {}): Said => ({ says, warns: null, press: false, busy: false, drops: false, field: false, joins: !known || refused, updates: false, ...more });
  const warned = (why: Why, more: Partial<Said>): Said => said([], { warns: why === "overlay too old" ? "This overlay is too old for this site." : SAYS[why], field: true, joins: !known || refused || JOINS_ANEW.includes(why), updates: why === "overlay too old", ...more });
  const joined = link?.stage === "joined" ? [`Joined. The overlay is connected${link.overlay === null ? "" : `, LeafPeek ${link.overlay}`}.`] : [];
  const one: OverlayState | null = fresh ?? link;
  if (one === null) return said([NOT_JOINED, RUNS_ALREADY], { field: true });
  const { stage, why } = one;
  if (stage === "connecting") return said([...joined, "Connecting.", ALLOW], { press: true, busy: true });
  if (fresh) {
    if (why === null) return said([...joined, ASKS, ALLOW, ...(reading ? [] : [DO_NOT_PRESS])], { press: true, drops: true });
    if (joined.length > 0) return said([...joined, NOT_NEEDED], { drops: true });
    // A code works once. Whoever opens its address again needs no new one while the key is good.
    if (known && JOINS_ANEW.includes(why) && !refused) return said([CODE_FAILED, WAITS], { drops: true, field: true });
    return warned(why, { says: why === "stranger" && !known ? [NOTHING_TO_DO] : [], press: PRESS_HELPS.includes(why), drops: true });
  }
  if (stage === "joined") return said([...joined, ...(reading ? [] : [NOT_READING, WRONG_BROWSER])]);
  if (why === null) return said([WAITS], { field: true });
  if (why === "replaced") return said(reading ? [SAYS.replaced, TAKE_IT_BACK] : [JOINED_ELSEWHERE, OR_HERE], { field: reading });
  if (why === "none" || why === "lost") return said([SAYS[why], ...(why === "none" && !refused ? [WAITS] : [])], { field: true });
  if (!reading && ONLY_A_PRESS.includes(why)) return said([SHARE_FIRST], { field: true });
  return warned(why, { press: reading && PRESS_HELPS.includes(why) });
}

/** The strip's one line, or null: only when this browser is joined, and something is wrong that the player can mend. The page about the overlay says what. */
export const stripSays = ({ link }: OverlayNow): string | null => (link?.why && MENDED_BY_THE_PLAYER.includes(link.why) ? "The overlay on the game is not connected." : null);
export const WHAT_TO_DO = "What to do";
