// The rules are those of rust/helpers/src/remembered.rs, and rust/books/helpers.jsonl holds both to the same answers.
import type { State } from "../messages.js";
import type { EquipmentNumbers, PlayerShop, PlayerShopRow } from "../values.js";
import { ANSWERS } from "../fields.js";
import { options } from "../words.js";
import { aState, equal, lookedAtFor, shopInSight, valueFor } from "./common.js";
import { type ReadRows, type ShopPage, ShopSlots, counted, differ, readRows, shownPage } from "./shop-slots.js";
import { SHOP_WINDOW, hoveredPoints } from "./shop-window.js";

const HELPER = "RememberedShop";
/** Seconds without the shop, and two pictures, after which it is closed. */
const GONE = 2;
/** Seconds since a page was last read for which one row that agrees brings back all of it. */
const TRUSTED = 60;
const { rows: ROWS, firstRow: FIRST_ROW, pitch: PITCH } = SHOP_WINDOW;

/** One place of the shop's list, as it can be shown now. */
export interface RememberedRow {
  /** The row as it was read; null where nothing is known of it. */
  entry: PlayerShopRow | null;
  /** When it was last read, on the clock of a state's `time`. */
  readAt: number | null;
  /** Since when it is covered, on the same clock; null while it is read. */
  coveredSince: number | null;
  /** Whether its page was left, or can have been, since it was read. */
  left: boolean;
  /** Whether the scroll bar said which page it is on. Else only the rows beside it did. */
  byBar: boolean;
  /** It is not read now, but was before. Show it so that the player sees that it is old. */
  remembered: boolean;
}

interface Kept {
  readonly kind: string;
  readonly entry: PlayerShopRow;
  readonly readAt: number;
  since: number | null;
  readonly left: boolean;
  /** The same object for the rows that began to wait together. */
  readonly batch: object | null;
  /** Whether its page was left again since: the bar must name the page then. */
  older: boolean;
  /** Whether the seller was read with it: else it can be another shop's with the same title. */
  readonly sure: boolean;
  readonly byBar: boolean;
}

/** What one picture shows of the shop. */
interface Picture {
  /** `ROWS` at most. */
  rows: readonly (PlayerShopRow | null)[];
  read: ReadRows;
  seller: string | null;
  title: string | null;
  /** The page that the bar names; null when it does not read. */
  bar: ShopPage | null;
  /** When it was read. */
  looked: number;
}

/** What is known of one page of the list. */
class Sheet {
  /** Certain to stand there while the page is not left. */
  rows = new Map<number, Kept>();
  /** From before it was left: hidden until a row agrees. */
  waiting = new Map<number, Kept>();
  /** Its rows are no more than this. */
  length: number = ROWS;

  /** `name`: null until the bar reads together with one of its rows. */
  constructor(public name: ShopPage | null) {}

  /** Another one with the same rows. Each row is made anew, since `cover` and `leave` change it in place; what it holds, its batch too, is never changed and stays the same object. */
  copy(): Sheet {
    const [other, anew] = [new Sheet(this.name), (rows: Map<number, Kept>) => new Map([...rows].map(([place, kept]) => [place, { ...kept }]))];
    other.rows = anew(this.rows);
    other.waiting = anew(this.waiting);
    other.length = this.length;
    return other;
  }

  /** What is known of this place: the certain row before the one that waits. */
  at(place: number): Kept | undefined {
    return this.rows.get(place) ?? this.waiting.get(place);
  }

  /** All that is known, one row for each place. */
  all(): [place: number, kept: Kept][] {
    return [...new Map([...this.waiting, ...this.rows])];
  }

  /** The places that read as before. Rows from before the page was last left (`older`) count only where the bar names it: they are no sign of which page it is. */
  agree(read: ReadRows, older: boolean): Set<number> {
    return new Set([...read].filter(([place, kind]) => {
      const kept = this.at(place);
      return kept?.kind === kind && (older || !kept.older);
    }).map(([place]) => place));
  }

  agrees(read: ReadRows): boolean {
    return this.agree(read, false).size > 0;
  }

  /** Whether a row that no other of the page is like agrees. */
  clear(read: ReadRows): boolean {
    const kinds = counted(this.all().map(([, { kind }]) => kind));
    return [...this.agree(read, false)].some((place) => kinds.get(read.get(place) ?? "") === 1);
  }

  /** Whether this list cannot be the page as it was: another row in a place, one past its end, or its end before a row it had. */
  differs(read: ReadRows, places: number): boolean {
    return [...read].some(([place, kind]) => place >= this.length || (this.at(place)?.kind ?? kind) !== kind) || this.all().some(([place]) => place >= places);
  }

  /** Makes its rows wait, as a batch of their own. Those that waited already wait on, but for those that can be another shop's. */
  leave(): void {
    if (this.rows.size === 0) return;
    const batch = {};
    for (const [place, kept] of this.waiting) {
      if (kept.sure) kept.older = true;
      else this.waiting.delete(place);
    }
    for (const [place, kept] of this.rows) this.waiting.set(place, { ...kept, left: true, batch });
    this.rows = new Map();
  }

  /** The places of the rows that wait and that what is read there now brings back. The caller has seen to it that no row differs. */
  spokenFor(read: ReadRows, looked: number, bar: boolean): Set<number> {
    const agreed = new Set([...this.agree(read, bar)].filter((place) => this.waiting.has(place)));
    const back = new Set<number>();
    for (const batch of new Set([...agreed].map((place) => this.waiting.get(place)?.batch))) {
      const its = [...this.waiting].filter(([, kept]) => kept.batch === batch);
      const isNew = looked - Math.max(...its.map(([, { readAt }]) => readAt)) <= TRUSTED;
      const last = Math.max(...its.map(([place]) => place).filter((place) => agreed.has(place)));
      for (const [place] of its) if (isNew || place <= last) back.add(place);
    }
    return back;
  }

  /** Takes in what is read there now, and brings back the rows that it speaks for. */
  take({ rows, read, bar, looked }: Picture, sure: boolean): void {
    for (const place of this.spokenFor(read, looked, bar !== null)) {
      const kept = this.waiting.get(place);
      this.waiting.delete(place);
      // Where one is certain already, it was read since, and what waited is older
      if (kept && !this.rows.has(place)) this.rows.set(place, { ...kept, older: false });
    }
    for (const [place, kind] of read) {
      const entry = rows[place];
      if (!entry) continue;
      const before = this.rows.get(place);
      const byBar = bar !== null || (before !== undefined && before.byBar && equal(before.entry, entry));
      this.rows.set(place, { kind, entry, readAt: looked, since: null, left: false, batch: null, older: false, sure, byBar });
    }
    this.length = Math.min(this.length, rows.length);
  }

  /** Notes since when each row that `read` does not have is not read. */
  cover(read: ReadRows, now: number): void {
    for (const [place, kept] of [...this.rows, ...this.waiting]) if (!read.has(place)) kept.since ??= now;
  }
}

const NOTHING_READ: ReadRows = new Map();

/** What the description last told: the picture's certain page and the item named, the page over which that description opened, and in how many pictures of it since. */
interface Told {
  page: ShopPage | null;
  item: string | null;
  over: ShopPage | null;
  times: number;
}
const NOTHING_TOLD: Told = { page: null, item: null, over: null, times: 0 };

/** The item under the mouse in a picture, and the places of the list that the mouse can be on. */
interface Hovered {
  item: string | null;
  places: Set<number>;
}

/** The name, without the dots with which the game shortens it; null for a whole one. */
const stemOf = (name: string): string | null => (name.endsWith("...") ? name.slice(0, -3) : null);

/** Whether a row's name, whole or shortened by the game, is this one. */
function isNamed({ entry }: Kept, name: string): boolean {
  const stem = stemOf(entry.name);
  return entry.name === name || (stem !== null && name.startsWith(stem));
}

/**
 * The rows of the player's shop that is open, with those that were read before and that the mouse or a description covers now. **For showing only:** what you store, count or compare
 * must come from `player_shop` itself, since a covered row can have changed. In doubt nothing old is shown. Give it every state, also those without a shop.
 */
export class RememberedShop {
  readonly #isItem: (name: string) => boolean;
  #rows: RememberedRow[] = [];
  #page: ShopPage | null = null;
  #underMouse: number | null = null;
  #movedFrom: number | null = null;
  /** Says when the bar shows another list; it is given only what is certain. */
  #slots = new ShopSlots();
  /** When the shop last taken in was read. */
  #looked: number | null = null;
  /** When the shop was last in sight, and that picture's time. */
  #last: number | null = null;
  #shown: number | null = null;
  /** The first state without it: its time, and its picture's. */
  #gone: { since: number; first: number | null } | null = null;
  #seller: string | null = null;
  #title: string | null = null;
  #told = NOTHING_TOLD;
  #pointed: (Hovered & { readAt: number }) | null = null;
  /** The pages known, by their names. One without a name is here only after `movedFrom` left it alone. */
  #pages = new Map<ShopPage | null, Sheet>();
  /** The last one whose name is not known. */
  #loose: Sheet | null = null;
  /** The page last certain. */
  #now: Sheet | null = null;
  /** Whether nothing says that it was left since. */
  #stayed = false;

  /**
   * `isItem`: whether an item has this name. With it a row is forgotten as soon as a description opens over its place that names another item: the row was sold, and the list moved up.
   * Without it such a row stays until its place is read again.
   */
  constructor(given: { isItem?: (name: string) => boolean } = {}) {
    options(given, ["isItem"], "new RememberedShop", "{ isItem: (name) => … }");
    const { isItem = () => false } = given;
    if (typeof isItem !== "function") throw new TypeError("the isItem of a RememberedShop has to be a function: { isItem: (name) => leafpeek.items.allNamed(name).length > 0 }");
    this.#isItem = isItem;
  }

  /** The places of the list as they can be shown now, from the top. */
  get rows(): readonly RememberedRow[] { return this.#rows; }
  /** Which page is in sight; null while not known. */
  get page(): ShopPage | null { return this.#page; }
  /** How many pages the shop has; null while not known. */
  get pages(): number | null { return this.#slots.pages; }
  /** The place in `rows` whose description is open, where that is certain. Else null. */
  get underMouse(): number | null { return this.#underMouse; }
  /** The first place whose remembered row the description took away in the last picture, or null: what else you remember of the list is old from there on too. */
  get movedFrom(): number | null { return this.#movedFrom; }

  /** Another one that knows the same. What either is given from then on changes nothing in the other. For a plugin with `every_picture`: give a copy the picture between two looks, and throw it away. */
  copy(): RememberedShop {
    const other = new RememberedShop({ isItem: this.#isItem });
    // The same page can be one of `#pages`, `#loose` and `#now`, and is then one in the copy too
    const sheets = new Map<Sheet, Sheet>();
    const copied = (sheet: Sheet): Sheet => {
      const made = sheets.get(sheet) ?? sheet.copy();
      sheets.set(sheet, made);
      return made;
    };
    other.#pages = new Map([...this.#pages].map(([name, sheet]) => [name, copied(sheet)]));
    other.#loose = this.#loose && copied(this.#loose);
    other.#now = this.#now && copied(this.#now);
    other.#stayed = this.#stayed;
    other.#slots = this.#slots.copy();
    // All of these are put in the place of the one before, and never changed themselves
    other.#rows = this.#rows;
    other.#page = this.#page;
    other.#underMouse = this.#underMouse;
    other.#movedFrom = this.#movedFrom;
    other.#looked = this.#looked;
    other.#last = this.#last;
    other.#shown = this.#shown;
    other.#gone = this.#gone;
    other.#seller = this.#seller;
    other.#title = this.#title;
    other.#told = this.#told;
    other.#pointed = this.#pointed;
    return other;
  }

  /** Forgets the shop. */
  forget(): void {
    this.#beginAnew();
    this.#seller = null;
    this.#title = null;
    this.#page = null;
    this.#rows = [];
    this.#underMouse = null;
    this.#movedFrom = null;
    this.#told = NOTHING_TOLD;
    this.#pointed = null;
  }

  #beginAnew(): void {
    this.#pages.clear();
    this.#loose = null;
    this.#now = null;
    this.#stayed = false;
    this.#slots.forget();
  }

  /** The pages known, with the one without a name. */
  #every(): Sheet[] {
    return [...this.#pages.values(), ...(this.#loose ? [this.#loose] : [])];
  }

  /** Takes in a state. */
  follow(state: State): void {
    const { time: now } = aState(state, "RememberedShop.follow");
    const picture = state.picture_time ?? null;
    const [shop, looked] = [shopInSight(HELPER, state), lookedAtFor(HELPER, state, "player_shop")];
    if (shop && looked !== null) {
      if (this.#last !== null && now - this.#last > GONE) {
        this.#stayed = false; // nobody told it what was in sight meanwhile
        this.#pointed = null;
      }
      const isNew = this.#looked !== looked;
      // Else no picture comes, and the values are the last one's
      if (isNew || picture !== null) {
        if (isNew || this.#last === null) {
          if (this.#gone) {
            if (this.#gone.first === null && this.#last !== null && now - this.#last >= GONE) this.forget(); // after a pause: no picture says that the shop stayed
            this.#stayed = false;
          }
          this.#looked = looked;
          this.#take(shop, looked, state);
        }
        this.#last = now;
        this.#shown = picture;
        this.#gone = null;
        return;
      }
    }
    if (this.#last === null) return;
    this.#pointed = null;
    if (!this.#gone || (picture !== null && (this.#gone.first === null || this.#gone.first === this.#shown))) {
      this.#cover(NOTHING_READ, now, null);
      this.#gone = { since: this.#gone?.since ?? now, first: picture };
    }
    const { since, first } = this.#gone;
    const isOver = picture !== null && picture === this.#shown
      ? now - since >= GONE // no picture without the shop yet
      : now - this.#last >= GONE && (picture === null || picture !== first);
    if (isOver) {
      this.forget();
      this.#last = null;
      this.#gone = null;
    }
  }

  /** Notes since when each row is not read. `page` is the one that `read` is of. */
  #cover(read: ReadRows, now: number, page: Sheet | null): void {
    for (const sheet of this.#every()) sheet.cover(sheet === page ? read : NOTHING_READ, now);
  }

  // One picture

  #take(shop: PlayerShop, looked: number, state: State): void {
    const rows = shop.rows.slice(0, ROWS);
    const read = readRows(rows);
    const now: Picture = { rows, read, seller: shop.seller || null, title: shop.title || null, bar: shownPage(shop), looked };
    const learns = this.#sameShop(now);
    const hovered = this.#hovered(state, looked);
    let page: Sheet | null = null;
    /** Of which page the rows can be shown, and which of those that wait; null there for its certain rows. */
    let showing: { sheet: Sheet; waiting: Set<number> | null } | null = null;
    if (learns) {
      page = now.bar === null ? this.#byRows(now) : this.#byBar(now.bar, shop, now);
      if (!page && read.size === 0 && now.bar === null && now.seller !== null && this.#isUnderMouse(hovered)) page = this.#now;
      if (page && (now.seller !== null || page.agrees(read))) showing = { sheet: page, waiting: null };
    } else if (now.title !== null && now.title === this.#title) {
      page = now.bar === null ? this.#only(read, ROWS) : (this.#pages.get(now.bar) ?? null);
      if (page && (!page.agrees(read) || page.differs(read, rows.length))) page = null;
      if (page) {
        page.leave();
        showing = { sheet: page, waiting: page.spokenFor(read, looked, false) };
      }
    }
    this.#hear(hovered, learns ? (showing?.sheet ?? null) : null, now, shop);
    const from = this.#movedFrom;
    if (from !== null && page) {
      for (const kept of [page.rows, page.waiting]) for (const place of kept.keys()) if (place >= from && !read.has(place)) kept.delete(place);
      this.#pages = new Map([[page.name, page]]);
      this.#loose = null;
    }
    if (now.seller === null) this.#stayed = false; // the next picture can be of another shop with the same title
    this.#cover(read, state.time, learns ? page : null);
    this.#page = showing ? showing.sheet.name : (now.bar ?? this.#likely(read, rows.length));
    this.#rows = rows.slice(0, showing?.sheet.length ?? rows.length).map((entry, place) => ANSWERS.row.alone(((): RememberedRow => {
      if (entry) return { entry, readAt: looked, coveredSince: null, left: false, byBar: now.bar !== null, remembered: false };
      const kept = !showing ? undefined : !showing.waiting ? showing.sheet.rows.get(place) : showing.waiting.has(place) ? showing.sheet.waiting.get(place) : undefined;
      if (!kept) return { entry: null, readAt: null, coveredSince: null, left: false, byBar: false, remembered: false };
      return { entry: kept.entry, readAt: kept.readAt, coveredSince: kept.since, left: kept.left, byBar: kept.byBar, remembered: kept.since !== null };
    })()));
  }

  /** Whether the picture is certainly of the shop remembered, or of the first one. Another one makes it forget. */
  #sameShop({ seller, title, read }: Picture): boolean {
    if (differ(this.#seller, seller) || differ(this.#title, title)) this.forget();
    else if (this.#seller !== null && seller === null) return false;
    else if (this.#seller === null && this.#title !== null) {
      if (seller === null && title === null) return false;
      // Its seller never read, and nothing says that this is the same one
      if (seller !== null && (title === null || !this.#every().some((sheet) => sheet.agrees(read)))) this.forget();
    }
    this.#seller = seller ?? this.#seller;
    this.#title = title ?? this.#title;
    return this.#seller !== null || this.#title !== null;
  }

  #byBar(bar: ShopPage, shop: PlayerShop, now: Picture): Sheet {
    const { rows, read } = now;
    const fits = (sheet: Sheet): boolean => sheet.agrees(read) && !sheet.differs(read, rows.length);
    // Covered empty places look like more rows
    const given = { ...shop, rows: Array.from({ length: ROWS }, (_, place) => rows[place] ?? null), seller: null, title: null };
    const { number } = this.#slots;
    let page = this.#pages.get(bar) ?? null;
    let before = this.#now;
    const loose = this.#loose;
    this.#slots.take(given);
    if (this.#slots.number !== number || page?.differs(read, rows.length)) {
      this.#beginAnew();
      this.#slots.take(given);
      page = null;
    }
    this.#loose = null;
    if (loose && fits(loose)) {
      const into = page;
      if (!into) {
        loose.name = bar;
        page = loose;
      } else if (loose.all().some(([place, { kind }]) => (into.at(place)?.kind ?? kind) !== kind)) {
        page = null; // one of the two is of another page, or of the list as it was
      } else {
        if (!(before === loose && this.#stayed)) loose.leave();
        into.leave();
        into.waiting = new Map([...[...into.waiting].filter(([place]) => !loose.at(place)), ...loose.waiting]);
        into.rows = loose.rows;
        into.length = Math.min(into.length, loose.length);
        before = into;
        this.#stayed = true;
      }
    }
    if (!page) page = new Sheet(bar);
    else if (!(before === page && this.#stayed)) page.leave();
    this.#pages.set(bar, page);
    return this.#stay(page, now);
  }

  #stay(page: Sheet, now: Picture): Sheet {
    page.take(now, this.#seller !== null);
    this.#now = page;
    this.#stayed = true;
    return page;
  }

  #fitting(read: ReadRows, places: number): Sheet[] {
    return this.#every().filter((sheet) => sheet.agrees(read) && !sheet.differs(read, places));
  }

  /** The only page that these rows fit, where one of them has no other like it on it. */
  #only(read: ReadRows, places: number): Sheet | null {
    const [first, ...others] = this.#fitting(read, places);
    return first && others.length === 0 && first.clear(read) ? first : null;
  }

  #byRows(now: Picture): Sheet | null {
    const { read, rows } = now;
    if (read.size === 0) return null;
    let page = this.#only(read, rows.length);
    if (page) {
      if (this.#loose !== page) this.#loose = null;
    } else if (this.#fitting(read, rows.length).length > 0) {
      this.#stayed = false; // it can be another page
      return null;
    } else {
      page = new Sheet(null);
      this.#loose = page;
    }
    if (!(this.#now === page && this.#stayed)) page.leave();
    return this.#stay(page, now);
  }

  /** In doubt, for the numbers of the rows that are read now: the last page while each of them was read there before, as `ShopSlots` has it. */
  #likely(read: ReadRows, places: number): ShopPage | null {
    const sheet = this.#now;
    return sheet && read.size > 0 && sheet.agree(read, false).size === read.size && !sheet.differs(read, places) ? sheet.name : null;
  }

  // The description that is open

  /** Works out `underMouse` and `movedFrom`. `sheet` is the page in sight, null where that is not certain. */
  #hear({ item, places }: Hovered, sheet: Sheet | null, now: Picture, shop: PlayerShop): void {
    const before = this.#told;
    const page = sheet?.name ?? null;
    const certain = item !== null && page !== null;
    let [over, times] = [page, 0];
    if (item !== before.item) {
      // A page turned under the mouse leaves its description for a moment, so the first picture of another page says nothing yet
      if (certain) times = page === before.page ? 2 : 1;
    } else {
      over = before.over ?? page;
      if (certain && page === over) times = before.times + 1;
    }
    this.#told = { page, item, over, times };
    [this.#underMouse, this.#movedFrom] = (sheet && item !== null && times >= 2 && this.#under(sheet, item, places, now, shop)) || [null, null];
  }

  /**
   * The name of the item under the mouse in this picture, and the places of the list that the mouse can be on. It is asked once for each picture: at the picture's edge it tells no
   * place before the picture before had the same.
   */
  #hovered(state: State, looked: number): Hovered {
    const before = this.#pointed;
    this.#pointed = null;
    const [found, readAt] = [valueFor(HELPER, state, "equipment_numbers"), lookedAtFor(HELPER, state, "equipment_numbers")];
    const { descriptions: from, player_shop: window } = state.areas;
    const one: Partial<EquipmentNumbers> | undefined = found?.value?.[0];
    if (!found?.visible || !one?.name || readAt === null || readAt < looked || !from || !window) return { item: null, places: new Set() };
    const item = one.name;
    const atEdge = one.at_edge === undefined || one.at_edge === true;
    if (!one.mouse && (atEdge || !one.place)) return { item, places: new Set() };
    const points = one.mouse ? [one.mouse] : one.place ? hoveredPoints(one.place) : [];
    const { x, y, width, height } = FIRST_ROW;
    const places = new Set(points.flatMap(([right, below]) => {
      const across = (from.x + right * from.scale - window.x) / window.scale;
      const down = (from.y + below * from.scale - window.y) / window.scale;
      const row = Math.floor((down - y) / PITCH);
      return row >= 0 && row < ROWS && x <= across && across < x + width && (down - y) % PITCH < height ? [row] : [];
    }));
    const twice = before !== null && before.item === item && before.places.size === places.size && [...places].every((place) => before.places.has(place)) && before.readAt < readAt;
    this.#pointed = { item, places, readAt };
    return { item, places: atEdge && !twice ? new Set() : places };
  }

  /** Whether the item under the mouse is the row remembered there on the last page, which has it once, and on no other page has it there. */
  #isUnderMouse({ item, places }: Hovered): boolean {
    const now = this.#now;
    if (item === null || !now || !this.#stayed) return false;
    const has = (kept: Kept | undefined): boolean => kept !== undefined && isNamed(kept, item);
    const here = this.#every().flatMap((sheet) => [...places].filter((place) => has(sheet.at(place))).map((place) => ({ sheet, place })));
    const isOnce = now.all().filter(([, kept]) => has(kept)).length === 1; // else a page turned unseen can have another of its name there
    return isOnce && here.length === 1 && here[0].sheet === now && now.rows.has(here[0].place);
  }

  /** The place under the mouse, and the first place whose row is gone, for an item that was named over this page often enough. null where that is not certain. */
  #under(sheet: Sheet, item: string, places: ReadonlySet<number>, { read }: Picture, shop: PlayerShop): [under: number, movedFrom: number | null] | null {
    const [place] = places;
    if (places.size !== 1 || place >= shop.rows.length) return null; // it is of no row
    // In plain view, though not read. Else another window may lie there
    for (let above = 0; above < place - 1; above += 1) if (!read.has(above) && shop.covered?.[above] !== false) return null;
    const there = sheet.at(place);
    if (read.has(place)) return there && isNamed(there, item) ? [place, null] : null;
    if (!there || !this.#isAnother(there.entry.name, item)) return [place, null];
    return [place, place > 0 && !read.has(place - 1) ? place - 1 : place]; // the one above can be the one that is gone
  }

  /** Whether a row is surely not of the item that a description names. A name that no item has can be misread, and one that only begins as the other does can be read in part. */
  #isAnother(row: string, item: string): boolean {
    const shown = stemOf(row) ?? row;
    return this.#isItem(item) && !item.startsWith(shown) && !shown.startsWith(item);
  }
}
