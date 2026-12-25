// Every text about the overlay on the game that a player reads on the site, apart from the parts that draw them. What went wrong is mostly told in the library's own words (`SAYS`).
import { SAYS, type OverlayState, type Why } from "@leafpeek/web/overlay";
import type { OverlayNow } from "./overlay.ts";
import { LEAFPEEK_ITSELF } from "./sharing-words.ts";

export const TO_THE_OVERLAY = "Overlay on the game";
export const TITLE = "Overlay";
export const WHAT_IT_IS = "The overlay is a LeafPeek program on your computer. It draws on top of the game what this page reads, so that you see it while you play.";
export const WHERE_IT_GOES = "Your browser hands it to the overlay on this computer. It does not go over the internet.";
export const START_IT = "To start the overlay, type this line into PowerShell, or into Terminal on a Mac:";
export const UPDATE_IT = "To update LeafPeek, type these lines there, in LeafPeek's folder:";
export const HOW_TO_INSTALL = "How to install LeafPeek";
export const INSTALL = `${LEAFPEEK_ITSELF}#install`;
export const CONNECT = "Connect the overlay";
/** In place of all that follows, where no game can be shared. */
export const NOT_HERE = "The overlay works together with Chrome and Edge. If it has opened this page, open the address that it printed in one of them.";

/** The line that starts the overlay for this site.
 * @param joins whether the two have to be joined anew: only so does an overlay that still has a key of its own make a new code */
export const startLine = (site: string, joins: boolean): string => `leafpeek overlay --page ${site}${joins ? " --join" : ""}`;

/** What brings LeafPeek up to date on this computer, as its README says under "Updating". */
export const updateLines = (onMac: boolean): string[] => ["git pull", onMac ? ".venv/bin/pip install -e '.[mac]'" : '.venv\\Scripts\\python -m pip install -e ".[windows]"'];

const ASKS = "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself.";
const ALLOW = "If your browser asks whether this site may access other apps on this device, choose Allow.";
const NOT_JOINED = "This browser and the overlay do not know each other yet. Start the overlay with the line above. It opens this page once more, and you join the two there.";
const WAITS = "This browser and the overlay know each other. They connect by themselves while the overlay runs and this page reads the game.";
const TAKE_IT_BACK = "To have it here, share the game here again.";
const NOT_READING = "Share the game, and it draws. If LeafPeek is open in another tab already, you can close this one.";

/** Only with a new code do the two find together again. */
const JOINS_ANEW: readonly Why[] = ["stranger", "not taken"];
/** Here a press can help. After a refusal too: the player has changed it in the browser meanwhile. */
const PRESS_HELPS: readonly Why[] = ["ask", "blocked", "unanswered", "none", "stranger", "lost"];
/** What is wrong and can be mended by the player, when this browser is joined. An overlay that does not run is nothing wrong. */
const MENDED_BY_THE_PLAYER: readonly Why[] = ["ask", "blocked", "unanswered", "stranger", "not taken", "overlay too old", "page too old"];

export type Said = {
  says: string[];
  /** Whether it is a warning. */
  wrong: boolean;
  /** Whether the button stands there. */
  press: boolean;
  /** Whether the line to start the overlay ends in `--join`. */
  joins: boolean;
  /** Whether the lines that update LeafPeek stand there. */
  updates: boolean;
};

/** What the page about the overlay says now.
 * @param reading whether this page reads the game */
export function overlaySays({ known, link, fresh }: OverlayNow, reading: boolean): Said {
  const said = (says: string[], more: Partial<Said> = {}): Said => ({ says, wrong: false, press: false, joins: !known, updates: false, ...more });
  const one: OverlayState | null = fresh ?? link;
  if (one === null) return said([NOT_JOINED]);
  if (one.stage === "connecting") return said(["Connecting.", ALLOW]);
  if (one.stage === "joined") return said([`Joined. The overlay is connected${one.overlay === null ? "" : `, LeafPeek ${one.overlay}`}.`, ...(reading ? [] : [NOT_READING])]);
  const { why } = one;
  if (why === null) return fresh ? said([ASKS, ALLOW], { press: true }) : said([WAITS]);
  if (why === "replaced") return said([SAYS.replaced, TAKE_IT_BACK]);
  if (!fresh && (why === "none" || why === "lost")) return said([SAYS[why], ...(why === "none" ? [WAITS] : [])]);
  return said([why === "overlay too old" ? "This overlay is too old for this site." : SAYS[why]],
    { wrong: true, press: PRESS_HELPS.includes(why), joins: !known || JOINS_ANEW.includes(why), updates: why === "overlay too old" });
}

/** The strip's one line, or null: only when this browser is joined, and something is wrong that the player can mend. The page about the overlay says what. */
export const stripSays = ({ link }: OverlayNow): string | null => (link?.why && MENDED_BY_THE_PLAYER.includes(link.why) ? "The overlay on the game is not connected." : null);
export const WHAT_TO_DO = "What to do";
