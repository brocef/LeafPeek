//! The situations that came after LeafPeek 0.3.0, as `rust/market/tests/` has them, each from its beginning: what earlier shops asked is seen in the same run.

use super::evening::{AVENGER, BAZLUD, CLEAN_BAZLUD, Evening, ME, Mouse, Offer, Scene, Shop, TO_SELL, Thing, hand, letters_of, own, shop, thing};
use crate::played::Run;

const DOLL: Thing = thing("Lupin Doll");
const STARS: Thing = thing("Kumbi Throwing Stars");
const SELLERS: [&str; 3] = ["SellerA", "SellerB", "SellerC"];
const GONE: Scene = Scene {
    shop: None,
    mouse: None,
    hand: None,
    to_sell: None,
    info: None,
    coin_hidden: false,
    numbers_unread: false,
    name_unread: false,
    mouse_unknown: false,
    info_unread: false,
    not_looked_for: &[],
    view: None,
};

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
    for (name, item, ticked, [sold, listed, mine]) in [
        ("a thing", DOLL, false, [130, 150, 124]),
        ("throwing stars", STARS, true, [130_000, 150_000, 140_000]),
        ("a piece of equipment", BAZLUD, true, [380_000, 420_000, 400_000]),
    ] {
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
fn drags(browser: bool) -> Run {
    let mut one = Evening::new(format!("dragged: what settles the item and what does not{}", if browser { ", from a browser" } else { "" }));
    one.browser = browser;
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
    // Something lies over the whole slot, so its picture says nothing of the item in it
    let mut under_all = away(&[(8, BAZLUD)]);
    under_all.hand.iter_mut().flat_map(|hand| &mut hand.fits).for_each(|slot| slot.picture = "------".repeat(3));
    let drags: [&[Scene]; 15] = [
        &[on(BAZLUD, 8, false), under_all],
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
    for apart in [0.6, 0.61, 0.625] {
        for scene in [on(BAZLUD, 8, false), slot(), away(&[(8, BAZLUD)]), Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() }] {
            one.see(apart, &scene);
            one.see(0.0, &scene); // the same picture is told again
        }
        one.see(0.25, &Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        one.nothing();
    }
    one.ends()
}

/// The same, for what the window "To sell" got wrong before a browser's pictures were read for it.
fn later_drags(browser: bool) -> Run {
    let mut one = Evening::new(format!("dragged: at the picture's edge, and an item that would outlive its window{}", if browser { ", from a browser" } else { "" }));
    one.browser = browser;
    let stocked = with(&own(false, &[("Garnet", 760, 1, 1)]));
    let on = |item, slot, at_edge| Scene { mouse: Some(Mouse::Slot(item, slot, at_edge)), ..stocked.clone() };
    let open = |ticked| Scene { to_sell: Some((TO_SELL, Some(ticked))), ..stocked.clone() };
    // One picture of a description at the edge is enough where no other slot fits, but not from a browser
    for scene in [
        on(BAZLUD, 8, true),
        Scene { hand: Some(hand(BAZLUD, Some(8), &[], &[7, 8, 9])), ..stocked.clone() },
        Scene { hand: Some(hand(BAZLUD, None, &[(8, BAZLUD)], &[])), ..stocked.clone() },
    ] {
        one.see(0.25, &scene);
    }
    one.watch(0.5, &open(true));
    one.watch(0.5, &stocked);
    // The next item is picked up while its description still stands, and its window opens before any picture without one
    one.drag(BAZLUD, stocked.shop.as_ref(), TO_SELL, Some(true));
    one.closed = true;
    one.see(0.25, &Scene { to_sell: Some((TO_SELL, Some(false))), ..on(DOLL, 3, false) });
    one.closed = false;
    one.watch(0.5, &open(false));
    one.watch(0.5, &stocked);
    // And without a description, by a hand that is still on the slot
    one.drag(BAZLUD, stocked.shop.as_ref(), TO_SELL, Some(true));
    one.see(0.25, &Scene { hand: Some(hand(DOLL, Some(3), &[], &[2, 3, 4])), ..open(true) });
    one.watch(0.5, &open(true));
    one.ends()
}

/// `dragged_item`: a description that was drawn before the inventory was scrolled, or its tab changed, counts for nothing until another one is seen.
fn scrolled() -> Run {
    const STRONGER: Thing = Thing { numbers: Some(("Dagger", &[("Weapon Attack", 73, 11)], 0)), ..BAZLUD };
    const IMPROVED: Thing = Thing { improved: 5, ..BAZLUD };
    const RENAMED: Thing = Thing { name: "Reef Claw", ..BAZLUD };
    const MORE_LEFT: Thing = Thing { numbers: Some(("Dagger", &[("Weapon Attack", 71, 9)], 2)), ..BAZLUD };
    let mut one = Evening::new("dragged: after the inventory was scrolled");
    let stocked = with(&own(false, &[("Garnet", 760, 1, 1)]));
    let on = |item, part, at_edge| Scene { mouse: Some(Mouse::Slot(item, 8, at_edge)), view: Some((Some("equip"), part)), ..stocked.clone() };
    let of = |part: &str, mouse, fits: &[(i64, Thing)], unknown: &[i64]| {
        let mut hand = hand(BAZLUD, mouse, fits, unknown);
        hand.part = Some(part.to_owned());
        Scene { hand: Some(hand), ..stocked.clone() }
    };
    let lets_go = |part| {
        let mut scene = of(part, None, &[], &[]);
        scene.hand.iter_mut().for_each(|hand| hand.hand = Some("open".into()));
        scene
    };
    let (first, second) = (Some("1"), Some("2"));
    let still = || on(BAZLUD, second, true);
    let unread = Scene { name_unread: true, ..still() };
    let elsewhere = Scene { mouse_unknown: true, ..on(BAZLUD, first, true) };
    let befores: Vec<Vec<Scene>> = vec![
        vec![still(), still()],
        vec![on(BAZLUD, first, true), still(), still()],
        vec![on(BAZLUD, first, false), on(BAZLUD, second, false)],
        vec![on(BAZLUD, first, true), unread.clone(), still()],
        vec![elsewhere, still()],
        vec![on(BAZLUD, first, true), still(), lets_go("2"), still(), still()],
        vec![on(CLEAN_BAZLUD, first, true), on(CLEAN_BAZLUD, second, true), still(), still()],
        vec![on(STRONGER, first, true), on(STRONGER, second, true), still(), still()],
        vec![on(MORE_LEFT, first, true), on(MORE_LEFT, second, true), still(), still()],
        vec![on(DOLL, first, true), on(DOLL, second, true), still(), still()],
        vec![on(STRONGER, second, true), still()],
        vec![on(MORE_LEFT, second, true), still()],
        vec![lets_go("1"), still(), still()],
        vec![on(BAZLUD, first, true), on(BAZLUD, None, true), on(BAZLUD, first, true), on(BAZLUD, first, true), still()],
        vec![still(), Scene { view: Some((None, second)), ..still() }, still()],
        vec![Scene { mouse_unknown: true, ..still() }],
        vec![still(), of("2", Some(8), &[], &[8]), still()],
        vec![unread],
        vec![still(), on(BAZLUD, None, true), still()],
        // Another number behind the name, or another name, with the same stats
        vec![on(IMPROVED, first, true), on(IMPROVED, second, true), still(), still()],
        vec![on(RENAMED, first, true), on(RENAMED, second, true), still(), still()],
        vec![on(IMPROVED, second, true), still()],
        vec![on(RENAMED, second, true), still()],
    ];
    for (twin, before) in befores.iter().flat_map(|before| [(true, before), (false, before)]) {
        let fits = [(8, BAZLUD), (9, BAZLUD)];
        one.see(0.25, &lets_go(if before.first().is_some_and(|scene| scene.view == Some((Some("equip"), first))) { "1" } else { "2" }));
        before.iter().for_each(|scene| one.see(0.25, scene));
        one.see(0.25, &of("2", Some(8), &[], &[7, 8, 9]));
        one.see(0.25, &of("2", None, if twin { &fits } else { &fits[..1] }, &[]));
        // The inventory's own words do not count while the window is open
        let mut inventory = lets_go("1").hand;
        inventory.iter_mut().for_each(|inventory| inventory.tab = Some("use".into()));
        for _ in 0..2 {
            one.see(0.25, &Scene { hand: inventory.clone(), to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        }
        // What the inventory showed under the window is no scrolling
        one.see(0.25, &lets_go("2"));
        one.see(0.25, &on(BAZLUD, second, false));
        one.see(0.25, &of("2", Some(8), &[], &[7, 8, 9]));
        one.see(0.25, &of("2", None, &fits, &[]));
        one.see(0.25, &Scene { hand: inventory.clone(), to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        one.see(0.25, &on(BAZLUD, second, false));
        one.see(0.25, &of("2", Some(8), &[], &[7, 8, 9]));
        one.see(0.25, &of("2", None, &fits, &[]));
        one.watch(0.5, &Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
        one.nothing(); // so that each begins anew
    }
    // The hand comes back to the slot, or was never on it, or the description is only found
    let away = |fits: &[(i64, Thing)]| of("2", None, fits, &[]);
    let mut found_alone = lets_go("2");
    found_alone.hand.iter_mut().for_each(|hand| hand.description = true);
    let mut described = of("2", None, &[(8, BAZLUD)], &[]);
    described.hand.iter_mut().for_each(|hand| hand.description = true);
    let twins = [(8, BAZLUD), (9, BAZLUD)];
    let sure = || on(BAZLUD, second, false);
    let slot = || of("2", Some(8), &[], &[7, 8, 9]);
    for drag in [
        vec![sure(), away(&twins), slot(), away(&twins)],
        vec![sure(), of("2", Some(4), &[], &[7, 8, 9]), away(&twins)],
        vec![sure(), found_alone, slot(), away(&twins[..1])],
        vec![sure(), described, away(&twins[..1])],
        vec![sure(), slot(), sure(), away(&twins[..1])],
        // A picture of a browser without the inventory, without the description, or without the window
        vec![sure(), slot(), Scene { not_looked_for: &["dragged_item"], ..away(&twins) }, away(&twins[..1])],
        vec![sure(), slot(), Scene { not_looked_for: &["dragged_item"], ..away(&twins) }],
        vec![sure(), Scene { not_looked_for: &["descriptions", "equipment_numbers"], ..slot() }, away(&twins[..1])],
        vec![sure(), slot(), away(&twins[..1]), Scene { not_looked_for: &["to_sell"], ..still() }],
        vec![still(), of("2", Some(8), &[], &[8]), still(), slot(), away(&twins)],
    ] {
        one.see(0.25, &lets_go("2"));
        drag.iter().for_each(|scene| one.see(0.25, scene));
        one.watch(0.5, &Scene { to_sell: Some((TO_SELL, Some(true))), ..stocked.clone() });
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

/// Shops whose seller does not read, near the limits of 2 and 10 seconds, on two servers, and with the own shop between them.
fn looks_at_the_limits() -> Vec<Run> {
    let mut one = Evening::new("unnamed: a name that reads after about 2 seconds");
    for (title, unnamed) in [("One", 1.7), ("Two", 1.72), ("Three", 1.75), ("Four", 1.8), ("Five", 1.85)] {
        let covered = with(&shop(title, None, OPAL));
        one.see(0.25, &covered);
        one.see(unnamed / 2.0, &covered);
        one.see(unnamed / 2.0, &covered);
        one.watch(1.0, &with(&shop(title, Some("SellerA"), OPAL)));
        one.nothing();
    }
    // Written after 2 seconds, and every 10 from then on
    for (title, passed) in [("Six", 1.95), ("Seven", 1.98), ("Eight", 2.0), ("Nine", 2.05)] {
        let covered = with(&shop(title, None, OPAL));
        one.see(0.25, &covered);
        one.see(passed, &covered);
        for after in [9.97, 0.05, 9.93, 0.05, 0.05] {
            one.see(after, &covered);
        }
        one.writing.same_picture(one.now + 0.5);
        one.nothing();
    }
    let mut runs = vec![one.ends()];

    let mut one = Evening::new("unnamed: another server, and the own shop");
    let covered = with(&shop("Wares", None, OPAL));
    one.server = None; // nobody knows it yet
    one.watch(2.5, &covered);
    one.server = Some("Windia");
    one.watch(3.0, &covered);
    one.server = Some("Bera");
    one.watch(3.0, &covered);
    one.server = None;
    one.watch(1.0, &covered);
    one.nothing();
    one.watch(3.0, &covered);
    one.server = Some("Windia");
    one.watch(3.0, &covered);
    one.channel = Some(7);
    one.watch(12.0, &covered);
    one.nothing();
    for own_open in [None, Some(true)] {
        let mut mine = Shop { own_open, ..own(true, &[("Pearl", 100, 1, 1)]) };
        one.watch(2.0, &with(&mine));
        (mine.seller, mine.own_open) = (None, None);
        one.watch(3.0, &with(&mine));
        one.no_picture(1.0);
        one.watch(3.0, &with(&mine));
        one.nothing();
    }
    // Known as the player's own by its button alone, since its name does not read
    one.watch(3.0, &with(&Shop { seller: None, ..own(true, &[("Garnet", 100, 1, 1)]) }));
    one.nothing();
    // Known as the player's own by its name alone, since its buttons do not read. What follows at once without a name may still be it
    one.watch(2.0, &with(&Shop { own_open: None, ..own(true, &[("Pearl", 100, 1, 1)]) }));
    one.watch(3.0, &covered);
    one.nothing();
    // An item that only such shops had is looked up in the player's own
    one.watch(1.0, &Scene { mouse: Some(Mouse::Slot(thing("Opal"), 3, false)), ..with(&own(false, &[("Opal", 90, 1, 1)])) });
    one.nothing();
    for name in ["Opal", "Garnet"] {
        one.searches(name); // a whole name opens the item in full
    }
    one.watch(3.0, &covered); // the numbers of what is unfolded change
    one.nothing();
    runs.push(one.ends());

    // Whether the rows in sight are kept: it is said while the button was seen with each of them
    let mut one = Evening::new("unnamed: rows and pages that the button was not seen with");
    let page = |rows: &[Offer], buttons, page, unread: &[usize]| with(&Shop { buttons, page, unread: unread.to_vec(), ..shop("Wares", None, rows) });
    let unread_page = |rows: &[Offer], unread: &[usize]| {
        with(&Shop {
            page_unread: true,
            unread: unread.to_vec(),
            buttons: unread.is_empty() && rows.len() == 2 && rows.iter().all(|row| row.0 != "Topaz"),
            ..shop("Wares", None, rows)
        })
    };
    let (a, b, c) = (("Opal", 100, 3, 1), ("Garnet", 5, 1, 1), ("Topaz", 7, 1, 1));
    for scene in [
        page(&[a, b], true, (0, 2), &[]),
        page(&[a, b], false, (0, 2), &[1]),
        page(&[a, c], false, (0, 2), &[0]),
        page(&[a, b], false, (0, 2), &[]),
        page(&[a, c], false, (0, 2), &[0, 1]),
        page(&[a, b], true, (0, 2), &[]),
        page(&[a, c], false, (1, 2), &[1]),
        page(&[a, c], false, (1, 2), &[0]),
        page(&[a, b], false, (0, 2), &[0]),
        page(&[c, b], false, (0, 2), &[1]),
        page(&[a, b], false, (0, 2), &[]),
        page(&[a, b, c], false, (0, 2), &[2]),
        page(&[a, b, c], false, (0, 2), &[0, 1]),
        page(&[a, b], false, (0, 2), &[0, 1]),
        page(&[a, b], true, (1, 2), &[0, 1]),
        page(&[a, b], false, (1, 2), &[1]),
        // The second row was never seen with the button, and is still there while something covers it: on this page, and not on the next
        page(&[a, c], false, (0, 2), &[]),
        page(&[a, c], false, (0, 2), &[1]),
        page(&[a, c], false, (1, 2), &[1]),
        page(&[a, c], false, (0, 2), &[]),
        unread_page(&[a, c], &[1]),
        // The first row is another one now, so the second one may be too
        page(&[b, c], false, (0, 2), &[]),
        page(&[a, c], false, (0, 2), &[1]),
        page(&[c, b], false, (0, 2), &[]),
        page(&[c, b], false, (0, 2), &[0]),
        page(&[c], false, (0, 2), &[]),
        page(&[c, a], false, (0, 2), &[1]),
        page(&[c, b], false, (0, 2), &[0]),
    ] {
        one.watch(1.0, &scene);
    }
    one.nothing();
    for scene in [unread_page(&[a, b], &[]), unread_page(&[a, c], &[]), page(&[a, c], false, (0, 2), &[1]), page(&[a, c], false, (0, 2), &[0, 1])] {
        one.watch(2.5, &scene);
    }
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

    // One letter speaks against it, then the one in its place fits: the name is back. The second time it is forgotten
    let right = |name| with(&Shop { letters: letters_of(name), ..shop("Wares", None, OPAL) });
    let wrong = || {
        let mut letters = letters_of("SellerA");
        letters.iter_mut().skip(3).take(1).for_each(|(letter, _)| *letter = "k".to_owned());
        with(&Shop { letters, ..shop("Wares", None, OPAL) })
    };
    for (name, from_the_shop) in [("from the window", false), ("from the shop's own line", true)] {
        let mut one = Evening::new(format!("character info: a doubt about a name {name}, once and twice"));
        let gets_it = |one: &mut Evening| {
            one.watch(0.5, &covered);
            one.watch(1.0, &if from_the_shop { with(&shop("Wares", Some("SellerA"), OPAL)) } else { proves("SellerA") });
            one.watch(0.5, &covered);
        };
        for times in [1, 2] {
            gets_it(&mut one);
            for _ in 0..times {
                one.see(0.25, &wrong());
                one.watch(0.5, &covered);
                one.see(0.25, &right("SellerA"));
                one.watch(0.5, &covered);
            }
            // Another name while this one is in doubt
            one.see(0.25, &wrong());
            one.watch(0.5, &covered);
            one.watch(0.5, &proves("SellerB"));
            one.watch(0.5, &covered);
            one.watch(0.5, &proves("SellerA"));
            one.watch(0.5, &covered);
            one.nothing();
            one.watch(2.5, &covered);
            one.nothing();
        }
        runs.push(one.ends());
    }
    // The window is there while the shop's own line reads, and stays when that is covered
    let mut one = Evening::new("character info: open while the shop shows the name, and the same picture told again");
    one.watch(0.5, &covered);
    let mut named = with(&shop("Wares", Some("SellerA"), OPAL));
    named.info = Some(("same", Some("SellerA")));
    one.watch(3.0, &named);
    one.watch(3.0, &proves("SellerA"));
    one.nothing();
    one.watch(0.5, &covered);
    one.watch(0.5, &named); // for two pictures only
    one.watch(1.0, &proves("SellerA"));
    one.nothing();
    one.watch(0.5, &covered);
    one.see(0.25, &proves("SellerB"));
    let now = one.now;
    one.writing.same_picture(now + 0.1); // the same picture is no second proof
    one.see(0.25, &covered);
    one.nothing();
    // The clock is set back, and the pictures count on
    one.watch(3.0, &covered);
    one.see(-60.0, &covered);
    one.watch(0.5, &proves("SellerB"));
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
            // Different items are called Leaf, so its prices say nothing of another one
            let potions = [("Red Potion", 60 + more, 0, 1), ("Red Potion", 80 + more, 9, 1)];
            let first = shop("Cheap wares", Some(seller), &[potions[0], potions[1], ("Blue Avenger", 1_900_000 + 1000 * more, 1, 1), ("Leaf", 40, 0, 1), ("Leaf", 90, 3, 1)]);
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
    one.channel = Some(3);
    one.visit(shop("Cheap wares", Some("SellerA"), &[("Lupin Doll", 200, 3, 1)]));
    (one.server, one.me) = (None, None); // and the status bar is out of sight
    one.visit(shop("Cheap wares", Some("SellerB"), &[("Lupin Doll", 210, 3, 1)]));
    one.ends()
}

/// The world and the channel: read in the window "Change Channel", known from a moment on, or not at all.
fn whereabouts() -> Run {
    let mut one = Evening::new("whereabouts: a channel that is read later, and others");
    let wares = |title, seller| shop(title, seller, &[("Opal", 100, 3, 1), ("Garnet", 5, 1, 1)]);
    // Nobody knows the channel yet. The two last shops were on the one that the window shows then, and the first may not have been
    one.channel = None;
    one.visit(wares("Wares", Some("SellerA")));
    let since = one.now;
    one.visit(wares("Cheap wares", Some("SellerB")));
    one.visit(wares("Third wares", None));
    one.watch(2.0, &with(&wares("Fourth", Some("SellerC"))));
    (one.channel, one.choosing, one.since) = (Some(5), true, Some(since));
    one.watch(1.0, &GONE);
    one.choosing = false;
    one.watch(1.0, &with(&wares("Fourth", Some("SellerC"))));
    one.nothing();
    // Another channel and another room: the same seller's shop is another visit
    (one.channel, one.choosing, one.since) = (Some(9), true, Some(one.now));
    one.watch(1.0, &with(&wares("Fourth", Some("SellerC"))));
    one.choosing = false;
    one.room = Some("Free Market <2>");
    one.watch(3.0, &with(&wares("Fourth", Some("SellerC"))));
    one.room = None;
    one.watch(3.0, &with(&wares("Fifth", Some("SellerC"))));
    one.nothing();
    // The channel is lost, and then the world too
    (one.channel, one.room) = (None, Some("Free Market <1>"));
    one.visit(wares("Wares", Some("SellerA")));
    one.server = None;
    one.visit(wares("Wares", Some("SellerB")));
    one.ends()
}

/// The plugin's page: a search, the kinds of items, a row that is unfolded, another piece of an item, and the newest listings page by page.
fn page() -> Run {
    let mut one = Evening::new("the page: searched, unfolded, turned, and another piece chosen");
    let goods = ["Opal", "Garnet", "Topaz", "Pearl", "Lupin Doll", "Red Potion", "Orange Potion"];
    for (seller, more) in SELLERS.into_iter().zip([0, 10, 20]) {
        for title in ["Wares", "Cheap wares", "Third wares"] {
            let rows: Vec<Offer> = goods.iter().zip(0..).map(|(name, at)| (*name, 90 + more + at, 1 + at % 3, 1)).collect();
            one.watch(1.0, &with(&shop(title, Some(seller), rows.get(..6).unwrap_or_default())));
            one.nothing();
        }
        // Equipment whose numbers the mouse shows
        let gear = shop("Equipment", Some(seller), &[("Bazlud", 400_000 + 1000 * more, 1, 1), ("Bazlud", 90_000 + 1000 * more, 1, 1), ("Blue Avenger", 1_900_000, 1, 1)]);
        one.watch(1.0, &with(&gear));
        for (row, item) in [(0, BAZLUD), (1, CLEAN_BAZLUD), (2, AVENGER)] {
            one.watch(1.0, &Scene { mouse: Some(Mouse::Row(item, row)), ..with(&gear) });
        }
        one.nothing();
    }
    // More items than the table shows at once
    let more = ["Leaf", "Tree Branch", "Squishy Liquid", "Blue Potion", "White Potion", "Mana Elixir", "Aquamarine", "Amethyst", "Emerald", "Sapphire"];
    for names in more.chunks(5) {
        let rows: Vec<Offer> = names.iter().map(|name| (*name, 40, 2, 1)).collect();
        one.watch(1.0, &with(&shop("Fourth", Some("SellerD"), &rows)));
        one.nothing();
    }
    one.turns("items", 15);
    one.turns("items", 0);
    for id in ["kind Etc", "kind Use", "kind Equip", "kind all"] {
        one.clicks(id);
    }
    for offset in [10, 20, 0] {
        one.turns("newest", offset);
    }
    one.clicks("item 1 Opal");
    one.clicks("item 1 Garnet"); // the one before is folded again
    one.clicks("item 1 Garnet");
    one.searches("ar"); // a part of several names lists them
    one.clicks("item 1 Pearl");
    one.searches("Opal"); // a whole name opens the item in full
    one.searches("Red"); // and so does a part that one item alone has
    one.searches("nothing of this name");
    one.clicks("all items");
    one.clicks("item 1 Bazlud");
    for another in ["show item 1 1332014 71.0", "back item 1 1332014 71.0", "set item 1 1332014 62.0", "show item 1 1332014 62.7"] {
        one.clicks(another);
    }
    one.ends()
}

/// The file with all visits cannot be opened, then it can.
fn not_opened() -> Run {
    let mut one = Evening::start("the file with the visits cannot be opened");
    one.writing.beside().laid.set("scans.sqlite3", types::Object::new().with("folder", true));
    one.hello();
    one.visit(shop("Wares", Some("SellerA"), OPAL));
    one.watch(1.0, &with(&shop("Wares", None, OPAL)));
    one.searches("Opal");
    one.nothing();
    one.writing.message(types::protocol::send::goodbye());
    one.writing.beside().laid.set("scans.sqlite3", types::Json::Null);
    one.hello();
    one.visit(shop("Wares", Some("SellerA"), OPAL));
    one.ends()
}

/// Prices for a shop's spot. The rule asks what an NPC shop pays, so every item here is one of the game's: 80 mesos for Silver Ore, 200 for Amethyst Ore, 160 for Opal
/// Ore, 2 for an apple, and 1 for scrolls and the feather, which says nothing.
fn spots() -> Vec<Run> {
    const ORE: &str = "Silver Ore";
    const SPOT: i64 = 500_000;
    let details = |one: &mut Evening| {
        one.searches(ORE);
        one.nothing();
    };

    let mut one = Evening::new("spots: more of them than real prices, and then as many");
    for (seller, price) in [("SellerA", 400), ("SellerB", SPOT), ("SellerC", 999_999)] {
        one.visit(shop("Wares", Some(seller), &[(ORE, price, 0, 1), (ORE, price, 1, 1)]));
    }
    details(&mut one);
    for (seller, price) in [("SellerD", 380), ("SellerE", 450), ("SellerF", 9_999_999)] {
        one.visit(shop("Wares", Some(seller), &[(ORE, price, 0, 1), (ORE, price, 1, 1)]));
    }
    // The whole shop is one ore, as in the owner's first example, and then one among ordinary wares, as in the second
    one.watch(3.0, &with(&shop("k", Some("SellerG"), &[(ORE, SPOT, 1, 1)])));
    one.nothing();
    one.watch(3.0, &with(&shop("Wares", Some("SellerH"), &[("Opal Ore", 9_999_999, 1, 1), (ORE, SPOT, 0, 1), (ORE, 280, 97, 1), (ORE, 600, 3, 1)])));
    details(&mut one);
    let mut runs = vec![one.ends()];

    let mut one = Evening::new("spots: what a shop sold before counts, and what it asked does not come back");
    for (seller, price) in [("SellerB", 380), ("SellerC", 450)] {
        one.visit(shop("Wares", Some(seller), &[(ORE, price, 0, 1), (ORE, price, 1, 1)]));
    }
    // Sold between two visits, which is a noticed sale: first some at an ordinary price, and later the one for the spot
    for rows in [
        &[(ORE, 400, 9, 1), ("Garnet", 5, 1, 1)][..],
        &[(ORE, 400, 4, 1), ("Garnet", 5, 1, 1)],
        &[(ORE, SPOT, 1, 1), ("Garnet", 5, 1, 1)],
        &[(ORE, SPOT, 0, 1), ("Garnet", 5, 1, 1)],
    ] {
        one.visit(shop("Wares", Some("SellerA"), rows));
        details(&mut one);
    }
    runs.push(one.ends());

    let mut one = Evening::new("spots: the player's own");
    one.visit(own(true, &[(ORE, 420, 5, 1)]));
    one.visit(own(true, &[(ORE, SPOT, 1, 1), ("Opal Ore", 9_999_999, 1, 1)]));
    let stocked = own(false, &[("Garnet", 760, 1, 1)]);
    for name in [ORE, "Opal Ore"] {
        one.drag(thing(name), Some(&stocked), TO_SELL, Some(false));
        one.nothing();
        one.searches(name);
    }
    one.watch(3.0, &with(&own(false, &[(ORE, SPOT, 1, 1), (ORE, 430, 1, 1)])));
    one.watch(3.0, &with(&shop("Wares", Some("SellerA"), &[(ORE, 450, 1, 1), (ORE, SPOT, 1, 1)])));
    one.nothing();
    runs.push(one.ends());

    // From which price on, and for which items. A stack and a bundle are judged by the price for one
    let mut one = Evening::new("spots: at the limits, and dear things that are none");
    for rows in [
        [(ORE, 99_999, 1, 1), (ORE, 100_000, 1, 1), (ORE, 100_000, 100, 1), (ORE, 1_000_000, 1, 10), (ORE, 999_999, 1, 10), (ORE, 100_000, 0, 1)],
        [
            ("Amethyst Ore", 199_999, 1, 1),
            ("Amethyst Ore", 200_000, 1, 1),
            ("Apple", 100_000, 1, 1),
            ("Mushmom Spore", 315_000, 1, 1),
            ("Flaming Feather", 9_999_999, 1, 1),
            ("Gloves Attack Scroll: Intermediate", 9_999_999, 1, 1),
        ],
        [
            ("Kumbi Throwing Stars", 9_999_999, 1, 1),
            ("Work Gloves", 9_999_999, 1, 1),
            ("Painting of Zombie Mushmom", 9_999_999, 1, 1),
            ("Leaf", 9_999_999, 1, 1),
            ("Armor Crafting Catalyst", 999_999, 1, 1),
            ("Armor Crafting Catalyst", 1_000_000, 1, 1),
        ],
    ] {
        one.watch(3.0, &with(&shop("Wares", None, &rows)));
        one.nothing();
    }
    one.text_size = 1.4;
    one.watch(3.0, &with(&own(false, &[(ORE, SPOT, 1, 1), (ORE, SPOT, 0, 1)])));
    one.nothing();
    runs.push(one.ends());
    runs
}

/// Three pairs of Work Gloves that all scrolls went into, alike but for their attack: each has prices of its own beside the rows, on the page and beside "To sell".
fn gloves() -> Run {
    const PLAIN: Thing = Thing { numbers: Some(("Gloves", &[("Weapon Def.", 6, 0), ("Critical Rate", 1, 0)], 0)), ..thing("Work Gloves") };
    const ATTACK: Thing = Thing { improved: 5, numbers: Some(("Gloves", &[("Weapon Def.", 6, 0), ("Critical Rate", 1, 0), ("Weapon Attack", 10, 10)], 0)), ..PLAIN };
    const MAGIC: Thing = Thing { improved: 5, numbers: Some(("Gloves", &[("Weapon Def.", 6, 0), ("Critical Rate", 1, 0), ("Magic Attack", 10, 10)], 0)), ..PLAIN };
    let mut one = Evening::new("gloves: each attack has prices of its own");
    // Three shops sold each pair, and one offers them. Before the third shop there are too few for a value
    for (seller, more, count) in [("SellerA", 0, 0), ("SellerB", 100, 0), ("SellerD", 0, 1), ("SellerC", 200, 0), ("SellerD", 0, 1)] {
        let wares = shop("Gloves", Some(seller), &[(PLAIN.name, 20_000 + more, count, 1), (PLAIN.name, 3_000_000 + more, count, 1), (PLAIN.name, 500_000 + more, count, 1)]);
        one.watch(1.0, &with(&wares));
        for (row, item) in [(0, PLAIN), (1, ATTACK), (2, MAGIC)] {
            one.watch(1.0, &Scene { mouse: Some(Mouse::Row(item, row)), ..with(&wares) });
        }
        one.watch(1.0, &with(&wares));
        one.nothing();
    }
    one.searches("Work Gloves");
    for pair in ["10.0.0.0.0.0.1.0.0", "0.10.0.0.0.0.1.0.0", "0.0.0.0.0.0.1.0.0"] {
        one.clicks(&format!("show search 1082000 {pair}"));
    }
    let stocked = own(false, &[("Garnet", 760, 1, 1)]);
    for item in [ATTACK, MAGIC, PLAIN] {
        one.drag(item, Some(&stocked), TO_SELL, Some(true));
        one.see(0.25, &with(&stocked));
    }
    one.ends()
}

pub fn runs() -> Vec<Run> {
    let mut runs = to_sell();
    runs.extend([drags(false), drags(true), later_drags(false), later_drags(true), scrolled()]);
    runs.extend(unnamed());
    runs.extend(looks_at_the_limits());
    runs.extend(character_info());
    runs.extend(labels());
    runs.extend([own_shop(), whereabouts(), page(), not_opened()]);
    runs.extend(spots());
    runs.push(gloves());
    runs
}
