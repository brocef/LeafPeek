// Price groups of equipment: which pieces of one name are alike enough that the price of one says something of the other's. After rust/market/src/groups.rs.
//
// A group is the item, the total of each of its primary stats, and the enhancements left; however a piece came to its totals, it is in the same one. Only a piece whose stats were read under the mouse has a group
// (`Check`), and nothing of it is stored: a changed list regroups everything already read.
//
// The game's equipment is handed in, as the kit gives it (`leafpeek.equipment`). It refuses a gender or a stat that it does not know, and a damaged record or a wrongly read description has one: so neither is asked of it
// here.
import type { EquipmentRecord, EquipmentTable } from "@leafpeek/plugin-kit";
import type { Check, Stat } from "./checks.js";

const ALL_ARMOR = ["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage"];
const WEAPON = ["Weapon Attack"];
const MAGIC = ["Magic Attack"];

/**
 * The primary stats by the Type a description shows: the owner's list, as they gave it on 2026-12-22, with both attacks for gloves since their decision of 2026-12-31. The enhancements left are primary for every kind, and
 * every other stat is secondary: it is kept with the check, and changes no price. Each kind has a line, so that a stat can be added to one of them alone.
 */
const PRIMARY: ReadonlyMap<string | null, readonly string[]> = new Map([
  ["Hat", ["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Accuracy"]],
  ["Earrings", ALL_ARMOR],
  ["Top", ALL_ARMOR],
  ["Outfit", ALL_ARMOR],
  ["Bottom", ALL_ARMOR],
  ["Shoes", ["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Speed", "Jump"]],
  // The attacks first: "4 attack, crit 1" is clearer than "crit 1, 4 attack"
  ["Gloves", ["Weapon Attack", "Magic Attack", "STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage"]],
  ["Shield", ["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Weapon Def.", "Accuracy"]],
  ["Cape", ALL_ARMOR],
  ["One-handed Sword", WEAPON],
  ["One-handed Axe", WEAPON],
  ["One-handed Blunt Weapon", WEAPON],
  ["Dagger", WEAPON],
  ["Wand", MAGIC],
  ["Staff", MAGIC],
  ["Two-handed Sword", WEAPON],
  ["Two-handed Axe", WEAPON],
  ["Two-handed Blunt Weapon", WEAPON],
  ["Spear", WEAPON],
  ["Polearm", WEAPON],
  ["Bow", WEAPON],
  ["Crossbow", WEAPON],
  ["Claw", WEAPON],
]);

export const CLEAN_AVERAGE = "clean, average";
/**
 * Description lines that the equipment table leaves out on purpose, as the game names them: a bow's "Knockback Chance: 20%". No scroll changes them, so `misfit` and the verdict skip them when nothing was added; with
 * something added they still don't match.
 */
export const LEFT_OUT: readonly string[] = ["Knockback Chance"];

/** How far a clean item's stat can differ from its standard, by the assumed drop rule. */
export const variation = (standard: number): number => (standard > 0 ? Math.min(Math.floor((standard + 9) / 10), 5) : 0);

const standardOf = ({ stats }: EquipmentRecord, stat: string): number => (Object.hasOwn(stats, stat) ? stats[stat] ?? 0 : 0);

/**
 * Why a description's numbers, its stats and its remaining slots, cannot be this piece of equipment's; null when they can. Each stat less what was added is the standard one, and a standard stat may be missing only when a
 * clean one's can have fallen to 0, as `variation` assumes.
 */
export function misfit(piece: EquipmentRecord, stats: readonly Stat[], left: number): string | null {
  const counted = stats.filter(([name, , added]) => added !== 0 || !LEFT_OUT.includes(name));
  // A name that stands there twice counts as it was read last, in the first one's place
  const clean = new Map(counted.map(([name, total, added]) => [name, total - added]));
  for (const [name, total] of clean) if (total !== standardOf(piece, name)) return `${name} is not the item's`;
  for (const [name, standard] of Object.entries(piece.stats)) if (!clean.has(name) && variation(standard) < standard) return `${name} is missing`;
  return piece.slots !== null && left > piece.slots ? "more slots than the item has" : null;
}

export interface Group {
  readonly name: string;
  /** The first three digits of the item's ID: Blue Moon is a top and an earring. */
  readonly kind: number;
  /** Each primary stat and its total, in the list's order; 0 where the piece does not have it. */
  readonly totals: readonly (readonly [stat: string, total: number])[];
  /** The enhancements left. */
  readonly left: number;
}

export const sameGroup = (one: Group, other: Group): boolean =>
  one.name === other.name && one.kind === other.kind && one.left === other.left && one.totals.length === other.totals.length &&
  one.totals.every(([stat, total], at) => other.totals[at]?.[0] === stat && other.totals[at]?.[1] === total);

/** The one piece that all of these are, or null when there is none or they differ in what a price depends on. */
function one(pieces: readonly EquipmentRecord[], equipment: EquipmentTable): EquipmentRecord | null {
  const [first, ...others] = pieces;
  return first && others.every((other) => equipment.sameBuild(first, other)) ? first : null;
}

/** The piece of equipment that a check was read of, by its gender, Type and numbers. null when they fit none, or two that differ. */
export function pieceOf(name: string, check: Check, equipment: EquipmentTable): EquipmentRecord | null {
  const fits = (piece: EquipmentRecord): boolean => (check.gender === null || piece.gender === check.gender) && misfit(piece, check.stats, check.slots) === null;
  return one(equipment.of(name, null, equipment.kindOfType(check.typeShown)).filter(fits), equipment);
}

/** null for a kind without a line, or all its pieces would be alike. */
function group(piece: EquipmentRecord, totalOf: (stat: string) => number, left: number, equipment: EquipmentTable): Group | null {
  const primary = PRIMARY.get(equipment.typeOfKind(piece.kind));
  return primary ? { name: piece.name, kind: piece.kind, totals: primary.map((stat) => [stat, totalOf(stat)]), left } : null;
}

/** The group of a piece that was read. A stat that its description does not show is 0: the reader gives numbers only when every line was read. */
export function groupOf(name: string, check: Check, equipment: EquipmentTable): Group | null {
  const piece = pieceOf(name, check, equipment);
  return piece && group(piece, (stat) => check.stats.filter(([its]) => its === stat).at(-1)?.[1] ?? 0, check.slots, equipment);
}

const standard = (name: string, kind: number | null, equipment: EquipmentTable): EquipmentRecord | null => one(equipment.of(name, null, kind), equipment);

/**
 * The group of an item's clean, average piece: every primary stat is the standard one and every enhancement is left. null when nobody knows how many a clean one has, and for a name of pieces that differ, unless `kind`
 * says which.
 */
export function average(name: string, kind: number | null, equipment: EquipmentTable): Group | null {
  const piece = standard(name, kind, equipment);
  return piece && piece.slots !== null ? group(piece, (stat) => standardOf(piece, stat), piece.slots, equipment) : null;
}

export function isAverage(group: Group, equipment: EquipmentTable): boolean {
  const its = average(group.name, group.kind, equipment);
  return its !== null && sameGroup(its, group);
}

type Shown = readonly [stat: string, total: number, isOther: boolean];

/** The primary stats that a piece of this group has, or that a standard one has, with whether the total is another than that one's. */
function shown(group: Group, equipment: EquipmentTable): Shown[] {
  const piece = standard(group.name, group.kind, equipment);
  return group.totals.map(([stat, total]) => [stat, total, piece ? standardOf(piece, stat) : 0] as const)
    .filter(([, total, its]) => total !== 0 || its !== 0)
    .map(([stat, total, its]) => [stat, total, total !== its]);
}

const SHORT: ReadonlyMap<string, string> = new Map([
  ["Critical Rate", "crit"], ["Critical Damage", "crit dmg"], ["Weapon Def.", "def"], ["Accuracy", "acc"], ["Speed", "speed"], ["Jump", "jump"],
]);

/** A stat beside a row on the game, where there is little room. An attack is said after its number, as players say it: "71 attack". */
function statWords([stat, total]: Shown): string {
  if (stat === "Weapon Attack") return `${total} attack`;
  if (stat === "Magic Attack") return `${total} magic`;
  return `${SHORT.get(stat) ?? stat} ${total}`;
}

const words = (stats: readonly Shown[], left: number): string => [...stats.map(statWords), `${left} left`].join(", ");

/**
 * What a group is called beside a row: "clean, average", or its primary totals and what is left, as the owner says it: "71 attack, 0 left". One without any primary total, as a standard one of its item has none, is
 * "average, 0 left": "0 left" alone would read as the shop's stock.
 */
export function named(group: Group, equipment: EquipmentTable): string {
  if (isAverage(group, equipment)) return CLEAN_AVERAGE;
  const stats = shown(group, equipment);
  return stats.length === 0 ? `average, ${group.left} left` : words(stats, group.left);
}

/** The same where there is less room, with only the totals that are not the standard ones, if there are any. So no two groups of an item have the same words. */
export function short(group: Group, equipment: EquipmentTable): string {
  const others = shown(group, equipment).filter(([, , isOther]) => isOther);
  return others.length === 0 ? named(group, equipment) : words(others, group.left);
}

/** Every primary total in full words, for the web page: "DEX 5, Accuracy 5, 7 enhancements left". */
export const full = (group: Group, equipment: EquipmentTable): string =>
  [...shown(group, equipment).map(([stat, total]) => `${stat} ${total}`), `${group.left} enhancement${group.left === 1 ? "" : "s"} left`].join(", ");

/** Sorts an item's groups: the clean, average one, then those with the most enhancements left, then by kind and by each total. So neighbours stand beside each other. */
export function compareGroups(one: Group, other: Group, equipment: EquipmentTable): number {
  const first = Number(isAverage(other, equipment)) - Number(isAverage(one, equipment)) || other.left - one.left || one.kind - other.kind;
  if (first !== 0) return first;
  for (const [at, [, total]] of one.totals.entries()) {
    const its = other.totals[at]?.[1];
    if (its === undefined) return 1;
    if (total !== its) return total - its;
  }
  return one.totals.length - other.totals.length;
}
