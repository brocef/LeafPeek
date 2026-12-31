//! Shapes that follow a shop's row or an item's description, plugins that are told of every picture, and what the view takes from which.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use engine::now::Showing;
use engine::reading_status::ReadingStatus;
use engine::subscriptions::Subscriptions;
use engine::view::{Looked, Shown, Wakes};
use files::{Files, Memory};
use leafpeek_host::core::{Host, INTERVAL, Options, Reads, Subscribed, locked};
use leafpeek_host::driven::{InProgram, Speaks};
use leafpeek_host::following::{Following, Follows, Moved};
use leafpeek_host::given::{Clock, CoreLog};
use leafpeek_host::held::Shelf;
use leafpeek_host::joining::{CoreLogs, Places, Prints, Sentences};
use leafpeek_host::plugins::find;
use telling::logs::Moment;
use types::{Accepted, Description, Equipment, Json, Object, PlayerShop, PlayerShopRow, ReadArea, Snapshot, Stat, Value};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// A test fails when what it waits for has not come by then.
const LONGEST: Duration = Duration::from_secs(30);

// ------------------------------------------------------------------------------------------------------------------------------ made pictures

fn area(x: i64, y: i64, scale: i64) -> ReadArea {
    ReadArea { x, y, width: 512 * scale, height: 400 * scale, reason: "", scale, down: 0, across: 0, browser: false, exact: true }
}

/// An item for sale, by a letter: two of one letter are equal. A small letter is the sold item.
fn item(letter: char, at: usize) -> PlayerShopRow {
    let big = letter.to_ascii_uppercase();
    PlayerShopRow {
        name: format!("Item {big}"),
        id: Some(i64::from(u32::from(big))),
        category: None,
        count: 1,
        per_bundle: 1,
        price: 1000 * i64::from(u32::from(big)),
        sold: letter.is_ascii_lowercase(),
        place: Some((5, 156 + 40 * at as i64, 199, 36)),
    }
}

/// The rows in sight, a letter for each; `?` for one that does not read.
fn shop(rows: &str, bar: Option<i64>) -> PlayerShop {
    let rows: Vec<_> = rows.chars().enumerate().map(|(at, letter)| (letter != '?').then(|| item(letter, at))).collect();
    let each = rows.len();
    PlayerShop {
        title: Some("Cheap".to_owned()),
        seller: Some("Somebody".to_owned()),
        rows,
        first_row_visible: bar.map(|bar| bar == 0),
        last_row_visible: None,
        scroll_position: bar,
        covered: vec![None; each],
        price_end_covered: vec![false; each],
        text_in_view: vec![true; each],
        own_open: None,
        buy_item: false,
        seller_unread: None,
        seller_letters: Vec::new(),
        seller_info: false,
    }
}

fn piece(name: &str, attack: i64, place: (i64, i64)) -> Description {
    let equipment = Equipment {
        kind: "Hat".to_owned(),
        attack_speed: None,
        requirements: Vec::new(),
        jobs: Vec::new(),
        stats: vec![Stat { name: "Weapon Attack".to_owned(), total: attack, added: 0 }],
        enhancements: 7,
    };
    Description { name: name.to_owned(), improved: 0, gender: None, id: Some(1), equipment: Some(equipment), place: Some((place.0, place.1, 200, 300)), at_edge: false }
}

/// What one picture shows.
#[derive(Clone, Default)]
struct Seen {
    shop: Option<(PlayerShop, ReadArea)>,
    described: Option<(Description, ReadArea)>,
}

impl Seen {
    fn shop(rows: &str, bar: Option<i64>) -> Self {
        Self::of(shop(rows, bar), (0, 0))
    }

    /// With the shop's window here.
    fn of(shop: PlayerShop, at: (i64, i64)) -> Self {
        Self { shop: Some((shop, area(at.0, at.1, 1))), described: None }
    }

    fn piece(description: Description) -> Self {
        Self { shop: None, described: Some((description, area(0, 0, 1))) }
    }

    fn look(&self, time: f64) -> Shown {
        let (mut values, mut areas) = (Vec::new(), Vec::new());
        let mut add = |name, value, area: &ReadArea| {
            values.push((name, Accepted { value: Some(value), read_at: time, visible: true }));
            areas.push((name, area.clone()));
        };
        if let Some((shop, area)) = &self.shop {
            add("player_shop", Value::PlayerShop(shop.clone()), area);
        }
        if let Some((description, area)) = &self.described {
            add("descriptions", Value::Descriptions(vec![description.clone()]), area);
        }
        let looked = Looked { areas, picture: Some((1366, 768)), time: Some(time), ..Looked::default() };
        let reading = ReadingStatus::Reading { per_second: Some(4) };
        Shown { values: Arc::new(Snapshot(values)), looked: Arc::new(looked), reading, picture_time: Some(time), new_picture_time: Some(time), letters: None }
    }
}

/// The looks and the pictures between, one after the other, each 0.05 seconds after the one before.
struct Film {
    following: Following,
    look: Shown,
    pictures: u32,
}

impl Film {
    /// Begins with this look.
    fn new(first: &Seen) -> Self {
        let mut film = Self { following: Following::default(), look: Shown::default(), pictures: 0 };
        film.look(first);
        film
    }

    fn next(&mut self) -> f64 {
        self.pictures += 1;
        100.0 + 0.05 * f64::from(self.pictures)
    }

    /// When it was taken.
    fn look(&mut self, seen: &Seen) -> f64 {
        let time = self.next();
        self.look = seen.look(time);
        self.following.see(&self.look, &Showing::of_look(&self.look));
        time
    }

    fn between(&mut self, seen: &Seen) {
        let time = self.next();
        self.following.see(&self.look, &Showing { look: false, ..Showing::of_look(&seen.look(time)) });
    }

    fn row(&self, row: usize, read_at: f64) -> Option<Moved> {
        self.following.place(&Follows::Row { row, read_at })
    }

    /// Where the shapes of the first look's rows are.
    fn rows(&self, count: usize) -> Vec<Option<Moved>> {
        (0..count).map(|row| self.row(row, 100.05)).collect()
    }

    fn lines(&self) -> Option<Moved> {
        self.following.place(&Follows::Description { read_at: 100.05 })
    }
}

/// How far the shapes of the first look's rows go down, in rows, with these pictures between after it.
fn after(first: &Seen, between: &[Seen]) -> Vec<Option<i64>> {
    let mut film = Film::new(first);
    between.iter().for_each(|seen| film.between(seen));
    let count = first.shop.as_ref().map_or(0, |(shop, _)| shop.rows.len());
    film.rows(count).into_iter().map(|moved| moved.map(|(right, down)| (right, down / 40)).map(|(right, down)| right + down)).collect()
}

const STAYS: Option<i64> = Some(0);
const HIDDEN: Option<i64> = None;

// ------------------------------------------------------------------------------------------------------------------- the first table: a row

#[test]
fn a_label_moves_with_its_window() {
    let mut film = Film::new(&Seen::of(shop("ABCD", Some(0)), (100, 50)));
    film.between(&Seen::of(shop("ABCD", Some(0)), (130, 45)));
    assert_eq!(film.rows(4), [Some((30, -5)); 4]);
    // Also a row that something covers meanwhile
    film.between(&Seen::of(shop("A?CD", Some(0)), (160, 40)));
    assert_eq!(film.rows(4), [Some((60, -10)); 4]);
    // And one that is unsure for a picture
    film.between(&Seen::of(shop("AXCD", Some(0)), (190, 35)));
    assert_eq!(film.rows(4), [Some((90, -15)); 4]);
}

#[test]
fn a_window_drawn_at_another_scale_hides_them() {
    let mut film = Film::new(&Seen::shop("ABCD", Some(0)));
    film.between(&Seen { shop: Some((shop("ABCD", Some(0)), area(0, 0, 2))), described: None });
    assert_eq!(film.rows(4), [None; 4]);
}

#[test]
fn after_a_scroll_a_label_goes_with_its_row_or_away() {
    let first = Seen::shop("ABCDEF", Some(0));
    assert_eq!(after(&first, &[Seen::shop("BCDEFG", Some(20))]), [HIDDEN, Some(-1), Some(-1), Some(-1), Some(-1), Some(-1)]);
    // Without the scroll bar the other rows show it
    assert_eq!(after(&first, &[Seen::shop("CDEFGH", None)]), [HIDDEN, HIDDEN, Some(-2), Some(-2), Some(-2), Some(-2)]);
    // The mouse is mostly over the list then, so one row does not read
    assert_eq!(after(&first, &[Seen::shop("BC?EFG", Some(20))]), [HIDDEN, Some(-1), Some(-1), HIDDEN, Some(-1), Some(-1)]);
    // All of them are other ones
    assert_eq!(after(&first, &[Seen::shop("GHIJKL", Some(120))]), [HIDDEN; 6]);
    // And back again, without a new drawing
    assert_eq!(after(&first, &[Seen::shop("GHIJKL", Some(120)), first.clone()]), [STAYS; 6]);
}

#[test]
fn at_scale_two_a_label_goes_twice_as_many_pixels() {
    let at_two = |rows: &str, bar| Seen { shop: Some((shop(rows, Some(bar)), area(10, 10, 2))), described: None };
    let mut film = Film::new(&at_two("ABCDEF", 0));
    film.between(&at_two("BCDEFG", 20));
    assert_eq!(film.row(2, 100.05), Some((0, -80)));
}

#[test]
fn a_row_under_the_mouse_keeps_its_label_while_something_shows_that_the_list_stands() {
    let first = Seen::shop("ABCDEF", Some(40));
    // Another row, and the scroll bar, each alone
    let by_a_row = Seen::shop("A?????", None);
    let by_the_bar = Seen::shop("??????", Some(40));
    for seen in [by_a_row, by_the_bar] {
        assert_eq!(after(&first, &vec![seen; 10]), [STAYS; 6]);
    }
}

#[test]
fn after_a_scroll_and_back_a_covered_row_has_its_label_at_the_old_place() {
    let first = Seen::shop("ABCDEF", Some(40));
    assert_eq!(after(&first, &[Seen::shop("BCDEFG", Some(60)), Seen::shop("AB?DEF", Some(40))]).get(2), Some(&STAYS));
}

#[test]
fn when_nothing_shows_that_the_list_stands_the_labels_go_with_the_second_picture() {
    let first = Seen::shop("ABCDEF", Some(40));
    let covered = Seen::shop("??????", None);
    assert_eq!(after(&first, std::slice::from_ref(&covered)), [STAYS; 6]);
    assert_eq!(after(&first, &[covered.clone(), covered.clone()]), [HIDDEN; 6]);
    // A picture between that reads begins the count anew
    assert_eq!(after(&first, &[covered.clone(), first.clone(), covered.clone()]), [STAYS; 6]);
    // They come back with their rows, each by itself: that the list stands is not enough
    assert_eq!(after(&first, &[covered.clone(), covered, Seen::shop("AB????", Some(40))]), [STAYS, STAYS, HIDDEN, HIDDEN, HIDDEN, HIDDEN]);
}

/// A plugin can draw a label also from such a look, by what it remembers. It must not go and come five times a second.
#[test]
fn a_picture_that_reads_just_as_the_look_did_leaves_all_as_it_is() {
    for rows in ["??????", "?X??X?"] {
        let first = Seen::shop(rows, None);
        assert_eq!(after(&first, &vec![first.clone(); 10]), [STAYS; 6]);
    }
}

#[test]
fn an_unread_row_beside_a_changed_one_is_no_evidence() {
    // The list can have changed there: with C sold and taken off it, D would stand at its place
    let first = Seen::shop("ABCDEF", Some(40));
    let doubtful = Seen::shop("AB?EFG", Some(40));
    assert_eq!(after(&first, &[doubtful.clone(), doubtful]).get(2), Some(&HIDDEN));
    // A short list that gets shorter has changed too
    let first = Seen::shop("ABC", Some(0));
    assert_eq!(after(&first, &[Seen::shop("A?", Some(0)), Seen::shop("A?", Some(0))]), [STAYS, HIDDEN, HIDDEN]);
}

#[test]
fn one_misread_row_does_not_blink_and_two_go_at_once() {
    let first = Seen::shop("ABCDEF", Some(40));
    let one = Seen::shop("ABXDEF", Some(40));
    assert_eq!(after(&first, std::slice::from_ref(&one)), [STAYS; 6]);
    assert_eq!(after(&first, &[one.clone(), first.clone(), one.clone()]), [STAYS; 6]);
    assert_eq!(after(&first, &[one.clone(), one]), [STAYS, STAYS, HIDDEN, STAYS, STAYS, STAYS]);
    assert_eq!(after(&first, &[Seen::shop("ABXYEF", Some(40))]), [STAYS, STAYS, HIDDEN, HIDDEN, STAYS, STAYS]);
    // A row that is sold now is another one than the label says, and shows as well as before that the list stands
    let sold = Seen::shop("ABcD?F", Some(40));
    assert_eq!(after(&first, &[sold.clone(), sold]), [STAYS, STAYS, HIDDEN, STAYS, STAYS, STAYS]);
}

#[test]
fn a_row_that_was_replaced_takes_its_label_away_also_where_it_does_not_read_in_every_other_picture() {
    let first = Seen::shop("ABCDEF", Some(40));
    let (other, unread) = (Seen::shop("XBCDEF", Some(40)), Seen::shop("?BCDEF", Some(40)));
    let gone = [HIDDEN, STAYS, STAYS, STAYS, STAYS, STAYS];
    // That the list stands is no sign that the row is the old one again
    assert_eq!(after(&first, std::slice::from_ref(&other)), [STAYS; 6]);
    assert_eq!(after(&first, &[other.clone(), unread.clone()]), gone);
    for pictures in 2..8 {
        let turns: Vec<Seen> = [&other, &unread].into_iter().cycle().take(pictures).cloned().collect();
        assert_eq!(after(&first, &turns), gone, "{pictures}");
    }
    // Only the row itself is, read there once more
    assert_eq!(after(&first, &[other.clone(), unread.clone(), first.clone()]), [STAYS; 6]);
    assert_eq!(after(&first, &[other.clone(), first.clone(), unread.clone(), other.clone()]), [STAYS; 6]);
    // While it only does not read it stays, as ever
    assert_eq!(after(&first, &vec![unread; 5]), [STAYS; 6]);
}

/// A plugin draws a label beside a covered row by what it remembers of the looks, and never learns what the pictures between them read there.
#[test]
fn a_row_that_was_replaced_has_no_label_from_a_later_look_that_does_not_read_it() {
    let first = Seen::shop("ABCDEF", Some(40));
    let unread = Seen::shop("?BCDEF", Some(40));
    // Alone, or with another one at once
    for other in ["XBCDEF", "XBYDEF"].map(|rows| Seen::shop(rows, Some(40))) {
        let mut film = Film::new(&first);
        for _ in 0..5 {
            film.between(&other);
            let read_at = film.look(&unread);
            assert_eq!((film.row(0, read_at), film.row(1, read_at)), (None, Some((0, 0))));
            film.between(&unread);
            assert_eq!(film.row(0, read_at), None);
        }
        // It is the old one after all, or a look reads what stands there now
        let read_at = film.look(&unread);
        film.between(&first);
        assert_eq!(film.row(0, read_at), Some((0, 0)));
        let read_at = film.look(&other);
        assert_eq!(film.row(0, read_at), Some((0, 0)));
        let read_at = film.look(&unread);
        assert_eq!(film.row(0, read_at), Some((0, 0)));
    }
}

#[test]
fn an_item_for_another_number_of_pieces_is_another_one() {
    let first = Seen::shop("ABC", Some(0));
    let mut other = shop("ABC", Some(0));
    other.rows.iter_mut().skip(1).take(1).flatten().for_each(|row| row.per_bundle = 10);
    let other = Seen::of(other, (0, 0));
    assert_eq!(after(&first, &[other.clone(), other]), [STAYS, HIDDEN, STAYS]);
}

#[test]
fn two_equal_rows_stay_while_the_list_stands_and_go_when_it_moves() {
    let first = Seen::shop("AXBXCD", Some(0));
    assert_eq!(after(&first, std::slice::from_ref(&first)), [STAYS; 6]);
    assert_eq!(after(&first, &[Seen::shop("A?BXCD", Some(0))]), [STAYS; 6]);
    // Up by two, the second one stands where the first one stood
    assert_eq!(after(&first, &[Seen::shop("BXCDEF", Some(40))]), [HIDDEN, HIDDEN, Some(-2), HIDDEN, Some(-2), Some(-2)]);
    // All rows are equal: only the scroll bar tells
    let first = Seen::shop("XXXXXX", Some(0));
    assert_eq!(after(&first, &[Seen::shop("XXXXXX", Some(20))]), [HIDDEN; 6]);
    assert_eq!(after(&first, &[Seen::shop("XX?XXX", Some(0))]), [STAYS; 6]);
}

#[test]
fn an_equal_row_that_was_out_of_sight_gets_no_label() {
    // It comes to stand where the labelled one stood
    assert_eq!(after(&Seen::shop("AXBCDE", Some(0)), &[Seen::shop("DXEFGH", Some(80))]).get(1), Some(&HIDDEN));
    assert_eq!(after(&Seen::shop("AXBCDE", Some(0)), &[Seen::shop("DXEFGH", None)]).get(1), Some(&HIDDEN));
    // Or at another place, where the other rows say that the list went the other way
    assert_eq!(after(&Seen::shop("XABCDE", Some(0)), &[Seen::shop("CDEXFG", Some(60))]).first(), Some(&HIDDEN));
    assert_eq!(after(&Seen::shop("XABCDE", Some(0)), &[Seen::shop("???X??", Some(60))]).first(), Some(&HIDDEN));
    // Or alone, so that nothing says that it is the same one
    assert_eq!(after(&Seen::shop("XABCDE", Some(0)), &[Seen::shop("???X??", None)]).first(), Some(&HIDDEN));
    // Nor does the bar alone say so, since nobody knows how long the list is
    assert_eq!(after(&Seen::shop("ABCXDE", Some(0)), &[Seen::shop("?X????", Some(40))]).get(3), Some(&HIDDEN));
    // Nor another row that happens to be equal to the one that stood there
    assert_eq!(after(&Seen::shop("JJEIFI", Some(0)), &[Seen::shop("EIFIFG", Some(124))]).get(3), Some(&HIDDEN));
}

#[test]
fn a_shop_that_closes_takes_its_labels_with_it_at_the_second_picture() {
    let (first, none) = (Seen::shop("ABC", Some(0)), Seen::default());
    assert_eq!(after(&first, std::slice::from_ref(&none)), [STAYS; 3]);
    assert_eq!(after(&first, &[none.clone(), first.clone(), none.clone()]), [STAYS; 3]);
    assert_eq!(after(&first, &[none.clone(), none.clone()]), [HIDDEN; 3]);
    // The same shop again
    assert_eq!(after(&first, &[none.clone(), none, first.clone()]), [STAYS; 3]);
}

#[test]
fn a_label_never_goes_over_to_another_shop() {
    let first = Seen::shop("ABC", Some(0));
    // The same rows at the same places, sold by somebody else
    let mut another = shop("ABC", Some(0));
    another.seller = Some("Another".to_owned());
    let another = Seen::of(another, (0, 0));
    assert_eq!(after(&first, std::slice::from_ref(&another)), [HIDDEN; 3]);
    assert_eq!(after(&first, &[Seen::default(), another]), [HIDDEN; 3]);
    // Nor back again while it does not read whose shop it is
    let mut nobody = shop("ABC", Some(0));
    nobody.seller = None;
    let mut another = shop("ABC", Some(0));
    another.seller = Some("Another".to_owned());
    assert_eq!(after(&first, &[Seen::of(another, (0, 0)), Seen::of(nobody, (0, 0))]), [HIDDEN; 3]);
    let mut titled = shop("ABC", Some(0));
    (titled.seller, titled.title) = (None, Some("Dear".to_owned()));
    assert_eq!(after(&first, &[Seen::of(titled, (0, 0))]), [HIDDEN; 3]);
    // Whose it is does not read: after a picture without a shop nobody knows
    let mut nobody = shop("ABC", Some(0));
    nobody.seller = None;
    let nobody = Seen::of(nobody, (0, 0));
    assert_eq!(after(&first, std::slice::from_ref(&nobody)), [STAYS; 3]);
    assert_eq!(after(&first, &[Seen::default(), nobody]), [HIDDEN; 3]);
}

#[test]
fn a_label_of_a_look_that_is_no_longer_kept_is_hidden() {
    let first = Seen::shop("ABC", Some(0));
    let mut film = Film::new(&first);
    for _ in 0..39 {
        film.look(&first);
    }
    assert_eq!(film.rows(3), [Some((0, 0)); 3]);
    for _ in 0..2 {
        film.look(&first);
    }
    assert_eq!(film.rows(3), [None; 3]);
    // Nor is one drawn whose look, or whose row, was never there
    assert_eq!((film.row(0, 7.0), film.row(3, 102.05)), (None, None));
    // The last look is kept however long the next one takes
    let (mut film, late) = (Film::new(&first), first.look(110.0));
    film.following.see(&late, &Showing::of_look(&late));
    assert_eq!((film.row(0, 100.05), film.row(0, 110.0)), (None, Some((0, 0))));
    film.following.see(&late, &Showing { look: false, ..Showing::of_look(&first.look(113.0)) });
    assert_eq!(film.row(0, 110.0), Some((0, 0)));
}

#[test]
fn a_row_that_the_look_did_not_read_is_known_from_the_look_before() {
    let mut film = Film::new(&Seen::shop("ABCDEF", Some(0)));
    let mut hovered = 0.0;
    (0..100).for_each(|_| hovered = film.look(&Seen::shop("AB?DEF", Some(0)))); // for 5 seconds
    film.between(&Seen::shop("ABCDEF", Some(0)));
    film.between(&Seen::shop("ABCDEF", Some(0)));
    assert_eq!(film.row(2, hovered), Some((0, 0)));
    // It goes with a scroll as well
    film.between(&Seen::shop("BCDEFG", Some(20)));
    assert_eq!(film.row(2, hovered), Some((0, -40)));
    // Nobody knows it where the list can have moved meanwhile
    let mut film = Film::new(&Seen::shop("ABCDEF", Some(0)));
    let hovered = film.look(&Seen::shop("BC?EFG", Some(20)));
    (0..2).for_each(|_| film.between(&Seen::shop("BCDEFG", Some(20))));
    assert_eq!(film.row(2, hovered), None);
}

#[test]
fn a_late_drawing_finds_what_the_pictures_since_its_look_have_shown() {
    // Nobody asks before the end: each row was compared all the same
    let first = Seen::shop("ABCDEF", Some(0));
    let mut film = Film::new(&first);
    film.between(&Seen::shop("AB?DEF", Some(0)));
    film.look(&Seen::shop("BCDEFG", Some(20)));
    assert_eq!((film.row(0, 100.05), film.row(1, 100.05)), (None, Some((0, -40))));
    // And seeing the same picture once more, as each display's view does, changes nothing
    let covered = Seen::shop("??????", None).look(100.1);
    let mut film = Film::new(&first);
    let between = Showing { look: false, ..Showing::of_look(&covered) };
    (0..5).for_each(|_| film.following.see(&film.look, &between));
    assert_eq!(film.row(0, 100.05), Some((0, 0)));
}

/// As a part of a picture that a browser shares: the panel is not looked for, and the old value stands.
#[test]
fn a_look_that_was_not_asked_for_the_shop_changes_nothing() {
    let mut film = Film::new(&Seen::shop("ABC", Some(0)));
    for _ in 0..100 {
        let time = film.next();
        let look = Shown { picture_time: Some(time), ..film.look.clone() };
        film.following.see(&look, &Showing::of_look(&look));
    }
    assert_eq!(film.rows(3), [Some((0, 0)); 3]);
    // While an old value beside a picture between two looks says that this one shows no shop
    for _ in 0..2 {
        let time = film.next();
        film.following.see(&film.look, &Showing { look: false, picture_time: Some(time), ..Showing::of_look(&film.look) });
    }
    assert_eq!(film.rows(3), [None; 3]);
}

// ----------------------------------------------------------------------------------------------------------------- the second: a description

#[test]
fn the_lines_beside_a_description_go_with_its_box() {
    let first = Seen::piece(piece("Hat", 5, (300, 200)));
    let mut film = Film::new(&first);
    film.between(&Seen::piece(piece("Hat", 5, (310, 180))));
    assert_eq!(film.lines(), Some((10, -20)));
    // Another piece of the same name, and another item, hide them at once
    for other in [piece("Hat", 6, (310, 180)), piece("Cap", 5, (310, 180))] {
        let mut film = Film::new(&first);
        film.between(&Seen::piece(other));
        assert_eq!(film.lines(), None);
        film.between(&first);
        assert_eq!(film.lines(), Some((0, 0)), "the same one brings them back");
    }
}

#[test]
fn the_lines_do_not_go_over_to_an_equal_piece_at_another_price() {
    // The mouse is on the first row. The shop has a piece that reads just the same in the third one
    let seen = |rows: &str, prices: [i64; 2], bar: i64, window: (i64, i64), at: (i64, i64)| {
        let mut shop = shop(rows, Some(bar));
        shop.rows.iter_mut().flatten().filter(|row| row.name == "Item H").zip(prices).for_each(|(row, price)| row.price = price);
        Seen { shop: Some((shop, area(window.0, window.1, 1))), described: Some((piece("Item H", 5, at), area(0, 0, 1))) }
    };
    let (dear, at) = ([1_000_000, 3_000_000], (300, 200));
    let first = seen("HBHD", dear, 0, (0, 0), at);
    let lines = |between: &[Seen]| {
        let mut film = Film::new(&first);
        between.iter().for_each(|seen| film.between(seen));
        film.lines()
    };
    assert_eq!(lines(std::slice::from_ref(&first)), Some((0, 0)));
    let moved = seen("HBHD", dear, 0, (0, 0), (300, 280));
    assert_eq!(lines(std::slice::from_ref(&moved)), None);
    assert_eq!(lines(&[moved, first.clone()]), Some((0, 0)));
    // Also where the shop does not read now, and where the list moves under the mouse
    assert_eq!(lines(&[Seen::piece(piece("Item H", 5, (300, 280)))]), None);
    assert_eq!(lines(&[seen("HDEF", [3_000_000, 0], 80, (0, 0), at)]), None);
    // With its window the box is dragged along, and the mouse stays on its row
    assert_eq!(lines(&[seen("HBHD", dear, 0, (30, -10), (330, 190))]), Some((30, -10)));
    // At one price it does not matter which of the two it is, nor where there is no other
    for (rows, prices) in [("HBHD", [1_000_000; 2]), ("HBCD", dear)] {
        let mut film = Film::new(&seen(rows, prices, 0, (0, 0), at));
        film.between(&seen(rows, prices, 0, (0, 0), (300, 220)));
        assert_eq!(film.lines(), Some((0, 20)), "{rows}");
    }
}

#[test]
fn without_a_description_the_lines_go_with_the_second_picture() {
    let first = Seen::piece(piece("Hat", 5, (300, 200)));
    // One that did not read in full tells no more than none
    let in_part = Seen::piece(Description { equipment: None, ..piece("Hat", 5, (300, 200)) });
    for unsure in [Seen::default(), in_part] {
        let mut film = Film::new(&first);
        film.between(&unsure);
        assert_eq!(film.lines(), Some((0, 0)));
        film.between(&unsure);
        assert_eq!(film.lines(), None);
        film.between(&first);
        assert_eq!(film.lines(), Some((0, 0)));
    }
}

// ----------------------------------------------------------------------------------------------------------- trying to get a wrong label

/// Numbers that look like chance, the same in each run (xorshift).
struct Chance(u64);

impl Chance {
    fn below(&mut self, end: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 % end.max(1) as u64) as usize
    }

    fn in_a_hundred(&mut self, part: usize) -> bool {
        self.below(100) < part
    }
}

const IN_SIGHT: usize = 6;

/// A shop as it really is. Rows of one letter look the same and are different things all the same.
struct Truth {
    seller: usize,
    /// Each with a number of its own.
    list: Vec<(usize, char)>,
    first: usize,
    window: (i64, i64),
    /// The rows that something lies over, and whether it lies over the scroll bar, the seller's name or the title.
    over: BTreeSet<usize>,
    bar_covered: bool,
    seller_covered: bool,
    title_covered: bool,
    open: bool,
}

impl Truth {
    fn new(chance: &mut Chance, number: &mut usize, kinds: usize) -> Self {
        let list = (0..1 + chance.below(16)).map(|_| {
            *number += 1;
            (*number, char::from(b'A' + chance.below(kinds) as u8))
        });
        let list = list.collect();
        Self { seller: *number, list, first: 0, window: (40, 40), over: BTreeSet::new(), bar_covered: false, seller_covered: false, title_covered: false, open: true }
    }

    fn last_first(&self) -> usize {
        self.list.len().saturating_sub(IN_SIGHT)
    }

    fn in_sight(&self) -> &[(usize, char)] {
        self.list.get(self.first..(self.first + IN_SIGHT).min(self.list.len())).unwrap_or_default()
    }

    /// Something happens in the game. The list itself changes only where it `sells`.
    fn goes_on(&mut self, chance: &mut Chance, number: &mut usize, how: &How) {
        match chance.below(12) {
            0 | 1 => self.first = (self.first + 1 + chance.below(3)).min(self.last_first()),
            2 | 3 => self.first = self.first.saturating_sub(1 + chance.below(3)),
            4 => self.window = (self.window.0 + chance.below(41) as i64 - 20, self.window.1 + chance.below(41) as i64 - 20),
            5 => self.over = (0..IN_SIGHT).filter(|_| chance.in_a_hundred(60)).collect(),
            6 => self.over = [chance.below(IN_SIGHT)].into(),
            7 => self.over.clear(),
            8 if how.covers => [&mut self.bar_covered, &mut self.seller_covered, &mut self.title_covered].into_iter().for_each(|one| *one = chance.in_a_hundred(40)),
            9 if chance.in_a_hundred(30) => self.open = !self.open,
            10 if chance.in_a_hundred(20) => *self = Self { window: self.window, ..Self::new(chance, number, how.kinds) },
            11 if how.sells && chance.in_a_hundred(40) && self.list.len() > 1 => {
                self.list.remove(chance.below(self.list.len()));
                self.first = self.first.min(self.last_first());
            }
            11 if how.replaces && chance.in_a_hundred(60) => {
                *number += 1;
                let (at, new) = (chance.below(self.list.len()), (*number, char::from(b'A' + chance.below(how.kinds) as u8)));
                self.list.iter_mut().skip(at).take(1).for_each(|one| *one = new);
            }
            _ => {}
        }
    }

    /// What LeafPeek reads of it, now and then with a row misread.
    fn seen(&self, chance: &mut Chance, misread: usize) -> Seen {
        if !self.open {
            return Seen::default();
        }
        let wrong = chance.in_a_hundred(misread).then(|| chance.below(IN_SIGHT));
        let other = char::from(b'a' + chance.below(26) as u8); // it reads as sold, which no made shop has
        let letter = |(at, (_, letter)): (usize, &(usize, char))| {
            if self.over.contains(&at) {
                '?'
            } else if wrong == Some(at) {
                other
            } else {
                *letter
            }
        };
        let rows: String = self.in_sight().iter().enumerate().map(letter).collect();
        let bar = (186 * self.first).checked_div(self.last_first()).unwrap_or(0) as i64;
        let mut shop = shop(&rows, (!self.bar_covered).then_some(bar));
        shop.title = (!self.title_covered).then(|| format!("Shop {}", self.seller));
        shop.seller = (!self.seller_covered).then(|| format!("Seller {}", self.seller));
        Seen::of(shop, self.window)
    }

    /// What stands in the row at this place of the picture.
    fn at(&self, (x, y): (i64, i64)) -> Option<(usize, char)> {
        let down = y - self.window.1;
        if !self.open || x != self.window.0 || down < 0 || down % 40 != 0 {
            return None;
        }
        self.in_sight().get((down / 40) as usize).copied()
    }
}

/// What can happen in a made world.
#[derive(Debug, Clone, Copy)]
struct How {
    /// Different things that a shop can have. With few of them many rows are equal.
    kinds: usize,
    /// How many pictures in a hundred have a misread row.
    misread: usize,
    /// Something can lie over the scroll bar, the seller's name and the title.
    covers: bool,
    /// Rows are sold and taken off the list.
    sells: bool,
    /// Another item comes to stand in a row's place, and the scroll bar does not move.
    replaces: bool,
}

/// What came of it.
#[derive(Debug, Default)]
struct Wrong {
    /// Labels that were drawn, each counted once a picture.
    shown: usize,
    /// Those that stood at another thing than their own in two pictures one after the other, also where something covers it or it looks the same.
    twice: Vec<String>,
    /// Those that stood beside a row in plain view with another item in two such pictures: a wrong price that the player can see.
    other_item: Vec<String>,
}

type Label = (Option<(usize, char)>, [usize; 2]);

/// The labels of one look: when it was, where the window was, whose shop and how far scrolled as far as it read, and for each row the number of what stood
/// there and its letter, if a plugin could know it, with how many pictures the label has stood wrong, and wrong in plain view.
struct Labels {
    read_at: f64,
    window: (i64, i64),
    key: (Option<String>, Option<i64>),
    rows: Vec<Label>,
}

/// Scrolls, drags, windows over the shop, closed shops and other shops in a long random order. After every picture each label that is drawn is compared with
/// what really stands at its place, whether it can be read or not.
fn tries(seed: u64, how: &How) -> Wrong {
    let (mut chance, mut number, mut found) = (Chance(seed), 0, Wrong::default());
    let mut truth = Truth::new(&mut chance, &mut number, how.kinds);
    let mut film = Film { following: Following::default(), look: Shown::default(), pictures: 0 };
    // Of the last looks: when, where the window was, and what stood in each row
    let mut labels: Vec<Labels> = Vec::new();
    let mut told: Vec<String> = Vec::new();
    for step in 0..4000 {
        if chance.in_a_hundred(40) {
            truth.goes_on(&mut chance, &mut number, how);
        }
        let seen = truth.seen(&mut chance, how.misread);
        told.push(match &seen.shop {
            Some((shop, _)) => {
                let rows: String = shop.rows.iter().map(|row| row.as_ref().map_or('?', |row| row.name.chars().last().unwrap_or('?'))).collect();
                format!("{}{rows} {:?} {:?} first {}", if step % 4 == 0 { "look " } else { "" }, shop.scroll_position, shop.seller, truth.first)
            }
            None => "none".to_owned(),
        });
        if step % 4 == 0 {
            let time = film.look(&seen);
            // A plugin labels what it reads, and what it read before while whose shop it is and the scroll bar say that it is still there
            let read = seen.shop.as_ref().map(|(shop, _)| shop.clone());
            let key = read.as_ref().map_or((None, None), |shop| (shop.seller.clone(), shop.scroll_position));
            let sure = key.0.is_some() && key.1.is_some();
            let before = labels.last().filter(|before| sure && before.key == key);
            let known = |at: usize| before.and_then(|before| before.rows.get(at)).and_then(|(what, _)| *what);
            let reads = |at: usize| read.as_ref().is_some_and(|shop| shop.rows.get(at).is_some_and(Option::is_some));
            let rows = truth.in_sight().iter().enumerate().map(|(at, thing)| (if reads(at) { Some(*thing) } else { known(at) }, [0; 2])).collect();
            labels.push(Labels { read_at: time, window: truth.window, key, rows });
            labels.retain(|one| time - one.read_at < 1.0);
        } else {
            film.between(&seen);
        }
        for Labels { read_at, window, rows, .. } in &mut labels {
            for (row, (what, wrong)) in rows.iter_mut().enumerate() {
                let (Some((number, letter)), Some((right, down))) = (*what, film.row(row, *read_at)) else {
                    *wrong = [0; 2];
                    continue;
                };
                found.shown += 1;
                let place = window.1 + 40 * row as i64 + down;
                let there = truth.at((window.0 + right, place));
                let in_view = truth.open && usize::try_from((place - truth.window.1) / 40).is_ok_and(|at| !truth.over.contains(&at));
                let now = [there.is_none_or(|there| there.0 != number), in_view && there.is_none_or(|there| there.1 != letter)];
                for (count, now) in wrong.iter_mut().zip(now) {
                    *count = if now { *count + 1 } else { 0 };
                }
                let tells = || {
                    format!("seed {seed}, picture {step}, the label of row {row} at {read_at}: {:?}, {:?}", truth.in_sight(), told.iter().rev().take(24).rev().collect::<Vec<_>>())
                };
                if wrong[0] == 2 {
                    found.twice.push(tells());
                }
                if wrong[1] == 2 {
                    found.other_item.push(tells());
                }
            }
        }
    }
    found
}

/// In each shop many rows look the same, a label is drawn for every row that a plugin could know, and other shops open without a picture between. All of
/// that is far worse than in the game.
#[test]
fn no_label_stands_at_a_wrong_item_for_more_than_one_picture() {
    let usual = How { kinds: 12, misread: 0, covers: false, sells: false, replaces: false };
    for how in [How { misread: 5, ..usual }, How { covers: true, ..usual }, How { sells: true, ..usual }, How { replaces: true, ..usual }, usual] {
        let (mut shown, mut twice, mut other_item) = (0, Vec::new(), Vec::new());
        for seed in 1..=20 {
            let one = tries(seed * 7919, &how);
            shown += one.shown;
            twice.extend(one.twice);
            other_item.extend(one.other_item);
        }
        assert!(shown > 500_000, "too few labels to say anything: {shown}");
        assert_eq!(other_item, Vec::<String>::new(), "{how:?}");
        // While the scroll bar is covered an equal row can take a row's place unseen, and so can the next row when a covered one is sold: a few in 10,000
        let unseen = how.covers || how.sells;
        // What replaces a covered row is unseen for as long as it stays covered, however long that is
        assert!(how.replaces || if unseen { twice.len() * 1000 < shown } else { twice.is_empty() }, "{how:?}: {twice:?}");
    }
}

// -------------------------------------------------------------------------------------------------------- the host, its plugins and its view

/// An engine that shows what a test says, and wakes the host for it.
struct Shows {
    both: Mutex<(Shown, Showing)>,
    wakes: Mutex<Option<Wakes>>,
    news: Subscriptions,
}

impl Shows {
    fn new() -> Arc<Self> {
        Arc::new(Self { both: Mutex::default(), wakes: Mutex::default(), news: Subscriptions::new(engine::Log::default()) })
    }

    /// `look` as the last look, and `showing` as what is shown now.
    fn picture(&self, look: Shown, showing: Showing) {
        *locked(&self.both) = (look, showing);
        let wakes = locked(&self.wakes).clone();
        if let Some(wakes) = wakes {
            wakes();
        }
    }

    /// A picture between two looks, over the last look.
    fn between(&self, picture: &Shown) {
        let look = locked(&self.both).0.clone();
        self.picture(look, Showing { look: false, ..Showing::of_look(picture) });
    }
}

struct Shared(Arc<Shows>);

impl Reads for Shared {
    fn now(&self) -> Shown {
        locked(&self.0.both).0.clone()
    }
    fn both(&self) -> (Shown, Showing) {
        locked(&self.0.both).clone()
    }
    fn wake(&self, wakes: Wakes) {
        *locked(&self.0.wakes) = Some(wakes);
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.news.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// What a plugin was sent, with its name and the moment.
type Heard = (String, Json, Instant);

struct Tells {
    name: String,
    heard: Sender<Heard>,
    draws: Arc<Mutex<Option<Json>>>,
}

impl Speaks for Tells {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        _ = self.heard.send((self.name.clone(), message.clone(), Instant::now()));
        Ok(if ["state", "now"].contains(&kind(message)) { locked(&self.draws).iter().cloned().collect() } else { Vec::new() })
    }

    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

struct Made {
    host: Arc<Host>,
    files: Arc<Memory>,
    shows: Arc<Shows>,
    heard: Receiver<Heard>,
    /// What both plugins draw, once there is something.
    draws: Arc<Mutex<Option<Json>>>,
}

/// A host with two plugins: `records` says nothing of pictures, and `shows` asks for every one. `own`: `shows` comes with LeafPeek.
fn made(own: bool, clock: Clock) -> Result<Made, Box<dyn std::error::Error>> {
    made_with(own, clock, "")
}

/// The same with these lines more in each plugin.yaml.
fn made_with(own: bool, clock: Clock, lines: &str) -> Result<Made, Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 1.8e12));
    for (name, more) in [("records", ""), ("shows", "every_picture: true\n")] {
        let folder = Path::new("/data/plugins").join(name);
        files.make_folders(&folder)?;
        files.write(&folder.join("plugin.yaml"), format!("title: One\ncommand: [x]\nreads: all\n{lines}{more}").as_bytes())?;
    }
    let shared: Arc<dyn Files> = files.clone();
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: shared.clone(), now, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let ((hears, heard), shows, draws) = (channel(), Shows::new(), Arc::<Mutex<Option<Json>>>::default());
    let drawn = draws.clone();
    let (engine, plugin_logs, core) = (shows.clone(), logs.clone(), logs.clone() as Arc<dyn CoreLog>);
    let mut manifests = find(shared.as_ref(), &[PathBuf::from("/data/plugins")], Path::new("python"), &core);
    manifests.iter_mut().for_each(|manifest| manifest.own = own && manifest.name == "shows");
    let options = Options {
        folder: PathBuf::from("/data/host"),
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests,
        development: None,
        browser: false,
        local: false,
        checking: false,
        usual_rate: Some(4),
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(InProgram {
            makes: Box::new(move |manifest, _| Some(Box::new(Tells { name: manifest.name.clone(), heard: hears.clone(), draws: drawn.clone() }))),
            version: "0".to_owned(),
            files: shared.clone(),
            time: Arc::new(|| 1.8e9),
        }),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(Path::new("/data/host/logs"), name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(move |_| Ok(Arc::new(Shared(engine)))),
        shelf: Shelf::plain(shared, Arc::new(|| "20261208-140312".to_owned())),
        log: core,
        logs,
        clock,
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
    };
    let host = Host::new(options).map_err(|why| format!("{why:?}"))?;
    Ok(Made { host, files, shows, heard, draws })
}

fn real() -> Clock {
    let begun = Instant::now();
    Arc::new(move || 1000.0 + begun.elapsed().as_secs_f64())
}

fn number(message: &Json, name: &str) -> Option<f64> {
    message.get(name).and_then(Json::number)
}

fn kind(message: &Json) -> &str {
    message.get("type").and_then(Json::text).unwrap_or_default()
}

/// The pictures come far faster than the steps, and without a pause: each as soon as the plugin that shows something was told of the one before.
#[test]
fn every_picture_reaches_the_plugin_that_shows_and_the_others_are_stepped_as_without() -> Tried {
    const PICTURES: u32 = 400;
    let Made { host, shows, heard, .. } = made(true, real())?;
    let first = Seen::shop("ABC", Some(0)).look(1.0);
    shows.picture(first.clone(), Showing::of_look(&first));
    host.start()?;
    let (mut states, mut waits) = (Vec::new(), Vec::new());
    for number_of in 0..PICTURES {
        let time = 2.0 + f64::from(number_of);
        let given = Instant::now();
        // Each eighth is a look
        let picture = Seen::shop(if number_of % 2 == 0 { "ABC" } else { "A?C" }, Some(0)).look(time);
        if number_of % 8 == 0 {
            shows.picture(picture.clone(), Showing::of_look(&picture))
        } else {
            shows.between(&picture)
        }
        loop {
            let (name, message, at) = heard.recv_timeout(LONGEST).map_err(|_| format!("the picture of {time} came to nobody"))?;
            match (name.as_str(), kind(&message)) {
                ("records", "state") => {
                    let looked = number(&message, "picture_time").ok_or("no picture")?;
                    assert!(looked < 2.0 || (looked - 2.0) % 8.0 == 0.0, "a picture between two looks reached it: {looked}");
                    states.push(number(&message, "time").ok_or("no time")?);
                }
                ("shows", "now") => {
                    if number(&message, "picture_time") == Some(time) {
                        assert_eq!(message.get("look"), Some(&Json::Bool(number_of % 8 == 0)));
                        waits.push(at.duration_since(given));
                        break;
                    }
                }
                (_, "hello") => {}
                (name, other) => return Err(format!("{name} was sent {other}").into()),
            }
        }
    }
    // Pictures without an end put off no step
    let begun = Instant::now();
    let mut time = 10_000.0;
    let mut more = 0;
    while more < 10 {
        assert!(begun.elapsed() < LONGEST, "the steps no longer come");
        time += 1.0;
        shows.between(&Seen::shop("ABC", Some(0)).look(time));
        for (name, message, _) in heard.try_iter() {
            if name == "records" {
                assert_eq!(kind(&message), "state");
                states.push(number(&message, "time").ok_or("no time")?);
                more += 1;
            }
        }
        std::thread::yield_now();
    }
    host.stop();
    for (one, next) in states.iter().zip(states.iter().skip(1)) {
        assert!(next - one >= INTERVAL - 0.001, "a step came {} seconds after the one before", next - one);
    }
    let mut gaps: Vec<f64> = states.iter().zip(states.iter().skip(1)).map(|(one, next)| next - one).collect();
    gaps.sort_by(f64::total_cmp);
    let usual = gaps.get(gaps.len() / 2).ok_or("no steps")?;
    assert!(*usual < 1.5 * INTERVAL, "the steps come only every {usual} seconds");
    waits.sort();
    let middle = waits.get(waits.len() / 2).ok_or("no picture")?;
    assert!(middle.as_secs_f64() < 0.02, "a picture takes {middle:?} to the plugin");
    Ok(())
}

#[test]
fn a_plugin_of_somebody_else_that_asks_for_every_picture_is_refused() -> Tried {
    let Made { host, files, .. } = made(false, real())?;
    assert!(host.knows("records") && !host.knows("shows"));
    host.start()?;
    host.stop();
    let log = String::from_utf8(files.read(Path::new("/data/host/logs/core.log"))?)?;
    let told: Vec<&str> = log.lines().filter(|line| line.contains("cannot be used")).collect();
    let [told] = told.as_slice() else { return Err(format!("{told:?}").into()) };
    assert!(told.contains("shows cannot be used: its `every_picture` is something that only LeafPeek's own plugins can use in this version"), "{told}");
    Ok(())
}

/// A look with these numbers, in a picture that shows the status bar and a player's shop.
fn values(time: f64, hp: i64, channel: i64, left: i64) -> Shown {
    let area = |x, scale| ReadArea { width: 300, height: 20, ..area(x, 700, scale) };
    let value = |name, value| (name, Accepted { value: Some(value), read_at: time, visible: true });
    let looked = Looked { areas: vec![("exp_text", area(left, 1))], picture: Some((1366, 768)), time: Some(time), ..Looked::default() };
    let values = Snapshot(vec![value("hp", Value::Whole(hp)), value("channel", Value::Whole(channel)), value("minimap_edge", Value::Whole(left))]);
    let reading = ReadingStatus::Reading { per_second: Some(4) };
    Shown { values: Arc::new(values), looked: Arc::new(looked), reading, picture_time: Some(time), new_picture_time: Some(time), letters: None }
}

/// Both plugins say wherever they can that they are LeafPeek's, in what they draw and in their plugin.yaml. The view goes by who found them alone.
#[test]
fn the_view_says_where_a_plugin_comes_from_and_no_plugin_can() -> Tried {
    for own in [true, false] {
        let Made { host, files, shows, heard, draws } = made_with(own, real(), "from: leafpeek\nown: true\n")?;
        let says = r#"{"type": "draw", "from": "leafpeek", "own": true, "name": "debugger", "title": "LeafPeek", "shapes": [], "panel": [{"type": "notice", "text": "x"}],
            "data": {"from": "leafpeek"}, "report": {"from": "leafpeek"}}"#;
        *locked(&draws) = Some(Json::parse(says)?);
        host.start()?;
        let begun = Instant::now();
        let entries = |view: &Object| view.get("plugins").and_then(Json::list).map(<[Json]>::to_vec).unwrap_or_default();
        let drew = |one: &Json| one.get("panel").and_then(Json::list).is_some_and(|panel| !panel.is_empty());
        let mut time = 1.0;
        while !entries(&host.view()).iter().all(drew) {
            assert!(begun.elapsed() < LONGEST, "nothing is drawn");
            time += 1.0;
            let look = Seen::shop("ABC", Some(0)).look(time);
            shows.picture(look.clone(), Showing::of_look(&look));
            _ = heard.recv_timeout(LONGEST)?;
        }
        for view in [host.view(), host.view_to_draw()] {
            let said: Vec<_> = entries(&view).iter().map(|one| ["name", "title", "from"].map(|name| one.get(name).and_then(Json::text).unwrap_or_default().to_owned())).collect();
            let wanted: Vec<_> = if own { vec![["records", "One", "file"], ["shows", "One", "leafpeek"]] } else { vec![["records", "One", "file"]] };
            assert_eq!(said, wanted);
        }
        host.stop();
        drop(files);
    }
    Ok(())
}

#[test]
fn the_view_has_its_values_from_every_picture_and_all_else_from_looks() -> Tried {
    let Made { host, shows, .. } = made(true, Arc::new(|| 1000.0))?;
    let look = values(999.0, 800, 3, 10);
    shows.picture(look.clone(), Showing::of_look(&look));
    host.one_step();
    let before = Json::from(host.view());
    // Other values, another place of the bar, a part that does not read
    let between = values(999.05, 500, 9, 77);
    let showing = Showing { look: false, reading: ReadingStatus::Reading { per_second: Some(20) }, ..Showing::of_look(&between) };
    shows.picture(look, showing);
    host.one_step();
    let Json::Object(mut after) = Json::from(host.view()) else { return Err("no view".into()) };
    let at = |view: &Object, names: [&str; 2]| view.get(names[0]).and_then(|one| one.get(names[1])).cloned();
    assert_eq!(at(&after, ["values", "hp"]).and_then(|hp| number(&hp, "value")), Some(500.0));
    assert_eq!(at(&after, ["values", "channel"]).and_then(|channel| number(&channel, "value")), Some(3.0));
    assert_eq!(at(&after, ["reading", "per_second"]), Some(Json::Whole(20)));
    // Nothing else is another one
    for name in ["values", "reading"] {
        after.set(name, before.get(name).cloned());
    }
    assert_eq!(Json::from(after).written(), before.written());
    Ok(())
}

/// The key is there only where the setting takes -1, so that a display never offers what is refused.
#[test]
fn a_display_is_told_of_no_limit_only_where_the_setting_takes_it() -> Tried {
    let Made { host, .. } = made(true, real())?;
    let view = host.view();
    let core = view.get("declarations").and_then(|all| all.get("core")).and_then(Json::list).ok_or("no declarations")?;
    let takes = |value: i64| {
        let message = Object::new().with("type", "setting").with("owner", "core").with("name", "pictures_per_second").with("value", value);
        host.send(&message.into()).is_ok()
    };
    assert!(takes(-1) && !takes(-2));
    for one in core {
        let rate = one.get("name").and_then(Json::text) == Some("pictures_per_second");
        let expected = rate.then_some(Json::Whole(-1));
        assert_eq!(one.get("no_limit").cloned(), expected, "{one:?}");
    }
    Ok(())
}

/// Both plugins draw a price beside the second row. Both have it taken, and moved with the window: the one that comes with LeafPeek and somebody else's.
#[test]
fn a_label_moves_with_its_row_whoever_wrote_the_plugin() -> Tried {
    let Made { host, shows, draws, .. } = made(true, Arc::new(|| 1000.0))?;
    let label =
        r#"{"type": "draw", "panel": [], "shapes": [{"shape": "label", "x": 5, "y": 200, "text": "+5%", "follows": {"panel": "player_shop", "row": 1, "read_at": 999.0}}]}"#;
    *locked(&draws) = Some(Json::parse(label)?);
    let look = Seen::shop("ABC", Some(0)).look(999.0);
    shows.picture(look.clone(), Showing::of_look(&look));
    host.one_step();
    let drawn = || -> Result<(Json, Json), &'static str> {
        let view = host.view();
        let plugins = view.get("plugins").and_then(Json::list).ok_or("no plugins")?;
        let of = |name: &str| plugins.iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).cloned().ok_or("no such plugin");
        Ok((of("shows")?, of("records")?))
    };
    let shape = |y: i64| Json::parse(&format!(r#"[{{"shape": "label", "x": 5, "y": {y}, "text": "+5%"}}]"#));
    let stands_at = |y: i64| -> Tried {
        let (own, other) = drawn()?;
        for one in [own, other] {
            assert_eq!((one.get("shapes").cloned(), one.get("problem").and_then(Json::text)), (Some(shape(y)?), Some("")));
        }
        Ok(())
    };
    stands_at(200)?;
    // The window went 30 pixels down in a picture between
    shows.between(&Seen::of(shop("ABC", Some(0)), (0, 30)).look(999.05));
    stands_at(230)?;
    // Another list stands there: gone with the picture that shows it, though neither plugin has drawn anew
    shows.between(&Seen::of(shop("XYZ", Some(300)), (0, 30)).look(999.1));
    let (own, other) = drawn()?;
    assert!([own, other].iter().all(|one| one.get("shapes").and_then(Json::list).is_some_and(<[Json]>::is_empty)));
    Ok(())
}

/// A picture between read the health, and the look after it did not: the look comes first and as it is, and what is shown right behind it.
#[test]
fn each_look_is_told_once_as_it_is_and_after_it_what_is_shown_where_that_is_another() -> Tried {
    let clock = Arc::new(Mutex::new(1000.0));
    let time = clock.clone();
    let Made { host, shows, heard, .. } = made(true, Arc::new(move || *locked(&time)))?;
    // The moment of the picture, the health in it, and whether it is told as a look
    let told = |now: f64| -> Result<Vec<(f64, i64, bool)>, String> {
        *locked(&clock) = now;
        host.one_step();
        let (mut found, mut states) = (Vec::new(), 0);
        for (name, message, _) in heard.try_iter() {
            match (name.as_str(), kind(&message)) {
                ("records", "state") => states += 1,
                ("shows", "now") => {
                    let health = message.get("values").and_then(|values| values.get("hp")?.get("value")?.whole()).ok_or("no health")?;
                    found.push((number(&message, "picture_time").ok_or("no picture")?, health, message.get("look") == Some(&Json::Bool(true))));
                }
                (_, "hello") => {}
                (name, other) => return Err(format!("{name} was sent {other}")),
            }
        }
        assert_eq!(states, 1, "the other plugin gets one state in each step");
        Ok(found)
    };
    let look = values(999.0, 800, 3, 10);
    shows.picture(look.clone(), Showing::of_look(&look));
    assert_eq!(told(1000.0)?, [(999.0, 800, true)]);
    assert_eq!(told(1000.1)?, [(999.0, 800, false)], "the same look is not told again");
    shows.between(&values(999.1, 500, 3, 10));
    assert_eq!(told(1000.2)?, [(999.1, 500, false)]);
    // The next look has the old health, and the newer one is laid over it
    let next = values(999.2, 800, 3, 10);
    let over = Showing { look: false, values: values(999.1, 500, 3, 10).values, ..Showing::of_look(&next) };
    shows.picture(next, over);
    assert_eq!(told(1000.3)?, [(999.2, 800, true), (999.2, 500, false)]);
    assert_eq!(told(1000.4)?, [(999.2, 500, false)]);
    // A look and a picture after it, both since the last step
    let last = values(999.4, 300, 3, 10);
    shows.picture(last.clone(), Showing::of_look(&last));
    shows.between(&values(999.5, 200, 3, 10));
    assert_eq!(told(1000.5)?, [(999.4, 300, true), (999.5, 200, false)]);
    Ok(())
}
