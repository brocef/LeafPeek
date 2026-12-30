//! The situations that came after LeafPeek 0.3.0, as `rust/market/tests/` has them, each from its beginning: what earlier shops asked is seen in the same run.

use super::evening::{AVENGER, BAZLUD, CLEAN_BAZLUD, Evening, ME, Mouse, Offer, Scene, Shop, TO_SELL, Thing, hand, own, shop, thing};
use crate::played::Run;

const DOLL: Thing = thing("Lupin Doll");
const STARS: Thing = thing("Kumbi Throwing Stars");
const SELLERS: [&str; 3] = ["SellerA", "SellerB", "SellerC"];
const GONE: Scene = Scene { shop: None, mouse: None, hand: None, to_sell: None, info: None, coin_hidden: false, numbers_unread: false };

fn with(shop: &Shop) -> Scene {
    Scene { shop: Some(shop.clone()), ..GONE }
}

/// Three shops sold the item for one price and ask another, and the player asked `mine` for it.
fn known(evening: &mut Evening, item: Thing, sold: i64, listed: i64, mine: i64) {
    for seller in SELLERS {
        evening.visit(shop("Cheap wares", Some(seller), &[(item.name, sold, 0, 1), (item.name, listed, 2, 1), ("Leaf", 70, 5, 1)]));
    }
    evening.visit(own(false, &[(item.name, mine, 1, 1)]));
}

/// `to_sell` and `dragged_item`: what stands beside the window for each kind of item, and what does not.
fn to_sell() -> Vec<Run> {
    let stocked = own(false, &[("Garnet", 760, 1, 1)]);
    let mut runs = Vec::new();
    for (name, item, ticked, [sold, listed, mine]) in
        [("a thing", DOLL, false, [130, 150, 124]), ("throwing stars", STARS, true, [130_000, 150_000, 140_000]), ("a piece of equipment", BAZLUD, true, [380_000, 420_000, 400_000])]
    {
        let mut one = Evening::new(format!("to sell: {name}"));
        known(&mut one, item, sold, listed, mine);
        one.drag(item, Some(&stocked), TO_SELL, Some(ticked));
        // Its box is ticked, does not read, and is ticked no more
        for ticked in [Some(true), None, Some(false)] {
            one.see(0.25, &Scene { to_sell: Some((TO_SELL, ticked)), ..with(&stocked) });
        }
        // It moves, and stands still again
        for _ in 0..3 {
            one.see(0.25, &Scene { to_sell: Some(((720, 330), Some(ticked))), ..with(&stocked) });
        }
        one.see(0.25, &with(&stocked));
        one.watch(0.75, &Scene { to_sell: Some((TO_SELL, Some(ticked))), ..with(&stocked) }); // without a drag of its own
        one.nothing();
        runs.push(one.ends());
    }
    let mut one = Evening::new("to sell: without a shop, in an open one, and where the window covers it");
    known(&mut one, DOLL, 130, 150, 124);
    one.drag(DOLL, None, TO_SELL, Some(false));
    one.nothing();
    one.drag(DOLL, Some(&own(true, &[("Garnet", 760, 1, 1)])), TO_SELL, Some(false));
    one.nothing();
    one.drag(DOLL, Some(&stocked), TO_SELL, Some(false));
    one.watch(3.0, &Scene { to_sell: Some((TO_SELL, Some(false))), ..GONE });
    runs.push(one.ends());
    let mut one = Evening::new("to sell: what is not known");
    one.drag(DOLL, Some(&stocked), TO_SELL, Some(false));
    one.see(0.25, &with(&stocked));
    one.drag(thing("Leaf"), Some(&stocked), TO_SELL, Some(false));
    one.see(0.25, &with(&stocked));
    one.drag(BAZLUD, Some(&stocked), TO_SELL, Some(true));
    one.see(0.25, &with(&stocked));
    one.drag(Thing { numbers: None, ..BAZLUD }, Some(&stocked), TO_SELL, Some(true));
    one.see(0.25, &with(&stocked));
    one.drag(DOLL, Some(&stocked), TO_SELL, Some(true)); // the box says that it is another item
    runs.push(one.ends());
    for (scale, text_size) in [(1, 1.0), (1, 2.0), (2, 1.0), (1, 6.0)] {
        let mut one = Evening::new(format!("to sell: near the edges at scale {scale} and text size {text_size}"));
        (one.scale, one.text_size) = (scale, text_size);
        known(&mut one, DOLL, 130, 150, 124);
        for corner in [(500, 10), (500, 626), (1134, 300), (0, 0), (1134, 626), (500, 320)] {
            one.drag(DOLL, Some(&stocked), corner, Some(false));
            one.see(0.25, &with(&stocked));
        }
        runs.push(one.ends());
    }
    runs
}

/// `dragged_item`: which slots can be the item's, picture by picture.
fn drags() -> Run {
    let mut one = Evening::new("dragged: what settles the item and what does not");
    let stocked = with(&own(false, &[("Garnet", 760, 1, 1)]));
    let twin = (9, BAZLUD);
    let on = |item, slot, at_edge| Scene { mouse: Some(Mouse::Slot(item, slot, at_edge)), ..stocked.clone() };
    let holds = |mouse, fits: &[(i64, Thing)], unknown: &[i64]| Scene { hand: Some(hand(BAZLUD, mouse, fits, unknown)), ..stocked.clone() };
    let slot = || holds(Some(8), &[], &[7, 8, 9]);
    let away = |fits: &[(i64, Thing)]| holds(None, fits, &[]);
    let mut other_tab = away(&[(8, BAZLUD)]);
    other_tab.hand.iter_mut().for_each(|hand| hand.tab = Some("use".into()));
    let mut scrolled = away(&[(8, BAZLUD)]);
    scrolled.hand.iter_mut().for_each(|hand| hand.part = Some("40".to_owned()));
    let drags: [&[Scene]; 14] = [
        &[on(BAZLUD, 8, false), slot(), away(&[(8, BAZLUD), twin])],
        &[on(BAZLUD, 8, false), away(&[(8, BAZLUD), twin])],
        &[on(BAZLUD, 8, false), away(&[(8, BAZLUD)])],
        &[on(BAZLUD, 8, false), holds(None, &[(8, BAZLUD)], &[20])],
        &[on(BAZLUD, 8, false), slot()],
        &[on(BAZLUD, 8, false), slot(), away(&[(8, DOLL)])],
        &[on(BAZLUD, 8, false), slot(), away(&[])],
        &[on(BAZLUD, 8, false), slot(), other_tab],
        &[on(BAZLUD, 8, false), slot(), scrolled],
        &[on(BAZLUD, 8, false), slot(), stocked.clone(), away(&[(8, BAZLUD)])],
        &[on(BAZLUD, 8, true), slot(), away(&[(8, BAZLUD), twin])],
        &[on(BAZLUD, 8, true), on(BAZLUD, 8, true), slot(), away(&[(8, BAZLUD), twin])],
        &[on(CLEAN_BAZLUD, 8, true), on(BAZLUD, 8, true), slot(), away(&[(8, BAZLUD), twin])],
        &[on(BAZLUD, 9, true), on(BAZLUD, 8, true), slot(), away(&[(8, BAZLUD), twin])],
    ];
    for pictures in drags {
        pictures.iter().for_each(|scene| one.see(0.25, scene));
        one.watch(0.5, &Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        one.see(0.25, &Scene { hand: Some(hand(BAZLUD, None, &[(3, BAZLUD)], &[])), to_sell: Some((TO_SELL, None)), ..stocked.clone() });
        one.watch(0.5, &stocked);
    }
    // Pictures that are too far apart say nothing of each other
    for apart in [0.6, 0.625] {
        for scene in [on(BAZLUD, 8, false), slot(), away(&[(8, BAZLUD)]), Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() }] {
            one.see(apart, &scene);
            one.see(0.0, &scene); // the same picture is told again
        }
        one.see(0.25, &Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        one.nothing();
    }
    one.ends()
}

const OPAL: &[Offer] = &[("Opal", 100, 3, 1), ("Garnet", 5, 1, 1)];

/// Shops whose seller does not read: their rows are kept without a name.
fn unnamed() -> Vec<Run> {
    let mut one = Evening::new("unnamed: what sold before the name read");
    one.watch(5.0, &with(&shop("Wares", Some("SellerA"), &[("Opal", 100, 10, 1)])));
    (0..8).for_each(|_| one.see(50.0, &GONE));
    let now = [("Opal", 100, 8, 1)];
    one.watch(5.0, &with(&shop("Wares", None, &now)));
    one.watch(5.0, &with(&shop("Wares", Some("SellerA"), &now)));
    one.nothing();
    let mut runs = vec![one.ends()];

    let mut one = Evening::new("unnamed: prices of shops without a name count beside the others");
    for (title, seller, sold, asked) in [("One", None, 100, 120), ("Two", None, 110, 130), ("Three", Some("SellerB"), 105, 125)] {
        one.visit(shop(title, seller, &[("Opal", sold, 0, 1), ("Opal", asked, 4, 1), ("Bazlud", 400_000, 1, 1)]));
    }
    let fourth = shop("Fourth", Some("SellerC"), &[("Opal", 200, 1, 1), ("Bazlud", 300_000, 1, 1), ("Red Potion", 60, 100, 10)]);
    one.watch(3.0, &with(&fourth));
    for (row, item) in [(0, thing("Opal")), (1, BAZLUD), (2, thing("Red Potion"))] {
        one.watch(1.0, &Scene { mouse: Some(Mouse::Row(item, row)), ..with(&fourth) });
    }
    one.nothing();
    // The same shop, whose title is covered for a moment, and whose name never reads
    let mut wares = shop("Wares", None, &[("Opal", 100, 0, 1), ("Opal", 200, 1, 1)]);
    one.watch(3.0, &with(&wares));
    wares.title = None;
    one.watch(1.0, &with(&wares));
    one.nothing();
    runs.push(one.ends());

    let mut one = Evening::new("unnamed: a page whose button was never seen, and a long look");
    let mut wares = shop("Wares", None, OPAL);
    one.watch(3.0, &with(&wares));
    (wares.buttons, wares.page) = (false, (1, 2));
    wares.rows = vec![("Topaz", 7, 1, 1)];
    one.watch(12.0, &with(&wares));
    wares.buttons = true;
    one.watch(12.0, &with(&wares));
    // The next shop follows at once
    one.watch(3.0, &with(&shop("Wares", Some("SellerA"), OPAL)));
    one.watch(3.0, &with(&shop("Other wares", None, OPAL)));
    one.watch(3.0, &with(&Shop { seller: None, own_open: None, ..own(true, &[("Pearl", 100, 1, 1)]) }));
    one.watch(1.0, &with(&shop("Third wares", None, OPAL)));
    // LeafPeek ends while a look is open, and starts again on what it wrote
    one.writing.message(types::protocol::send::goodbye());
    one.hello();
    one.watch(3.0, &with(&shop("Fourth", Some("SellerB"), OPAL)));
    one.nothing();
    runs.push(one.ends());
    runs
}

/// `character_info`: the seller's name from the window that SELLER INFO opens.
fn character_info() -> Vec<Run> {
    let covered = with(&shop("Wares", None, OPAL));
    let proves = |name| Scene { info: Some(("same", Some(name))), ..covered.clone() };
    let says = |answer| Scene { info: Some((answer, None)), ..covered.clone() };
    let mut one = Evening::new("character info: the window proves the name");
    one.watch(3.0, &covered);
    one.see(0.25, &proves("SellerA"));
    one.see(0.25, &proves("SellerA"));
    one.watch(2.0, &covered); // the window is closed, and the name holds
    one.watch(2.0, &Scene { coin_hidden: true, ..covered.clone() });
    one.watch(1.0, &covered);
    one.nothing();
    one.watch(3.0, &covered); // the next shop has none
    one.nothing();
    let mut runs = vec![one.ends()];

    let mut one = Evening::new("character info: what proves nothing, and the advice");
    one.watch(3.0, &proves("SellerA")); // it was open before the shop
    one.watch(1.0, &covered);
    for answer in ["other", "not_enough", "in_part"] {
        one.watch(3.0, &says(answer));
        one.watch(0.5, &covered);
    }
    one.watch(1.0, &proves(ME)); // the player's own
    one.watch(0.5, &covered);
    one.see(0.25, &proves("SellerA"));
    one.see(0.25, &proves("SellerB"));
    one.see(0.25, &proves("SellerA"));
    one.watch(0.5, &covered);
    let mut in_view = shop("Wares", None, OPAL);
    in_view.covered = false;
    one.watch(1.0, &with(&in_view));
    one.watch(0.5, &proves("SellerA"));
    one.watch(0.5, &proves("SellerB")); // two names for one shop
    one.watch(1.0, &covered);
    one.nothing();
    runs.push(one.ends());

    // Letters that are seen speak against a name, and for it
    let lettered = |letters: &[(&str, i64)]| {
        let mut shop = shop("Wares", None, OPAL);
        shop.letters = letters.iter().map(|(letter, column)| ((*letter).to_owned(), *column)).collect();
        with(&shop)
    };
    let mut one = Evening::new("character info: letters against the name");
    one.watch(1.0, &covered);
    one.watch(0.5, &proves("SellerA"));
    one.watch(1.0, &lettered(&[("W", 24), ("k", 40)]));
    one.watch(0.5, &covered);
    one.watch(0.5, &proves("SellerA"));
    one.watch(1.0, &covered);
    one.watch(1.0, &with(&shop("Wares", Some("SellerA"), OPAL)));
    one.watch(1.0, &lettered(&[("W", 24), ("k", 40)]));
    one.watch(1.0, &covered);
    one.nothing();
    runs.push(one.ends());
    runs
}

/// Each label beside a row follows its row, and each line beside the description follows that.
fn labels() -> Vec<Run> {
    let rows = [("Red Potion", 50, 1, 1), ("Blue Avenger", 2_300_000, 1, 1), ("Leaf", 70, 1, 1)];
    let mut runs = Vec::new();
    for seller in [Some("SellerD"), None] {
        let mut one = Evening::new(format!("labels: beside the rows of {}", if seller.is_some() { "a seller" } else { "a shop without a name" }));
        for (seller, more) in SELLERS.into_iter().zip([0, 10, 20]) {
            let first = shop("Cheap wares", Some(seller), &[("Red Potion", 60 + more, 0, 1), ("Red Potion", 80 + more, 9, 1), ("Blue Avenger", 1_900_000 + 1000 * more, 1, 1)]);
            one.watch(1.0, &with(&first));
            one.watch(1.0, &Scene { mouse: Some(Mouse::Row(AVENGER, 2)), ..with(&first) });
            one.nothing();
        }
        let mut wares = shop("Made-up wares", seller, &rows);
        one.watch(3.0, &with(&wares));
        one.watch(1.5, &Scene { mouse: Some(Mouse::Row(AVENGER, 1)), ..with(&wares) });
        one.see(0.25, &Scene { mouse: Some(Mouse::Row(AVENGER, 1)), numbers_unread: true, ..with(&wares) });
        wares.moved = 60;
        one.watch(0.75, &with(&wares));
        // One is sold, so the rows below it move up
        wares.rows.remove(0);
        one.watch(1.0, &with(&wares));
        one.writing.message(types::protocol::send::settings(super::settings(-30, 40, 1)));
        one.watch(0.5, &with(&wares));
        one.nothing();
        runs.push(one.ends());
    }
    runs
}

/// The own shop: what an NPC pays, what sells, and what the player asked before; on another server too.
fn own_shop() -> Run {
    let mut one = Evening::new("the own shop, an NPC's prices and another server");
    for seller in SELLERS {
        one.visit(shop("Cheap wares", Some(seller), &[("Lupin Doll", 90, 0, 1), ("Kumbi Throwing Stars", 130_000, 1, 500), ("Garnet", 800, 0, 1)]));
    }
    let rows = [("Lupin Doll", 80, 10, 1), ("Kumbi Throwing Stars", 1_000, 1, 500), ("Bazlud", 9_000, 1, 1), ("Garnet", 760, 4, 2)];
    let mut mine = own(false, &rows);
    one.watch(3.0, &with(&mine));
    for (row, item) in [(0, DOLL), (1, STARS), (2, CLEAN_BAZLUD)] {
        one.watch(1.0, &Scene { mouse: Some(Mouse::Row(item, row)), ..with(&mine) });
    }
    one.watch(1.0, &Scene { mouse: Some(Mouse::Slot(DOLL, 3, false)), ..with(&mine) });
    one.watch(3.0, &with(&mine));
    mine.own_open = Some(true);
    one.watch(2.0, &with(&mine));
    mine.rows = vec![("Lupin Doll", 80, 6, 1), ("Kumbi Throwing Stars", 1_000, 0, 500), ("Bazlud", 9_000, 1, 1), ("Garnet", 760, 4, 2)];
    one.watch(3.0, &with(&mine));
    one.nothing();
    one.server = Some("Bera");
    let at = one.now;
    one.writing.event("whereabouts_changed", at, vec![("server", "Bera".into()), ("channel", Some(3).into()), ("since", at.into())]);
    one.visit(shop("Cheap wares", Some("SellerA"), &[("Lupin Doll", 200, 3, 1)]));
    (one.server, one.me) = (None, None);
    one.visit(shop("Cheap wares", Some("SellerB"), &[("Lupin Doll", 210, 3, 1)]));
    one.ends()
}

pub fn runs() -> Vec<Run> {
    let mut runs = to_sell();
    runs.push(drags());
    runs.extend(unnamed());
    runs.extend(character_info());
    runs.extend(labels());
    runs.push(own_shop());
    runs
}
