// Every piece of equipment's standard stats, and what each equipment scroll does. The rules are those of rust/reader/src/tables/equipment.rs.
import { RECORDS } from "./fields.js";
import { type Named, straight } from "./items.js";
import { aText, aWhole, kindOf, oneOf } from "./words.js";

/** Names of stats with their numbers, as the game's descriptions name them: "Weapon Def.", "Critical Rate". */
export type Stats = Readonly<Record<string, number>>;

export interface EquipmentRecord {
  readonly id: number;
  readonly name: string;
  /** "F" or "M" when only women or only men can wear it. */
  readonly gender: "F" | "M" | null;
  /** The first three digits of its ID: 105 for overalls. A scroll's `kind` is that of the equipment that it is for. */
  readonly kind: number;
  /** How many scrolls a clean one takes. null when that is not known. */
  readonly slots: number | null;
  /** The standard stats, without those that are 0. */
  readonly stats: Stats;
}

export interface ScrollRecord {
  readonly name: string;
  readonly kind: number;
  readonly tier: "Lesser" | "Intermediate" | "Greater" | "Chaos" | null;
  /** The chance that it works, 0 to 1. */
  readonly success: number;
  /** The chance that a failure destroys the piece, 0 to 1. */
  readonly destroy: number;
  /** What it adds when it works. */
  readonly adds: Stats;
}

/** What is known of a name that several of the game's IDs have: whether a player could mistake one for the other. */
export type SharedName = "one item" | "different items" | "not known";

export interface EquipmentTable {
  byId(id: number): EquipmentRecord | null;
  /** Every piece of equipment with this full name, whose apostrophe can be a curly one or a straight one. `gender` and `kind` leave out the others, and null leaves out none. */
  of(name: string, gender?: "F" | "M" | null, kind?: number | null): readonly EquipmentRecord[];
  /** Whether both have the same standard stats, slots and kind, so that one price holds for both. */
  sameBuild(one: EquipmentRecord, other: EquipmentRecord): boolean;
  /** The kind of a type as a description writes it: 105 for "Outfit". */
  kindOfType(type: string | null | undefined): number | null;
  /** The type of a kind: "Outfit" for 105. */
  typeOfKind(kind: number): string | null;
  /** The equipment scrolls for this kind, one for each name. */
  scrollsFor(kind: number): readonly ScrollRecord[];
  /** What is known of an item's name that several IDs have, also of one that is no equipment. null when at most one ID has it. */
  shared(name: string): SharedName | null;
  /** Every name of a stat, sorted. */
  readonly statNames: readonly string[];
}

/** The type that a description shows, with the first three digits of the equipment's IDs. */
const TYPE_KINDS: readonly (readonly [string, number])[] = [
  ["Hat", 100],
  ["Earrings", 103],
  ["Top", 104],
  ["Outfit", 105],
  ["Bottom", 106],
  ["Shoes", 107],
  ["Gloves", 108],
  ["Shield", 109],
  ["Cape", 110],
  ["One-handed Sword", 130],
  ["One-handed Axe", 131],
  ["One-handed Blunt Weapon", 132],
  ["Dagger", 133],
  ["Wand", 137],
  ["Staff", 138],
  ["Two-handed Sword", 140],
  ["Two-handed Axe", 141],
  ["Two-handed Blunt Weapon", 142],
  ["Spear", 143],
  ["Polearm", 144],
  ["Bow", 145],
  ["Crossbow", 146],
  ["Claw", 147],
];

interface Lines {
  equipment: Omit<EquipmentRecord, "kind">[];
  scrolls: (ScrollRecord & { id: number })[];
}

/** The same text for the same stats, in whatever order they stand. */
const inOrder = (stats: Stats): string => JSON.stringify(Object.entries(stats).sort(([one], [other]) => (one < other ? -1 : 1)));

function aPiece(given: EquipmentRecord): true {
  if (typeof given?.stats !== "object" || given.stats === null) throw new TypeError(`equipment.sameBuild takes two pieces, as equipment.of and equipment.byId give them, and not ${given && typeof given === "object" ? "another object" : kindOf(given)}`);
  return true;
}

/** @internal */
export function equipmentTable(text: string, items: Named): EquipmentTable {
  const { equipment, scrolls } = JSON.parse(text) as Lines;
  const statNames = [...new Set([...equipment.map(({ stats }) => stats), ...scrolls.map(({ adds }) => adds)].flatMap(Object.keys))].sort();
  const stats = RECORDS.statsOf(statNames);
  const byId = new Map<number, EquipmentRecord>(), byName = new Map<string, EquipmentRecord[]>();
  for (const { id, name, gender, slots, stats: its } of equipment) {
    const piece: EquipmentRecord = Object.freeze(RECORDS.piece.alone({ id, name, gender, kind: Math.floor(id / 10_000), slots, stats: Object.freeze(stats.alone(its)) }));
    byId.set(id, piece);
    byName.set(straight(name), [...(byName.get(straight(name)) ?? []), piece]);
  }
  const byKind = new Map<number, ScrollRecord[]>(), effects = new Map<number, string>();
  for (const { id, name, kind, tier, success, destroy, adds } of scrolls) {
    effects.set(id, JSON.stringify([kind, success, destroy, inOrder(adds)]));
    const ofKind = byKind.get(kind) ?? [];
    byKind.set(kind, ofKind);
    // Two of one name do the same
    if (!ofKind.some((other) => other.name === name)) ofKind.push(Object.freeze(RECORDS.scroll.alone({ name, kind, tier, success, destroy, adds: Object.freeze(stats.alone(adds)) })));
  }

  return Object.freeze<EquipmentTable>({
    byId: (id) => byId.get(aWhole(id, "the ID that equipment.byId takes")) ?? null,
    of: (name, gender = null, kind = null) => {
      if (gender !== null) oneOf(gender, ["F", "M"], "the gender that equipment.of takes");
      if (kind !== null) aWhole(kind, "the kind that equipment.of takes");
      return (byName.get(straight(name)) ?? []).filter((piece) => (gender === null || piece.gender === gender) && (kind === null || piece.kind === kind));
    },
    sameBuild: (one, other) => aPiece(one) && aPiece(other) && one.slots === other.slots && one.kind === other.kind && inOrder(one.stats) === inOrder(other.stats),
    kindOfType: (type) => {
      if (type !== null && type !== undefined) aText(type, "the type that equipment.kindOfType takes");
      return TYPE_KINDS.find(([name]) => name === type)?.[1] ?? null;
    },
    typeOfKind: (kind) => TYPE_KINDS.find(([, its]) => its === aWhole(kind, "the kind that equipment.typeOfKind takes"))?.[0] ?? null,
    scrollsFor: (kind) => [...(byKind.get(aWhole(kind, "the kind that equipment.scrollsFor takes, such as 105 for overalls,")) ?? [])],
    shared: (name) => {
      const found = items.allNamed(name);
      const ids = found.flatMap((item) => item.ids);
      if (new Set(ids).size < 2) return null;
      const does = new Set(ids.map((id) => effects.get(id)));
      if (does.size > 1) return "different items";
      if (!does.has(undefined)) return "one item"; // scrolls that all do the same
      const [item, another] = found;
      if (!item || another || item.sub_categories.length > 1) return "different items";
      return item.one_item ? "one item" : "not known";
    },
    statNames: Object.freeze(statNames),
  });
}
