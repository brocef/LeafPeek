//! What an NPC shop pays, as the player sees it in their own shop: a made-up shop is shown to the plugin picture by picture, and its drawings are read. The prices
//! are the item table's; the market values come from made-up visits of other shops.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod folder;
mod shown;

use shown::{Evening, Item, Mouse, OTHER, Shop, item, shop};

const CAP: &str = "Brown Skullcap";

#[test]
fn a_row_shows_the_npc_price_while_the_shop_is_stocked_and_once_it_is_open() {
    let mut labels = Vec::new();
    for open in [Some(false), Some(true)] {
        let mut evening = Evening::new(&format!("stocked-{open:?}"), &[("Orange Mushroom Cap", 1190)], &[("Orange Mushroom Cap", 1300)]);
        let drawn = evening.after_a_moment(&Shop { open, ..shop(&[item("Orange Mushroom Cap", 1050)]) }, Mouse::Nowhere);
        assert_eq!(drawn.beside(0), ["-12%", "1,050", "NPC 8", "market sold 1,190, listed 1,300"]);
        assert!(drawn.card(&[]).iter().any(|line| line.starts_with("Your shop")));
        labels.push(drawn.shapes(&[]));
    }
    assert_eq!(labels[0], labels[1]);
}

#[test]
fn a_bundle_says_each_and_throwing_stars_a_plus() {
    let mut evening = Evening::new("each", &[], &[]);
    let stars = |per_bundle| Item { category: "Use", id: Some(2_070_003), per_bundle, ..item("Kumbi Throwing Stars", 150_000) };
    let drawn = evening.after_a_moment(&shop(&[Item { per_bundle: 100, ..item("Orange Mushroom Cap", 5000) }, stars(1), stars(700)]), Mouse::Nowhere);
    assert!(drawn.beside(0).contains(&"NPC 8 each".to_owned()), "{:?}", drawn.beside(0));
    for row in [1, 2] {
        assert!(drawn.beside(row).contains(&"NPC 1,500+".to_owned()), "{:?}", drawn.beside(row));
    }
    let (columns, rows) = drawn.table("Your shop");
    assert_eq!(columns, ["Item", "Deal", "Recorded", "NPC", "Market, sold", "Market, listed"]);
    assert_eq!([&rows[0][3], &rows[1][3]], [r#"{"text": "8"}"#, r#"{"text": "1,500+"}"#]);
    assert!(drawn.says("NPC: what an NPC shop pays you for one. “+”: more with each star in the stack."));
}

#[test]
fn nothing_is_shown_where_the_price_is_not_known() {
    let mut evening = Evening::new("unknown", &[], &[]);
    let rows = ["Arrows for Bows", "Leaf", "Blue Moon", "Wares That No Table Has", "Red Potion"].map(|name| item(name, 1050));
    let drawn = evening.after_a_moment(&shop(&rows), Mouse::Nowhere);
    let has = |row| drawn.beside(row).iter().any(|text| text.contains("NPC"));
    assert_eq!([0, 1, 2, 3, 4].map(has), [false, false, false, false, true]);
    assert!((0..4).all(|row| !drawn.beside(row).is_empty()));
    let (_, cells) = drawn.table("Your shop");
    assert!(cells[..4].iter().all(|row| row[3] == "\"–\""), "{cells:?}");
    assert!(drawn.says("NPC: what an NPC shop pays you for one.") && !drawn.says("more with each star"));
}

#[test]
fn equipment_shows_it_unchecked_and_scrolled_alike() {
    let mut evening = Evening::new("scrolled", &[], &[]);
    let mine = shop(&[Item { category: "Equip", ..item(CAP, 1050) }]);
    let drawn = evening.after_a_moment(&mine, Mouse::Nowhere);
    assert!(drawn.beside(0).contains(&"hover to check".to_owned()) && drawn.beside(0).contains(&"NPC 300".to_owned()), "{:?}", drawn.beside(0));
    for after in [1.5, 2.0, 2.5] {
        evening.see(after, Some(&mine), Mouse::OnScrolled(CAP));
    }
    let drawn = evening.see(3.0, Some(&mine), Mouse::OnScrolled(CAP));
    assert!(drawn.beside(0).iter().any(|text| text.contains("6 left")) && drawn.beside(0).contains(&"NPC 300".to_owned()), "{:?}", drawn.beside(0));
    assert_eq!(drawn.under()[0], "Brown Skullcap (+1): NPC 300");
}

#[test]
fn a_sold_row_and_every_other_shop_show_none() {
    let mut evening = Evening::new("others", &[], &[]);
    let rows = [Item { sold: true, ..item(CAP, 1050) }, item(CAP, 1050)];
    let drawn = evening.after_a_moment(&shop(&rows), Mouse::Nowhere);
    assert!(!drawn.beside(0).is_empty() && !drawn.beside(0).iter().any(|text| text.contains("NPC")));
    assert!(drawn.beside(1).contains(&"NPC 300".to_owned()));
    let (_, cells) = drawn.table("Your shop");
    assert_eq!([&cells[0][3], &cells[1][3]], ["\"–\"", r#"{"text": "300"}"#]);
    for (number, seller) in [Some(OTHER), None].into_iter().enumerate() {
        let mut evening = Evening::new(&format!("others-{number}"), &[], &[]);
        let drawn = evening.after_a_moment(&Shop { seller, open: None, ..shop(&rows) }, Mouse::On(CAP));
        assert!(!drawn.beside(1).is_empty() && !drawn.says("NPC"), "{seller:?}");
    }
}

#[test]
fn it_is_hidden_with_the_values() {
    let mut evening = Evening::new("hidden", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    let shown = |hidden: &[&str]| drawn.shapes(hidden).iter().any(|(_, _, text, _)| text.contains("NPC")) || drawn.card(hidden).iter().any(|line| line.contains("NPC"));
    assert!(shown(&[]) && shown(&["deals", "own_prices", "checks"]));
    assert!(!shown(&["values"]));
}

#[test]
fn the_sign_for_too_few_sales_stays_where_the_npc_price_has_no_room() {
    let stars = Item { category: "Use", id: Some(2_070_007), ..item("Hwabi Throwing Stars", 1050) };
    let mut evening = Evening::new("sign", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[stars]), Mouse::Nowhere);
    let mut at_one = drawn.beside(0);
    at_one.sort();
    assert_eq!(at_one, ["-", "1,050, market -", "NPC 25,000+"]);
    evening.text_size = 1.4;
    assert_eq!(evening.see(1.5, Some(&shop(&[stars])), Mouse::Nowhere).beside(0), ["-", "1,050, market -"]);
}

#[test]
fn an_item_in_the_inventory_gives_a_line_on_the_card_and_on_the_page() {
    let mut evening = Evening::new("inventory", &[("Orange Mushroom Cap", 300)], &[("Orange Mushroom Cap", 350)]);
    let drawn = evening.after_a_moment(&Shop { open: Some(false), ..shop(&[item(CAP, 1050)]) }, Mouse::On("Orange Mushroom Cap"));
    assert_eq!(drawn.hovered().unwrap(), "NPC 8, market sold 300, listed 350");
    assert_eq!(drawn.under()[0], "Orange Mushroom Cap: NPC 8, market sold 300, listed 350");
    assert_eq!(drawn.under().len(), 4);
}

#[test]
fn equipment_that_takes_scrolls_gives_its_npc_price_alone_and_an_item_without_either_no_line() {
    let mut evening = Evening::new("equipment", &[(CAP, 5000)], &[(CAP, 6000)]);
    let mine = shop(&[item("Orange Mushroom Cap", 1050)]);
    assert_eq!(evening.after_a_moment(&mine, Mouse::On(CAP)).hovered().unwrap(), "NPC 300");
    evening.see(1.5, Some(&mine), Mouse::On("Arrows for Bows"));
    let drawn = evening.see(2.0, Some(&mine), Mouse::On("Arrows for Bows"));
    assert_eq!((drawn.hovered(), drawn.under()[0].as_str()), (None, "Arrows for Bows"));
}

#[test]
fn one_misread_picture_shows_no_other_item_s_price() {
    let mut evening = Evening::new("misread", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    let (right, wrong) = ("Orange Mushroom Cap", "Red Potion");
    // One picture says nothing yet, and after a misread one two have to agree again
    for (number, (name, line)) in
        [(right, None), (right, Some("NPC 8")), (wrong, None), (right, None), (right, Some("NPC 8")), (wrong, None), (wrong, Some("NPC 5"))].into_iter().enumerate()
    {
        let drawn = evening.see(number as f64 / 2.0, Some(&mine), Mouse::On(name));
        assert_eq!(drawn.hovered().as_deref(), line, "picture {number}");
        assert_eq!(drawn.under()[0], line.map_or_else(|| name.to_owned(), |line| format!("{name}: {line}")), "picture {number}");
    }
    // Also where the box goes right after the misread one
    evening.see(3.5, Some(&mine), Mouse::On(right));
    assert_eq!(evening.see(4.0, Some(&mine), Mouse::Nowhere).hovered(), None);
}

#[test]
fn the_line_goes_two_seconds_after_the_description() {
    let mut evening = Evening::new("goes", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    evening.after_a_moment(&mine, Mouse::On("Orange Mushroom Cap"));
    for (after, stays) in [(1.5, true), (2.5, true), (3.4, true), (3.5, false), (4.0, false)] {
        let drawn = evening.see(after, Some(&mine), Mouse::Nowhere);
        assert_eq!(drawn.hovered().is_some(), stays, "after {after}");
        assert_eq!(drawn.under().iter().any(|line| line.contains("NPC")), stays, "after {after}");
    }
}

#[test]
fn a_description_that_did_not_read_brings_back_no_earlier_item() {
    let mut evening = Evening::new("again", &[], &[]);
    let mine = shop(&[item(CAP, 1050)]);
    evening.after_a_moment(&mine, Mouse::On("Orange Mushroom Cap"));
    for (after, mouse) in [(1.5, Mouse::Unread), (2.0, Mouse::Unread), (2.5, Mouse::Nowhere), (3.0, Mouse::Nowhere)] {
        let drawn = evening.see(after, Some(&mine), mouse);
        assert!(drawn.hovered().is_none() && !drawn.under().iter().any(|line| line.contains("NPC")), "after {after}");
    }
    evening.see(3.5, Some(&mine), Mouse::On("Orange Mushroom Cap"));
    assert_eq!(evening.see(4.0, Some(&mine), Mouse::On("Orange Mushroom Cap")).hovered().unwrap(), "NPC 8");
}

#[test]
fn the_line_goes_when_the_own_shop_is_left() {
    let mut evening = Evening::new("left", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    assert!(drawn.hovered().is_some() && drawn.under()[0].contains("NPC 8"));
    let drawn = evening.see(1.1, None, Mouse::Nowhere);
    assert!(drawn.hovered().is_none() && !drawn.under().iter().any(|line| line.contains("NPC")));
}

#[test]
fn the_line_goes_when_another_shop_opens() {
    let mut evening = Evening::new("another", &[], &[]);
    let drawn = evening.after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::On("Orange Mushroom Cap"));
    assert!(drawn.hovered().is_some() && drawn.under()[0].contains("NPC 8"));
    let other = Shop { seller: Some(OTHER), title: "Other wares", open: None, ..shop(&[item("Red Potion", 90)]) };
    let drawn = evening.see(1.1, Some(&other), Mouse::Nowhere);
    assert!(!drawn.says("NPC"));
}

#[test]
fn only_the_own_shop_has_the_column() {
    let mine = Evening::new("column-own", &[], &[]).after_a_moment(&shop(&[item(CAP, 1050)]), Mouse::Nowhere);
    assert_eq!(mine.table("Your shop").0.join(" "), "Item Deal Recorded NPC Market, sold Market, listed");
    let mut evening = Evening::new("column", &[], &[]);
    let other = Shop { seller: Some(OTHER), open: None, ..shop(&[item(CAP, 1050)]) };
    let (columns, rows) = evening.after_a_moment(&other, Mouse::Nowhere).table("Seller D");
    assert_eq!((columns.join(" "), rows[0].len()), ("Item Deal Recorded Market value".to_owned(), 4));
}
