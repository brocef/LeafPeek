// The card on the web pages' Overview. After rust/tracker/src/card.rs (there until commit 04d1a1ab4).
import type { DrawnPart, LeafPeek } from "@leafpeek/plugin-kit";
import { type Panel, type Piece, SAVING, allItems, buttons, inWords, perHourOf } from "./panel.js";
import { duration, grouped, groupedWhole, inMinutes } from "./texts.js";
import type { Tracker } from "./tracker.js";

type Cell = Exclude<Extract<DrawnPart, { type: "stat" }>["value"], string>;

/** Seconds: its numbers per hour are made anew at most so often, all at once. At every drawing they changed several times a second. */
const NEW_NUMBERS = 10;
/** Seconds: the time to the next level is left out from here on: in town it rises to days, which tells nothing. */
const FAR = 10 * 3600;
/** A figure on the card always has a line below it, so that nothing moves when one comes or goes. */
const NOTHING_BELOW = "\u00a0";
const NONE: Cell = { text: "–", note: NOTHING_BELOW };

/** The card's numbers per hour, which stay for `NEW_NUMBERS` seconds. */
interface Numbers {
  /** With another of these they are made anew at once. */
  readonly of: string;
  readonly made: number;
  /** Over the last 10 minutes. */
  readonly exp: number | null;
  readonly mesos: number | null;
  /** Over the session, without its pauses. */
  readonly expAverage: number | null;
  readonly mesosAverage: number | null;
  /** Seconds. */
  readonly toLevel: number | null;
}

export class Card {
  readonly #tracker: Tracker;
  readonly #panel: Panel;
  readonly #leafpeek: Pick<LeafPeek, "format" | "helpers">;
  #numbers: Numbers | null = null;

  constructor(tracker: Tracker, panel: Panel, leafpeek: Pick<LeafPeek, "format" | "helpers">) {
    [this.#tracker, this.#panel, this.#leafpeek] = [tracker, panel, leafpeek];
  }

  /** From the drawing just made: always the same six parts, so that nothing on the page moves. It changes nothing that the panel or the kept session shows. */
  parts(): DrawnPart[] {
    const tracker = this.#tracker, { session, now, notice } = tracker, says = (text: string): Piece[] => [{ text }];
    if (!session) return this.#card("no session", [NONE, NONE, NONE, NONE], says(notice || "A session counts the EXP, mesos and items that you gain"));
    const numbers = this.#made(), { unread, request } = this.#panel.found;
    const exp: Cell = { number: session.exp, note: unread ?? (session.lost === 0 ? NOTHING_BELOW : `lost ${grouped(session.lost)}`) };
    const figures: Cell[] = [
      unread === null ? exp : { ...exp, tone: "warning" },
      this.#anHour(numbers.exp, numbers.expAverage),
      { number: session.mesos, note: NOTHING_BELOW },
      this.#anHour(numbers.mesos, numbers.mesosAverage),
    ];
    const gained = (): string => {
      const [atLeast, items] = allItems(session), { toLevel } = numbers;
      return `${atLeast}${grouped(items)} item${items === 1 ? "" : "s"} gained${toLevel !== null && toLevel >= 0 && toLevel < FAR ? `, level in ${duration(toLevel)}` : ""}`;
    };
    const last = notice ? says(notice) : tracker.isSlow() ? says(SAVING) : request.length > 0 ? request : says(gained());
    return this.#card(`${inWords(tracker.status())}, ${inMinutes(Math.max(0, session.length(now)))}`, figures, last);
  }

  #card(status: string, figures: readonly Cell[], last: readonly Piece[]): DrawnPart[] {
    const of = perHourOf(this.#tracker.isOnlyFighting());
    return [
      { type: "row", pieces: [...buttons(this.#tracker), { text: `  ${status}` }], wrap: true, tone: "neutral" },
      ...["EXP gained", `EXP ${of}`, "Mesos gained", `Mesos ${of}`].map((label, at): DrawnPart => ({ type: "stat", label, value: figures[at]! })),
      { type: "row", pieces: last, wrap: true, mark: "auto", tone: this.#tracker.notice === "" ? "neutral" : "bad" },
    ];
  }

  /** A figure per hour in a session: large the rate of the last 10 minutes, below it the average, both to three figures, and exact when pointed at. */
  #anHour(rate: number | null, average: number | null): Cell {
    const { price } = this.#leafpeek.format;
    const exact = ([[rate, "in the last 10 minutes"], [average, "over the session"]] as const).flatMap(([number, of]) => (number === null ? [] : [`${groupedWhole(number)} ${of}`]));
    return {
      text: rate === null ? "–" : price(rate), unit: "last 10 min", note: average === null ? NOTHING_BELOW : `${price(average)} over the session`,
      ...(exact.length > 0 && { hint: `Per hour: ${exact.join(", ")}` }),
    };
  }

  /** Those of the last drawing in which they were made, until `NEW_NUMBERS` seconds have passed or the session began, paused, went on or ended, or the game went or came back. Not at each sign of fighting, which would be several times a second. */
  #made(): Numbers {
    const { session, sessionNumber, ended, now } = this.#tracker, { found } = this.#panel;
    const of = [sessionNumber, session!.runningSince, session!.isHeldSince, ended].join(), kept = this.#numbers;
    if (kept?.of === of && now >= kept.made && now - kept.made < NEW_NUMBERS) return kept;
    const seconds = session!.length(now), average = (gained: number): number | null => (seconds >= this.#leafpeek.helpers.RateTracker.shortest ? (gained * 3600) / seconds : null), [exp, mesos] = session!.inItsTime;
    return this.#numbers = { of, made: now, exp: found.exp, mesos: found.mesos, expAverage: average(exp), mesosAverage: average(mesos), toLevel: found.toLevel };
  }
}
