// What a player reads when something of LeafPeek's gets no more room in the browser, while everything else is saved.
import type { HeldBack } from "../reader/messages.js";

/** "market_analyzer" as "Market Analyzer", for whoever has no view at hand. LeafPeek's own plugins have just these titles. */
const titleFrom = (name: string): string => name.split("_").map((word) => word.slice(0, 1).toUpperCase() + word.slice(1)).join(" ");

/** One text for each thing that is held back (`heldBack` of a reader's `keeping`): what is full, what still works, and what the player can do.
 * @param title a plugin's title by its name */
export function heldBackWords(heldBack: readonly HeldBack[], title: (plugin: string) => string = titleFrom): string[] {
  return heldBack.map(({ what, plugin }) => {
    if (what === "pictures") return "LeafPeek has no room for new small pictures of items, so it may not know some items again. Everything else is saved.";
    if (what === "from files") return `${title(plugin ?? "")} has no room for more. What it saved before stays, and everything else is saved. If it can delete something of its own, that makes room.`;
    const whose = plugin === null ? "LeafPeek's largest files are full and take in nothing new." : `The ${title(plugin)}'s records are full and get no new ones.`;
    return `${whose} What is new counts only until this page closes. The old ones stay, and everything else is saved. Only deleting LeafPeek's data in this browser makes room now, and that takes your settings and sessions too.`;
  });
}
