// Party Quester: in the stages of a party quest that ask for items, how many of them the player holds, how old that number is, and the same of the party that a page hands it (party.ts).
import type { DrawnPart, LeafPeek, Plugin, State } from "@leafpeek/plugin-kit";
import { type Count, Handed, type Member, MOST, type QuestItem, canCountTwice, table } from "./party.js";
import { Etc, type Held, type Open, TAB } from "./stacks.js";
import { ago, typed } from "./words.js";

/** The items that a quest asks for, with their names in the game. */
const DUST: QuestItem = { id: 4001024, name: "Glowing Dust" };
const COUPON: QuestItem = { id: 4001001, name: "Coupon" };
const PASS: QuestItem = { id: 4001002, name: "Pass" };
const ITEMS = [DUST, COUPON, PASS];
const WHERE = ["Forgotten Hollow's party quest: The Dimlit Path (Glowing Dust)", "Kerning City's party quest: the first and the last stage (Coupon and Pass)"];
/** Seconds after which the card asks to open the tab again. */
const RENEW = 60;
/** Seconds within which a number that has just gone out of sight shows no age yet. */
const CURRENT = 1;
/** The same while it reads in the newest picture. At 1 picture a second, the fewest a player can choose, they come a little more than 1 second apart. */
const STILL = 3;
/** Where `leafpeek run` shows this, since it sends nothing itself. */
const ELSEWHERE = "The party's counts are on leafpeek.app, which passes them between players.";
/** On the card, where it takes one line. */
const TWICE = "Just handed over? Then it can count twice for a while";
const WRONG = "Type a whole number from 0 to 9,999";
const MOVE_AWAY = "Move the inventory away from the edge, then point again";

/** What a map's stage asks for, by the map's ID. */
function stageOf(map: number | null): readonly QuestItem[] {
  if (map === 80004400) return [DUST];
  return map === 80000000 || map === 80000400 ? [COUPON, PASS] : [];
}

/** Whether the map is one of a quest's: Kerning City's, and Forgotten Hollow's. */
const inAQuest = (map: number | null): boolean => map !== null && ((map >= 80000000 && map <= 80000600) || (map >= 80004000 && map <= 80004900));

type RowPart = Extract<DrawnPart, { type: "row" }>;
const row = (text: string, tone?: RowPart["tone"]): RowPart => ({ type: "row", pieces: [{ text }], wrap: true, ...(tone && { tone }) });

class PartyQuester {
  readonly #leafpeek: LeafPeek;
  readonly #etc: Etc;
  /** The stage's items; null while no map was read. */
  #asked: readonly QuestItem[] | null = null;
  #character: string | null = null;
  /** The item for which something was typed that is no number. */
  #wrong: QuestItem | null = null;
  #now = 0;
  /** When the newest picture was taken. */
  #picture: number | null = null;
  #atEdge = false;
  #handed = new Handed();

  constructor(leafpeek: LeafPeek) {
    this.#leafpeek = leafpeek;
    this.#etc = new Etc(leafpeek.items, ITEMS.map(({ name }) => name));
  }

  // What happens

  /** Called before anything is told or drawn of a state. With the same state once more it changes nothing. */
  see(state: State): void {
    const { map, character_name_folded: character } = state.values;
    [this.#now, this.#picture] = [state.time, state.picture_time];
    if (map) {
      this.#asked = stageOf(map.value.id);
      if (!inAQuest(map.value.id)) this.forget();
    }
    if (character && character.value !== this.#character) {
      if (this.#character !== null) this.forget();
      this.#character = character.value;
    }
    this.#etc.see(state.time, this.#open(state));
    this.#atEdge = this.#pointsFromTheEdge(state);
  }

  forget(): void {
    this.#etc.forget();
    this.#wrong = null;
  }

  /** What the page has of the party. It is dropped by what the page hands over next, and when the party is over. */
  hand(data: unknown): void {
    this.#handed = new Handed(data, this.#now);
  }

  #type(item: QuestItem, text: string): void {
    const count = typed(text);
    const isRight = count !== null && count <= MOST;
    this.#wrong = isRight ? null : item;
    if (isRight) this.#etc.type(item.name, count);
  }

  /** The inventory of a state, if it is in sight. */
  #open(state: State): Open | null {
    const { inventory, inventory_part: part, descriptions } = state.values;
    const lookedAt = this.#leafpeek.helpers.lookedAt(state, "inventory");
    if (!inventory?.visible || lookedAt === null) return null;
    return {
      tab: inventory.value.tab,
      slots: inventory.value.slots,
      readAt: inventory.read_at,
      lookedAt,
      part: part?.visible && part.read_at >= inventory.read_at ? part.value : null,
      described: descriptions?.visible === true && descriptions.value.length > 0,
    };
  }

  /** Whether the mouse is on one of the stage's items, or on one that looks like it, and the game moved the description away from it, so that it does not say which slot is meant. */
  #pointsFromTheEdge({ values: { inventory, descriptions } }: State): boolean {
    const first = descriptions?.visible ? descriptions.value[0] : undefined;
    if (!first?.at_edge || !inventory?.visible || inventory.value.tab !== TAB) return false;
    return this.#stage.some(({ name }) => this.#etc.alike(name).includes(first.name));
  }

  // What the player sees

  /** The stage's items; none also while no map was read. */
  get #stage(): readonly QuestItem[] {
    return this.#asked ?? [];
  }

  /**
   * The panel: on the game, in the stages that ask for items alone. The party stands first: a card shows 14 lines, and what the player is asked to do takes up to 8 of them in Kerning City.
   */
  card(): DrawnPart[] {
    return [...this.#party(this.#stage, true), ...this.#own(true)];
  }

  /** The player's own numbers of the stage. With the party's table beside them, only those of which there is more to say than stands in it. */
  #own(buttons: boolean): DrawnPart[] {
    const inAParty = this.#members().length > 0;
    return this.#stage.flatMap((item) => {
      const rows = this.#rows(item, buttons);
      return inAParty && rows.length === 1 && this.#etc.number(item.name) ? [] : rows;
    });
  }

  #members(): Member[] {
    const own = new Map<number, Count>();
    for (const { id, name } of ITEMS) {
      const held = this.#etc.number(name);
      if (held) own.set(id, { count: held.count, age: Math.floor(this.#age(held)), typed: held.typed, atLeast: held.atLeast });
    }
    return this.#handed.members(this.#now, own);
  }

  /** The party's numbers of these items, and what the page says of the party. That dust can count twice stands on the card too, where there is one table; the two of Kerning City leave no room for it. */
  #party(items: readonly QuestItem[], narrow: boolean): DrawnPart[] {
    if (items.length === 0) return [];
    const members = this.#members();
    const found = table(members, items, { noTotal: COUPON.id, narrow, grouped: this.#leafpeek.format.number });
    if (narrow && items.length === 1 && items[0] === DUST && canCountTwice(members, DUST.id)) found.push(row(TWICE));
    if (this.#handed.note !== "") found.push(row(this.#handed.note, "warning"));
    return found;
  }

  /** The card on a web page's Overview. */
  glance(): DrawnPart[] {
    if (this.#stage.length === 0) return ["Its card appears in these stages:", ...WHERE].map((line) => row(line));
    return [...this.#own(false), ...this.#party(this.#stage, false)];
  }

  /** The plugin's own page. Where no map reads, as from a browser with the game at normal size, it offers all three items. */
  page(): DrawnPart[] {
    const items = this.#stage.length > 0 ? this.#stage : ITEMS;
    const party = this.#party(items, false);
    if (this.#members().length > 0) party.push(row("The numbers stand here as each player's LeafPeek says. What was handed over can count twice until both have looked at their inventory again."));
    const first: DrawnPart[] = party.length > 0 ? [{ type: "section", title: "Your party", parts: party }] : [];
    const last = this.#leafpeek.where === "page" ? [] : [row(ELSEWHERE)];
    if (this.#asked?.length === 0) return [...first, ...this.glance(), ...last];
    return [...first, ...items.map((item) => this.#section(item)), row("A number that is read takes the place of the one you typed."), ...last];
  }

  #section(item: QuestItem): DrawnPart {
    const input: DrawnPart = { type: "input", id: `typed ${item.id}`, button: "Set", placeholder: `How many you hold: ${item.name}`, action: (text) => this.#type(item, text) };
    const none: DrawnPart = { type: "row", pieces: [{ text: this.#wrong === item ? WRONG : "" }, this.#none(`no ${item.id}`, item)], wrap: true };
    return { type: "section", title: item.name, parts: [...this.#rows(item, false), input, none] };
  }

  #none(id: string, item: QuestItem): RowPart["pieces"][number] {
    return { button: "I have none", id, action: () => this.#type(item, "0") };
  }

  /** `button`: with the button "I have none", where there is no number. */
  #rows(item: QuestItem, button: boolean): RowPart[] {
    const { name } = item;
    const held = this.#etc.number(name);
    if (!held) {
      if (this.#etc.pointedAt(name)) return [row(`${name}: open the Etc tab with the mouse off the inventory, so that its number can be read`)];
      const asks = row(this.#asks(name), "warning");
      return button ? [asks, { type: "row", pieces: [this.#none(`none ${item.id}`, item)], wrap: true }] : [asks];
    }
    const [old, said] = [this.#age(held), `${name}: ${this.#leafpeek.format.number(held.count)}`];
    const found: RowPart[] = held.typed ? [row(`${said}, typed ${ago(this.#now - held.readAt)}`, "remembered")]
      : old > 0 ? [row(`${said}, seen ${ago(old)}`, "remembered")]
      : [{ type: "row", pieces: [{ text: said }], tone: "neutral" }];
    if (!held.typed && old > RENEW) found.push(row("Open the Etc tab to renew"));
    if (held.atLeast) found.push(row(this.#atEdge ? MOVE_AWAY : "Another item looks the same. Point at it too", "warning"));
    return found;
  }

  /** What the player is to do so that the number of this item can be read. */
  #asks(name: string): string {
    if (this.#atEdge) return MOVE_AWAY;
    if (!this.#leafpeek.items.pictureKnown(name)) {
      // `leafpeek run` learns it from the mouse on it; in a web page nothing is learned
      if (this.#leafpeek.where === "page") return `Type how many you hold on Party Quester's page: ${name}`;
      return `Open the Etc tab and point at your ${name}, or type how many you hold on Party Quester's page`;
    }
    if (this.#etc.lost(name)) return `Not sure any more which is your ${name}. Point at it again and hold the mouse still`;
    return `Open the Etc tab, point at your ${name} and hold the mouse still`;
  }

  /** How many seconds ago the number was read or typed; 0 while it reads. It grows also when no more pictures come. */
  #age(held: Held): number {
    const old = Math.max(0, this.#now - held.readAt);
    const reads = !held.typed && this.#picture !== null && held.readAt >= this.#picture;
    return old >= (reads ? STILL : CURRENT) ? old : 0;
  }

  // What programs and pages get, such as one that passes the numbers on to a party

  /**
   * Each item's number as it is on the card, with its age in whole seconds and whether it can be more; `count` null means that there is none. The form is fixed, with the order of its fields: players with LeafPeek 0.3
   * are in one party with those who have this one.
   */
  told(): unknown {
    const counts = ITEMS.map(({ id, name }) => {
      const held = this.#etc.number(name);
      if (!held) return { item: id, name, count: null, age: null, how: null, at_least: false };
      return { item: id, name, count: held.count, age: Math.floor(this.#age(held)), how: held.typed ? "typed" : "read", at_least: held.atLeast };
    });
    return { party_quest: { asked: this.#asked?.map(({ id }) => id) ?? null, counts } };
  }
}

const plugin: Plugin = (leafpeek) => {
  const quester = new PartyQuester(leafpeek);
  // Another character, whose name perhaps did not read
  leafpeek.on("stint_ended", ({ data }) => {
    if (data.reason.startsWith("character")) quester.forget();
  });
  leafpeek.handed((data) => quester.hand(data));
  // LeafPeek asks for the data first. `draw` looks at the state too, so that an error in it stands in the panel
  leafpeek.data((state) => {
    quester.see(state);
    return quester.told();
  });
  leafpeek.draw((state) => {
    quester.see(state);
    return quester.card();
  });
  leafpeek.webPanel(() => quester.page());
  leafpeek.overview(() => quester.glance());
};
export default plugin;
