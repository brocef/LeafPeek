// Written by `cargo dev kit-states` from what LeafPeek sends. Never edit this by hand: run the command.
import type { Values } from "./values.js";

/** What a manifest can name under `reads`. */
export const PANELS: readonly string[] = ["status_bar", "gain_messages", "shop", "player_shop", "inventory", "descriptions", "minimap", "change_channel", "to_sell", "dragged_item", "character_info"];

/** The panels to which each value belongs; none for what every plugin gets. */
export const PANELS_OF_VALUES: Readonly<Record<keyof Values, readonly string[]>> = {
  level: [],
  exp: [],
  exp_percent: [],
  exp_format: [],
  hp: [],
  hp_max: [],
  mp: [],
  mp_max: [],
  character_name: [],
  character_name_folded: [],
  job: [],
  gain_lines: ["gain_messages"],
  gain_unread: ["gain_messages"],
  shop: ["shop"],
  player_shop: ["player_shop"],
  inventory: ["inventory"],
  inventory_part: ["inventory"],
  descriptions: ["descriptions"],
  equipment_numbers: ["descriptions"],
  map: [],
  minimap_edge: [],
  minimap_bottom: [],
  channel_window: [],
  to_sell: ["to_sell"],
  dragged_item: ["dragged_item"],
  character_info: ["character_info"],
  server: [],
  channel: [],
};

/** The values of which a change is told, as `value_changed`. */
export const ANNOUNCED: readonly string[] = ["level", "exp", "exp_percent", "exp_format", "hp", "hp_max", "mp", "mp_max", "character_name", "job", "map"];

/** The same for each reader that says what does not read. */
export const PANELS_OF_READERS: Readonly<Record<string, readonly string[]>> = {
  level_badge: [],
  exp_text: [],
  hp_text: [],
  mp_text: [],
  name_text: [],
  name_folded_text: [],
  job_text: [],
  gain_lines: ["gain_messages"],
  shop: ["shop"],
  player_shop: ["player_shop"],
  inventory: ["inventory"],
  inventory_part: ["inventory"],
  descriptions: ["descriptions"],
  minimap: [],
  change_channel: [],
  to_sell: ["to_sell"],
  dragged_item: ["dragged_item"],
  character_info: ["character_info"],
};
