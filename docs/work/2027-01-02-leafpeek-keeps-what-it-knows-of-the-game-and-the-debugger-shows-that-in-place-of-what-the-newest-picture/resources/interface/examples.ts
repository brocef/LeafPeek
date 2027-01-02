// Programs against game.ts, to see whether it can be used. They compile; nothing runs them yet.
import { type Core, type Game, type Update, shown, sure } from "./game.ts";

/** EXP an hour, in any web page. */
export function expAnHour(core: Core, show: (text: string) => void): () => void {
  let stint = -1;
  let from = 0;
  let gained = 0;
  return core.onUpdate(({ game, events }) => {
    if (game.stint !== stint) [stint, from, gained] = [game.stint, game.time, 0];
    for (const event of events) if (event.kind === "gained" && event.stint === stint && event.what === "exp") gained += event.amount;
    const hours = (game.time - from) / 3600;
    show(game.pictures.state !== "arriving" ? "No pictures of the game" : hours > 0 ? `${Math.round(gained / hours)} EXP an hour` : "…");
  });
}

/** How many of each scroll. */
export const scrolls = (game: Game): string[] =>
  game.inventory.tabs.use.totals
    .filter((total) => total.item.name.startsWith("Scroll for"))
    .map((total) => (total.at_least === total.likely ? `${total.item.name}: ${total.likely}` : `${total.item.name}: ${total.likely} when last seen, at least ${total.at_least}`));

/** The prices of a player's shop, for an application's own server. */
export const prices = ({ game }: Update) =>
  sure(game.player_shop.whose) !== "other"
    ? []
    : game.player_shop.rows.rows.flatMap((row) => {
        const [item, price, per] = [shown(row.item), shown(row.price), shown(row.per_bundle)];
        return item && price && per ? [{ item: item.value.id, each: price.value / per.value, seen_at: Math.min(item.seen_at, price.seen_at) }] : [];
      });

/** A mark on each slot with an item that is wanted: a plugin. */
export const marks = (game: Game, wanted: ReadonlySet<number>) =>
  (game.inventory.tabs.equip.slots ?? game.inventory.tabs.equip.parts.flat()).flatMap((slot) => {
    const item = sure(slot.item);
    return slot.on_screen && item?.id != null && wanted.has(item.id) ? [{ shape: "outline", ...slot.on_screen, tone: "good" }] : [];
  });

/** Potions used, as the Progression Tracker counts them: what fell while no shop was open. */
export function potionsUsed({ game, events }: Update): number {
  const shopOpen = [game.npc_shop.window, game.player_shop.window].some((window) => window.state !== "closed");
  return shopOpen ? 0 : events.reduce((sum, event) => (event.kind === "total" && event.after < event.before ? sum + event.before - event.after : sum), 0);
}
