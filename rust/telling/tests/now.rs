//! What "Reading now" says of a shop whose seller does not read. The words of all other parts are compared with Python's in `rust/books/words.jsonl`.

use std::collections::HashMap;

use leafpeek_telling::now::{Looked, Now, Values};
use types::{Accepted, PlayerShop, Snapshot, UnreadPart, Value};

fn shop(why: Option<&'static str>) -> Snapshot {
    let shop = PlayerShop {
        title: Some("Wares".to_owned()),
        seller: None,
        rows: Vec::new(),
        first_row_visible: None,
        last_row_visible: None,
        scroll_position: None,
        covered: Vec::new(),
        price_end_covered: Vec::new(),
        text_in_view: Vec::new(),
        own_open: None,
        buy_item: true,
        seller_unread: why.map(Into::into),
        seller_letters: vec![("Q".to_owned(), 3)],
        seller_info: true,
    };
    Snapshot(vec![("player_shop", Accepted { value: Some(Value::PlayerShop(shop)), read_at: 1.0, visible: true })])
}

/// The panels that are told after three pictures, each with what does not read.
fn told(values: &Snapshot, areas: &[(&'static str, &'static str)], unread: &[UnreadPart]) -> Vec<(String, Vec<String>)> {
    let mut now = Now::new(HashMap::from([("player_shop".to_owned(), "player_shop".to_owned()), ("minimap".to_owned(), "minimap".to_owned())]));
    for (number, time) in [(1, 1.0), (2, 2.0), (3, 3.0)] {
        let looked = Looked { number, time: Some(time), taken: true, areas: areas.to_vec(), unread: unread.to_vec(), ..Looked::default() };
        now.see(&looked, Values::of(values));
    }
    now.entries(&[]).into_iter().map(|entry| (entry.panel, entry.unread.into_iter().map(|one| one.text).collect())).collect()
}

#[test]
fn a_seller_that_does_not_read_is_told_with_what_is_over_the_name() {
    let said = |why| told(&shop(why), &[("player_shop", "")], &[]);
    let of = |text: &str| vec![("player_shop".to_owned(), vec![text.to_owned()])];
    assert_eq!(said(Some("covered")), of("Something covers the seller's name, so it does not read."));
    assert_eq!(said(Some("in_view")), of("The seller's name does not read, though nothing covers it."));
    assert_eq!(said(None), of("The seller's name does not read."));
}

/// Nothing is read of such a shop, so nothing is said of it, as of one that is not open.
#[test]
fn a_shop_whose_coin_is_hidden_is_no_panel_in_the_picture() {
    let hidden = UnreadPart { reader: "player_shop", part: "window", code: "coin_hidden", facts: Vec::new(), place: None };
    assert_eq!(told(&Snapshot::default(), &[("minimap", "")], &[hidden]).into_iter().map(|(panel, _)| panel).collect::<Vec<_>>(), ["minimap"]);
}
