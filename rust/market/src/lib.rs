//! The Market Analyzer: it records the shops of other players that the player looks at, and tells what an item sells for. It follows
//! `leafpeek/plugins/market_analyzer/`, with a file here for each file there.

// One line for each file, in the order of their names.
pub mod analyzer;
pub mod checks;
pub mod counts;
pub mod dates;
pub mod db;
pub mod field;
pub mod groups;
pub mod hovers;
pub mod later;
pub mod looks;
pub mod names;
pub mod npc;
pub mod ordered;
pub mod page;
pub mod pairing;
pub mod pictures;
pub mod prices;
#[cfg(feature = "proof")]
pub mod proof;
pub mod rows;
pub mod scrolling;
pub mod shops;
pub mod slot_sales;
pub mod small;
pub mod sold;
pub mod spot;
pub mod spot_price;
pub mod stacks;
pub mod stocking;
pub mod store;
pub mod to_sell;
pub mod under_mouse;
pub mod verdict;
pub mod visit;
pub mod visits;
pub mod worlds;
