// What the Tracker's panel shows. After rust/tracker/src/panel.rs (there until commit 04d1a1ab4).
import type { DrawnPart, State } from "@leafpeek/plugin-kit";
import { type Seen, seen } from "./looks.js";
import type { Session } from "./session.js";
import { duration, grouped, groupedWhole } from "./texts.js";
import type { Count } from "./things.js";
import type { Status, Tracker } from "./tracker.js";

export type Row = Extract<DrawnPart, { type: "row" }>;
export type Piece = Exclude<Row["pieces"][number], null | undefined | false | 0 | "">;

/** Seconds for which the panel asks for the inventory. */
const ASK_FOR = 300;
/**
 * EXP is counted from the EXP and its percentage, without the level (docs/design.md, section 7.2). While the level is not read, the EXP still waits at times: below 0.5% at the start of a stint or after a level-up, and while
 * a change is held or the character is checked. The panel says so once the EXP has read without being counted for `WAIT` seconds, since the mouse pointer can rest on the level for a moment. The EXP may go unread for
 * `EXP_GAP` seconds meanwhile.
 */
const WAIT = 5, EXP_GAP = 1;
/** It is counted, in one lump if need be, once it can be told again. */
const WAITS = "EXP waits: level not read";

/** @internal */
export const ASKS = "Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell.";
/** @internal */
export const ASKS_AGAIN = "Show equip, use and etc again, so that new drops are checked";
/** On the card each stands on one line with its button, also in a window of 1,280 pixels and with Windows' own letters. @internal */
export const ASKS_SHORT = "Show your equip, use and etc tabs, each to its end ";
/** @internal */
export const ASKS_AGAIN_SHORT = "Show equip, use and etc again, to check new drops ";

/** What the player reads while the session waits. It goes on by itself, which a paused one does not. @internal */
export const WAITS_FOR_A_FIGHT = "waiting for a fight";
/** What a session does, in words that stand alone. */
export const inWords = (status: Status): string => (status === "waits" ? WAITS_FOR_A_FIGHT : status);

/** The time is that of fighting alone while the switch is on, and the numbers' names say so. */
export const perHourOf = (isOnlyFighting: boolean): string => (isOnlyFighting ? "per fighting hour" : "per hour");

/** While a click on "Start session" or "Clear" waits for the files. @internal */
export const SAVING = "saving the last session…";

/** What the panel found out in the drawing just made, for the card. Finding it out a second time would change what the Tracker remembers. */
export interface Found {
  /** The line about the level. */
  readonly unread: string | null;
  /** To show the inventory, in the card's words. */
  readonly request: readonly Piece[];
  /** Per hour. */
  readonly exp: number | null;
  readonly mesos: number | null;
  /** Seconds. */
  readonly toLevel: number | null;
}

/** A row whose letters stand under each other, as all of this panel did before there were parts. */
const row = (text: string): Row => ofPieces([{ text }]);
const ofPieces = (pieces: Row["pieces"]): Row => ({ type: "row", pieces, mono: true, mark: "none", tone: "neutral" });
const bad = (text: string): Row => ({ ...row(text), tone: "bad" });
const wrapped = (...pieces: Piece[]): Row => ({ type: "row", pieces, wrap: true });

/** "equip, use and etc". @internal */
export const named = (tabs: readonly string[]): string => (tabs.length < 2 ? tabs.join("") : `${tabs.slice(0, -1).join(", ")} and ${tabs.at(-1)}`);

/** A thing's row, once a tab of the inventory was seen. `inTwoTabs`: another row has the same name. */
function said({ name, tab, gained, used, checked }: Count, inTwoTabs: boolean): string {
  const its = inTwoTabs && tab !== "" ? `${name} (${tab})` : name;
  if (checked) return `${its}: ${grouped(gained)} (checked in your bag)`;
  if (used === 0) return `${its}: at least ${grouped(gained)}`;
  return `${its}: ${gained === 0 ? "" : `at least ${grouped(gained)} gained, `}at least ${grouped(used)} used or gone`;
}

/** How many things in the inventory have no name, so that nobody can tell how many came. */
function nameless({ things }: Session): Row | null {
  const found = things.bags.filter(({ unnamed }) => unnamed !== 0), [first] = found;
  if (!first) return null;
  if (found.length > 1) return wrapped({ text: `Things without a name here: ${found.map(({ tab, unnamed }) => `${tab} ${unnamed}`).join(", ")}. Their drops count only from messages` });
  const { tab, unnamed } = first;
  return wrapped({ text: unnamed === 1 ? `${tab}: 1 thing has no name here, so its drops count only from messages` : `${tab}: ${unnamed} things have no name here, so their drops count only from messages` });
}

/** How many items were gained, and "at least " before it where a tab of the inventory was seen and the count is not sure. */
export function allItems({ things }: Session): [atLeast: string, count: number] {
  const all = (counts: readonly number[]): number => counts.reduce((sum, one) => sum + one, 0);
  if (!things.looked()) return ["", all(things.mostFirst().map(([, count]) => count))];
  const counts = things.counts();
  // A tab that was not seen whole at the start may have got more, whose messages were missed
  const isSure = counts.every(({ checked }) => checked) && things.bags.every((bag) => bag.fromTheStart());
  return [isSure ? "" : "at least ", all(counts.map(({ gained }) => gained))];
}

/** Once a tab of the inventory was seen, each count says how sure it is. */
function items(session: Session): (Row | null)[] {
  const { things } = session, [atLeast, total] = allItems(session), first = row(`items                   ${atLeast}${grouped(total)}`);
  if (!things.looked()) return [first, ...things.mostFirst().map(([name, count]) => row(`${grouped(count).padStart(5)} × ${name}`))];
  const counts = things.counts(), times = new Map<string, number>();
  for (const { name } of counts) times.set(name, (times.get(name) ?? 0) + 1);
  return [first, ...counts.map((count) => wrapped({ text: said(count, times.get(count.name)! > 1) })), nameless(session)];
}

/** How many seconds until the next level. From the EXP and its percentage, since there is no table of the EXP each level needs yet. */
function toLevel({ values: { exp, exp_percent: percent } }: State, perHour: number | null): number | null {
  return perHour && percent?.value && exp ? ((exp.value * 100) / percent.value - exp.value) / perHour * 3600 : null;
}

/** Those of the session as it is now, on the panel and on the card. */
export function buttons({ session, ended, press }: Tracker): Piece[] {
  const start: Piece = { button: "Start session", action: press.start };
  if (!session) return [start];
  if (ended) return [start, { button: "Clear", action: press.clear }];
  return [session.runningSince === null ? { button: "Resume", action: press.resume } : { button: "Pause", action: press.pause }, { button: "End", action: press.end }];
}

const SEEN_SO_FAR: Readonly<Record<Seen, (tab: string) => string | null>> = { all: (tab) => tab, "not its end": (tab) => `${tab} (not its end)`, "a part": (tab) => `${tab} (only a part)`, nothing: () => null };

export class Panel {
  /** Of the last drawing with a session. Without one the card asks for nothing of it. */
  found: Found = { unread: null, request: [], exp: null, mesos: null, toLevel: null };
  readonly #tracker: Tracker;
  readonly #isInAPage: boolean;
  /** Since when the level is not read, and when the accepted EXP was read then. */
  #unreadSince: { time: number; expReadAt: number | null } | null = null;
  /** The last drawing at which the EXP read. */
  #expRead: number | null = null;

  constructor(tracker: Tracker, isInAPage: boolean) {
    this.#tracker = tracker;
    this.#isInAPage = isInAPage;
  }

  rows(state: State): (Row | null | false)[] {
    const tracker = this.#tracker;
    tracker.takeIn(state);
    const { session, now, notice } = tracker, its = notice === "" ? null : bad(notice);
    if (!session) return [ofPieces(buttons(tracker)), its];
    const [exp, mesos] = session.perHour(now), unread = this.#levelUnread(state), { asks, request } = this.#asks(state.scale);
    this.found = { unread, request, exp, mesos, toLevel: toLevel(state, exp) };
    const status = tracker.status(), of = perHourOf(tracker.isOnlyFighting()), perHour = (what: string, rate: number | null): string => `${`${what} ${of}`.padEnd(24)}${rate ? groupedWhole(rate) : "-"}`;
    return [
      ofPieces(buttons(tracker)),
      ...asks,
      its,
      tracker.isSlow() && row(SAVING),
      row(`${(status === "waits" ? WAITS_FOR_A_FIGHT : `session ${status}`).padEnd(24)}${duration(session.length(now))}`),
      row(`EXP gained              ${grouped(session.exp)}${session.lost === 0 ? "" : `   lost ${grouped(session.lost)}`}`),
      unread === null ? null : bad(unread),
      row(perHour("EXP", exp)),
      row(`time to level           ${this.found.toLevel === null ? "-" : duration(this.found.toLevel)}`),
      row(`mesos                   ${grouped(session.mesos)}`),
      row(perHour("mesos", mesos)),
      ...items(session),
    ];
  }

  /** What asks the player to show the inventory, if anything: for the panel, and in the card's shorter words. */
  #asks(scale: number): { asks: Row[]; request: Piece[] } {
    const tracker = this.#tracker, { session, now, asksSince, press } = tracker, nothing = { asks: [], request: [] };
    const tabs = tracker.stillWaitsFor();
    if (tabs) {
      const onceMore: Piece[] = [{ text: `Show ${named(tabs)} once more, or click ` }, { button: "Finish", action: press.finish }];
      return { asks: [wrapped(...onceMore)], request: onceMore };
    }
    if (!session || session.runningSince === null || asksSince === null) return nothing;
    // Inside a web page the pictures come from the browser, and at the interface's normal size no inventory is read there (docs/compatibility.md). The scale is 1 also until it is known
    if (session.things.looks.shopOpen(now) || (this.#isInAPage && scale === 1)) return nothing;
    const shown = session.things.bags.map((bag) => ({ tab: bag.tab, seen: seen(bag) }));
    if (now - asksSince >= ASK_FOR || shown.every(({ seen }) => seen === "all")) {
      tracker.asksSince = null;
      return nothing;
    }
    const soFar = shown.map(({ tab, seen }) => SEEN_SO_FAR[seen](tab)).filter((one) => one !== null), notNow: Piece = { button: "Not now", action: press.notNow };
    const second: Piece[] = soFar.length > 0 ? [{ text: `seen: ${soFar.join(", ")}   ` }, notNow] : [notNow];
    return { asks: [wrapped({ text: tracker.asksAgain ? ASKS_AGAIN : ASKS }), wrapped(...second)], request: [{ text: tracker.asksAgain ? ASKS_AGAIN_SHORT : ASKS_SHORT }, notNow] };
  }

  /**
   * What to say under EXP gained when the EXP waits because the level is not read, or null. That is so while the EXP reads, the level does not, and the accepted EXP is not refreshed (it is read anew whenever a change is
   * accepted, with or without a level). Called at every drawing of a session, so that it starts again.
   */
  #levelUnread({ time, areas, values }: State): string | null {
    const { session, ended } = this.#tracker, areaOf = (name: string) => (Object.hasOwn(areas, name) ? areas[name] : undefined);
    const exp = areaOf("exp_text"), level = areaOf("level_badge"), expReads = exp?.reason === "";
    if (expReads) this.#expRead = time;
    // A picture without the EXP (one bad picture, or the status bar not found at all, so neither area) does not end a stretch for `EXP_GAP` seconds; it cannot begin one
    const isGap = !expReads && this.#unreadSince !== null && this.#expRead !== null && time - this.#expRead <= EXP_GAP;
    if (ended || session?.runningSince == null || level?.reason === "" || (expReads && !level) || (!expReads && !isGap)) {
      this.#unreadSince = null;
      return null;
    }
    const expReadAt = values.exp?.read_at ?? null;
    if (this.#unreadSince?.expReadAt !== expReadAt) this.#unreadSince = expReads ? { time, expReadAt } : null; // a new stretch, or EXP was counted
    return this.#unreadSince && time - this.#unreadSince.time >= WAIT ? WAITS : null;
  }
}
