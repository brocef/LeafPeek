//! Which item "To sell" is said to be for, from drawn pictures of a drag as a browser sends them, through the reader and the rule.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

extern crate reader as leafpeek_reader;

#[path = "../../reader/tests/made_inventory/mod.rs"]
mod made_inventory;

use leafpeek_market::to_sell::{Following, Item, Picture};
use made_inventory::{AWAY, Made, USUAL, corner, from_a_browser, item};
use picture::sent::WAYS;
use types::DraggedItem;

/// One item is described, and the other one is taken from its slot and dropped before the next picture. Until 2026-12-31 an Orihalcon Ingot was taken for a Silver Ingot: its own
/// slot was ruled out for a few pixels, and the other one's fits.
#[test]
fn an_item_that_was_only_described_is_never_taken_for_the_dragged_one() {
    let items = [
        ("Silver Ingot", "c879563971a042ca"),
        ("Orihalcon Ingot", "21fcc6df2089d4c4"),
        ("Bronze Ingot", "b21db3f4e6a43ff0"),
        ("Orihalcon Ore", "8c6ca2dd5de3ab9a"),
        ("Silver Ore", "8d658683dfabfc3a"),
        ("Tree Branch", "06aabe5a2198b46b"),
        ("Slime Bubble", "39a117d9c49b75eb"),
        ("Forked Dagger", "ce319f40203be148"),
    ]
    .map(|(name, picture)| (name, item(picture)));
    let (x, y) = corner(0);
    // The drawn inventory has neither a chosen tab nor a scroll bar
    let in_a_tab = |one: DraggedItem| DraggedItem { tab: Some("etc".into()), part: Some("whole".into()), ..one };
    // Off the blocks of colour in both ways, where an item's colours run farthest into the empty ground
    for way in WAYS.into_iter().filter(|(_, start)| *start == (1, 1)) {
        let mut known = Vec::new();
        for (name, described) in &items {
            let mut first = Made::new(&[(0, described)]);
            first.description((x + 16, y + 46), described);
            let first = in_a_tab(from_a_browser(&first.hand("open", (y as i64 + 4, x as i64 + 2)), way).unwrap());
            let item = Item { name: (*name).to_owned(), improved: 0, id: None, numbers: None, whole: false, twice: false };
            let described_first =
                Picture { time: 1.0, description: true, described: Some(item), elsewhere: first.at_description != Some(true), inventory: Some(first), ..Picture::default() };
            for (other, dragged) in &items {
                for ground in [None, Some([20, 25, 30])] {
                    let mut away = if name == other { Made::new(&[(0, described)]) } else { Made::new(&[(0, described), (12, dragged)]) };
                    ground.into_iter().for_each(|ground| away.fill(120, 240, 200, 160, ground));
                    let away = in_a_tab(from_a_browser(&away.dragging(dragged, AWAY, USUAL, 0), way).unwrap());
                    let open = DraggedItem { hand: None, fits: vec![], unknown: vec![], ..away.clone() };
                    let mut following = Following::default();
                    following.take(&described_first);
                    following.take(&Picture { time: 1.5, inventory: Some(away), ..Picture::default() });
                    following.take(&Picture { time: 2.0, window: Some(Some(false)), inventory: Some(open), ..Picture::default() });
                    let said = following.item().map(Item::title);
                    assert!(said.is_none() || name == other, "{way:?}, before {ground:?}: {name} described, {other} dragged, and {said:?} named");
                    known.extend(said);
                }
            }
        }
        println!("{way:?}: known {known:?}");
        assert!(known.len() >= 8, "{way:?}: {known:?}");
    }
}
