// What the page "Manage plugins" says of a plugin from a file: what each word of its manifest means for the player, and why one was refused. tests/plugin-manifests.json holds the lists of panels and events to those of LeafPeek's
// program (test/pages/plugin-words.test.ts).
import type { PluginFile } from "../reader/plugins/loading.js";

/** What every plugin gets, whatever its manifest says (`Portion` in rust/host/src/plugins/portion.rs, and the `areas` of each state). */
export const ALWAYS = "Your level, job, HP, MP and EXP, your character's name, the map, your world and your channel, and which of the game's windows are open, and where. Every plugin gets these";

/** The panels that `ALWAYS` covers. */
const ALWAYS_READ = ["status_bar", "minimap", "change_channel"];

const READS: Readonly<Record<string, string>> = {
  gain_messages: "The messages about what you gain: EXP, mesos and items",
  shop: "Shops of the game's own characters: their items and prices",
  player_shop: "Shops of other players: their items and prices",
  inventory: "Your inventory: which items you have, and how many",
  descriptions: "The description of an item that you point at",
  to_sell: "The window in which you set a price for your own shop",
  dragged_item: "The item that you drag with the mouse",
  character_info: "The window Character Info of other players",
};

/** While LeafPeek leaves other players' names out, for the two panels that hold them. */
const WITHOUT_NAMES: Readonly<Record<string, string>> = {
  player_shop: "Shops of other players: their items and prices, without the seller's name and the shop's title",
  character_info: "The window Character Info of other players: it asks for this, but gets nothing of it, because their names are in it",
};

const EVENTS: Readonly<Record<string, string>> = {
  stint_started: "a character comes into sight",
  stint_ended: "your character is out of sight, or another one takes its place",
  game_window_found: "the game's window is found",
  game_window_lost: "the game's window is gone",
  capture_paused: "no pictures of the game come any more",
  capture_resumed: "pictures of the game come again",
  identity_check_started: "LeafPeek is not sure whether you still play the same character",
  identity_check_ended: "LeafPeek is sure of that again",
  problem: "something keeps LeafPeek from reading",
  problem_ended: "LeafPeek can read again",
  events_dropped: "the plugin was too slow and missed something",
  value_changed: "anything that LeafPeek reads changes, with what it was before",
  whereabouts_changed: "you change your world or channel",
  level_up: "you gain a level",
  exp_progress: "your EXP changes",
  died: "you die",
  death_updated: "it becomes known how much EXP a death took",
  revived: "you are alive again",
  exp_received: "you receive EXP",
  mesos_gained: "you gain mesos",
  item_gained: "you gain an item",
  item_not_in_table: "you gain an item that LeafPeek does not know",
  new_item: "LeafPeek sees an item for the first time",
};

const CHANGES: Readonly<Record<string, string>> = {
  level: "your level changes",
  exp: "your EXP changes",
  exp_percent: "your EXP in percent changes",
  exp_format: "the game writes your EXP in another way",
  hp: "your HP changes",
  hp_max: "your highest HP changes",
  mp: "your MP changes",
  mp_max: "your highest MP changes",
  character_name: "your character's name changes",
  job: "your job changes",
  map: "you go to another map",
};

const EVERY_PICTURE = "LeafPeek has read a picture of the game. It gets what was read, and never the picture";
const DATABASE = "Records in a database";
export const NAMES = "The names of other players, for example in their shops";

const of = (words: Readonly<Record<string, string>>, name: string): string | undefined => (Object.hasOwn(words, name) ? words[name] : undefined);

/** What it gets to see, when it is told something, and what it keeps beyond the small files that every plugin may have. */
export interface InWords {
  sees: string[];
  told: string[];
  keeps: string[];
}

/** @param room bytes that it may keep, where the page says that below these words
 *
 * The words of a file's `new`, or of a kept one's `asks`, as sentences. `title` and `data` are not among them: each has a sentence of its own. A word that this page does not know is shown as it is, and never left out. */
export function inWords(words: readonly string[], seesNames: boolean, room?: number): InWords {
  const sees: string[] = [], told: string[] = [], keeps: string[] = [];
  for (const word of words) {
    const [kind, ...rest] = word.split(":"), name = rest.join(":");
    if (kind === "reads") {
      if (!ALWAYS_READ.includes(name)) sees.push((seesNames ? undefined : of(WITHOUT_NAMES, name)) ?? of(READS, name) ?? `Something that this page has no words for: ${name}`);
    } else if (kind === "events") {
      told.push(of(EVENTS, name) ?? (name.startsWith("value_changed:") ? of(CHANGES, name.slice("value_changed:".length)) : undefined) ?? `of something that this page has no words for: ${name}`);
    } else if (word === "every_picture") told.push(EVERY_PICTURE);
    else if (word === "names") sees.push(NAMES);
    else if (word === "database") keeps.push(room === undefined ? DATABASE : `${DATABASE}, within the ${megabytes(room)} below`);
    else if (word !== "title" && word !== "data") sees.push(`Something that this page has no words for: ${word}`);
  }
  return { sees: [...new Set(sees)], told: [...new Set(told)], keeps: [...new Set(keeps)] };
}

/** All that a file asks for, in the words of its `new`. */
export const allOf = ({ reads, events, every_picture, sees_names, database }: Pick<PluginFile, "reads" | "events" | "every_picture" | "sees_names" | "database">): string[] =>
  [...reads.map((name) => `reads:${name}`), ...events.map((name) => `events:${name}`), ...(every_picture ? ["every_picture"] : []), ...(sees_names ? ["names"] : []), ...(database ? ["database"] : [])];

/** A number of bytes, never less than there are. */
export const megabytes = (bytes: number): string => (bytes < 100_000 ? "less than 0.1 MB" : `${(Math.ceil(bytes / 100_000) / 10).toFixed(1).replace(".0", "")} MB`);

/** How two versions of three numbers stand to each other: below 0 when the first is older. */
export function compared(one: string, other: string): number {
  const [first, second] = [one, other].map((version) => version.split(".").map(Number)) as [number[], number[]];
  const at = first.findIndex((part, place) => part !== second[place]);
  return at < 0 ? 0 : first[at]! - (second[at] ?? 0);
}

/** Why a file was not taken. */
export interface Refusal {
  /** What that means for the player. */
  says: string;
  /** What they can do. */
  more: string | null;
  /** What LeafPeek's program said, for whoever wrote the plugin. It can hold names and values out of the file, so it is shown as a stranger's words. */
  quotes: string | null;
}

/** LeafPeek's program says it for whoever writes plugins. The words that this goes by stand in rust/host/src/plugins/package.rs, loaded.rs and in_browser.rs. */
export function refusal(why: string): Refusal {
  const says = (says: string, more: string | null = null, quotes: string | null = null): Refusal => ({ says, more, quotes });
  if (why.startsWith("the manifest: the plugin needs a newer LeafPeek")) return says("This plugin was made for a newer LeafPeek than the one on this page. Load the page anew. If that does not help, this site does not have the newer one yet.");
  // Before all that looks for words in the middle, which a name in the file could hold too
  if (why.startsWith("the manifest: ") || why.startsWith("its title is the name of")) return says("Something in this file is wrong, so LeafPeek does not take it. Whoever wrote the plugin can mend it with these words:", null, why);
  if (/the plugin's file has more than \d+ MB/.test(why)) return says("The file is too large. A plugin may have 2 MB at most.");
  if (why.includes("does not keep plugins from files apart")) {
    return says("This browser does not keep plugins from files apart from each other, so one could read what another has kept. That is why LeafPeek loads none here. Chrome and Edge keep them apart. LeafPeek's own plugins run here as always.");
  }
  if (why.includes("has no room for it")) return says(why, "To make room, remove a plugin from a file that you do not need, together with what it has kept.");
  if (why.includes("does not begin with a manifest") || why.includes("is no text in UTF-8")) return says("This file is no plugin for LeafPeek. A plugin is a single file whose name ends in .js, and it begins with a description of itself.");
  return says(why);
}
