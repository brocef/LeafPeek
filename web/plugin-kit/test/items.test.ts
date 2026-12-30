import { expect, test } from "vitest";
import type { Category, ItemRecord } from "../src/index.js";
import { answers, given } from "./given.js";

interface Answer {
  name: string;
  straight: string;
  items: ItemRecord[];
  named: boolean;
  named_in: Category[];
  several: boolean;
  npc_price: number | null;
  picture_known: boolean;
  /** For the equipment's test. */
  shared: string | null;
  /** The place of each tab's list in `lists`. */
  look_alikes: Record<string, number>;
}
const { names, lists } = answers("items") as { names: Answer[]; lists: string[][] };
const { items } = given("items");
const CATEGORIES: Category[] = ["Equip", "Use", "Setup", "Etc", "Cash"];

test("the answers ask for what is easily mistaken", () => {
  const having = (what: (answer: Answer) => boolean): number => names.filter(what).length;
  expect(names.length).toBeGreaterThan(1000);
  expect(having(({ look_alikes }) => Object.keys(look_alikes).length > 0)).toBeGreaterThan(500);
  expect(having(({ several }) => several)).toBeGreaterThan(100);
  expect(having(({ items: found }) => found.length === 0)).toBeGreaterThan(3);
  expect(having(({ name, straight }) => name !== straight)).toBeGreaterThan(3);
  // One that looks like another in some tabs only
  expect(having(({ look_alikes }) => "none" in look_alikes && !("etc" in look_alikes && "use" in look_alikes))).toBeGreaterThan(100);
});

test("each name has the items, the price and the look-alikes that the Rust version gives", () => {
  for (const { name, look_alikes, shared: _, ...answer } of names) {
    const [item = null, another] = answer.items;
    expect({
      straight: items.straight(name),
      items: items.allNamed(name),
      named: items.named(name),
      named_in: CATEGORIES.filter((category) => items.named(name, category)?.category === category),
      several: items.several(name),
      npc_price: items.npcPrice(name),
      picture_known: items.pictureKnown(name),
    }, name).toEqual({ ...answer, named: another ? null : item });
    for (const tab of ["equip", "use", "setup", "etc", "cash", "deco", "none"] as const) {
      const place = look_alikes[tab];
      expect(items.lookAlikes(name, tab === "none" ? null : tab), `${name} in ${tab}`).toEqual(place === undefined ? [] : lists[place]);
    }
    expect(items.lookAlikes(name)).toEqual(items.lookAlikes(name, null));
    for (const one of answer.items) for (const id of one.ids) expect(items.byId(id)).toEqual(one);
  }
  expect(items.byId(-1)).toBeNull();
});

test("a name that LeafPeek could not read is an error that says so", () => {
  expect(() => items.npcPrice(null as unknown as string)).toThrow("a name has to be a text, and not null");
});

test("a wrong kind, or a word that is none, is an error that says the right ones", () => {
  const ask = items as unknown as Record<string, (...given: unknown[]) => unknown>;
  expect(() => ask.named("Red Potion", "use")).toThrow('the category that items.named takes has to be one of "Equip", "Use", "Setup", "Etc", "Cash"');
  expect(() => ask.lookAlikes("Red Potion", "Use")).toThrow('has to be one of "equip", "use", "setup", "etc", "cash", "deco"');
  expect(() => ask.byId("2000000")).toThrow("the ID that items.byId takes has to be a number, and not a text");
  // What was given can be a player's name
  expect(() => ask.straight(["MadeUpPlayer"])).toThrow(/^a name has to be a text, and not a list$/);
});
