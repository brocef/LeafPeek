//! Which item "To sell" is said to be for, from drawn pictures of a drag as a browser sends them, through the reader and the rule.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

extern crate reader as leafpeek_reader;

#[path = "../../reader/tests/made_inventory/mod.rs"]
mod made_inventory;

use leafpeek_market::to_sell::{Following, Item, Picture};
use made_inventory::{AT, AWAY, Made, USUAL, corner, every_way, from_a_browser, item, seen};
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

/// The window opens over the inventory. A click anywhere on it ends nothing, but a hand that is still on the slot from which it picks the next item does.
#[test]
fn a_click_on_the_window_keeps_its_item_and_the_next_item_ends_it() {
    let (dagger, scimitar) = (item("06aabe5a2198b46b"), item("2490588774ef3ae1"));
    let slots = [(4, &dagger), (9, &scimitar)];
    let (x, y) = corner(4);
    let window = (AT.0 - 100, AT.1 + 100);
    let in_a_tab = |one: DraggedItem| DraggedItem { tab: Some("etc".into()), part: Some("whole".into()), ..one };
    for way in every_way() {
        let picture = |time, made: Made, open: bool| Picture { time, window: open.then_some(Some(false)), inventory: Some(in_a_tab(seen(&made, way))), ..Picture::default() };
        let opened = |hand: &str, (x, y): (usize, usize)| {
            let mut made = Made::new(&slots);
            made.window_to_sell(window);
            made.hand(hand, (y as i64 - 9, x as i64 - 12))
        };
        let after = |clicks: &[(usize, usize)]| {
            let mut first = Made::new(&slots);
            first.description((x + 16, y + 46), &dagger);
            let first = picture(1.0, first.hand("open", (y as i64 + 4, x as i64 + 2)), false);
            let named = Item { name: "Tree Branch".to_owned(), improved: 0, id: None, numbers: None, whole: false, twice: false };
            let mut following = Following::default();
            following.take(&Picture {
                description: true,
                described: Some(named),
                elsewhere: way.is_some() && first.inventory.as_ref().unwrap().at_description != Some(true),
                ..first
            });
            following.take(&picture(1.25, Made::new(&slots).dragging(&dagger, AWAY, USUAL, 0), false));
            following.take(&picture(1.5, opened("open", (200, 300)), true));
            assert!(following.item().is_some(), "{way:?}: known when the window opens");
            for (number, at) in clicks.iter().enumerate() {
                following.take(&picture(1.75 + number as f64 / 4.0, opened("closed", *at), true));
            }
            following.item().map(Item::title)
        };
        let on_it = [(110, 20), (125, 60), (200, 100), (20, 120), (225, 135)].map(|(x, y)| (window.0 + x, window.1 + y));
        assert_eq!(after(&on_it).as_deref(), Some("Tree Branch"), "{way:?}");
        let (x, y) = corner(9);
        assert_eq!(after(&[on_it[0], (x + 10, y + 10), on_it[1]]), None, "{way:?}: the next item");
    }
}
