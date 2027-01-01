// What a player reads when LeafPeek cannot read some of its files in the browser, and the browser's other copy of everything may help (`other` of a reader's `keeping`).
import type { Keeping } from "../reader/messages.js";
import { clockText, numberText } from "./formats.js";
import { titleFrom } from "./held-back.js";

/** The texts of the question. Each answer's text belongs beside its button, so that the player has read it before the press. */
export interface OtherCopyWords {
  /** Above the buttons: what was in the lost files, what is known of the other copy, and that nothing changes yet. */
  about: string[];
  /** Beside the button that ends this reader and makes another. It comes first. */
  tryAgain: string;
  /** Beside the button that answers "the older copy". Null where none can be offered: then there is no such button. */
  useOlder: string | null;
  /** Beside the button that answers "without the lost files". */
  goOn: string;
}

const MOST = 5; // names in one sentence
const AGES: [milliseconds: number, unit: string][] = [[86_400_000, "day"], [3_600_000, "hour"], [60_000, "minute"]];

/** "a", "a and b", "a, b and 3 more". */
function together(names: readonly string[]): string {
  const more = names.length - MOST, all = more > 0 ? [...names.slice(0, MOST), `${numberText(more)} more`] : names;
  return all.length < 2 ? all.join() : `${all.slice(0, -1).join(", ")} and ${all.at(-1)}`;
}

/** What a file holds, from its path. LeafPeek has not started yet, so nobody knows a plugin's title: for LeafPeek's own it is made from the name, and of one from a file the name itself is shown. */
function contentOf(path: string): string {
  const [top, second = "", third] = path.split("/");
  if (top === "loaded" && third !== undefined) return `something of the plugin "${second}"`;
  if (top === "plugin-data" && third !== undefined) return `the ${titleFrom(second)}'s records`;
  if (top === "settings") return third === undefined ? "LeafPeek's settings" : `the ${titleFrom(third.split(".")[0])}'s settings`;
  return top === "items" ? "pictures of items" : "something else of LeafPeek's";
}

function ageOf(milliseconds: number): string {
  const [size, unit] = AGES.find(([size]) => milliseconds >= size) ?? [0, ""], count = Math.floor(milliseconds / size);
  return size === 0 ? "less than a minute" : `${numberText(count)} ${unit}${count === 1 ? "" : "s"}`;
}

/** The older copy, if that is what a reader tells of. One of another version can send something else, or nothing. */
function olderIn(other: Keeping["other"] | undefined): { savedAt: number; newest: number; has: string[] } | null {
  if (typeof other !== "object" || other === null) return null;
  return Number.isFinite(other.savedAt) && Number.isFinite(other.newest) && Array.isArray(other.has) && other.has.length > 0 ? other : null;
}

/** The texts of the question in the state `damaged`, or null when nothing is known of another copy that could help. Then the question is only whether to go on without the lost files.
 * @param keeping what the reader tells
 * @param zone the time zone of the times, by default the browser's */
export function otherCopyWords({ lost, other }: { lost: readonly string[]; other?: Keeping["other"] }, zone?: string): OtherCopyWords | null {
  const older = olderIn(other);
  if (!older && other !== "did not open") return null;
  const content = `${lost.length === 1 ? "It holds" : "They hold"} ${together([...new Set(lost.map(contentOf))])}.`;
  const tryAgain = "LeafPeek looks at both copies once more. Nothing is lost by it.", choose = "Nothing changes until you choose.", gone = "What was in the files that cannot be read is lost for good,";
  if (!older) {
    return {
      about: [content, "LeafPeek may have a second copy here, but could not look into it now. What cannot be read may still be whole there.", choose],
      tryAgain, useOlder: null, goOn: `${gone} also if it is whole in the second copy. Everything else stays as it is.`,
    };
  }
  const { savedAt, newest, has } = older, [its, last] = [savedAt, newest].map((time) => clockText(time / 1000, zone)), missing = lost.filter((path) => !has.includes(path));
  const age = savedAt < newest ? `It is from ${its}, ${ageOf(newest - savedAt)} older than the newest one (${last}).`
    : `It says ${its}, and the newest one ${last}. The computer's clock may have been changed, so its age is not known.`;
  const some = missing.length > 0 ? ` It has only ${numberText(lost.length - missing.length)} of these ${numberText(lost.length)} files. Not in it: ${together(missing)}.` : "";
  return {
    about: [content, `There is an older copy, and LeafPeek can read every file in it. ${age}${some}`, choose],
    tryAgain,
    useOlder: `Everything is as it was then: settings, records, and which plugins you had loaded and turned on. What is newer is lost, and what you have deleted since then is back.${some && " The files that it does not have stay lost."}`,
    goOn: `${gone} since the older copy is overwritten too. Everything else stays as it is in the newest one.`,
  };
}
