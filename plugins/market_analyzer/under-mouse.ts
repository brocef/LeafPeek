// What the player is told of the item under the mouse in a player's shop: what was read, what is missing, and what to do (`UnderMouse`). The page shows it in its section "Under the mouse", and the overlay's panel has a line
// while something is missing, or when the row is checked already. hovers.ts finds the reasons. After rust/market/src/under_mouse.rs.
//
// The words must be true while the box is open and for `STAYS` seconds after, and also of an item in the player's own inventory, which has no row.
//
// Every time here is LeafPeek's. Only inside a check that spoke against a hover (`speaksAgainst`) stands one of the computer's, and it names the check: nothing is reckoned with it.
import type { Unread } from "@leafpeek/plugin-kit";
import { type Check, type Stat, needsHover, sameStats, shownKind } from "./checks.js";
import { type Numbers, type OnRows, type Tables, type Why, needsCheck, sameNumbers, sameOnRows } from "./hovers.js";
import { type Piece, pieceIn, samePiece } from "./later.js";
import type { Row } from "./rows.js";
import { sameKind } from "./slot-sales.js";
import { type Spot, sameSpot } from "./spot.js";

/** Seconds that what was said stays after the box has closed. */
const STAYS = 2;
/** Letters of a line that the overlay's panel does not cut: what the Mac's font leaves room for; Windows' has room for one more. */
export const LETTERS = 47;
/** Letters shown of a piece's stats on the page: ten of them, as many as an item has, take 175 with three figures and two added to each. */
const STATS = 180;
/** Nobody knows which: every line that was found reads, and the one that ends every description is not among them. */
const SOME_LINES = "Some lines of its stats";
/** The overlay's words of "kept", only once a part did not read: else LeafPeek's own line would say that it does not. */
const KEPT_NOW = "Kept for this row";
/** On the page alone: nothing is missing, and the overlay would have it for every potion. */
const NO_CHECK = "This item needs no check.";
const NAME_NOT_READ = "Name not read";
const STATS_NOT_READ = "Stats not read";

/** A row and its slot, each as far as it is known. No row with "checked_earlier", since it has not read. */
export interface RowAt {
  readonly row: Row | null;
  readonly spot: Spot | null;
}

/** A part that does not read, by its reader, part and code. */
export type Code = readonly [reader: string, part: string, code: string];

const sameCode = (one: Code, other: Code): boolean => one.every((text, at) => text === other[at]);

/** The one part of which LeafPeek's own line says nothing: the numbers do without it. */
const isSilent = (code: Code): boolean => sameCode(code, ["descriptions", "stat", "word_unread"]);

/** By the code of an unread box, of which nothing else is known. */
const BOX: readonly (readonly [code: string, why: Why])[] = [["covered", "name_covered"], ["no_dot", "no_name"], ["normal_size", "too_small"]];

/** Whether nothing is missing, whatever does not read now. */
const hasCheck = (why: Why | null): boolean => why === "kept" || why === "checked" || why === "checked_earlier";

/** The words of a reason: the page's two lines, what is and what to do, and the overlay's one. */
const WORDS: Readonly<Record<Why, readonly [is: string, toDo: string, onGame: string]>> = {
  kept: ["", "", ""], // `UnderMouse` makes these
  // Of the row and never of the item: the box can be of the player's own piece
  checked: ["This row is checked already.", "", "This row is checked already"],
  checked_earlier: ["Checked on an earlier visit.", "", "Checked on an earlier visit"],
  row_covered: ["The shop's row at this place cannot be read now.", "Move the mouse off the list for a moment.", "Move the mouse off the list to read the row"],
  page_unknown: [
    "The shop's scroll bar could not be read, so the row is not certain.", "Move the mouse off the list, then hold it on the right end of the row.", "Leave the list, then hold the row's right end",
  ],
  row_unsure: ["Not sure which of two rows this is.", "Move the mouse up or down within the row.", "Not sure which row: move up or down within it"],
  hold_the_end: ["A row further up does not read: another window may lie over the list.", "Hold the mouse on the right end of the row.", "Hold the mouse on the right end of the row"],
  row_above: ["A row further up does not read: another window may lie over the list.", "If one does, move it off the list.", "A row further up does not read: nothing is kept"],
  window_over: ["Something lies over the end of a row: it may be another window.", "If it is one, move it off the list.", "Another window may lie over the list"],
  row_unreadable: ["This row of the shop does not read, so nothing can be kept for it.", "", "This row does not read, so nothing is kept"],
  page_unreadable: ["The shop's scroll bar does not read, so the row is not certain.", "", "The scroll bar does not read: row not certain"],
  list_changed: ["The list changed under the mouse.", "Move the mouse off the list for a moment.", "The list changed: move the mouse off it"],
  edge: ["The screen's edge may have moved the details, so the row is not certain.", "Move the shop's window further up or to the left.", "Near the screen's edge: move the shop away"],
  mouse_moved: ["Hold the mouse still for a moment.", "", "Hold the mouse still for a moment"],
  stats_unread: ["Its stats did not read, so they are not kept.", "", "Its stats did not read"],
  stats_unfit: ["Its stats, as read, fit no such item, so they are not kept.", "", "Its stats fit no such item"],
  name_covered: ["The mouse pointer lies on its name, which does not read.", "Move the mouse a little up or down.", "The pointer hides the name: move up or down"],
  no_name: ["LeafPeek does not find where its name begins, so it reads nothing of it.", "", "Its name was not found"],
  too_small: [
    "Item details do not read in a shared picture of the game at this size.", "They read from a window at least 1,440 pixels tall, with UI Size Ideal.", "Item details do not read at this picture size",
  ],
};

// --- What does not read ---

const isOfDescriptions = ({ reader }: Unread): boolean => reader === "descriptions";

/** Whether it is of the hovered item, by its box. */
const isOfFirstBox = ({ facts }: Unread): boolean => facts.box === 1;

const NUMBERS: readonly string[] = ["stat", "stats", "requirement", "jobs"];

/** What of the hovered item's numbers does not read. The word after Type is no number, and the numbers are kept without it. */
export const numbersUnread = (unread: readonly Unread[]): Unread[] => unread.filter((one) => isOfDescriptions(one) && NUMBERS.includes(one.part) && isOfFirstBox(one) && one.code !== "word_unread");

/** Their codes, each once, in the order in which they first stand there. */
function once(unread: readonly Unread[]): Code[] {
  const found: Code[] = [];
  for (const { reader, part, code } of unread) if (!found.some((one) => sameCode(one, [reader, part, code]))) found.push([reader, part, code]);
  return found;
}

/** Of these numbers, those that the sentence made of `notRead` tells of: where some lines of the stats were not found and no other is named, it says that alone. */
export function codesOf(unread: readonly Unread[]): Code[] {
  const isSome = notRead(unread)[0] === SOME_LINES;
  return once(unread.filter(({ code }) => !isSome || code === "no_last_line"));
}

/** All that does not read of the hovered item, whose box is found. */
export const everyCode = (unread: readonly Unread[]): Code[] => once(unread.filter((one) => isOfDescriptions(one) && one.part !== "box" && isOfFirstBox(one)));

const NEEDS: ReadonlyMap<unknown, string> = new Map([["str", "STR"], ["dex", "DEX"], ["int", "INT"], ["luk", "LUK"], ["fame", "fame"]]);

/** What of the hovered item's numbers does not read, each as the words of a sentence begin with it. The names of stats are LeafPeek's own. It takes what `numbersUnread` gave. */
export function notRead(unread: readonly Unread[]): string[] {
  const lines = unread.filter(({ part }) => part === "stat").map(({ facts }) => (facts.stat === undefined ? `Line ${facts.line ?? "?"} of its stats` : `“${facts.stat}”`));
  const others = unread.filter(({ part }) => part !== "stat").map(({ part, code, facts }) => {
    if (part === "stats") return code === "no_type" ? "“Type”" : SOME_LINES;
    return part === "requirement" ? `The ${NEEDS.get(facts.need) ?? "level"} it needs` : "The row of its jobs";
  });
  return [...lines, ...others];
}

/** Whether the pointer's hand lies on the hovered item's name. */
export const isNameCovered = (unread: readonly Unread[]): boolean => unread.some((one) => isOfDescriptions(one) && one.part === "name" && one.code === "covered" && isOfFirstBox(one));

/** Why nothing of the hovered item's box, which is open, can be read; null where none is, as far as the reader says. The worn item's says nothing of the hovered one. */
export function unreadBox(unread: readonly Unread[]): Why | null {
  const boxes = unread.filter((one) => isOfDescriptions(one) && one.part === "box" && (one.facts.box === undefined || isOfFirstBox(one)));
  return boxes.flatMap(({ code }) => BOX.filter(([its]) => its === code))[0]?.[1] ?? null;
}

// --- Words ---

/** The letters of a text. JavaScript counts one beyond U+FFFF as two. */
const lettersOf = (text: string): string[] => [...text];

/** The words as they stand inside a sentence. */
function inside(words: string): string {
  const [first = "", ...others] = lettersOf(words);
  return first.toLowerCase() + others.join("");
}

/** A piece's stats and the enhancements left, for the page. */
export function statsText(stats: readonly Stat[], slots: number): string {
  const said = stats.map(([name, total, added]) => `${name} ${total}${added === 0 ? "" : ` (${added > 0 ? "+" : ""}${added})`}`).join(", "), letters = lettersOf(said);
  const cut = letters.length <= STATS ? said : `${letters.slice(0, STATS - 1).join("")}…`;
  return `${cut}${cut && ", "}${slots} enhancement${slots === 1 ? "" : "s"} left`;
}

// --- The item under the mouse ---

/** What was under the mouse: its numbers, and the rows it can be of. */
export interface Item {
  readonly numbers: Numbers;
  readonly on: OnRows;
}

/** What a check was made of, and its row. */
export interface Made {
  readonly numbers: Numbers;
  readonly at: RowAt;
}

/** The item under the mouse in one new picture. */
export interface SeenItem extends Item {
  readonly why: Why | null;
  /** Whether two pictures say so; one alone takes nothing back. */
  readonly sure: boolean;
  /** The row that it belongs to, where that is known. */
  readonly at: RowAt | null;
  /** Whether LeafPeek waits for one of its rows to be read. */
  readonly waits: boolean;
  /** What of its numbers does not read (`notRead`). */
  readonly parts: readonly string[];
  /** The same as the reader says it (`codesOf`). */
  readonly codes: readonly Code[];
  /** And all that does not read of it (`everyCode`). */
  readonly every: readonly Code[];
  /** What the item before was, and its row, where its check was made only now: the row can read later than the stats. */
  readonly made: Made | null;
}

/** A picture without a description. */
export interface Missed {
  /** The row for which the last item's check was made just now, as it could be read; or, with `already`, which had it before. */
  readonly made: RowAt | null;
  readonly already: boolean;
  /** As for `SeenItem`. */
  readonly waits: boolean;
  /** As for `UnderMouse.see`. */
  readonly holds: boolean;
}

/** What spoke against a row's check: the item's name as it read then, the slot, and which check. */
export interface Against {
  readonly name: string | null;
  readonly spot: Spot;
  readonly check: Piece;
}

/** Whether both are of one slot, or, where the page of either is not known, of rows that show the same. */
function sameSlot(one: RowAt | null, other: RowAt | null): boolean {
  if (!one || !other) return false;
  if (one.spot && other.spot) return sameSpot(one.spot, other.spot);
  return one.row !== null && other.row !== null && sameKind(shownKind(one.row), shownKind(other.row));
}

/** Whether the mouse, which can be on these rows, is on another one than this slot's. At an edge nothing says so. */
const isOff = (spot: Spot, { rows, page }: OnRows): boolean => rows.size > 0 && (!rows.has(spot.row) || (page !== null && page !== spot.page));

/** Whether both are known, and differ. */
const differ = <T>(one: T | null, other: T | null, isSame: (one: T, other: T) => boolean = (one, other) => one === other): boolean => one !== null && other !== null && !isSame(one, other);

/** What is said now. It is told of each new picture, and asked at each drawing. */
export class UnderMouse {
  /** Until when a check is kept, where that is not for good. */
  until = "";
  /** The last one that was under the mouse. */
  item: Item | null = null;
  /** The reason that was given for it last, also when it is no longer shown. */
  why: Why | null = null;
  /** When its box was first seen closed. */
  closed: number | null = null;
  /** The row that it was said to be kept for, or to be checked. */
  at: RowAt | null = null;
  /** What this hover made a check of, until it ends: that row is not "checked already" to the player. */
  made: Made | null = null;
  /** Whether a part did not read during that hover, so that the overlay says `KEPT_NOW` until it ends. */
  partly = false;
  /** Once a number of this hover spoke against the row's check, until the hover ends. */
  against: Against | null = null;
  /** The reason of a box of which nothing reads, and for how many pictures it is open. */
  unreadBox: { readonly why: Why; readonly pictures: number } | null = null;
  /** The item before one picture with such a box: it can be the same, and its row can still read. */
  before: Item | null = null;
  /** What did not read, while that is why, and the same as the reader says it. */
  #parts: readonly string[] = [];
  #codes: readonly Code[] = [];
  /** Whether the last one was taken up again from `before`, until the next that reads: nobody knows that the box which did not read was of it. */
  #isAgain = false;
  /** Whether the last two pictures with a description read the same name: one alone can be misread. `SeenItem.sure` asks more, that the box stands still too, and the box moves with the mouse. */
  #isTwice = false;
  readonly #tables: Tables;

  constructor(tables: Tables) { this.#tables = tables; }

  forget(): void {
    [this.item, this.why, this.closed, this.at, this.made, this.partly] = [null, null, null, null, null, false];
    [this.against, this.unreadBox, this.before, this.#parts, this.#codes, this.#isAgain, this.#isTwice] = [null, null, null, [], [], false, false];
  }

  /** Takes in a picture with a description. What was said of another item, or of this one over other rows, is gone. `holds`: whether the row that `at` gives still has the check. */
  see(now: number, seen: SeenItem, holds: boolean): void {
    const { numbers, on } = seen, isShown = this.#stands(now);
    const was = isShown && this.item && sameNumbers(this.item.numbers, numbers) && sameOnRows(this.item.on, on) ? this.why : null;
    const before = isShown && !this.#isAgain ? this.item?.numbers.name ?? null : null;
    if (seen.made) [this.made, this.against] = [seen.made, null];
    if (this.made && (this.#isLeft(this.made, seen) || !(isShown || this.unreadBox))) [this.made, this.partly] = [null, false];
    const isOwn = seen.why === "checked" && this.made !== null && sameSlot(this.made.at, seen.at), why = isOwn ? "kept" : seen.why;
    [this.why, this.closed] = [this.#stays(was, why, seen, holds) ? was : why, null];
    if (hasCheck(why)) this.at = seen.at;
    else if (!hasCheck(this.why)) this.at = null;
    // The check is this hover's own
    if (seen.why === "kept") [this.made, this.against] = [seen.at && { numbers, at: seen.at }, null];
    this.#isTwice = before !== null && before === numbers.name;
    [this.item, this.#isAgain] = [{ numbers, on }, false];
    [this.#parts, this.#codes] = [seen.parts, hasCheck(this.why) ? seen.every : seen.codes];
    this.partly ||= this.why === "kept" && this.#codes.some((code) => !isSilent(code));
    this.unreadBox = null;
  }

  /** Whether what was said before, `was`, is still to be said, and not `why`. */
  #stays(was: Why | null, why: Why | null, { waits, sure }: SeenItem, holds: boolean): boolean {
    // To move the mouse is what these three ask for
    if (why !== null) return why === "mouse_moved" && (was === "row_unsure" || was === "page_unknown" || was === "hold_the_end");
    switch (was) {
      case "kept": return holds;
      // Two pictures that do not find that row any more say more than what was found before
      case "checked": case "checked_earlier": return holds && !sure;
      case "row_covered": return waits;
      case "mouse_moved": case "name_covered": return false;
      default: return !sure;
    }
  }

  /** Whether another item is under the mouse than the one that a check was made of, or the mouse is on another row. What does not read says nothing. */
  #isLeft({ numbers: was, at: { spot } }: Made, { numbers: now, on }: SeenItem): boolean {
    return differ(was.name, now.name) || differ(was.improved, now.improved) || differ(was.stats, now.stats, sameStats) || differ(was.slots, now.slots) || (spot !== null && isOff(spot, on));
  }

  /**
   * Before anything is asked of a new picture with a description: forgets what spoke against the row's check, if that hover has ended. `spot`: the row's slot, where that is certain. Other numbers alone are no other hover: one
   * picture can be misread.
   */
  follow(now: number, { numbers, on }: Item, spot: Spot | null): void {
    if (!this.against) return;
    const { name, spot: its } = this.against, isEnded = !(this.#stands(now) || this.unreadBox);
    if (isEnded || differ(name, numbers.name) || differ<Spot>(its, spot, sameSpot) || isOff(its, on)) this.against = null;
  }

  /** These numbers of the item under the mouse are not those of the row's check. */
  speaksAgainst({ name }: Numbers, spot: Spot, check: Check): void { this.against = { name, spot, check: pieceIn(check) }; }

  /** Whether a number of this hover did so. A check made since is another one. */
  spokeAgainst(check: Check | null): boolean { return this.against !== null && check !== null && samePiece(this.against.check, pieceIn(check)); }

  /**
   * Takes in a picture with a box of which nothing reads, not even which item it is of. What was said of another item is gone. As every reason, this one comes with the second picture, and nothing is said with the first: where a
   * browser sends parts, the box is not looked for in most pictures. It goes with the box.
   */
  seeBox(why: Why): void {
    const { unreadBox: last, item, made, partly, against } = this;
    this.forget();
    this.unreadBox = { why, pictures: last?.why === why ? last.pictures + 1 : 1 };
    this.against = against; // the box is still open, and the next picture that reads says whether the mouse is on another row
    if (!last) [this.before, this.made, this.partly] = [item, made, partly];
  }

  /** Takes in a picture without a description. */
  miss(now: number, { made, already, waits, holds }: Missed): void {
    this.unreadBox = null;
    if (made && !this.item) [this.item, this.#isAgain] = [this.before, true];
    if (!this.item) return;
    if (made && already) [this.why, this.at] = [this.made && sameSlot(this.made.at, made) ? "kept" : "checked", made];
    else if (made) {
      [this.made, this.against] = [{ numbers: this.item.numbers, at: made }, null];
      [this.why, this.at, this.closed] = ["kept", made, now];
    } else if (this.#isGone(waits, holds)) [this.why, this.at] = [null, null];
    this.pause(now);
  }

  /** Whether the reason goes with the box. */
  #isGone(waits: boolean, holds: boolean): boolean {
    const { why } = this;
    return why === "mouse_moved" || why === "name_covered" || why === "list_changed" || (why === "row_covered" ? !waits : hasCheck(why) && !holds);
  }

  /** No picture says any more that the box is open. */
  pause(now: number): void {
    this.unreadBox = null;
    this.closed ??= now;
    if (!this.item) [this.made, this.partly] = [null, false];
  }

  /** Whether a hover with these numbers that belongs to this slot was the last item's. */
  isOf(numbers: Numbers, spot: Spot | null): boolean {
    const last = this.item ?? this.before;
    return last !== null && spot !== null && sameNumbers(last.numbers, numbers) && last.on.page === spot.page && last.on.rows.has(spot.row);
  }

  /** Whether it was just said of this row that it is kept or checked. */
  isToldOf(at: RowAt, now: number): boolean { return hasCheck(this.why) && this.#stands(now) && sameSlot(this.at, at); }

  #stands(now: number): boolean { return this.item !== null && (this.closed === null || now - this.closed < STAYS); }

  /** The name of the item under the mouse, as long as something is said of it. null where it does not read, until a second picture in a row reads the same, and for an item before a box that did not read. */
  name(now: number): string | null { return this.#stands(now) && !this.#isAgain && this.#isTwice ? this.item?.numbers.name || null : null; }

  /** The page's four lines: the name, the stats, what is and what to do, each empty where there is nothing to say; none when no item was under the mouse just now. */
  lines(now: number): string[] {
    if (this.unreadBox) {
      const { why, pictures } = this.unreadBox, [is, toDo] = WORDS[why];
      return pictures > 1 ? [NAME_NOT_READ, "", is, toDo] : [];
    }
    if (!this.item || !this.#stands(now)) return [];
    const { numbers } = this.item, { name, improved } = numbers;
    const [is, toDo] = this.why === null ? [this.#needsNone(name) ? NO_CHECK : "", ""] : this.#words(this.why);
    return [name === null ? NAME_NOT_READ : improved ? `${name} (+${improved})` : name, this.#statsLine(numbers), is, toDo];
  }

  #statsLine(numbers: Numbers): string {
    const { stats, slots } = numbers;
    if (stats !== null && slots !== null) return statsText(stats, slots);
    return needsCheck(numbers, this.#tables) && this.why !== "stats_unread" && !hasCheck(this.why) ? STATS_NOT_READ : "";
  }

  /** Whether every item of this name is known, and none is a piece that needs a check. */
  #needsNone(name: string | null): boolean { return Boolean(name) && this.#tables.items.allNamed(name!).length > 0 && !needsHover(name!, this.#tables.equipment); }

  /** The words of the reason that is given: the page's two lines, and the overlay's one. */
  #words(why: Why): readonly [is: string, toDo: string, onGame: string | null] {
    if (why === "kept") return [`Kept for this row${this.until}.`, "", this.partly ? (this.until ? `Kept${this.until}` : KEPT_NOW) : null];
    const [first, ...more] = this.#parts, count = more.length;
    if (why !== "stats_unread" || first === undefined) return WORDS[why];
    // Whether a stat reads, and only its numbers do not add up
    const differs = this.#codes.filter(([, , code]) => code === "sum_differs").length, some = differs > 0, all = some && differs === this.#codes.length;
    if (first === SOME_LINES) return ["Not all lines of its stats read, so they are not kept.", "", "Not all lines of its stats read"];
    if (count > 0 && all) return [`${first} and ${count} more do not add up, so none are kept.`, "", `${count + 1} lines of its stats do not add up`];
    if (count > 0 && some) return [`${count + 1} of its lines do not read or add up, so none are kept.`, "", `${count + 1} of its lines do not read or add up`];
    if (some) return [`The numbers of ${inside(first)} do not add up, so none are kept.`, "", `${first} does not add up`];
    if (count > 0) return [`${first} and ${count} more do not read, so none are kept.`, "", `${first} and ${count} more do not read`];
    return [`${first} does not read, so ${first.startsWith("Line") ? "they" : "its stats"} are not kept.`, "", `${first} does not read`];
  }

  /** The overlay's line, or null when there is nothing to say. */
  line(now: number): string | null {
    if (this.unreadBox) return this.unreadBox.pictures > 1 ? WORDS[this.unreadBox.why][2] : null;
    const words = this.why === null || !this.#stands(now) ? null : this.#words(this.why)[2], name = this.item?.numbers.name;
    // The overlay says whose stats, where there is room
    if (words === null || !name || (this.why !== "stats_unread" && this.why !== "stats_unfit")) return words;
    const ofIt = `${name}: ${inside(words)}`;
    return lettersOf(ofIt).length <= LETTERS ? ofIt : words;
  }

  /**
   * The parts of which the overlay's line says that they do not read, so that LeafPeek does not say it too; or, where the row has its check, all that do not read, since nothing is missing then. None where the line is about
   * something else, such as a row that is covered.
   */
  tells(): readonly Code[] {
    const box = this.unreadBox;
    if (box) return BOX.filter(([, why]) => why === box.why).map(([code]): Code => ["descriptions", "box", code]);
    return this.why === "name_covered" ? [["descriptions", "name", "covered"]] : this.#codes;
  }
}
