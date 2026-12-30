//! What the player sees of a price for a shop's spot: "spot?" beside its row and on the page, and no such price where one of the item is told. A made-up shop is
//! shown to the plugin picture by picture; what an NPC shop pays is the item table's.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod folder;
mod shown;

use shown::{Drawing, Evening, Item, Mouse, OTHER, Shop, item, list, shop, text};
use types::Json;
use types::protocol::send;

/// An NPC pays 80 mesos for it.
const ORE: &str = "Silver Ore";
const SPOT: i64 = 500_000;

fn of_other(rows: &[Item]) -> Shop {
    Shop { seller: Some(OTHER), open: None, ..shop(rows) }
}

fn sold(one: Item) -> Item {
    Item { sold: true, ..one }
}

/// The card's line of the open shop.
fn line(drawn: &Drawing, hidden: &[&str]) -> String {
    drawn.card(hidden).into_iter().find(|line| line.contains("'s shop: ")).unwrap()
}

#[test]
fn a_row_says_spot_in_place_of_a_percent_and_is_no_deal() {
    let mut evening = Evening::new("spot-row", &[(ORE, 400)], &[]);
    let rows = [item(ORE, SPOT), item(ORE, 200), item(ORE, 800), sold(item(ORE, SPOT)), sold(item(ORE, 400))];
    let drawn = evening.after_a_moment(&of_other(&rows), Mouse::Nowhere);
    assert_eq!(drawn.beside(0), ["spot?", "500K, market sold 400"]);
    assert_eq!(drawn.beside(1), ["-50%", "200, market sold 400"]);
    assert_eq!(drawn.beside(2), ["+100%", "800, market sold 400"]);
    assert_eq!(drawn.beside(3), ["spot?", "500K, market sold 400"]);
    assert_eq!(drawn.beside(4), ["400, market sold 400"]);
    let black = drawn.shapes(&[]).into_iter().filter(|(_, _, text, _)| text == "spot?").map(|(.., colour)| colour).collect::<Vec<_>>();
    assert_eq!(black, ["#000000", "#000000"]);
    // One good deal and one bad one: the row for 200, and the one for 800
    let alone = evening_of("spot-deals", &rows[1..3]);
    assert_eq!(line(&drawn, &[]), line(&alone, &[]));
}

fn evening_of(test: &str, rows: &[Item]) -> Drawing {
    Evening::new(test, &[(ORE, 400)], &[]).after_a_moment(&of_other(rows), Mouse::Nowhere)
}

#[test]
fn it_stands_where_no_value_is_known_and_goes_with_the_deals() {
    let mut evening = Evening::new("spot-unknown", &[], &[]);
    let drawn = evening.after_a_moment(&of_other(&[item(ORE, SPOT), item("Garnet Ore", 50)]), Mouse::Nowhere);
    assert_eq!(drawn.beside(0), ["spot?", "500K, market -"]);
    assert_eq!(drawn.beside(1), ["-", "50, market -"]);
    let says = |hidden: &[&str]| drawn.shapes(hidden).iter().any(|(_, _, text, _)| text == "spot?");
    assert!(says(&[]) && says(&["values"]) && says(&["values", "own_prices", "checks"]));
    assert!(!says(&["deals"]));
}

#[test]
fn the_own_shop_says_it_too_at_every_text_size() {
    let mut evening = Evening::new("spot-own", &[(ORE, 400)], &[(ORE, 450)]);
    let mine = shop(&[item(ORE, SPOT), sold(item(ORE, SPOT))]);
    let drawn = evening.after_a_moment(&mine, Mouse::Nowhere);
    assert_eq!(drawn.beside(0), ["spot?", "500K", "NPC 80", "market sold 400, listed 450"]);
    assert_eq!(drawn.beside(1), ["spot?", "500K", "market sold 400, listed 450"]);
    evening.text_size = 1.4;
    let larger = evening.see(1.5, Some(&mine), Mouse::Nowhere).beside(0);
    assert_eq!(larger[0], "spot?", "{larger:?}");
    assert!(larger.iter().any(|text| text.contains("sold 400")), "{larger:?}");
}

#[test]
fn a_shop_whose_seller_does_not_read_says_it_too() {
    let mut evening = Evening::new("spot-unnamed", &[], &[]);
    let drawn = evening.after_a_moment(&Shop { seller: None, open: None, ..shop(&[item(ORE, SPOT)]) }, Mouse::Nowhere);
    assert_eq!(drawn.beside(0)[0], "spot?");
}

/// The cells of a table's column, as they are written.
fn column(table: &Json, title: &str) -> Vec<String> {
    let place = list(table, "columns").iter().position(|name| name.text() == Some(title)).unwrap_or_else(|| panic!("{title}: {:?}", table.get("columns").map(Json::written)));
    list(table, "rows").iter().map(|row| list(row, "cells")[place].written_in_letters()).collect()
}

fn tables<'a>(parts: &'a [Json]) -> Vec<&'a Json> {
    parts.iter().filter(|part| text(part, "type") == "table").collect()
}

const CHIP: &str = r#"{"text": "spot?", "chip": true, "hint": "One cheap thing for a very high price: this shop probably sells its spot"}"#;

#[test]
fn the_page_says_it_in_the_open_shop_on_the_overview_and_in_what_was_recorded_last() {
    let mut evening = Evening::new("spot-page", &[(ORE, 400)], &[]);
    let rows = [item(ORE, SPOT), sold(item(ORE, SPOT)), item(ORE, 400)];
    evening.after_a_moment(&of_other(&rows), Mouse::Nowhere);
    let drawn = evening.see(20.0, Some(&of_other(&rows)), Mouse::Nowhere);
    let open = tables(drawn.section(OTHER))[0];
    let deals = column(open, "Deal");
    assert_eq!(same(&deals[0]), same(CHIP));
    assert!(deals[1].contains("SOLD") && deals[1].contains(r#""note": "spot?""#), "{deals:?}");
    assert!(deals[2].contains("0%") && !deals[2].contains("spot"), "{deals:?}");
    let card = tables(list(&drawn.0, "overview"))[0];
    assert_eq!(column(card, "Deal").iter().map(|cell| cell.contains("spot?")).collect::<Vec<_>>(), [true, true, false]);
    let newest = tables(drawn.section("Newest"))[0];
    let prices = column(newest, "Price, each");
    let spots: Vec<bool> = prices.iter().map(|cell| cell.contains(r#""note": "spot?""#)).collect();
    assert_eq!(spots.iter().filter(|spot| **spot).count(), 2, "{prices:?}");
    assert!(prices.iter().zip(&spots).all(|(price, spot)| price.contains("500000") == *spot), "{prices:?}");
}

/// A cell's fields in the order of their names.
fn same(cell: &str) -> Vec<String> {
    let cell = Json::parse(cell).unwrap();
    let mut fields: Vec<String> = cell.object().unwrap().iter().map(|(name, value)| format!("{name}: {}", value.written())).collect();
    fields.sort();
    fields
}

/// The page after an item was searched, while no shop is in sight.
fn searched(evening: &mut Evening, name: &str) -> Drawing {
    evening.runner.receive(&send::input("search", name)).unwrap();
    evening.see(60.0, None, Mouse::Nowhere)
}

#[test]
fn an_item_s_details_leave_it_out_and_say_so() {
    let mut evening = Evening::new("spot-details", &[(ORE, 400)], &[(ORE, 450)]);
    evening.after_a_moment(&of_other(&[item(ORE, SPOT)]), Mouse::Nowhere);
    evening.see(20.0, Some(&of_other(&[item(ORE, SPOT)])), Mouse::Nowhere);
    let drawn = searched(&mut evening, ORE);
    let parts = drawn.section(ORE);
    let all = Json::from(parts.to_vec()).written_in_letters();
    assert!(all.contains("1 price is left out: a shop that sells its spot."), "{all}");
    let listed = tables(parts).into_iter().find(|table| text(table, "title").starts_with("Listed now")).unwrap();
    let against = column(listed, "Against sold");
    assert_eq!(against.len(), 4, "{against:?}");
    assert_eq!(same(&against[3]), same(CHIP));
    assert!(against[..3].iter().all(|cell| cell.contains("+13%")), "{against:?}");
    let chart = parts.iter().find(|part| text(part, "type") == "chart").unwrap().written_in_letters();
    assert!(!chart.contains("500000"), "{chart}");
}

#[test]
fn an_item_seen_only_as_a_spot_has_no_figure_in_the_list_and_none_of_the_own_spot() {
    let mut evening = Evening::new("spot-only", &[], &[]);
    let mine = shop(&[item(ORE, SPOT)]);
    evening.after_a_moment(&mine, Mouse::Nowhere);
    evening.see(20.0, Some(&mine), Mouse::Nowhere);
    let drawn = evening.see(60.0, None, Mouse::Nowhere);
    let items = tables(drawn.section("Items recorded"))[0];
    for title in ["Sold", "Listed", "Lowest now", "7 days"] {
        let cell = &column(items, title)[0];
        assert!(cell.contains('–') && !cell.contains("500000"), "{title}: {cell}");
    }
    let all = Json::from(searched(&mut evening, ORE).section(ORE).to_vec()).written_in_letters();
    assert!(all.contains("only for your spot") && all.contains("1 price is left out"), "{all}");
}
