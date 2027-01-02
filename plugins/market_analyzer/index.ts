// The Market Analyzer: it records the shops of other players that the player looks at, and tells what an item sells for. It is being written anew after rust/market, which players have until then, one part after the other
// (docs/work/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit). It draws nothing yet.
//
// - rows.ts, slot-sales.ts, stocking.ts, pictures.ts: a shop's list, as pictures show it. sold.ts, dates.ts, counts.ts: what sold, and which visits are of one shop. pairing.ts: the row that a description is under.
// - spot-price.ts, stacks.ts, shops.ts, worlds.ts, names.ts: what an item, a shop and a world are to the prices.
// - ordered.ts, small.ts, field.ts: maps, counts and values.
import type { Plugin } from "@leafpeek/plugin-kit";

const plugin: Plugin = (leafpeek) => leafpeek.draw(() => []);
export default plugin;
