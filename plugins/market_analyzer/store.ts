// What was seen, on its way into the database: visits, looks at shops without a name, notes that a shop is being stocked, and channels that were learned later. After `write_all` in rust/market/src/analyzer.rs.
//
// A change is made at once, and LeafPeek has it only later. Until the kit's `saved()` says so, what was written is kept in memory too. So there are two lists: what waits to be written, and what is written and not saved. Both are lost
// when the page is closed, and the player is told how many they are.
//
// - **No room, or a statement that took too long:** it waits, with all after it, since a visit's sales are worked out from the same shop's visit before it. It is tried again after a while.
//   Where that lasts, and one behind it can be written, it is the visit's own fault: one that is too large in itself would hold up the rest for good.
// - **The database is over,** since somebody else changed the file or SQLite broke: it is opened again as LeafPeek has it, which can be an older state. All that was not saved is written anew. Each write looks whether the store still has
//   the visit, so none is there twice (store/writing.ts).
// - **Any other error is the visit's own:** it is dropped, or it would hold up the rest for good. It can come back with what is seen later, as long as no later visit of its own shop has a record.
//
// Whoever asks the store does it here too (`ask`), since a question can find out that the database is over.
//
// Nothing here asks what time it is, and nothing throws.
import type { Database, LeafPeek } from "@leafpeek/plugin-kit";
import type { OneLook } from "./looks.js";
import { type Asked, isOfShop, shopOf } from "./store/before.js";
import { Changes } from "./store/changes.js";
import { had } from "./store/earlier.js";
import { openStore } from "./store/opening.js";
import { problemOf } from "./store/problem.js";
import { type Items, isStored, leaveVisit, writeChannel, writeLook, writeStocked, writeVisit } from "./store/writing.js";
import type { Visit } from "./visit.js";
import { type Shop, type ToWrite, isShop } from "./visits.js";

/** Seconds after which it is tried again, by the computer's clock. */
export const AGAIN = 10;

/** So often one thing is tried that takes too long or too much memory, before it is looked whether one behind it can be written. */
export const TRIES = 3;

/** Why something is not saved yet: the kit's word, or "not opened" for a file that cannot be used as it is. */
export type Trouble = NonNullable<ReturnType<typeof problemOf>> | "not opened";

/**
 * What a question to the store gives: the answer, or that it could not be asked. So nobody takes a refusal for "nothing there".
 *
 * `why` is the kit's word, "not opened" while the store is not open, or "wrong" for any other error. What is not asked now can be asked again later.
 */
export type Told<Answer> = { readonly asked: true; readonly is: Answer } | { readonly asked: false; readonly why: Trouble | "wrong" };

/** One thing that is written. A visit that is being stocked is only noted, and has a record from its opening on. */
type One =
  | { readonly does: "visit"; readonly what: Visit; readonly ended: boolean }
  /** "leave": it was given up or dropped, and the store is readied for what comes after it (`leaveVisit`). */
  | { readonly does: "note" | "channel" | "leave"; readonly what: Visit }
  | { readonly does: "look"; readonly what: OneLook };

/** Whether the newer one makes the older one needless. A channel alone does not say what its visit does. */
const isSame = (one: One, other: One): boolean => one.what === other.what && (one.does === "channel") === (other.does === "channel");

/** Whether the newer one goes in the older one's place. A visit that was left has its place still. A shop that was stocked and is open now comes to the end: its record begins only then. */
const keepsPlace = (older: One, newer: One): boolean => { const [one, other] = [older, newer].map(({ does }) => (does === "leave" ? "visit" : does)); return one === other; };

/** The items that a visit's record has, in its rows, its checks or its places. */
const namesIn = ({ rows, checks }: Visit): string[] => [...[...rows.keys()].map(({ name }) => name), ...checks.all().map(({ name }) => name), ...checks.slots().flatMap(({ row }) => (row ? [row.name] : []))];

/** One that was written. */
interface Written { readonly one: One; /** How many writes there were with this one. */ readonly made: number }

export interface ForRecords extends Pick<LeafPeek, "database" | "files"> {
  readonly items: Items;
  /** A line for the plugin's log. */
  log(line: string): void;
  /**
   * The store was opened, for the first time or again. It is called before anything is written.
   *
   * @param stocked the own shops that it has as being stocked
   * @param unsaved every visit that is not saved, the oldest first: `Visits.toldLate` needs also those that were written already
   */
  opened(stocked: readonly Shop[], unsaved: readonly Visit[]): void;
}

export class Records {
  readonly #of: ForRecords;
  #db: Database | null = null;
  /** While it is being opened. */
  #opening: Promise<void> | null = null;
  #waits: One[] = [];
  /** In the order in which each was first written since it was last saved. */
  #written: Written[] = [];
  /** How many writes there were. */
  #made = 0;
  /** When something was refused last, and why: until `AGAIN` is over nothing is tried. */
  #refused: { readonly when: number; readonly why: Trouble } | null = null;
  /** The same of the hand-over to LeafPeek. */
  #unsaved: { readonly when: number; readonly why: Trouble } | null = null;
  /** When it was opened last, or was tried to be. */
  #tried = -Infinity;
  /** How many times each took too long or too much memory since the last one that could be written. */
  readonly #tries = new Map<One["what"], number>();
  /** What was dropped and did not come again. */
  #lost: One["what"][] = [];
  /** What was passed over and given up. It is not written any more, or it would get a number after later ones. */
  readonly #gone = new WeakSet<One["what"]>();
  /** Of each dropped visit, the same seller's visits that were written since. */
  readonly #since = new Map<Visit, Visit[]>();
  /** The openings of the own shop that have no record, since they could not be written. */
  #openings: Visit[] = [];
  /** When each question took too long or too much memory last. */
  readonly #slow = new Map<string, { readonly when: number; readonly why: Trouble }>();
  /** The errors that the log has of questions. */
  readonly #told = new Set<string>();
  /** How often it was written. */
  readonly changes = new Changes();
  #isClosed = false;
  /** The newest time that it was told. */
  #now = 0;

  constructor(of: ForRecords) { this.#of = of; }

  /** The store itself. null while it is not open. Questions go through `ask`. */
  get db(): Database | null { return this.#db; }

  /**
   * Asks the store.
   *
   * One that took too long or too much memory is not asked again for `AGAIN` seconds, or each picture would wait for it. Others are.
   *
   * @param what names the question with its values, but without the time, by which it is known again: "sold Opal Windia"
   * @param question all of it: where one part is refused, the whole is not asked. It changes nothing
   */
  ask<Answer>(what: string, question: (db: Asked) => Answer): Told<Answer> {
    const slow = this.#slow.get(what);
    if (slow && !this.#isOver(slow.when)) return { asked: false, why: slow.why };
    this.#slow.delete(what);
    if (!this.#db) return { asked: false, why: this.#refused?.why ?? "not opened" };
    try {
      return { asked: true, is: question(this.#db) };
    } catch (error) {
      const why = problemOf(error), text = String(error);
      if (why === "over") this.#ends();
      else if (why === "too long" || why === "too much") this.#slow.set(what, { when: this.#now, why });
      else if (!this.#told.has(text)) {
        this.#told.add(text);
        this.#of.log(`the market records could not be asked: ${text}`);
      }
      return { asked: false, why: why ?? "wrong" };
    }
  }

  /**
   * Whether, since there were so many `changes`, a seller was written who ever had this item. Else what the store says of it is as it was: what sold is worked out from all visits of the sellers who had it, also from those without
   * it. Where that could not be asked it is true: what is kept is not trusted then.
   */
  isNewOf(name: string, count: number): boolean {
    const since = this.changes.since(count);
    return since === null || since.some(({ seller, names }) => { if (names.has(name)) return true; const its = this.ask(`had ${JSON.stringify([seller, name])}`, (db) => had(db, seller, name)); return !its.asked || its.is; });
  }

  /** How many visits and looks LeafPeek has not said yet that it has. They can be lost if the page is closed now. A note and a channel are none. */
  get unsaved(): number { return new Set([...this.#written.map(({ one }) => one), ...this.#waits].filter(({ does, what }) => (does === "visit" || does === "look") && !this.#lost.includes(what)).map(({ what }) => what)).size; }

  /** How many could not be written at all. */
  get lost(): number { return this.#lost.length; }

  /** What is wrong now; null when all goes well. */
  get trouble(): Trouble | null { return this.#refused?.why ?? this.#unsaved?.why ?? null; }

  /** Opens the store, for the first time. Kept when it was tried: where that failed, all that comes waits, and it is tried again. */
  open(now: number): Promise<void> {
    this.#now = now;
    return this.#open();
  }

  /**
   * Writes what came, after what still waits. What cannot be written now waits.
   *
   * Call it with every picture, also with nothing: what waits is tried again then.
   *
   * @param now by the computer's clock
   */
  take(visits: readonly ToWrite[], look: OneLook | null, now: number): void {
    this.#now = now;
    for (const [visit, ended] of visits) {
      if (visit.stocking) this.#wait({ does: "note", what: visit });
      else if (visit.recorded) this.#wait({ does: "visit", what: visit, ended });
    }
    if (look) this.#wait({ does: "look", what: look });
    this.#goOn();
  }

  /** Writes the channels of visits that began before it was known. */
  place(visits: readonly Visit[], now: number): void {
    this.#now = now;
    for (const what of visits) this.#wait({ does: "channel", what });
    this.#goOn();
  }

  /**
   * The plugin ends. Writes what is left, once more also where it was refused just now, and closes the store.
   *
   * @param visits the visit of a shop that is still open, as ended
   */
  async close(visits: readonly ToWrite[], look: OneLook | null, now: number): Promise<void> {
    await this.#opening;
    this.#refused = null;
    this.take(visits, look, now);
    // It can be over now, or since the last picture: then it is opened once more
    for (let again = true; ; again = false) {
      if (!this.#db && this.#waits.length > 0) await (this.#opening ?? this.#open());
      const db = this.#db;
      try {
        await db?.close();
        if (db) this.#written = [];
        break;
      } catch (error) {
        if (again && problemOf(error) === "over") {
          if (this.#db === db) this.#ends();
          continue;
        }
        this.#of.log(`the newest records could not be kept: ${String(error)}`);
        break;
      }
    }
    [this.#db, this.#isClosed] = [null, true];
    const many = this.unsaved + this.lost;
    if (many > 0) this.#of.log(`${many} shop visit${many === 1 ? "" : "s"} could not be kept`);
  }

  /**
   * One that waits already keeps its place, as in `#written`: a shop that was left and looked into again would else get a higher number than the one between, though it was seen before it. A shop that was noted and is open now comes to
   * the end: its record begins only then (`keepsPlace`).
   */
  #wait(one: One): void {
    if (this.#gone.has(one.what)) return;
    const at = this.#waits.findIndex((other) => isSame(one, other));
    if (at >= 0 && keepsPlace(this.#waits[at]!, one)) this.#waits[at] = one;
    else this.#waits = [...this.#waits.filter((_, place) => place !== at), one];
    if (one.does !== "channel") this.#lost = this.#lost.filter((what) => what !== one.what); // it is tried again
  }

  #isOver(since: number): boolean { return Math.abs(this.#now - since) >= AGAIN; } // the clock can be set back

  #goOn(): void {
    if (this.#isClosed) return;
    if (!this.#db) {
      if (!this.#opening && this.#isOver(this.#tried)) void this.#open();
      return;
    }
    if (this.#refused && !this.#isOver(this.#refused.when)) return;
    this.#refused = null;
    const before = this.#made;
    this.#writes(this.#db);
    if (this.#db && (this.#made > before || (this.#unsaved && this.#isOver(this.#unsaved.when)))) this.#save(this.#db);
  }

  /** Writes all that waits, up to the first that has to wait on. */
  #writes(db: Database): void {
    /** Those that are passed over, to see whether one behind them can be written. They still wait. */
    const passed: One[] = [];
    for (const one of [...this.#waits]) {
      try {
        if (one.does === "leave") {
          if (!this.#leaves(db, one.what)) return;
          this.#waits = this.#waits.filter((other) => other !== one);
          continue;
        }
        if (one.does === "visit" && this.#isTooLate(db, one.what)) {
          this.#gone.add(one.what);
          this.#since.delete(one.what);
          this.#drops(one, "a later visit to the shop is there already");
          continue;
        }
        this.#write(db, one);
      } catch (error) {
        const why = problemOf(error);
        if (why === "over") return this.#ends();
        const isForNow = why === "full" || why === "too long" || why === "too much";
        if (isForNow) {
          this.#refused = { when: this.#now, why };
          if (why === "full" || !this.#isStuck(one)) return;
        }
        // Before those behind it are written: they are compared with what is stored of it
        if (one.does === "visit" && !this.#leaves(db, one.what)) return;
        if (isForNow) passed.push(one);
        else this.#drops(one, String(error));
        continue;
      }
      this.#waits = this.#waits.filter((other) => other !== one);
      // A note or a channel is so small that it says nothing of the rest
      if (one.does === "note" || one.does === "channel") continue;
      // Later ones are there now. Those that are passed over cannot wait on: with a higher number they would be compared with a visit that came after them, and sales would be stored twice
      for (const its of passed.splice(0)) {
        if (its.does !== "note") this.#gone.add(its.what); // the shop's opening is still to come
        this.#drops(its, `it takes too long or too much memory, and one after it did not: "${this.#refused?.why ?? ""}"`);
      }
      this.#refused = null;
      this.#tries.clear();
    }
  }

  /**
   * Whether a dropped visit would get a number after a later visit of its own shop: that one was compared with the one before both, and its sales would be stored twice. Its own shop is the one that it is compared with.
   */
  #isTooLate(db: Database, visit: Visit): boolean {
    const later = this.#since.get(visit);
    if (!later?.length || isStored(db, visit)) return false;
    const shop = shopOf(db, visit);
    return shop !== null && later.some((one) => isStored(db, one) && isOfShop(db, shop, one.number!));
  }

  /**
   * Readies the store for what comes after a visit that cannot be written. False: nothing can be written now.
   *
   * It is kept in the visit's place among what is not saved, since a note can be lost with the database too. That a record is ended need not be: whoever opens the store ends all (store/opening.ts).
   */
  #leaves(db: Database, visit: Visit): boolean {
    const leave: One = { does: "leave", what: visit };
    let isNoted = false;
    try {
      if (leaveVisit(db, visit) && !this.#openings.includes(visit)) {
        isNoted = true;
        this.#openings.push(visit);
      }
    } catch (error) {
      const why = problemOf(error);
      if (why === "over") {
        this.#ends();
        return false;
      }
      if (why === "full" || why === "too long" || why === "too much") {
        this.#refused = { when: this.#now, why };
        return false;
      }
    }
    if (isNoted || this.#written.some(({ one }) => one.does !== "leave" && isSame(one, leave))) this.#keeps(leave);
    return true;
  }

  /** Counts one more try, and says whether there were enough. */
  #isStuck({ what }: One): boolean {
    const times = (this.#tries.get(what) ?? 0) + 1;
    this.#tries.set(what, times);
    return times > TRIES;
  }

  #drops(one: One, why: string): void {
    this.#waits = this.#waits.filter((other) => other !== one);
    if (one.does !== "channel") this.#lost.push(one.what);
    if (one.does === "visit" && !this.#gone.has(one.what) && !this.#since.has(one.what)) this.#since.set(one.what, []);
    this.#of.log(`a ${one.does === "look" ? "look at a shop" : "shop visit"} could not be written: ${why}`);
  }

  #write(db: Database, one: One): void {
    const { items } = this.#of;
    switch (one.does) {
      case "visit": this.#writeVisit(db, one.what, one.ended); this.changes.visit(one.what.seller, namesIn(one.what)); break;
      case "note": writeStocked(db, one.what); break;
      case "look": writeLook(db, items, one.what); this.changes.look(one.what.title); break;
      case "channel": writeChannel(db, one.what); this.changes.visit(one.what.seller, []);
    }
    this.#keeps(one);
  }

  /** Until it is saved. */
  #keeps(one: One): void {
    const its: Written = { one, made: (this.#made += 1) }, at = this.#written.findIndex(({ one: other }) => isSame(other, one));
    if (at >= 0 && keepsPlace(this.#written[at]!.one, one)) this.#written[at] = its;
    else this.#written = [...this.#written.filter((_, place) => place !== at), its];
  }

  /** After an opening without a record the shop's next part is compared with nothing (`Visit.missed`), and not with the shop before. */
  #writeVisit(db: Database, visit: Visit, ended: boolean): void {
    const { missed, compared, opened } = visit;
    if (!opened && this.#openings.some((one) => one !== visit && isShop(one, visit))) [visit.missed, visit.compared] = [true, false];
    try {
      writeVisit(db, this.#of.items, visit, ended);
    } catch (error) {
      [visit.missed, visit.compared] = [missed, compared]; // the opening can still be written
      throw error;
    }
    this.#openings = this.#openings.filter((one) => !isShop(one, visit));
    this.#since.delete(visit);
    for (const [dropped, later] of this.#since) if (dropped.seller === visit.seller && !later.includes(visit)) later.push(visit);
  }

  /** Asks LeafPeek to have all that was written so far. */
  #save(db: Database): void {
    const made = this.#made;
    db.saved().then(() => {
      if (this.#db !== db) return;
      this.#written = this.#written.filter((one) => one.made > made);
      this.#unsaved = null;
    }, (error: unknown) => {
      if (this.#db !== db) return;
      const why = problemOf(error);
      if (why === "over") this.#ends();
      else this.#unsaved = { when: this.#now, why: why ?? "not saved" };
    });
  }

  /**
   * Nothing can be done with the database any more. What is not saved is written anew once it is open again, before all that waited, and with the newest that is known of each.
   *
   * Of a visit that was given up or dropped only that it was left. Whether it has a record then, the file says that is opened. A look or a channel of one is left out.
   */
  #ends(): void {
    this.#db = null;
    this.changes.everything();
    this.#slow.clear();
    const isLeftOut = ({ does, what }: One): boolean => (does === "look" || does === "channel") && (this.#gone.has(what) || this.#lost.includes(what)), left = this.#written.filter(({ one }) => one.does === "leave").map(({ one }) => one.what);
    this.#openings = this.#openings.filter((visit) => !left.includes(visit)); // their notes can be gone, and are made anew
    const newest = (one: One): One => this.#waits.find((other) => isSame(other, one)) ?? one, again = this.#written.filter(({ one }) => !isLeftOut(one)).map(({ one }) => newest(one));
    this.#waits = [...again, ...this.#waits.filter((one) => !again.includes(one))];
    [this.#written, this.#unsaved] = [[], null];
    this.#refused = { when: this.#now, why: "over" };
    if (!this.#isClosed && this.#isOver(this.#tried)) void this.#open();
  }

  #open(): Promise<void> {
    this.#tried = this.#now;
    return (this.#opening = this.#opens().finally(() => { this.#opening = null; }));
  }

  async #opens(): Promise<void> {
    await null; // what the plugin is doing comes first, such as its drawing
    try {
      const { db, stocked } = await openStore(this.#of, (line) => this.#of.log(line));
      [this.#db, this.#refused] = [db, null];
      this.changes.everything();
      this.#of.opened(stocked, this.#waits.flatMap((one) => (one.does === "visit" || one.does === "note" ? [one.what] : [])));
      this.#goOn();
    } catch (error) {
      const why = problemOf(error) ?? "not opened";
      if (this.#refused?.why !== why) this.#of.log(`the market records could not be opened: ${String(error)}`);
      this.#refused = { when: this.#now, why };
    }
  }
}
