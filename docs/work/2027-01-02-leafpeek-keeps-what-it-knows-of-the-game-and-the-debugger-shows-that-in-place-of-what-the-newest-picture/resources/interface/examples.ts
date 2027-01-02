// Programs against game.ts, to see whether it can be used. They compile; nothing runs them yet.
import { type Core, type Game, type Update, shown, sure } from "./game.ts";

/** EXP an hour, in any web page. Time without pictures does not count. */
export function expAnHour(core: Core, show: (text: string) => void): () => void {
  let stint = -1;
  let last = 0;
  let seconds = 0;
  let gained = 0;
  return core.onUpdate(({ game, events, events_lost }) => {
    const arriving = game.pictures.state === "arriving";
    if (game.stint !== stint || events_lost) [stint, seconds, gained] = [game.stint, 0, 0];
    else if (arriving && !events.some((event) => event.kind === "pictures_back")) seconds += game.time - last;
    last = game.time;
    for (const event of events) if (event.kind === "gained" && event.stint === stint && event.what === "exp") gained += event.amount;
    show(!arriving ? "No pictures of the game" : seconds > 0 ? `${Math.round((gained / seconds) * 3600)} EXP an hour` : "…");
  });
}

/** How many of each scroll, and how many stacks nobody has named yet. */
export function scrolls(game: Game): string[] {
  const tab = game.inventory.tabs.use;
  const lines = tab.totals
    .filter((total) => total.item.name.startsWith("Scroll for"))
    .map((total) => (total.at_least === total.likely ? `${total.item.name}: ${total.likely}` : `${total.item.name}: ${total.likely} when last seen`));
  const unnamed = tab.slots?.filter((slot) => slot.item.is === "missing" && slot.one_of !== null).length ?? 0;
  return unnamed ? [...lines, `Point at ${unnamed} more to name them`] : lines;
}

/** What a player's shop asks, for an application's own server: only what is sure, now in sight and not sold. */
export const prices = ({ game }: Update) =>
  sure(game.player_shop.whose) !== "other"
    ? []
    : game.player_shop.rows.rows.flatMap((row) => {
        const [item, price, per, sold] = [sure(row.item), sure(row.price), sure(row.per_bundle), sure(row.sold)];
        return item && price !== undefined && per && sold === false ? [{ item: item.id, name: item.name, each: price / per, at: game.time }] : [];
      });

/** A mark on each piece that is wanted: a plugin. */
export const marks = (game: Game, wanted: ReadonlySet<number>) =>
  (game.inventory.tabs.equip.slots ?? game.inventory.tabs.equip.parts.flat()).flatMap((slot) => {
    const item = shown(slot.item);
    return slot.on_screen && item?.value?.id != null && wanted.has(item.value.id) ? [{ shape: "outline", ...slot.on_screen, tone: item.old ? "muted" : "good" }] : [];
  });

/** Potions used: what of them became fewer while no shop was open. Those dropped are in it. */
export const potionsUsed = ({ events }: Update, potions: ReadonlySet<number>): number =>
  events.reduce((sum, event) => (event.kind === "total" && event.shop === "no" && event.item.id !== null && potions.has(event.item.id) && event.after < event.before ? sum + event.before - event.after : sum), 0);
