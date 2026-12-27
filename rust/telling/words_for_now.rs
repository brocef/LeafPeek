pub(super) const OTHER_SAY: &str = "This part does not read.";
pub(super) const OTHER_MANY: &str = "{count} parts do not read.";
pub(super) static PANELS: &[PanelWords] = &[
PanelWords { panel: "descriptions", title: "Item descriptions", reads: &[("name", "The item's name is read."), ("stats", "The item's name and stats are read.")], reader: "descriptions", parts: &[
Words { part: "box", codes: &["normal_size"], with: None, say: "Item details do not read in a shared picture of the game at this size.", many: None, todo: "They read from a window at least 1,440 pixels tall, with UI Size Ideal.", short: Some("Item details do not read at this picture size"), short_many: None, holds: 1.0 },
Words { part: "box", codes: &["covered"], with: None, say: "The mouse pointer lies where the name of {item} begins, so no item details are read.", many: None, todo: "Move the mouse a little up or down.", short: Some("The pointer is where the name begins: move it"), short_many: None, holds: 1.0 },
Words { part: "box", codes: &["no_dot"], with: None, say: "LeafPeek does not find where the name of {item} begins, so no item details are read.", many: None, todo: "", short: Some("The beginning of the name was not found"), short_many: None, holds: 1.0 },
Words { part: "box", codes: &["gave_up"], with: None, say: "Too many places look like item details, so none are read.", many: None, todo: "", short: Some("Too many places look like item details"), short_many: None, holds: 1.0 },
Words { part: "name", codes: &["covered"], with: None, say: "The mouse pointer lies on the line of the name of {item}, which does not read.", many: None, todo: "Move the mouse a little up or down.", short: Some("The pointer is on the item's name: move it"), short_many: None, holds: 1.0 },
Words { part: "name", codes: &["no_ink", "letters_unread"], with: None, say: "The name of {item} does not read.", many: None, todo: "", short: Some("The item's name does not read"), short_many: None, holds: 1.0 },
Words { part: "name", codes: &["several_texts", "wrong_colour"], with: None, say: "The name of {item} does not read for certain.", many: None, todo: "", short: Some("The item's name does not read for certain"), short_many: None, holds: 1.0 },
Words { part: "name", codes: &["end_hidden"], with: None, say: "Something right after the name of {item} may hide more of it, so the name is not taken.", many: None, todo: "", short: Some("More of the item's name may be hidden"), short_many: None, holds: 1.0 },
Words { part: "name", codes: &["no_such_item"], with: None, say: "The name of {item}, as read, is not in LeafPeek's list.", many: None, todo: "", short: Some("The item's name is not in LeafPeek's list"), short_many: None, holds: 1.0 },
Words { part: "stat", codes: &["value_unread", "change_unread"], with: Some("stat"), say: "{stat} of {item} does not read.", many: Some("{stat} of {item} do not read."), todo: "", short: Some("{stat} does not read"), short_many: Some("{count} lines of the item's stats do not read"), holds: 1.0 },
Words { part: "stat", codes: &["sum_differs"], with: Some("stat"), say: "{stat} of {item} reads, but its numbers do not add up.", many: Some("{stat} of {item} read, but their numbers do not add up."), todo: "", short: Some("{stat} does not add up"), short_many: Some("{count} lines of its stats do not add up"), holds: 1.0 },
Words { part: "stat", codes: &["word_unread"], with: Some("stat"), say: "LeafPeek finds no word it knows after {stat} of {item}.", many: Some("LeafPeek finds no words it knows after {stat} of {item}."), todo: "", short: None, short_many: None, holds: 1.0 },
Words { part: "stat", codes: &["label_unread", "no_value", "value_unread", "change_unread", "sum_differs", "word_unread"], with: None, say: "A line of the stats of {item} does not read.", many: Some("{count} lines of the stats of {item} do not read."), todo: "", short: Some("A line of the item's stats does not read"), short_many: Some("{count} lines of the item's stats do not read"), holds: 1.0 },
Words { part: "stats", codes: &["no_last_line"], with: None, say: "The last line of the stats of {item} was not found.", many: None, todo: "", short: Some("The last line of its stats was not found"), short_many: None, holds: 1.0 },
Words { part: "stats", codes: &["no_type"], with: None, say: "None of the lines found says the type of {item}.", many: None, todo: "", short: Some("The item's type was not found"), short_many: None, holds: 1.0 },
Words { part: "requirement", codes: &["unread"], with: Some("need"), say: "The {need} that {item} needs does not read.", many: Some("The {need} that {item} needs do not read."), todo: "", short: Some("The {need} the item needs does not read"), short_many: Some("{count} of the item's needs do not read"), holds: 1.0 },
Words { part: "jobs", codes: &["unread"], with: None, say: "The row with the jobs of {item} does not read.", many: None, todo: "", short: Some("The row of the item's jobs does not read"), short_many: None, holds: 1.0 },
] },
PanelWords { panel: "player_shop", title: "Player shop", reads: &[("all", "The seller's name and every row in sight are read.")], reader: "player_shop", parts: &[
Words { part: "seller", codes: &["unread"], with: None, say: "The seller's name does not read.", many: None, todo: "", short: Some("The seller's name does not read"), short_many: None, holds: 1.0 },
Words { part: "row", codes: &["in_view"], with: Some("row"), say: "Row {row} from the top does not read, though nothing covers it.", many: Some("Rows {row} from the top do not read, though nothing covers them."), todo: "", short: Some("Row {row} of the shop does not read"), short_many: Some("{count} rows of the shop do not read"), holds: 1.0 },
Words { part: "row", codes: &["perhaps_covered"], with: None, say: "Some of the list does not read.", many: None, todo: "", short: None, short_many: None, holds: 5.0 },
Words { part: "row", codes: &["covered"], with: None, say: "Something covers some of the list.", many: None, todo: "", short: None, short_many: None, holds: 5.0 },
] },
PanelWords { panel: "minimap", title: "Minimap", reads: &[("all", "The map's name is read.")], reader: "minimap", parts: &[
Words { part: "map", codes: &["unreadable"], with: None, say: "The map's name does not read.", many: None, todo: "", short: None, short_many: None, holds: 1.0 },
Words { part: "map", codes: &["not_in_table"], with: None, say: "The map's name, as read, is not in LeafPeek's list.", many: None, todo: "", short: None, short_many: None, holds: 1.0 },
] },
PanelWords { panel: "status_bar", title: "Status bar", reads: &[], reader: "level_badge", parts: &[
Words { part: "bar", codes: &["another_scale"], with: None, say: "LeafPeek cannot read the game at this UI Size.", many: None, todo: "Try setting UI Size to Ideal in the game's options.", short: Some("This UI Size does not read: try Ideal"), short_many: None, holds: 5.0 },
] },
PanelWords { panel: "gain_messages", title: "Gain messages", reads: &[], reader: "gain_messages", parts: &[
] },
PanelWords { panel: "inventory", title: "Inventory", reads: &[], reader: "inventory", parts: &[
] },
PanelWords { panel: "shop", title: "NPC shop", reads: &[], reader: "shop", parts: &[
] },
];