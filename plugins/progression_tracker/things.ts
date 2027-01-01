// The items of a session: what the messages told and what the inventory showed. After rust/tracker/src/things.rs (there until commit 04d1a1ab4).
import type { LeafPeek, State } from "@leafpeek/plugin-kit";
import type { KeptItem, KeptPart } from "./kept.js";
import { Looks, TABS, bagOf, newBags } from "./looks.js";

/** How many of one thing were gained. */
export interface Count {
  readonly name: string;
  /** Empty when it is not known. */
  readonly tab: string;
  readonly gained: number;
  /** Or gone; only for the use tab. */
  readonly used: number;
  /** Whether the bag itself says so. */
  readonly checked: boolean;
  readonly byMessages: number;
}

type Total = readonly [name: string, count: number];

/** The order of the letters' codes, which is the same on every computer. */
const byCode = (one: string, other: string): number => (one < other ? -1 : one > other ? 1 : 0);

export class Things {
  readonly bags = newBags();
  readonly looks: Looks;
  readonly #items: () => LeafPeek["items"];
  /** What no tab of `TABS` holds, counted from the messages alone, by tab and name. The tab is empty where nobody told it, as in sessions that were kept before the tabs were. */
  readonly #others = new Map<string, Map<string, number>>();
  /** Goes up with each change of `others`. */
  #changes = 0;
  /** The names as they came, for things with equal counts: each with its place. */
  readonly #order = new Map<string, number>();
  /** The last answer of `counts`, and what it was made from. */
  #counted: { of: string; counts: readonly Count[] } | null = null;
  /** Whether the inventory was seen before the session was kept. */
  #keptLooks = false;
  /** The game's IDs (docs/game-data.md). */
  readonly #ids = new Map<string, number>();

  /** @param items the game's table. It is read when something in it is first asked for, so it is not touched before */
  constructor(items: () => LeafPeek["items"], lookedAt: LeafPeek["helpers"]["lookedAt"]) {
    this.#items = items;
    this.looks = new Looks(lookedAt);
  }

  #came(name: string): void {
    if (!this.#order.has(name)) this.#order.set(name, this.#order.size);
  }

  #toOthers(tab: string, name: string, count: number): void {
    const names = this.#others.get(tab) ?? new Map<string, number>();
    this.#others.set(tab, names.set(name, (names.get(name) ?? 0) + count));
    this.#changes += 1;
  }

  /** What a message told. */
  gained(time: number, name: string, count: number, tab: string, id: number | null): void {
    this.#came(name);
    if (tab !== "") this.#give(name, tab);
    const bag = bagOf(this.bags, tab);
    if (bag) bag.told(time, name, count);
    else this.#toOthers(tab, name, count);
    if (id !== null) this.#ids.set(name, id);
  }

  /** An item that was kept without its tab gets it. Nothing happens to any other. */
  #give(name: string, tab: string): void {
    const loose = this.#others.get(""), count = loose?.get(name);
    if (!loose || count === undefined) return;
    loose.delete(name);
    this.#changes += 1;
    const bag = bagOf(this.bags, tab);
    if (bag) bag.keep(name, count, 0, count);
    else this.#toOthers(tab, name, count);
  }

  /** What the picture shows of the inventory. `counts`: whether the session runs. */
  see(state: State, counts: boolean): void {
    this.looks.see(this.bags, state, counts);
    const loose = this.#others.get("");
    if (!loose?.size || !this.looked()) return;
    for (const name of [...loose.keys()].sort()) {
      const [only, ...more] = this.#items().allNamed(name);
      if (only && more.length === 0) this.#give(name, only.category.toLowerCase());
    }
  }

  /** Whether a tab of the inventory was seen in this session. */
  looked(): boolean {
    return this.#keptLooks || this.bags.some((bag) => bag.wasSeen());
  }

  /** What was gained or used, the most first. A name that is a thing in two tabs is there twice. Worked out only after something changed, since a drawing asks several times and comes several times a second. */
  counts(): readonly Count[] {
    const of = [this.#changes, ...this.bags.map(({ changes }) => changes)].join();
    if (this.#counted?.of !== of) this.#counted = { of, counts: this.#count() };
    return this.#counted.counts;
  }

  #count(): Count[] {
    const found = [...this.#others].flatMap(([tab, names]) => [...names].map(([name, count]): Count => ({ name, tab, gained: count, used: 0, checked: false, byMessages: count })));
    for (const bag of this.bags) {
      for (const name of bag.names()) {
        const [gained, used] = bag.count(name);
        if (gained > 0 || used > 0) found.push({ name, tab: bag.tab, gained: Math.max(0, gained), used, checked: bag.checked(name), byMessages: bag.toldOf(name) });
      }
    }
    for (const name of found.map(({ name }) => name).sort()) this.#came(name); // those that only the inventory told of
    return found.sort((one, other) => other.gained - one.gained || this.#inOrder(one.name, other.name) || byCode(one.tab, other.tab));
  }

  #inOrder(one: string, other: string): number {
    return this.#order.get(one)! - this.#order.get(other)!;
  }

  /** How many of each name were gained, the most first, and those with as many in the order in which they came. */
  mostFirst(): Total[] {
    const gained = new Map<string, number>();
    for (const count of this.counts()) gained.set(count.name, (gained.get(count.name) ?? 0) + count.gained);
    return [...gained].filter(([, count]) => count !== 0).sort(([one, its], [other, others]) => others - its || this.#inOrder(one, other));
  }

  /** Each name once, with its whole count, as the versions before read it. A name that is a thing in two tabs has both under `tabs`. */
  saved(): KeptItem[] {
    const looked = this.looked(), named = new Map(this.mostFirst().map(([name, total]) => [name, { total, parts: [] as KeptPart[] }]));
    for (const { name, tab, gained, used, byMessages } of this.counts()) {
      const its = named.get(name) ?? { total: 0, parts: [] };
      named.set(name, its);
      its.parts.push({ count: gained, ...(tab !== "" && { tab }), ...(looked && TABS.includes(tab) && { used, by_messages: byMessages }) });
    }
    return [...named].map(([name, { total, parts }]) => ({ name, game_id: this.#ids.get(name) ?? null, count: total, ...(parts.length === 1 ? parts[0] : { tabs: parts }) }));
  }

  /** The items of a kept session, which `isKept` has looked through. */
  keep(saved: readonly KeptItem[]): void {
    for (const item of saved) {
      const { name, game_id: id } = item;
      this.#came(name);
      for (const { tab = "", count, used = 0, by_messages: told } of item.tabs ?? [item]) {
        this.#keptLooks ||= told !== undefined;
        const bag = bagOf(this.bags, tab);
        if (bag) bag.keep(name, count, used, told ?? count);
        else this.#toOthers(tab, name, count);
      }
      // Sessions saved before the game's IDs were used kept another site's numbers under "id". Those are left out
      if (typeof id === "number") this.#ids.set(name, id);
    }
  }
}
