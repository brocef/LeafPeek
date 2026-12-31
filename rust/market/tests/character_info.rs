//! A seller's name from the game's window "Character Info", through the finished reader and the whole plugin: pictures are drawn with made names, read, and played one
//! after another. The numbers of the criteria are those of the specification.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

extern crate reader as leafpeek_reader;

mod folder;
#[path = "../../reader/tests/made/mod.rs"]
mod made;
mod records;

use std::cell::{Cell, RefCell};
use std::collections::{BTreeSet, HashMap};
use std::ops::Range;
use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::prices;
use leafpeek_market::shops::LeftOut;
use leafpeek_market::store::{Outside, Store};
use made::{ALL, Chance, Drawing, NOTHING, Parts, SHOP, SHOP_LINE, WINDOW, WINDOW_LINE, places};
use picture::LetterSet;
use plugin::{Around, Runner};
use reader::analysis::{Asked, Wanted, analyse_wanted};
use reader::character_info::CharacterInfoWindow;
use reader::panels::{Panel, PanelPlace};
use reader::player_shop::PlayerShopWindow;
use records::ME;
use types::{Json, Object, ToJson};

const START: f64 = 1_790_000_000.0;
static PANELS: &[&dyn Panel] = &[&PlayerShopWindow, &CharacterInfoWindow];

type Offer = (&'static str, i64);
const OPAL: &[Offer] = &[("Opal", 100)];

/// The window beside the shop.
#[derive(Debug, Clone, PartialEq)]
struct Info {
    name: String,
    covered: Range<i64>,
    parts: [bool; 8],
    twice: bool,
}

/// What stands on the screen in one picture.
#[derive(Debug, Clone)]
struct Scene {
    title: Option<&'static str>,
    name: String,
    /// The columns of the name's line that something covers.
    covered: Range<i64>,
    /// Columns that something else covers besides.
    hand: Option<Range<i64>>,
    info: Option<Info>,
    button: bool,
    /// Something lies over the coin, and over these of the three other marks: SELLER INFO and the two arrows.
    coin_hidden: Option<[bool; 3]>,
    /// The shop is moved by so much.
    moved: i64,
    rows: Vec<Offer>,
    server: Option<&'static str>,
    /// It is the player's own shop, open for sale.
    own: bool,
    letters: LetterSet,
    browser: bool,
}

fn scene(name: &str) -> Scene {
    Scene {
        title: Some("Wares"),
        name: name.to_owned(),
        covered: 0..0,
        hand: None,
        info: None,
        button: true,
        coin_hidden: None,
        moved: 0,
        rows: OPAL.to_vec(),
        server: Some("Windia"),
        own: false,
        letters: LetterSet::Windows,
        browser: false,
    }
}

fn flags(parts: Parts) -> [bool; 8] {
    let [a, b, c, d] = parts.corners;
    [parts.title, a, b, c, d, parts.left, parts.right, parts.inside]
}

impl Scene {
    fn covered(&self, covered: Range<i64>) -> Self {
        Self { covered, ..self.clone() }
    }

    fn with(&self, name: &str) -> Self {
        self.with_parts(name, ALL)
    }

    fn with_parts(&self, name: &str, parts: Parts) -> Self {
        Self { info: Some(Info { name: name.to_owned(), covered: 0..0, parts: flags(parts), twice: false }), ..self.clone() }
    }

    fn rows(&self, rows: &[Offer]) -> Self {
        Self { rows: rows.to_vec(), ..self.clone() }
    }

    /// The picture's values and unread parts, as an engine gives them. `was`: where the shop was before.
    fn read(&self, was: Option<PanelPlace>) -> (Object, bool, Option<PanelPlace>) {
        let mut drawing = Drawing::new();
        let at = (SHOP.0 + self.moved, SHOP.1);
        drawing.shop(at, &self.name, self.button, self.letters);
        drawing.cover(at, SHOP_LINE, self.covered.clone());
        if let Some(hand) = &self.hand {
            drawing.cover(at, SHOP_LINE, hand.clone());
        }
        if let Some(info) = &self.info {
            let [title, a, b, c, d, left, right, inside] = info.parts;
            let parts = Parts { title, corners: [a, b, c, d], left, right, inside };
            drawing.window(WINDOW, &info.name, parts, self.letters);
            drawing.cover(WINDOW, WINDOW_LINE, info.covered.clone());
            if info.twice {
                drawing.window((WINDOW.0, WINDOW.1 + 250), &info.name, parts, self.letters);
            }
        }
        if let Some(marks) = self.coin_hidden {
            drawing.fill((at.0 + 105, at.1 + 128, 30, 26), made::COVER);
            for (_, (x, y, width, height)) in marks.into_iter().zip([(142, 60, 80, 18), (204, 154, 25, 13), (204, 380, 25, 13)]).filter(|(hidden, _)| *hidden) {
                drawing.fill((at.0 + x, at.1 + y, width, height), made::COVER);
            }
        }
        let asked = Asked { browser: self.browser, letters: self.letters, kept: None, panels: PANELS };
        let analysis = analyse_wanted(&drawing.pixels(), &asked, Wanted { shop_was: was, ..Wanted::default() }, &mut |_| ()).analysis;
        let mut values = Object::new();
        for name in ["player_shop", "character_info"] {
            if let Some(value) = &analysis.readings[name].value {
                values.set(name, value.to_json());
            }
        }
        let hidden = analysis.unread.iter().any(|one| one.code == "coin_hidden");
        let place = analysis.areas.get("player_shop").map(|area| PanelPlace { x: area.x, y: area.y }).or(was.filter(|_| hidden));
        (values, hidden, place)
    }
}

type Readings = (Object, bool, Option<PanelPlace>);

/// The plugin on a store.
struct Played {
    runner: Runner<Analyzer>,
    store: Rc<Store>,
    clock: Rc<Cell<f64>>,
    was: Option<PanelPlace>,
    /// What was read before, by the scene and the shop's last place: drawing takes long.
    known: RefCell<HashMap<String, Readings>>,
    last: Json,
    /// The time of the next picture, in seconds from the start, and how far apart they are.
    at: f64,
    apart: f64,
    /// When the newest picture was taken that was no old one sent again.
    newest: f64,
    me: &'static str,
    /// Whether a shop was ever shown as the player's own.
    owned: bool,
}

impl Played {
    fn new() -> Self {
        let clock = Rc::new(Cell::new(START));
        let now: Rc<dyn Fn() -> f64> = {
            let clock = Rc::clone(&clock);
            Rc::new(move || clock.get())
        };
        let store = Rc::new(Store::in_memory(Outside::new(Rc::clone(&now), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap());
        let mut runner = Runner::new(Analyzer::new(now), Around::for_tests());
        runner.plugin().open(Rc::clone(&store), String::new()).unwrap();
        Self { runner, store, clock, was: None, known: RefCell::default(), last: Json::Null, at: 0.0, apart: 0.25, newest: START, me: ME, owned: false }
    }

    fn each(apart: f64) -> Self {
        Self { apart, ..Self::new() }
    }

    /// The next picture. Without a scene no shop is there.
    fn see(&mut self, scene: Option<&Scene>) {
        let time = START + self.at;
        self.newest = time;
        self.show(scene, time, time);
        self.at += self.apart;
    }

    /// The picture before once more, as a browser's share sends it.
    fn again(&mut self, scene: &Scene) {
        let time = START + self.at;
        self.show(Some(scene), time, self.newest);
        self.at += self.apart;
    }

    fn show(&mut self, scene: Option<&Scene>, time: f64, new: f64) {
        self.clock.set(time);
        let server = scene.map_or(Some("Windia"), |scene| scene.server);
        let accepted = |value: Json| Object::new().with("value", value).with("read_at", time).with("visible", true);
        let mut values = Object::new().with("character_name_folded", accepted(self.me.into()));
        if let Some(server) = server {
            values.set("server", accepted(server.into()));
        }
        let (mut areas, mut unread) = (Object::new(), Vec::new());
        let area = || Object::new().with("x", 100).with("y", 50).with("width", 512).with("height", 400).with("reason", "").with("scale", 1);
        if let Some(scene) = scene {
            let key = format!("{:?} {:?}", self.was, Scene { title: None, rows: Vec::new(), ..scene.clone() });
            let known = self.known.borrow().get(&key).cloned();
            let (read, hidden, place) = known.unwrap_or_else(|| scene.read(self.was));
            self.known.borrow_mut().insert(key, (read.clone(), hidden, place));
            self.was = place;
            if let Some(shop) = read.get("player_shop") {
                let mut shop = shop.object().unwrap().clone();
                let row = |(number, (name, price)): (usize, &Offer)| {
                    let text = format!(
                        r#"{{"name": "{name}", "id": null, "category": "Etc", "count": 3, "per_bundle": 1, "price": {price}, "sold": false, "place": [5, {}, 199, 36]}}"#,
                        156 + 40 * number
                    );
                    Json::parse(&text).unwrap()
                };
                shop.set("title", scene.title.map_or(Json::Null, Json::from));
                shop.set("rows", scene.rows.iter().enumerate().map(row).collect::<Json>());
                for (list, one) in [("covered", Json::Null), ("price_end_covered", false.into()), ("text_in_view", true.into())] {
                    shop.set(list, scene.rows.iter().map(|_| one.clone()).collect::<Json>());
                }
                (["first_row_visible", "last_row_visible", "buy_item"]).iter().for_each(|name| shop.set(*name, true));
                shop.set("scroll_position", 0);
                if scene.own {
                    shop.set("own_open", true);
                }
                values.set("player_shop", accepted(shop.into()));
                areas.set("player_shop", area());
            }
            if let Some(info) = read.get("character_info") {
                values.set("character_info", accepted(info.clone()));
                areas.set("character_info", area());
            }
            if hidden {
                unread.push(Json::parse(r#"{"reader": "player_shop", "part": "window", "code": "coin_hidden", "facts": {}, "place": null}"#).unwrap());
            }
        } else {
            self.was = None;
        }
        let state = Object::new().with("type", "state").with("time", time).with("values", values).with("areas", areas).with("scale", 1).with("text_size", 1.0);
        let state = state.with("picture_time", time).with("new_picture_time", new).with("unread", Json::List(unread));
        if let Some(drawn) = self.runner.receive(&state.into()).unwrap().pop() {
            self.owned |= drawn.written().contains("Your shop");
            self.last = drawn;
        }
    }

    fn times(&mut self, many: usize, scene: Option<&Scene>) {
        (0..many).for_each(|_| self.see(scene));
    }

    /// All that the last drawing holds.
    fn says(&self) -> String {
        self.last.written()
    }

    /// Whose shop the panel names.
    fn names(&self, name: &str) -> bool {
        self.says().contains(&format!("{name}'s shop"))
    }

    /// Each visit's seller, and how many rows it has.
    fn visits(&self) -> Vec<(String, usize)> {
        let tables = self.store.tables().unwrap();
        let rows = |visit: &leafpeek_market::field::Field| tables["listings"].iter().filter(|row| row[1] == *visit).count();
        tables["visits"].iter().map(|row| (row[2].text().unwrap().to_owned(), rows(&row[1]))).collect()
    }

    /// The names of the rows that this seller's visits have.
    fn rows_of(&self, seller: &str) -> BTreeSet<String> {
        let tables = self.store.tables().unwrap();
        let its: Vec<_> = tables["visits"].iter().filter(|row| row[2].text() == Some(seller)).map(|row| row[1].clone()).collect();
        tables["listings"].iter().filter(|row| its.contains(&row[1])).map(|row| row[2].text().unwrap().to_owned()).collect()
    }

    /// Ends all visits.
    fn end(&mut self) {
        self.times((5.0 / self.apart) as usize + 1, None);
    }

    /// The shop, then a click on SELLER INFO, until the name is there.
    fn prove(&mut self, shop: &Scene) {
        self.times(2, Some(shop));
        self.times(2, Some(&shop.with(&shop.name)));
        assert!(self.names(&shop.name), "{}", self.says());
    }
}

const LINES: [&str; 5] = [
    "For the seller, click SELLER INFO",
    "Uncover the name, or click SELLER INFO",
    "Close Character Info, click SELLER INFO again",
    "Character Info shows another player",
    "Character Info did not help with the name",
];
const ON_THE_PAGE: [&str; 5] = [
    "The seller's name cannot be read here. Click SELLER INFO in the shop: the name may be readable there.",
    "Something covers the seller's name. Move the mouse or a window off it, or click SELLER INFO in the shop.",
    "Character Info was open before this shop was in sight, so it can be another player's. Close it, then click SELLER INFO in this shop.",
    "Character Info shows another player. Close it, then click SELLER INFO in this shop.",
    "Character Info did not help: too little of the name can be seen in the two windows. If the mouse or a window covers it, move that away. Otherwise this shop \
     stays without a seller.",
];

/// Which of the lines are said on the game, which is the same one as on the page.
fn line(played: &Played) -> Option<usize> {
    let said = played.says();
    let found = |lines: &[&str]| lines.iter().enumerate().filter(|(_, line)| said.contains(&format!("{line}\""))).map(|(number, _)| number).collect::<Vec<_>>();
    let (on_the_game, on_the_page) = (found(&LINES), found(&ON_THE_PAGE));
    assert_eq!(on_the_game, on_the_page, "{said}");
    assert!(on_the_game.len() < 2, "{on_the_game:?}");
    on_the_game.first().copied()
}

fn cut_names(seed: u64, many: usize) -> Vec<String> {
    let mut chance = Chance(seed);
    (0..many).map(|_| chance.cut_name(LetterSet::Windows)).filter(|name| !name.contains(['I', 'l'])).collect()
}

/// A name whose letters stand apart, with a cover that leaves the first four whole, and nothing else.
fn covered_name(seed: u64) -> (String, Range<i64>) {
    let mut chance = Chance(seed);
    loop {
        let name = chance.name_apart(8, LetterSet::Windows);
        let read = scene(&name).covered(places(&name, 85, LetterSet::Windows)[4].0..85);
        let (values, ..) = read.read(None);
        let letters = values.get("player_shop").and_then(|shop| shop.get("seller_letters")).and_then(Json::list).unwrap().len();
        if letters == 4 && !name.contains(['I', 'l']) {
            return (name, read.covered);
        }
    }
}

/// The name with another letter at this place, which leaves all others where they are.
fn with_another_letter(name: &str, place: usize) -> String {
    let font = reader::names::FONT.of(LetterSet::Windows);
    let own = name.chars().nth(place).unwrap().to_string();
    let same = |letter: &char| {
        let glyph = |text: &str| font.glyph(text).unwrap().clone();
        let (one, other) = (glyph(&own), glyph(&letter.to_string()));
        letter.to_string() != own
            && one.before == other.before
            && font.advance(&own) == font.advance(&letter.to_string())
            && one.ink != other.ink
            && one.ink.width() == other.ink.width()
    };
    let other = "abcdeghnopqsuvxyzABCDEFGHKLMNPRSTUVXYZ0123456789".chars().find(same).unwrap();
    name.chars().enumerate().map(|(at, letter)| if at == place { other } else { letter }).collect()
}

/// A covered name with a letter that has such a twin at the first place.
fn twins(seed: u64) -> (String, String, Range<i64>) {
    (seed..seed + 1000)
        .find_map(|seed| {
            let (name, covered) = covered_name(seed);
            let has = "abdeghnopquABCEHKNPRSUVXY0123456789".contains(name.chars().next().unwrap());
            let other = has.then(|| std::panic::catch_unwind(|| with_another_letter(&name, 0)).ok()).flatten()?;
            Some((name, other, covered))
        })
        .unwrap()
}

/// Criteria 1 and 15.
#[test]
fn a_cut_name_is_known_after_two_pictures_and_its_visit_is_recorded_once() {
    for apart in [0.25, 1.05] {
        for name in cut_names(1, 12) {
            let shop = scene(&name);
            let mut played = Played::each(apart);
            played.times(4, Some(&shop));
            assert!(!played.names(&name));
            played.see(Some(&shop.with(&name)));
            assert!(!played.names(&name), "after one picture");
            played.see(Some(&shop.with(&name)));
            assert!(played.names(&name), "{name}: {}", played.says());
            // It holds with the window closed, also where one picture is missing
            played.at += if apart > 1.0 { apart } else { 0.0 };
            played.times(12, Some(&shop));
            assert!(played.names(&name));
            assert_eq!(line(&played), None);
            played.end();
            assert_eq!(played.visits(), [(name.clone(), 1)]);
        }
    }
}

/// What is recorded is what a shop gives whose own line reads.
#[test]
fn the_records_are_as_if_the_name_had_read_in_the_shop() {
    let name = cut_names(2, 1).remove(0);
    let after = |named: bool| {
        let shop = scene(&name).rows(&[("Opal", 100), ("Garnet", 7)]);
        let mut played = Played::new();
        played.at = 10.0;
        if named {
            played.at = 9.0;
            played.prove(&shop);
        }
        for number in 0..20 {
            let mut shop = shop.clone();
            if number > 9 {
                shop.rows.pop();
            }
            if named {
                played.see(Some(&shop));
            } else {
                // The same picture in which the line reads
                played.at = if number == 0 { 9.75 } else { played.at };
                let short = Scene { name: "Shortname".to_owned(), ..shop };
                played.see(Some(&short));
            }
        }
        played.end();
        let mut tables = played.store.tables().unwrap();
        tables.retain(|table, _| !table.starts_with("unnamed"));
        format!("{tables:?}").replace(&name, "Shortname")
    };
    let (window, own) = (after(true), after(false));
    let without_times = |text: &str| text.split(',').filter(|part| !part.contains("Real(17900")).collect::<Vec<_>>().join(",");
    assert_eq!(without_times(&window), without_times(&own));
}

/// Criterion 6.
#[test]
fn a_window_that_was_open_before_the_shop_gives_no_name() {
    let name = cut_names(3, 1).remove(0);
    let shop = scene(&name);
    let mut lower_right = [false; 4];
    lower_right[3] = true;
    let twice = {
        let mut scene = shop.with(&name);
        scene.info.as_mut().unwrap().twice = true;
        scene
    };
    let firsts = [
        shop.with(&name),
        shop.with_parts(&name, Parts { title: true, ..NOTHING }),
        shop.with_parts(&name, Parts { corners: lower_right, ..NOTHING }),
        shop.with_parts(&name, Parts { left: true, ..NOTHING }),
        shop.with_parts(&name, Parts { right: true, ..NOTHING }),
        twice,
    ];
    for (number, first) in firsts.iter().enumerate() {
        let mut played = Played::new();
        played.times(1, Some(first));
        played.times(20, Some(&shop.with(&name)));
        assert!(!played.names(&name), "first {number}");
        assert_eq!(line(&played), Some(2), "first {number}");
        played.end();
        assert!(played.visits().is_empty());
        // Closed and opened again in this shop, it counts
        played.times(1, Some(first));
        played.prove(&shop);
    }
}

/// The gap between two pictures of the window breaks the row, and so does a picture that is sent again.
#[test]
fn two_new_pictures_in_a_row_must_give_the_name() {
    let name = cut_names(4, 1).remove(0);
    let shop = scene(&name);
    let mut played = Played::new();
    for _ in 0..4 {
        played.see(Some(&shop));
        played.see(Some(&shop.with(&name)));
        assert!(!played.names(&name));
    }
    played.see(Some(&shop));
    played.see(Some(&shop.with(&name)));
    for _ in 0..5 {
        played.again(&shop.with(&name));
        assert!(!played.names(&name), "a picture that is sent again is no second one");
    }
    played.see(Some(&shop.with(&name)));
    assert!(played.names(&name));
}

#[test]
fn without_seller_info_no_name_is_taken_and_nothing_is_advised() {
    let name = cut_names(5, 1).remove(0);
    let shop = Scene { button: false, ..scene(&name) };
    let mut played = Played::new();
    played.times(12, Some(&shop));
    assert_eq!(line(&played), None);
    played.times(12, Some(&shop.with(&name)));
    assert!(!played.names(&name) && line(&played).is_none());
    // Once is enough: the mouse can lie over it afterwards
    played.times(1, Some(&scene(&name)));
    played.times(2, Some(&shop.with(&name)));
    assert!(played.names(&name));
}

/// Not even where the shop has the button.
#[test]
fn the_player_s_own_name_is_not_taken() {
    const MINE: &str = "Madeuphero";
    let shop = scene(MINE).covered(places(MINE, 85, LetterSet::Windows)[8].0..85);
    let info = shop.with(MINE).read(None).0;
    assert_eq!(info.get("character_info").and_then(|info| info.get("answer")).and_then(Json::text), Some("same"));
    for (me, taken) in [(MINE, false), (ME, true)] {
        let mut played = Played { me, ..Played::new() };
        played.times(4, Some(&shop));
        played.times(20, Some(&shop.with(MINE)));
        played.end();
        assert_eq!(!played.visits().is_empty(), taken);
        assert!(!played.owned, "it is taken for the own shop");
    }
}

/// Criterion 7.
#[test]
fn the_next_shop_has_no_seller_until_it_is_proved_anew() {
    let (name, covered) = covered_name(10);
    let shop = scene(&name).covered(covered);
    let mut played = Played::new();
    played.prove(&shop);
    played.times(4, Some(&shop));
    assert!(played.names(&name));
    played.see(None);
    assert!(!played.names(&name));
    // The same title, the same row, and no letter that disagrees: it could still be another player's
    for _ in 0..12 {
        played.see(Some(&shop));
        assert!(!played.names(&name), "{}", played.says());
    }
    // Proved again within a minute, its visit goes on
    played.prove(&shop);
    played.end();
    assert_eq!(played.visits(), [(name, 1)]);
}

#[test]
fn a_name_is_forgotten_without_pictures_for_2_5_seconds_and_with_another_title() {
    let (name, covered) = covered_name(11);
    let shop = scene(&name).covered(covered);
    for (gap, holds) in [(2.4, true), (2.6, false)] {
        let mut played = Played::new();
        played.prove(&shop);
        played.at += gap - played.apart;
        played.see(Some(&shop));
        assert_eq!(played.names(&name), holds, "{gap}");
    }
    let mut played = Played::new();
    played.prove(&shop);
    let another = Scene { title: Some("Other wares"), ..shop.clone() };
    played.see(Some(&another));
    assert!(!played.names(&name));
    played.see(Some(&shop));
    assert!(!played.names(&name));
    // A title that does not read says nothing
    played.prove(&shop);
    played.see(Some(&Scene { title: None, ..shop.clone() }));
    assert!(played.names(&name));
}

/// The shop's own line counts, and what the window said before is no longer needed.
#[test]
fn the_shop_s_own_line_comes_first() {
    let (name, covered) = covered_name(12);
    let shop = scene(&name).covered(covered);
    let mut played = Played::new();
    played.prove(&shop);
    let other = scene("Shortname");
    played.see(Some(&other));
    assert!(played.names("Shortname") && !played.names(&name));
    played.times(3, Some(&other));
    played.times(12, Some(&shop));
    assert!(!played.names(&name));
}

/// Criterion 8.
#[test]
fn a_hidden_coin_keeps_the_name_while_another_mark_stands_there() {
    let name = cut_names(6, 1).remove(0);
    let shop = scene(&name);
    let hidden = |marks: [bool; 3]| Scene { coin_hidden: Some(marks), ..shop.clone() };
    for (marks, holds) in [([false; 3], true), ([true, true, false], true), ([false, true, true], true), ([true, false, true], true), ([true; 3], false)] {
        let mut played = Played::new();
        played.prove(&shop);
        played.times(6, Some(&hidden(marks)));
        played.times(1, Some(&shop));
        assert_eq!(played.names(&name), holds, "{marks:?}");
    }
    let mut played = Played::new();
    played.prove(&shop);
    played.times(2, Some(&Scene { moved: 9, ..hidden([true, false, false]) })); // arrows, but of something else
    played.times(1, Some(&shop));
    assert!(!played.names(&name));
    // Such a picture is neither one without the window nor one with both
    let mut played = Played::new();
    played.times(3, Some(&shop.with(&name)));
    played.times(3, Some(&hidden([false; 3])));
    played.times(3, Some(&shop.with(&name)));
    assert!(!played.names(&name));
    let mut played = Played::new();
    played.times(2, Some(&shop));
    played.see(Some(&shop.with(&name)));
    played.see(Some(&Scene { coin_hidden: Some([false; 3]), ..shop.with(&name) }));
    played.see(Some(&shop.with(&name)));
    assert!(!played.names(&name));
    played.see(Some(&shop.with(&name)));
    assert!(played.names(&name));
}

/// Criterion 9, and 15 for it.
#[test]
fn a_letter_that_disagrees_puts_the_name_in_doubt_and_a_second_one_forgets_it() {
    for (apart, seed) in [(0.25, 20), (1.05, 21), (0.25, 1022)] {
        let (name, other, covered) = twins(seed);
        let shop = scene(&name).covered(covered.clone());
        let another = scene(&other).covered(covered.clone());
        let place = places(&name, 85, LetterSet::Windows)[0];
        // Its first letter is covered too
        let hides_it = |from: &Scene| from.covered(0..place.1 + 1);
        let mut played = Played::each(apart);
        played.prove(&shop);
        played.see(Some(&another));
        assert!(!played.names(&name), "out in that picture");
        played.times(2, Some(&hides_it(&scene(&name))));
        assert!(!played.names(&name), "and while the letter is covered");
        played.see(Some(&shop));
        assert!(played.names(&name), "back with the first that shows it: {}", played.says());
        // A second one, after it had come back
        played.see(Some(&another));
        played.times(4, Some(&shop));
        assert!(!played.names(&name));
        // The window that is open does not count until it is opened anew
        played.times(1, Some(&shop.with(&name)));
        played.see(None);
        played.see(Some(&shop.with(&name)));
        played.times(4, Some(&shop.with(&name)));
        assert!(!played.names(&name));
        played.prove(&shop);
        // A second one before it came back
        let mut played = Played::each(apart);
        played.prove(&shop);
        played.times(2, Some(&another));
        played.times(4, Some(&shop));
        assert!(!played.names(&name));
        played.prove(&shop);
    }
}

/// The window stays open over the disagreement: what it says then counts only once it was closed.
#[test]
fn a_window_that_stays_open_does_not_prove_a_name_in_doubt() {
    let (name, other, covered) = twins(40);
    let (shop, another) = (scene(&name).covered(covered.clone()), scene(&other).covered(covered));
    let mut played = Played::new();
    // After a single one, while the letter is covered, the window agrees with the three that are left
    played.prove(&shop);
    played.see(Some(&another.with(&name)));
    let mut hidden = shop.with(&name);
    let hand = places(&name, 85, LetterSet::Windows)[0];
    hidden.hand = Some(hand.0..hand.1);
    played.times(6, Some(&hidden));
    assert!(!played.names(&name));
    played.see(None);
    played.prove(&shop);
    played.times(2, Some(&another.with(&name)));
    played.times(6, Some(&shop.with(&name)));
    assert!(!played.names(&name));
    played.prove(&shop);
}

/// Criterion 5: a weapon sways over the name.
#[test]
fn a_cover_that_sways_changes_nothing() {
    for seed in 60..64 {
        let (name, covered) = covered_name(seed);
        let shop = scene(&name).covered(covered.clone());
        let mut played = Played::new();
        played.prove(&shop);
        for number in 0..100 {
            let sway = [0, 1, 2, 1, 0, -1, -2, -1][number % 8];
            played.see(Some(&scene(&name).covered(covered.start + sway..85)));
            assert!(played.names(&name), "{name}, picture {number}");
        }
        played.end();
        assert_eq!(played.visits(), [(name, 1)]);
    }
}

/// Criterion 10.
#[test]
fn rows_that_only_pictures_in_doubt_showed_are_in_no_visit() {
    let (name, other, covered) = twins(80);
    let (before, during, after) = ([("Opal", 100)], [("Opal", 100), ("Garnet", 5)], [("Opal", 100), ("Topaz", 9)]);
    let shop = scene(&name).covered(covered.clone());
    let mut played = Played::new();
    played.prove(&shop.rows(&before));
    played.times(2, Some(&shop.rows(&before)));
    played.see(Some(&scene(&other).covered(covered).rows(&during)));
    let hidden = scene(&name).covered(0..places(&name, 85, LetterSet::Windows)[0].1 + 1);
    played.times(3, Some(&hidden.rows(&during)));
    played.times(4, Some(&shop.rows(&after)));
    assert!(played.names(&name));
    played.end();
    assert_eq!(played.rows_of(&name), BTreeSet::from(["Opal".to_owned(), "Topaz".to_owned()]));
    assert_eq!(played.visits().len(), 1);
}

/// Criterion 11: shop B comes after shop A without a picture between.
#[test]
fn the_name_of_the_shop_before_is_given_nowhere() {
    // The world is that of the only one in which A was seen. For B it is only assumed, as the last one known
    const CERTAIN: &str = r#""Prices from", "value": "Windia""#;
    let (name, other, covered) = twins(100);
    let rows = [("Opal", 100), ("Garnet", 5)];
    for from_the_window in [true, false] {
        for server in [Some("Windia"), None] {
            let mut played = Played::new();
            // A's name is on record in the one world, and the newest visit is in another
            let own_line = Scene { rows: rows.to_vec(), ..scene("Shortname") };
            let (a, a_line) = if from_the_window { (name.clone(), scene(&name).covered(covered.clone()).rows(&rows)) } else { ("Shortname".to_owned(), own_line) };
            let known = |played: &mut Played| if from_the_window { played.prove(&a_line) } else { played.times(4, Some(&a_line)) };
            known(&mut played);
            played.end();
            played.times(8, Some(&Scene { title: Some("Elsewhere"), server: Some("Scania"), ..scene("Somebody") }));
            played.end();
            played.at += 300.0;
            let a_line = Scene { server, ..a_line };
            let known = |played: &mut Played| if from_the_window { played.prove(&a_line) } else { played.times(4, Some(&a_line)) };
            known(&mut played);
            if server.is_none() {
                assert!(played.says().contains(CERTAIN), "{}", played.says());
            }
            // B: the same title, one row in common, and a first letter that A's name has not
            let b_name = if from_the_window { other.clone() } else { "Xqortname".to_owned() };
            let b_at = places(&b_name, 85, LetterSet::Windows);
            let b = Scene { server, ..scene(&b_name).covered(b_at[4].0..85).rows(&[("Opal", 100), ("Zircon", 3)]) };
            let b_covered = Scene { server, ..b.covered(0..b_at[1].1 + 1) };
            let coin_hidden = Scene { coin_hidden: Some([false; 3]), ..b.clone() };
            for (number, scene) in [&b, &coin_hidden, &b_covered, &b_covered, &b_covered, &b_covered, &b_covered, &b_covered, &b, &b_covered, &b_covered].into_iter().enumerate() {
                played.see(Some(scene));
                assert!(!played.says().contains(&format!("{a}'s shop")), "picture {number}, window {from_the_window}: {}", played.says());
                if server.is_none() {
                    assert!(!played.says().contains(CERTAIN), "picture {number}, window {from_the_window}: {}", played.says());
                    assert!(played.says().contains("(assumed): yours was not read"));
                }
            }
            played.end();
            assert_eq!(played.rows_of(&a), BTreeSet::from(["Opal".to_owned(), "Garnet".to_owned()]));
        }
    }
}

/// Criterion 11 with a picture between: what spoke against a name that the shop's own line gave is not forgotten with the shop, while the visit is still open.
#[test]
fn a_name_in_doubt_does_not_come_back_after_a_picture_without_a_shop() {
    let name = "Shortname";
    let other = with_another_letter(name, 0);
    let at = places(&other, 85, LetterSet::Windows);
    let b = scene(&other).covered(at[4].0..85);
    let b_covered = b.covered(0..at[1].1 + 1);
    let mut played = Played::new();
    played.times(4, Some(&scene(name)));
    assert!(played.names(name));
    // Without a letter that speaks against it, the open visit gives its name back
    played.see(None);
    played.see(Some(&b_covered));
    assert!(played.names(name), "{}", played.says());
    played.times(2, Some(&scene(name)));
    played.see(Some(&b));
    assert!(!played.names(name));
    played.see(None);
    for _ in 0..4 {
        played.see(Some(&b_covered));
        assert!(!played.names(name), "{}", played.says());
    }
    // Its own line gives it again
    played.see(Some(&scene(name)));
    played.see(Some(&b_covered));
    assert!(played.names(name), "{}", played.says());
}

/// A name that holds is given to no shop that could be another one: where the title does not read, a row must be one that the visit saw.
#[test]
fn a_shop_without_a_title_needs_a_row_of_the_visit() {
    let (name, covered) = covered_name(13);
    let shop = scene(&name).covered(covered);
    let next = shop.rows(&[("Zircon", 3)]);
    let without_a_title = |scene: &Scene| Scene { title: None, ..scene.clone() };
    let mut played = Played::new();
    played.prove(&shop);
    played.see(Some(&without_a_title(&shop)));
    assert!(played.names(&name), "{}", played.says());
    played.see(Some(&without_a_title(&next)));
    assert!(!played.names(&name), "{}", played.says());
    // It is left out, and not forgotten
    played.see(Some(&shop));
    assert!(played.names(&name), "{}", played.says());
    played.see(Some(&without_a_title(&next)));
    played.times(4, Some(&Scene { title: Some("Other wares"), ..next.clone() }));
    assert!(!played.names(&name));
    played.end();
    assert_eq!(played.rows_of(&name), BTreeSet::from(["Opal".to_owned()]));
}

/// Two names proved for one shop, which differ only where the shop shows nothing: neither is certain.
#[test]
fn a_second_name_for_the_same_shop_takes_both_away() {
    let (name, other, covered) = (0..1000)
        .find_map(|seed| {
            let (name, covered) = covered_name(seed);
            let last = name.chars().count() - 1;
            let hidden = covered.contains(&places(&name, 85, LetterSet::Windows)[last].0);
            let other = hidden.then(|| std::panic::catch_unwind(|| with_another_letter(&name, last)).ok()).flatten()?;
            Some((name, other, covered))
        })
        .unwrap();
    let shop = scene(&name).covered(covered);
    let mut played = Played::new();
    played.prove(&shop);
    played.times(2, Some(&shop));
    played.see(Some(&shop.with(&other)));
    assert!(played.names(&name), "one picture proves nothing");
    for _ in 0..6 {
        played.see(Some(&shop.with(&other)));
        assert!(!played.names(&name) && !played.names(&other), "{}", played.says());
    }
}

/// The player's own shop takes nothing over from the shop before it, which can have the same title.
#[test]
fn the_player_s_own_shop_gets_no_advice() {
    let shop = scene(&cut_names(11, 1).remove(0));
    let own = Scene { own: true, button: false, ..shop.clone() };
    let mut played = Played::new();
    played.times(12, Some(&shop));
    assert_eq!(line(&played), Some(0));
    for _ in 0..12 {
        played.see(Some(&own));
        assert_eq!(line(&played), None, "{}", played.says());
    }
    // And the shop after it begins anew
    played.see(Some(&shop));
    assert_eq!(line(&played), None);
}

/// Criteria 13 and 4: each line in its case.
#[test]
fn each_line_is_said_in_its_case_alone() {
    assert!(LINES.iter().all(|line| line.chars().count() <= 47));
    let name = cut_names(7, 1).remove(0);
    let shop = scene(&name);
    let (hidden_name, covered) = covered_name(120);
    let said = |parts: &[(usize, &Scene)]| {
        let mut played = Played::new();
        parts.iter().for_each(|(many, scene)| played.times(*many, Some(scene)));
        let says = played.says();
        (line(&played), says)
    };
    assert_eq!(said(&[(12, &shop)]).0, Some(0));
    assert_eq!(said(&[(12, &scene(&hidden_name).covered(covered.clone()))]).0, Some(1));
    assert_eq!(said(&[(12, &shop.with(&name))]).0, Some(2));
    let stranger = cut_names(8, 1).remove(0);
    let (another, says) = said(&[(2, &shop), (12, &shop.with(&stranger))]);
    assert_eq!(another, Some(3));
    assert!(!says.contains(&stranger), "another player's name is said");
    // Case B: covered at the end in the shop, and at the beginning in the window
    let in_window = places(&hidden_name, 106, LetterSet::Windows);
    let shop_b = scene(&hidden_name).covered(covered);
    let mut both = shop_b.with(&hidden_name);
    both.info.as_mut().unwrap().covered = 0..in_window[1].1;
    assert_eq!(said(&[(2, &shop_b), (12, &both)]).0, Some(4));
    // Nothing where the name reads, and nothing in the player's own shop
    assert_eq!(said(&[(12, &scene("Shortname"))]).0, None);
    assert_eq!(said(&[(12, &Scene { button: false, ..scene("Madeuphero") })]).0, None);
    // Of the two last ones nothing before both windows were there for 2 seconds, nor an older one
    for (many, expected) in [(1, None), (7, None), (9, Some(3))] {
        assert_eq!(said(&[(12, &shop), (many, &shop.with(&stranger))]).0, expected, "{many}");
    }
    // Once the window is closed, the first line comes again
    assert_eq!(said(&[(2, &shop), (12, &shop.with(&stranger)), (1, &shop)]).0, Some(0));
}

/// Criterion 14, and 15 for it.
#[test]
fn advice_comes_once_the_name_was_unread_for_2_seconds() {
    let (name, covered) = covered_name(140);
    for (apart, unread, expected) in [(0.1, 20_i32, None), (0.1, 22, Some(1)), (1.05, 2, None), (1.05, 3, Some(1))] {
        let mut played = Played::each(apart);
        played.times((10.0 / apart) as usize, Some(&scene(&name)));
        assert!(played.names(&name));
        for number in 0..unread {
            played.see(Some(&scene(&name).covered(covered.clone())));
            assert!(f64::from(number) * apart > 1.95 || line(&played).is_none(), "{apart} {number}");
        }
        assert_eq!(line(&played), expected, "{unread} pictures, {apart} seconds apart");
        // It begins anew with the name, and without a shop
        for between in [Some(scene(&name)), None] {
            played.see(between.as_ref());
            played.times(1, Some(&scene(&name).covered(covered.clone())));
            assert_eq!(line(&played), None);
        }
    }
    // One picture alone is not enough, however late it comes
    let mut played = Played::new();
    played.see(Some(&scene(&name).covered(covered)));
    assert_eq!(line(&played), None);
}

/// Criterion 17: nothing changes from a browser.
#[test]
fn from_a_browser_no_name_is_taken_and_no_advice_given() {
    let name = cut_names(9, 1).remove(0);
    for letters in [LetterSet::Windows, LetterSet::Crossover] {
        let shop = Scene { letters, browser: true, ..scene(&name) };
        let mut played = Played::new();
        played.times(12, Some(&shop));
        assert_eq!(line(&played), None);
        played.times(12, Some(&shop.with(&name)));
        assert_eq!(line(&played), None);
        assert!(!played.names(&name));
    }
}

/// With a Mac's letters: the advice, the name after the click, another player's window, and a name that is covered later.
#[test]
fn on_a_mac_the_window_gives_the_name_too() {
    let letters = LetterSet::Crossover;
    let mut chance = Chance(11);
    for _ in 0..5 {
        let (name, other) = (chance.cut_name(letters), chance.cut_name(letters));
        let written = reader::names::with_capital_i(&name).unwrap_or_else(|| name.clone());
        let shop = Scene { letters, ..scene(&name) };
        let mut played = Played::new();
        played.times(12, Some(&shop));
        assert!(line(&played).is_some(), "{name}");
        played.times(12, Some(&shop.with(&other)));
        assert!(!played.names(&written) && !played.names(&other), "{name} {other}");
        played.times(2, Some(&shop));
        played.times(2, Some(&shop.with(&name)));
        assert!(played.names(&written), "{name}");
        assert_eq!(line(&played), None);
        // It holds without the window, and while something lies over a letter
        let first = places(&name, 85, letters)[0];
        played.times(4, Some(&shop.covered(0..first.1 + 1)));
        assert!(played.names(&written), "{name}");
        played.end();
        assert_eq!(played.visits().into_iter().map(|(seller, _)| seller).collect::<Vec<_>>(), [written]);
    }
}

/// Prices that were kept without a name, in a look at the same shop before its name is known, count once: as that seller's.
#[test]
fn prices_kept_before_the_name_was_known_count_once_as_the_seller_s() {
    let name = cut_names(10, 1).remove(0);
    let (first, second) = ([("Opal", 100), ("Garnet", 5)], [("Opal", 100), ("Topaz", 9)]);
    let shop = scene(&name);
    let mut played = Played::new();
    // Long enough for the look to be written
    played.times(20, Some(&shop.rows(&first)));
    let looks = |played: &Played| played.store.tables().unwrap()["unnamed_rows"].len();
    assert_eq!((looks(&played), played.visits().len()), (2, 0));
    played.times(2, Some(&shop.rows(&first).with(&name)));
    assert!(played.names(&name));
    played.times(4, Some(&shop.rows(&first)));
    played.times(4, Some(&shop.rows(&second)));
    played.end();
    assert_eq!(played.visits(), [(name.clone(), 3)]);
    assert_eq!(looks(&played), 2, "what was kept stays as it is");
    let shops = |played: &Played, item: &str| {
        prices::Recorded::of(&played.store, item, 0.0, None).unwrap().offered().iter().map(|row| (row.seller.clone(), row.price.whole().unwrap())).collect::<Vec<_>>()
    };
    for (item, price) in [("Opal", 100), ("Garnet", 5), ("Topaz", 9)] {
        assert_eq!(shops(&played, item), [(Some(name.clone()), price)], "{item}");
    }
    // With two more shops there is a value, of three shops and not four
    for (title, seller, price) in [("One", "Sellerone", 90), ("Two", "Sellertwo", 110)] {
        played.times(6, Some(&Scene { title: Some(title), rows: vec![("Opal", price)], ..scene(seller) }));
        played.end();
    }
    let value = prices::values(&played.store, "Opal", played.clock.get(), &LeftOut::default(), 7, None).unwrap().listed.unwrap();
    assert_eq!((value.price, value.how.as_str()), (100.0, "listed by 3 shops"));
}

/// The look that began before the name came, too short to be written, is dropped, as with a name that was covered for a moment.
#[test]
fn a_shop_whose_name_comes_at_once_leaves_no_look() {
    let name = cut_names(11, 1).remove(0);
    let mut played = Played::new();
    played.prove(&scene(&name));
    played.times(8, Some(&scene(&name)));
    played.end();
    assert!(played.store.tables().unwrap()["unnamed"].is_empty());
    assert_eq!(played.visits(), [(name, 1)]);
}
