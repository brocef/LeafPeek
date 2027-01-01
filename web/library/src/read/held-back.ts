// What a player reads when something of LeafPeek's gets no more room in the browser, while everything else is saved.
import type { HeldBack } from "../reader/messages.js";

/** "market_analyzer" as "Market Analyzer", for whoever has no view at hand. LeafPeek's own plugins have just these titles. */
export const titleFrom = (name: string): string => name.split("_").map((word) => word.slice(0, 1).toUpperCase() + word.slice(1)).join(" ");

/** One text for each thing that is held back (`heldBack` of a reader's `keeping`): what is full, and what the player can do. The last one also says that everything else is saved.
 * @param title a plugin's title by its name
 * @param where a sentence that says where the player can delete LeafPeek's data, for a page that has a button for it */
export function heldBackWords(heldBack: readonly HeldBack[], title: (plugin: string) => string = titleFrom, where = ""): string[] {
  const texts = heldBack.map(({ what, plugin }) => {
    if (what === "pictures") return "LeafPeek has no room for new small pictures of items, so it may not know some items again.";
    if (what === "from files") return `${title(plugin ?? "")} has no room for more. What it saved before stays. If it can delete something of its own, that makes room.`;
    const whose = plugin === null ? "LeafPeek's" : `The ${title(plugin)}'s`;
    return `${whose} records are full and get no new ones. What is new counts only until this page closes. The old ones stay. Only deleting LeafPeek's data in this browser makes room now, and that takes your settings and sessions too.${where && ` ${where}`}`;
  });
  return texts.map((text, at) => (at === texts.length - 1 ? `${text} Everything else is saved.` : text));
}
