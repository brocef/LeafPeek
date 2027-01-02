// Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and the sales since the same shop's previous visit. After rust/market/src/visits.rs.
//
// The player's own shop stays open for long stretches, so its visit is cut into parts while it is open: each part is a visit record of its own, compared with the part before it. The visit keeps a top view, the rows of the
// list's first places as two pictures in a row showing the first row read them alike, place by place. A cut happens only when that view changes: a picture at the top shows a change, and the next such picture shows the same
// change, with every changed place read in both. No reading from a single picture enters the view or the rows a part is compared by. A picture in which the changed row is not read, since a description lies over it, says
// nothing about it: what was seen of the row waits for the next picture that reads it.
//
// A list too short to scroll is in sight whole, so its places after the last row are known to be empty (`PAST_END`). A row put in there joins the visit and ends nothing. A row taken out moves the rows below it up, which can
// look like a sale when some of them are covered; what a row taken out explains as well is never counted as a sale (`rowsMovedUp`).
//
// A row of the own shop is known through its counts (`Stack`): its stock is believed only to fall, so a count no higher than the row's newest one is the same row, sold from, and a part lists the row once, at the count it had
// first. Where the belief is wrong, because the player added to a stack of an open shop, the row is listed once too often (`Visit.unsure`).
//
// Sales are found by the places of the rows (`soldSince`, slot-sales.ts), from what each place surely showed last in the one visit to what it showed last in the next. The listed rows decide only against a record of an older
// LeafPeek that has no places (`compare`), and give an item's old price.
//
// The own shop's button "Open Store" says whether the shop is open or still being stocked, when nobody can buy. A visit being stocked (`Visit.stocking`) is kept in memory and has no record; only that the shop is being stocked
// is stored, so that the next visit of it is taken for its opening, however long after (`Visits.stocked`). Its record begins with the opening (`Visit.opens`), which forgets every row read before it: a count from then can be
// old, and would look like a sale. What the whole list had is known all the same where every page was followed (`Listed`), and then the record lists it. What is seen to be sold in the first part counts there, place by place
// (`Visit.watches`). While the button does not read, no rows are taken for a minute (`UNREAD`): the shop can be another one, being stocked. Then it is recorded all the same, or a covered button would leave a whole evening out.
//
// The database has one owner at a time. So nothing here asks what another LeafPeek saw of a shop meanwhile, as the version in Rust does (`Visit::before`, `Visit::shut`).
import type { ShopPage } from "@leafpeek/plugin-kit";
import type { Asks } from "./checks.js";
import { type Sold, soldText } from "./counts.js";
import { Keyed, compareTexts } from "./ordered.js";
import { type Picture, Waiting, changeOf, confirmed, filled, isNews, isPastEnd, placesOf, rowsMovedUp } from "./pictures.js";
import { type Look, type Row, type Sale, bundleOf, eachOf, itemsOf, kindOf, readIn, sameRow } from "./rows.js";
import { type Kind, type Sight, kindText, soldBetween } from "./slot-sales.js";
import type { Counted } from "./small.js";
import type { Spot } from "./spot.js";
import { isWholeStack } from "./stacks.js";
import { type Moment, Visit, countedRows } from "./visit.js";
import { countsFor } from "./worlds.js";

/** Seconds without the shop window that end a visit. But one picture without it ends none, however late the next one comes: that one may show it again. */
export const GONE = 2;
/** Seconds between rewrites of an open visit. */
export const WRITE_EVERY = 10;
/** Seconds within which the same shop seen again continues its visit. */
const JOIN = 60;
/** Seconds for which the own shop's rows wait for the button "Open Store" to read; then the shop is taken to be open. */
const UNREAD = 60;
/** Visits without a channel that are remembered, in case it is read later. */
const UNPLACED = 500;
/** A visit is continued, but not one that began this long ago, so looking in again and again does not make one endless visit. */
const LONGEST = 300;

/** A shop, by its seller and world. */
export interface Shop {
  readonly seller: string;
  readonly server: string | null;
}

const compareShops = (one: Shop, other: Shop): number =>
  compareTexts(one.seller, other.seller) || Number(one.server !== null) - Number(other.server !== null) || compareTexts(one.server ?? "", other.server ?? "");

const shopText = ({ seller, server }: Shop): string => JSON.stringify([seller, server]);

/** What is known beside the shop in a picture, each where it is known. */
export interface Context {
  readonly server: string | null;
  readonly channel: number | null;
  readonly map: string | null;
  /** The character's name. */
  readonly character: string | null;
}

/**
 * In which worlds a seller was seen before. It may not throw: it is asked in the middle of a picture, and the visits that the picture ended until then would never be given to be written. Where the store cannot say it, the answer
 * is none, and whoever asks the store remembers that it failed and writes what `see` gives all the same.
 */
export type KnownWorlds = (seller: string) => Iterable<string>;

/** A visit to write, and whether it has ended. */
export type ToWrite = readonly [visit: Visit, ended: boolean];

/** An empty text says as little as none. */
export const told = (text: string | null): string | null => text || null;

/** Whether a shop can be this visit's: a world that is not known can be any. */
export const isShop = ({ seller, server }: Shop, visit: Shop): boolean => seller === visit.seller && (server === visit.server || server === null || visit.server === null);

/** The visits cut into parts while open: the player's own shop, once the character's name says so. */
export const isOwnShop = (visit: Visit): boolean => visit.own() === true;

/** One picture with the shop in it. */
interface Given extends Moment {
  readonly look: Look;
  readonly context: Context;
}

const sameView = (one: Picture | null, other: Picture): boolean =>
  one !== null && one.length === other.length && one.every((row, at) => { const its = other[at] ?? null; return row && its ? sameRow(row, its) : row === its; });

/** The rows of a view. */
const rowsOf = (view: Picture): Counted<Row> => countedRows(view.filter((row) => row !== null && !isPastEnd(row)) as Row[]);

/** What the view has at the places that were read. */
const readOf = (view: Picture, read: Picture): Counted<Row> => rowsOf(view.filter((_, at) => read[at]));

/**
 * Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends.
 *
 * A shop seen again within `JOIN` seconds of the end of its visit continues that visit, so a visit split in two (its window hidden for a moment, or another shop looked at in between) is not compared with its own first half;
 * but only while the visit began less than `LONGEST` seconds ago, or a shop looked into every minute would never be compared. One being stocked goes on however old it is.
 *
 * A visit takes the world, its `server`, when it begins or when that becomes known, and keeps it. Neither learning nor losing it ends the visit; only another world does. It takes the channel in the same way, but a shop that
 * was out of sight takes what is known when it is seen again, also nothing: the player can have changed the channel meanwhile. A channel that is read later goes to the visits before it with `place`.
 */
export class Visits {
  /** Whether every visit is cut into parts while open, or none, as a test wants it. null: `isOwnShop` says it. */
  parted: boolean | null = null;
  #open: Visit | null = null;
  /** Each shop's last ended visit, as it had its world at its end. */
  readonly #ended = new Keyed<Shop, Visit>(shopText);
  /** The shops that were seen being stocked and not seen open since, however long ago. */
  readonly #stocked = new Keyed<Shop, null>(shopText);
  /** Those that began without a channel, the newest last. */
  #unplaced: Visit[] = [];
  /** When the picture was taken in which the open visit's shop was last seen, by LeafPeek's clock. */
  #shown: number | null = null;
  /** Since when it is out of sight, by the computer's. */
  #unseen: number | null = null;
  /** When the first picture without it was taken, by LeafPeek's. */
  #missing: number | null = null;

  /** @param asks `leafpeek` */
  constructor(readonly asks: Asks) {}

  get open(): Visit | null { return this.#open; }

  /** By their sellers, and of one seller's the one without a world first, as in Rust. */
  get stocked(): readonly Shop[] { return this.#stocked.keys().sort(compareShops); }

  /** The shops that the store has as being stocked when it is opened. */
  told(stocked: Iterable<Shop>): void { for (const { seller, server } of stocked) this.#stocked.set({ seller, server }, null); }

  /**
   * The shops that the store has as being stocked, known only now since it opened after shops were seen. The first visit of such a shop since then is no other than its opening, so what sold in it is not compared with the shop
   * before.
   *
   * @param waiting every visit that is not saved yet, the oldest first, also one that was written: after the kit's "over" such a one can be lost, while the note that its shop is being stocked is there again. Without it the next
   *   part would pass for the opening, and what sold in it would never be counted
   */
  toldLate(stocked: Iterable<Shop>, waiting: readonly Visit[]): void {
    const open = this.#open;
    for (const shop of stocked) {
      const visit = [...waiting, ...(open ? [open] : [])].find((one) => isShop(shop, one));
      if (!visit) this.told([shop]); // not seen since
      else if (visit.stocking || (visit === open && !visit.recorded)) {
        this.told([shop]); // not seen open
        if (visit.own() !== false) visit.stocking = true;
      } else if (!visit.opened) [visit.missed, visit.compared] = [true, false];
    }
  }

  #end(out: ToWrite[]): void {
    const visit = this.#open;
    if (!visit) return;
    this.#open = null;
    this.#ended.set({ seller: visit.seller, server: visit.server }, visit);
    out.push([visit, true]);
  }

  #rememberUnplaced(visit: Visit): void {
    if (visit.channel !== null) return;
    this.#unplaced.push(visit);
    if (this.#unplaced.length > UNPLACED) this.#unplaced.shift();
  }

  #begin(seller: string, { look, context, now, picture }: Given): Visit {
    const visit = Object.assign(new Visit(this.asks, seller, now), { title: look.title ?? "", server: context.server, channel: context.channel, map: context.map, player: context.character, began: picture });
    this.#open = visit;
    this.#rememberUnplaced(visit);
    return visit;
  }

  #opens(visit: Visit, now: number): void {
    visit.opens(now);
    this.#stocked.retain((shop) => !isShop(shop, visit));
  }

  /**
   * What the button "Open Store" says of the open visit, which can be another one afterwards; null while the picture's rows are not to be taken. One grey reading opens the shop, since grey and orange are never mixed up.
   * Orange in a recorded shop is another shop, and asked for twice, since it cuts a record.
   *
   * @param isNew whether the visit begins with this picture
   */
  #button(visit: Visit, given: Given, isNew: boolean, out: ToWrite[]): Visit | null {
    const { look, now } = given;
    if (visit.own() === false || look.button === "not asked") {
      // Another player's shop, or a LeafPeek that does not read the button
      [visit.stocking, visit.recorded] = [false, true];
      return visit;
    }
    if (isNew && this.stocked.some((shop) => isShop(shop, visit))) [visit.stocking, visit.recorded] = [true, false]; // it can only be the opening that was missed
    if (look.button === "open") {
      visit.unread = null;
      if (visit.stocking) this.#opens(visit, now);
      [visit.recorded, visit.orange] = [true, false];
    } else if (look.button === "stocking") {
      visit.unread = null;
      let its = visit;
      if (!isNew && visit.recorded) {
        if (!visit.orange) {
          visit.orange = true;
          return null;
        }
        // Its record stays as it is, and the new shop does not go on with it
        this.#end(out);
        its = this.#begin(visit.seller, given);
      }
      [its.stocking, its.recorded] = [true, false];
      this.told([its]);
      return its;
    } else if (visit.own() !== null || visit.stocking) {
      visit.unread ??= now;
      if (now - visit.unread < UNREAD) {
        visit.recorded &&= !isNew;
        return null;
      }
      if (visit.stocking) this.#opens(visit, now);
      visit.recorded = true;
    } // else it is most likely another player's
    return visit;
  }

  /** The key in `#ended` of the visit that this shop goes on with, if it is there: of the same seller, where both count for the same world, or both for none. */
  #again(shop: Shop, known: KnownWorlds): Shop {
    const { seller, server } = shop, others = this.#ended.keys().filter((other) => other.seller === seller && other.server !== server);
    if (others.length === 0 || this.#ended.has(shop)) return shop;
    const worlds = [...new Set([...known(seller), ...[...others, shop].flatMap((one) => one.server ?? [])])], its = countsFor(server, worlds);
    return others.find((other) => countsFor(other.server, worlds) === its) ?? shop;
  }

  /**
   * Gives the visits that began since the channel can last have changed the one that was read now, and says which they are. The others can no longer be told.
   *
   * @param since by LeafPeek's clock, as the event `whereabouts_changed` has it
   */
  place(server: string | null, channel: number, since: number): Visit[] {
    const found = this.#unplaced.filter((visit) => visit.channel === null && visit.began !== null && visit.began >= since && (visit.server === null || visit.server === server));
    this.#unplaced = [];
    for (const visit of found) visit.channel = channel;
    return found;
  }

  /** The last picture was sent again: the open visit's shop is still in view, and nothing new was read. */
  still({ now, picture }: Moment): void {
    if (!this.#open) return;
    this.#open.seen = now;
    this.#inSight(picture);
  }

  #inSight(picture: number | null): void { [this.#shown, this.#unseen, this.#missing] = [picture, null, null]; }

  /**
   * The visits to write now.
   *
   * @param look the shop, when its window is seen
   * @param moment `picture` is when the newest picture was taken, also one sent again, by which two are told apart: null when none comes, and then `GONE` alone ends a visit
   */
  see(look: Look | null, context: Context, moment: Moment, known: KnownWorlds): readonly ToWrite[] {
    const out: ToWrite[] = [], seller = look && told(look.seller);
    if (look && seller) this.#seeShop(seller, { look, context, ...moment }, known, out);
    else this.#seeNone(moment, out);
    return out;
  }

  /** A picture without the shop, or without its seller. */
  #seeNone({ now, picture }: Moment, out: ToWrite[]): void {
    if (!this.#open) return;
    this.#unseen ??= now;
    let isOver: boolean;
    if (picture !== null && picture === this.#shown) isOver = now - this.#unseen >= GONE; // no picture without it yet: one could not be taken, or these values are ahead of the time beside them
    else {
      this.#missing ??= picture;
      isOver = now - this.#open.seen >= GONE && (picture === null || picture !== this.#missing);
    }
    if (isOver) this.#end(out);
  }

  /** The visit that this shop goes on with, or a new one. */
  #visitOf(seller: string, given: Given, known: KnownWorlds): readonly [visit: Visit, isNew: boolean] {
    if (this.#open) return [this.#open, false];
    const { context, now } = given;
    this.#ended.retain((_, { seen, started, stocking }) => now - seen < JOIN && (stocking || now - started < LONGEST));
    const shop = this.#again({ seller, server: context.server }, known), again = this.#ended.get(shop);
    if (!again) return [this.#begin(seller, given), true];
    this.#ended.delete(shop);
    again.written = -Infinity; // written again at once, as open
    again.unread = null; // out of sight it can have been closed, so the button is waited for anew
    this.#open = again;
    return [again, false];
  }

  #seeShop(seller: string, given: Given, known: KnownWorlds, out: ToWrite[]): void {
    const { look, context, now, picture } = given, { server } = context;
    if (this.#open && (this.#open.seller !== seller || (this.#open.server !== null && server !== null && this.#open.server !== server))) this.#end(out); // another shop at once
    const isInSight = this.#open !== null && this.#unseen === null, [open, isNew] = this.#visitOf(seller, given, known);
    this.#inSight(picture);
    if (open.stocking && now - open.seen >= GONE) open.listed.forget(); // what was read before can have been changed meanwhile
    open.seen = now;
    open.player = told(context.character) ?? open.player;
    const taken = this.#button(open, given, isNew, out), visit = taken ?? open, read = countedRows(readIn(look));
    visit.follows(look);
    visit.taken = taken !== null;
    if (!taken) {
      visit.last = read; // by which the shop is known while its seller is covered
      return;
    }
    visit.title = told(look.title) ?? visit.title;
    if (!visit.server) visit.server = server;
    visit.channel = context.channel || (isInSight ? visit.channel : null);
    visit.map = told(context.map) ?? visit.map;
    const twice = read.common(visit.last); // the rows this picture and the one before both show
    visit.watches(look, now);
    if (visit.stocking) {
      // Not cut into parts, since nothing of it is compared
      visit.add(twice);
      visit.last = read;
      if (visit.written === -Infinity) {
        visit.written = now; // not its rows, only that the shop is being stocked
        out.push([visit, false]);
      }
      return;
    }
    if (!(this.parted ?? isOwnShop(visit))) {
      visit.add(read);
      visit.matchStacks(twice);
      this.#finish(visit, read, now, out);
      return;
    }
    visit.parted = true; // from now on only rows read alike in two pictures in a row are kept, those gathered before too
    const [its, rows] = look.firstRowVisible === true ? this.#atTop(visit, placesOf(look), now, out) : [visit, twice]; // not at the top (scrolled, or the scroll bar not read)
    its.matchStacks(rows);
    its.gather();
    this.#finish(its, read, now, out);
  }

  /** The end of a picture whose rows were taken into a recorded visit. */
  #finish(visit: Visit, read: Counted<Row>, now: number, out: ToWrite[]): void {
    visit.listStocked();
    visit.last = read;
    if (now - visit.written < WRITE_EVERY) return;
    visit.written = now;
    out.push([visit, false]);
  }

  /**
   * A picture of a visit cut into parts that shows the list's first row: the visit it belongs to and the rows to gather, which are the top view's rows at the places this picture read too, never the picture's own: what the view
   * keeps at a covered place may be an old count. A picture with news for the view (`isNews`) is held back until the next picture at the top agrees with it (`confirmed`). Then the view takes what both read; if that changes a
   * place the view held, the part is written as finished and the next part begins with the new view. A picture with no news drops what is held of the places that it reads (a misreading in one picture makes nothing); one with
   * news that does not confirm the held one is held in its place. A place that a picture does not read keeps what was last read there, and the next picture that reads it is compared with that, also when two pictures confirm
   * other places meanwhile. Each reading has its own time, so that a change has the time of the first reading of a row that changed, and not of one that never was confirmed.
   */
  #atTop(visit: Visit, picture: Picture, now: number, out: ToWrite[]): readonly [visit: Visit, rows: Counted<Row>] {
    const fits = (kept: Waiting | null): Waiting | null => (kept?.rows.length === picture.length ? kept : null);
    const earlier = fits(visit.earlier), again = earlier && earlier.at(picture), newer = fits(visit.held), held = newer && again ? newer.over(again) : newer ?? again;
    const agreed = held && confirmed(visit.top, held.rows, picture);
    // Not alike, or what is new was read in one of the two only
    if (!held || !agreed || sameView(visit.top, agreed)) return [visit, holdBack(visit, picture, now)];
    let view = agreed, found = changeOf(visit.top, view);
    const together = Waiting.of(picture, now).over(held), { top } = visit;
    if (top && found === "in place") {
      const several = visit.kinds().entries().filter(([, times]) => times > 1).map(([kind]) => kind);
      if (rowsMovedUp(top, together.rows, several)) {
        // Perhaps no sale at all: a row may have been taken out. But not if the places not read are as before: they decide it
        if (!rowsMovedUp(top, filled(together.rows, top), several)) {
          visit.earlier = earlier && earlier.without(together.rows, top);
          visit.held = together;
          return [visit, countedRows()];
        }
        found = "otherwise";
      }
    }
    const both: Picture = held.rows.slice(0, picture.length).map((old, at) => (old ? picture[at] ?? null : null));
    [visit.held, visit.earlier] = [null, null];
    if (!top || found === "same") {
      // Only places never read before are taken
      visit.earlier = together.over(earlier).without(both, view);
      visit.checks.together();
      visit.top = view;
      return [visit, readOf(view, both)];
    }
    const began = held.began(top, both);
    if (found === "otherwise") view = both; // the list itself changed: what the old view held at an unread place is not kept
    visit.seen = began; // the part lasted until the change was first seen
    visit.listStocked(); // with what this picture showed to be sold
    view = visit.counted(view);
    const end = view.findIndex((row) => row !== null && isPastEnd(row));
    const part = Object.assign(new Visit(this.asks, visit.seller, began), {
      title: visit.title, server: visit.server, channel: visit.channel, map: visit.map, seen: now, player: visit.player, compared: found === "in place", parted: true, checks: visit.checks.nextPart(), began: visit.began,
      unread: visit.unread, first: visit.first ?? visit.started, length: end < 0 ? null : end,
    });
    if (found === "otherwise") part.checks.partFrom(visit.checks, began, visit.opened);
    if (visit.opened) part.checks.hold([...visit.places().values()].flatMap(([spot, row, isCounted]) => (isCounted && row ? [[spot, row] as const] : [])));
    // The change is the next part's: this one ends with the view that it had, and the next begins with the new one. The checks take in this picture only later
    if (!visit.checks.topGone) {
      // Else the pages after it are newer than the view, and the two do not go together
      const stood = visit.opened && found === "otherwise" ? view : top;
      const rows = stood.flatMap((row, at): (readonly [Spot, Row])[] => (row && !isPastEnd(row) ? [[{ page: "top", row: at }, row]] : []));
      visit.checks.hold(rows);
      part.checks.hold(rows);
    }
    part.checks.topNow(view.filter((row) => !row || !isPastEnd(row)), found === "in place");
    part.checks.together();
    if (visit.checks.many && visit.checks.pages === 1) visit.checks.pages = null; // the one page is the next part's; this one had more rows, and nobody may take its six for the whole list
    if (!visit.certain) visit.checks.before(visit.rows, began); // else what sold in it is listed as sold, and counted there
    part.top = view;
    out.push([visit, true]);
    this.#rememberUnplaced(part);
    this.#open = part;
    return [part, rowsOf(view)];
  }
}

/** After a picture at the top that confirms nothing: what is held from now on, and the rows to gather. */
function holdBack(visit: Visit, picture: Picture, now: number): Counted<Row> {
  const { held, earlier, top } = visit, read = Waiting.of(picture, now);
  [visit.held, visit.earlier] = [null, null];
  if (!top) {
    visit.held = read; // with no view, everything is news
    return countedRows();
  }
  // The newer one last, whose readings count
  let waiting: Waiting | null = null;
  for (const kept of [earlier, held]) if (kept && kept.rows.length === top.length && top.length === picture.length) waiting = kept.over(waiting);
  if (isNews(top, picture)) {
    visit.earlier = waiting && waiting.without(picture, top);
    visit.held = read;
    return countedRows();
  }
  if (!picture.includes(null)) visit.checks.together();
  const together = read.over(waiting);
  visit.held = isNews(top, together.rows) ? together : null;
  return readOf(top, picture);
}

/** Whether a row is of this item at this price for one. */
const isOf = (row: Row, { name, each }: Sold): boolean => row.name === name && eachOf(row) === each;

const sum = (numbers: readonly number[]): number => numbers.reduce((all, one) => all + one, 0);

export const stockOf = (rows: Counted<Row>, one: Sold): number => sum(rows.entries().filter(([row]) => !row.sold && isOf(row, one)).map(([row, times]) => itemsOf(row) * times));

/** The rows seen of an item at a price, sold ones too: a stack that sold out is still seen. With `sold`, only the rows shown sold or only those for sale. */
const stacksOf = (rows: Counted<Row>, one: Sold, sold: boolean | null = null): number => sum(rows.entries().filter(([row]) => isOf(row, one) && (sold === null || row.sold === sold)).map(([, times]) => times));

/**
 * The items of the rows of an item at a price that were seen for sale before and are seen sold now.
 *
 * A row shown sold now matches one seen for sale before only while there are rows seen for sale before that are not seen for sale now; a sold row the previous visit never saw for sale (it did not scroll to it, or saw it sold
 * already) is no sale. Of the rows newly shown sold, the ones with the fewest items are counted, so as not to count more than was sold.
 */
function newlySold(previous: Counted<Row>, now: Counted<Row>, one: Sold): number {
  const more = (sold: boolean, its: Counted<Row>, other: Counted<Row>): number => stacksOf(its, one, sold) - stacksOf(other, one, sold);
  const rows = Math.min(more(true, now, previous), more(false, previous, now));
  const sold = now.entries().filter(([row]) => row.sold && isOf(row, one));
  const items = sold.flatMap(([row, times]) => Array<number>(Math.max(times - previous.count(row), 0)).fill(Math.max(itemsOf(row), bundleOf(row))));
  return sum(items.sort((less, other) => less - other).slice(0, Math.max(rows, 0)));
}

/** What the store has of a visit, for the comparison with a later one. */
export interface VisitRecord {
  /** As listed. */
  readonly rows: Counted<Row>;
  /** Without places where the scroll bar never read. */
  readonly sight: Sight;
  /** Whether its sales were found by the places. An older LeafPeek's were not. */
  readonly byPlaces: boolean;
}

const compareSold = (one: Sold, other: Sold): number => compareTexts(one.name, other.name) || one.each - other.each;

/**
 * The sales since an earlier visit of the shop: what surely sold at the places that both saw (slot-sales.ts). A record of an older LeafPeek that has no places is compared by its rows (`compare`). A visit that knows no place,
 * now or then, says nothing: the rows of a visit keep the first count of a stack, and would find once more what the places found already.
 */
export function soldSince(before: VisitRecord | null, visit: Visit): Sale[] {
  if (!before || visit.missed) return [];
  const doubtful: ReadonlySet<ShopPage> = before.byPlaces ? visit.checks.doubtful(before.sight) : new Set(), sight = visit.sight(doubtful);
  if (sight.places.size === 0) return [];
  if (!before.byPlaces && before.sight.places.size === 0) return visit.compared ? compare(before.rows, visit.rows, visit.unsure).sales : [];
  const { length } = visit, places = new Map([...sight.places].map(([number, place]) => [number, length !== null && number > length ? null : place]));
  const rows = new Keyed<Kind, Row>(kindText, [...visit.places().values()].flatMap(([, row]) => (row ? [[kindOf(row), row] as const] : [])));
  const found = new Keyed<Sold, Sale>(soldText);
  for (const [kind, count] of soldBetween(before.sight, { places, pages: sight.pages })) {
    const row = rows.get(kind);
    if (!row) continue;
    const one = { name: row.name, each: eachOf(row) }, items = isWholeStack(row.id) ? count : count * row.perBundle;
    found.set(one, { ...one, id: row.id, category: row.category, items: items + (found.get(one)?.items ?? 0), time: null });
  }
  return found.values().sort(compareSold);
}

/** What `compare` found. */
export interface Compared {
  readonly sales: Sale[];
  /** The old price for one of each item whose price changed, by its name and new price. */
  readonly was: Keyed<Sold, number>;
}

/**
 * The sales since the shop's previous finished visit, and the old price for one of an item whose price changed.
 *
 * A sale is a row seen for sale before and shown sold now, or a drop in an item's stock at a price that is still there; the larger of the two, since a stack seen selling out is both. Both are counted only when at least as many
 * of the item's rows at that price were seen as before (sold ones included): rows are known by what they show, not where they are in the list, so this is the belief that the two visits saw the same rows. A visit that did not
 * scroll to a stack would otherwise count it as sold. The belief is wrong when each visit missed a different row of the item at that price and they saw as many: then a sale can still be counted that did not happen. An item is
 * not compared either where the previous visit is the own shop's first part since its opening and did not see all its rows, which it then lists 0 times (`Visit.listStocked`). An item at a new price is not compared, so a drop
 * hidden by a price change is missed. Nor is an item of which a part of the own shop's visit is `unsure` how many rows it has.
 *
 * @param unsure as `Visit.unsure`
 */
export function compare(previous: Counted<Row> | null, now: Counted<Row>, unsure: readonly Sold[]): Compared {
  const then = previous ?? countedRows(), sales: Sale[] = [], was = new Keyed<Sold, number>(soldText);
  const priced = new Keyed<Sold, null>(soldText, now.keys().map((row) => [{ name: row.name, each: eachOf(row) }, null]));
  for (const one of priced.keys().sort(compareSold)) {
    const before = then.keys().filter(({ name }) => name === one.name).map(eachOf);
    const isUnsure = (): boolean => unsure.some(({ name, each }) => name === one.name && each === one.each) || then.entries().some(([row, times]) => times === 0 && isOf(row, one));
    let items = 0;
    if (before.includes(one.each) && !isUnsure() && stacksOf(now, one) >= stacksOf(then, one)) items = Math.max(newlySold(then, now, one), stockOf(then, one) - stockOf(now, one));
    else if (before.length > 0 && !now.keys().some((row) => row.name === one.name && before.includes(eachOf(row)))) was.set(one, Math.min(...before));
    const first = now.keys().find((row) => isOf(row, one));
    if (first && items > 0) sales.push({ ...one, id: first.id, category: first.category, items, time: null });
  }
  return { sales, was };
}
