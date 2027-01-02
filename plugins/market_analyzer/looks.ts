// The shops of other players whose seller's name does not read: what their rows cost is kept without a name. After rust/market/src/looks.rs.
//
// A look is one such shop window for as long as it stays in sight under one title. It is no visit, since nothing tells for certain which visits are of one shop: no sale is found by it, and nothing of it ever goes to a seller.
// In the prices, looks with one title are one shop, and give way to a seller with that title.
//
// The player's own shop can have its name covered as well, and its button "Open Store" too. So a row counts only from a picture that shows "BUY ITEM" beside it, the button that only another player's shop has. A picture before
// or after says nothing: the own shop can have stood there. After the own shop no look begins until the shop was out of sight.
import { type Look, type Row, pageIn, readIn, sameRow } from "./rows.js";
import { type Page, samePage } from "./stocking.js";
import { type Moment, countedRows, own } from "./visit.js";
import { type Context, WRITE_EVERY, told } from "./visits.js";

/** Seconds after which a look is written first. One that ends before with a seller's name is not kept: the name was only covered for a moment. */
const FIRST = 2;

/** One look. It goes on changing while it is open, also while it waits to be written. */
export class OneLook {
  server: string | null = null;
  channel: number | null = null;
  map: string | null = null;
  /** By the computer's clock, as `seen`. */
  started: number;
  seen: number;
  /** Each kind of row, as many times as most seen in one picture with "BUY ITEM". */
  readonly rows = countedRows();
  /** Its record in the store, once written. */
  number: number | null = null;
  /** Seconds since it began, by the pictures' own time: the computer's clock can be set back meanwhile. */
  age = 0;
  /** And since it was last given to be written. */
  unwritten = Infinity;

  /** @param now by the computer's clock */
  constructor(readonly title: string, now: number) {
    this.started = now;
    this.seen = now;
  }
}

/** Turns what is seen, picture by picture, into looks to write. */
export class Looks {
  #open: OneLook | null = null;
  /** The player's own shop was seen since the shop was last out of sight. */
  #isOwn = false;
  /** When the newest picture that was taken in was taken, by LeafPeek's clock. */
  #taken: number | null = null;
  /** The computer's clock, when the last one was taken in. */
  #now = 0;
  /** The page of the shop's list in sight, and the row last read at each of its places: one that is covered for a moment is still there. */
  #page: Page | null = null;
  #rows: readonly (Row | null)[] = [];
  /** Whether the open look has all of these. A page on which none was read yet leaves it as it was. */
  #allInSight = false;

  /**
   * Whether the shop in sight is a look that the store has, with the rows in sight: a page of its list that never showed "BUY ITEM" is not in it. It goes by the rows and not by the button, which the mouse hides now and then, so
   * that what the panel says of it does not come and go.
   */
  get isRecorded(): boolean { return this.#allInSight && this.#open !== null && this.#open.number !== null; }

  /** The open look's title, also while it does not read. */
  get title(): string | null { return this.#open?.title ?? null; }

  /**
   * The look to write now, if one is. The same picture again changes nothing, and neither does an older one: the core's state can still have the time of the picture before the one that a shop was read in.
   *
   * @param look the shop, when its window is seen
   */
  see(look: Look | null, context: Context, { now, picture }: Moment): OneLook | null {
    const before = this.#taken;
    if (picture !== null && before !== null && picture <= before) return null;
    // Without pictures' times a clock that was set back counts as no time
    const passed = Math.max(picture !== null && before !== null ? picture - before : now - this.#now, 0);
    [this.#taken, this.#now] = [picture ?? before, now];
    const open = this.#open;
    if (open) [open.age, open.unwritten] = [open.age + passed, open.unwritten + passed];
    if (!look) {
      // Where no picture comes, nobody knows what stood there meanwhile
      this.#isOwn &&= picture === null;
      return this.end();
    }
    const seller = told(look.seller);
    if (look.button === "open" || look.button === "stocking" || own(seller, context.character) === true) {
      this.#isOwn = true;
      return this.end();
    }
    if (seller !== null) {
      const ended = this.end();
      return open && open.age < FIRST ? null : ended;
    }
    const title = told(look.title);
    if (title === null || this.#isOwn) {
      this.#compare(look);
      return null; // one whose title does not read adds nothing, and ends nothing
    }
    const server = told(context.server);
    const isAnother = open !== null && (open.title !== title || (open.server !== null && server !== null && open.server !== server));
    const ended = isAnother ? this.end() : null;
    const its = (this.#open ??= new OneLook(title, now));
    its.seen = now;
    its.server ??= server;
    its.channel = context.channel || its.channel;
    its.map = told(context.map) ?? its.map;
    if (look.buyItem) for (const [row, times] of countedRows(readIn(look)).entries()) its.rows.atLeast(row, times);
    const isDue = its.rows.size > 0 && its.age >= FIRST && its.unwritten >= WRITE_EVERY;
    if (isDue) its.unwritten = 0;
    this.#compare(look);
    return ended ?? (isDue ? its : null);
  }

  /** Whether the open look has the rows in sight. */
  #compare(look: Look): void {
    const page = pageIn(look), { rows } = look;
    const isTurned = page !== null && this.#page !== null && !samePage(this.#page, page);
    const isOther = (row: Row | null, at: number): boolean => { const before = this.#rows[at]; return !!row && !!before && !sameRow(row, before); };
    const kept = isTurned || rows.length !== this.#rows.length || rows.some(isOther) ? [] : this.#rows;
    this.#page = page ?? this.#page;
    this.#rows = rows.map((row, at) => row ?? kept[at] ?? null);
    const read = this.#rows.filter((row) => row !== null), open = this.#open;
    if (read.length > 0) this.#allInSight = open !== null && read.every((row) => open.rows.count(row) > 0);
  }

  /** Ends the open look, and gives it when there is something to write. */
  end(): OneLook | null {
    const open = this.#open;
    [this.#page, this.#rows, this.#open] = [null, [], null];
    return open && open.rows.size > 0 ? open : null;
  }
}
