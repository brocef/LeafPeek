// The Market Analyzer: it records the shops of other players that the player looks at, and tells what an item sells for. It is being written anew after rust/market, which players have until then, one part after the other
// (docs/work/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit). It draws nothing yet.
//
// - rows.ts, slot-sales.ts, stocking.ts, pictures.ts: a shop's list, as pictures show it. sold.ts, dates.ts, counts.ts: what sold, and which visits are of one shop. pairing.ts: the row that a description is under.
// - visit.ts, visits.ts: what was seen of one shop from its opening to its closing, and what sold since the time before. looks.ts: the same of a shop whose seller does not read.
// - spot-price.ts, stacks.ts, shops.ts, worlds.ts, names.ts: what an item, a shop and a world are to the prices.
// - checks.ts, later.ts: what was read of a piece of equipment when the player pointed at it, to which row it belongs, and which checks of earlier visits still stand. groups.ts: the pieces that share a price.
// - hovers.ts, under-mouse.ts: which row the description under the mouse belongs to, and what the player is told of it.
// - spot.ts: a row's place by the scroll bar.
// - store.ts: what was seen goes into the plugin's database, and waits while that refuses. store/: its tables (tables.ts), its opening, what is written, the shop's visit before, and the sums of each day (days.ts).
// - ordered.ts, small.ts, field.ts: maps, counts and values.
import type { Plugin } from "@leafpeek/plugin-kit";

const plugin: Plugin = (leafpeek) => leafpeek.draw(() => []);
export default plugin;
