//! Questions by chance on visits to shops: whole sequences of pictures of a made-up street of shops, in which one opens, is scrolled, sells and closes, another one comes at once or the same one again, and pictures fail to read
//! in between. One of the shops is the player's own, which is stocked, opened, sold from, and stocked again.
//!
//! Nothing is put in order before it is asked: times can be equal or go back, pictures can have more rows than a shop shows, and records can lack any of their parts. LeafPeek's clock and the computer's are some 57 years apart
//! in each run, and the distance changes while some of them go on.

use serde_json::{Value, json};
use types::{Json, Object};

use super::checks::{at_path, plain, put};
use super::{Answering, Make, NAMES, ROWS, STARS, Ware, of, whole};
use crate::played::Chance;

/// 13 of 20 are steps of visits, 3 of looks, and the others functions.
pub(super) fn questions(seed: u64, many: usize) -> Result<String, String> {
    let (mut chance, mut answering) = (Chance(seed), Answering::default());
    chance.below(1); // neighbouring seeds then differ from the first number on
    let mut found = format!("{}\n", json!({"book": "market-questions", "format": 1, "seed": seed}));
    let mut number = 0;
    for (of, steps) in [("visits", many * 13 / 20), ("looks", many * 3 / 20)] {
        let mut asked = 0;
        while asked < steps {
            number += 1;
            answering.write(&json!({"run": format!("{of} by chance {seed}, {number}"), "of": of}), &mut found)?;
            let length = (30 + chance.below(130)).min(steps - asked);
            let mut street = Street::new(&mut chance, of == "looks");
            for step in 0..length {
                let step = if of == "looks" { street.look_step(&mut chance, &answering) } else { street.step(&mut chance, &answering, step == 0) };
                answering.write(&step, &mut found)?;
            }
            asked += length;
        }
    }
    let functions = many - many * 13 / 20 - many * 3 / 20;
    for (_, (name, make)) in (0..functions).zip(FUNCTIONS.iter().cycle()) {
        answering.write(&json!({"function": name, "arguments": make(&mut chance)}), &mut found)?;
    }
    Ok(found)
}

/// What is asked, each as often as the others; the one on which more depends stands here more than once.
const FUNCTIONS: [(&str, Make); 8] = [
    ("compare", two_lists),
    ("compare", two_lists),
    ("compare", two_lists),
    ("compare", two_lists),
    ("compare", two_lists),
    ("compare", two_lists),
    ("own", two_names),
    ("stock_of", one_stock),
];

/// The character as the game draws the name, and as the reader gives it: every capital I is a lowercase l.
const ME: &str = "HeroIl";
const CHARACTER: &str = "Heroll";
const WORLDS: [Option<&str>; 5] = [Some("Scania"), Some("Scania"), Some("Bera"), None, Some("")];

/// What the two clocks are apart: LeafPeek's begins near 0 and the computer's counts from 1970.
const APART: f64 = 1_798_000_000.0;

/// A shop of the street.
struct Stall {
    seller: &'static str,
    title: &'static str,
    rows: Vec<Ware>,
    kinds: u64,
    stocking: bool,
    page: usize,
    /// The places between the bar's ends that were seen, from which the kit works out how many pages there are, and how many there were then.
    between: Vec<i64>,
    counted: usize,
    number: i64,
}

impl Stall {
    fn new(chance: &mut Chance, seller: &'static str) -> Self {
        let kinds = of(chance, &[1, 2, 4, 9, 30, 30]);
        let many = of(chance, &[0, 1, 2, 3, 5, 6, 6, 7, 8, 12, 13, 14, 18, 19, 25]);
        let title = of(chance, &["Cheap wares", "Cheap wares", "Other wares", "\u{1f341}"]);
        let rows = (0..many).map(|_| Ware::by(chance, kinds)).collect();
        Self { seller, title, rows, kinds, stocking: chance.percent(60), page: 0, between: Vec::new(), counted: 0, number: 0 }
    }

    fn is_own(&self) -> bool {
        self.seller == ME
    }

    fn pages(&self) -> usize {
        self.rows.len().div_ceil(ROWS).max(1)
    }

    /// Something that happens in it between two pictures.
    fn happens(&mut self, chance: &mut Chance) {
        let at = chance.below(self.rows.len().max(1) as u64);
        let is_stocked = self.is_own() && self.stocking;
        match chance.below(12) {
            0..=5 if !is_stocked => self.rows.iter_mut().skip(at).take(1).for_each(|row| row.sells(chance)),
            6 | 7 if !self.rows.is_empty() => drop(self.rows.remove(at)),
            0..=4 | 8 | 9 if self.rows.len() < 30 => self.rows.push(Ware::by(chance, self.kinds)),
            10 => self.rows.iter_mut().skip(at).take(1).for_each(|row| *row = Ware::by(chance, self.kinds)),
            11 => self.rows.iter_mut().skip(at).take(1).for_each(|row| row.count += whole(chance, 1, 2)),
            _ => {}
        }
    }

    /// As the kit counts the pages: a shop of five is taken for one of three while only its middle was seen.
    fn known_pages(&self) -> Option<i64> {
        if self.counted == 1 {
            return Some(1);
        }
        let stands = |place: i64, pages: i64| (1..pages - 1).any(|page| (page * 186 - place * (pages - 1)).abs() < pages);
        (3..9).find(|pages| self.between.iter().all(|place| stands(*place, *pages))).filter(|_| !self.between.is_empty())
    }
}

/// One picture of a shop, as the reader gives it, and what the checks are given of it.
struct Shown {
    value: Value,
    rows: Vec<Value>,
    /// Where the bar stands, as the book has it; null when it does not read.
    page: Value,
}

pub(super) struct Street {
    stalls: [Stall; 3],
    here: usize,
    /// How many pictures more no shop is in sight, and how long it takes until the next one comes.
    away: usize,
    pause: f64,
    /// By LeafPeek's clock, and how far the computer's is ahead of it.
    time: f64,
    ahead: f64,
    /// Whether pictures have their times.
    timed: bool,
    /// How often what is known beside the shop changes.
    learns: usize,
    parted: Value,
    context: [Value; 4],
    /// The last picture with a shop in it, which the checks of the open visit get too.
    shown: Option<Shown>,
    /// How many pictures more the seller, or the own shop's button, is covered.
    no_seller: usize,
    no_button: usize,
    /// In 100: rows and bars that do not read, pictures before which something happened, and pages turned.
    unread: usize,
    no_bar: usize,
    happens: usize,
    turns: usize,
    /// Pictures that are a misreading, or fit nothing.
    odd: usize,
    /// How often the seller is covered, and the button, and how often a window closes.
    covers: usize,
    hides: usize,
    covers_buy: usize,
    closes: usize,
    /// The button is one that this LeafPeek does not know.
    not_asked: bool,
    /// Steps that are still to come after a picture.
    after: Vec<Value>,
    /// Seconds between two pictures, beside what chance gives.
    pub(super) goes_by: f64,
    /// As `is_busy` sets it: a shop is away for so long that it comes back as another visit, and mostly something was sold then.
    busy: bool,
}

impl Street {
    pub(super) fn new(chance: &mut Chance, looks: bool) -> Self {
        let sellers = if looks { [ME, "Somebody", "Nobody"] } else { [ME, "Somebody", of(chance, &["Nobody", "Somebody"])] };
        let stalls = sellers.map(|seller| Stall::new(chance, seller));
        let mut street = Self {
            stalls,
            here: if chance.percent(70) { 0 } else { chance.below(3) },
            away: 0,
            pause: 0.0,
            time: 100.0 + chance.below(40) as f64 * 0.25,
            ahead: APART + chance.below(1000) as f64,
            timed: !chance.percent(6),
            learns: of(chance, &[1, 6]),
            parted: of(chance, &[Value::Null, Value::Null, Value::Null, Value::Null, Value::Null, Value::Null, json!(true), json!(false)]),
            context: [
                json!(of(chance, &WORLDS)),
                json!(of(chance, &[Some(3), None, None, Some(0)])),
                json!(of(chance, &[Some("Market"), None, Some("")])),
                json!(of(chance, &[Some(CHARACTER), Some(CHARACTER), Some(CHARACTER), None])),
            ],
            shown: None,
            no_seller: 0,
            no_button: 0,
            unread: of(chance, &[0, 0, 5, 15, 40]),
            no_bar: of(chance, &[0, 0, 5, 20]),
            happens: of(chance, &[3, 10, 20, 35]),
            turns: of(chance, &[0, 15, 40]),
            odd: of(chance, &[0, 0, 2, 8]),
            covers: if looks { 30 } else { of(chance, &[0, 2, 6]) },
            hides: of(chance, &[0, 3, 12]),
            closes: of(chance, &[1, 3, 6]),
            covers_buy: 8,
            not_asked: chance.percent(8),
            after: Vec::new(),
            goes_by: 0.0,
            busy: false,
        };
        if !looks && chance.percent(50) {
            // An evening beside the own shop, of which most is read
            (street.here, street.closes, street.not_asked) = (0, 1, false);
            (street.unread, street.happens, street.turns) = (of(chance, &[0, 3, 15]), of(chance, &[10, 15, 25]), of(chance, &[0, 5, 30]));
            street.learns = 1;
            street.context[3] = json!(CHARACTER);
        }
        if looks {
            // Most of these shops have their seller covered, and the mouse on their button for a while
            (street.here, street.covers, street.no_seller) = (of(chance, &[0, 1, 1, 2, 2]), of(chance, &[10, 60]), 20 + chance.below(40));
            (street.turns, street.happens, street.covers_buy) = (of(chance, &[3, 15, 40]), of(chance, &[0, 2, 10]), of(chance, &[0, 10, 50]));
        } else if chance.percent(35) {
            street.is_followed(chance);
        }
        street
    }

    /// The own shop from its stocking on, with many pages that all read: the plugin then knows the whole list.
    fn is_followed(&mut self, chance: &mut Chance) {
        (self.here, self.closes, self.not_asked, self.timed) = (0, of(chance, &[0, 1]), false, true);
        (self.unread, self.no_bar, self.odd, self.covers, self.hides, self.learns) = (of(chance, &[0, 0, 2]), 0, 0, 0, of(chance, &[0, 1]), 0);
        (self.turns, self.happens) = (of(chance, &[30, 45]), of(chance, &[6, 12]));
        self.context[3] = json!(CHARACTER);
        let many = of(chance, &[2, 7, 11, 13, 14, 18, 25, 28, 30, 34]);
        let kinds = of(chance, &[2, 4, 9, 30]);
        let stall = self.stall();
        stall.stocking = true;
        stall.kinds = kinds;
        stall.rows = (0..many).map(|_| Ware::by(chance, kinds)).collect();
        if chance.percent(50) {
            stall.rows.iter_mut().for_each(|row| row.sold = false);
        }
    }

    /// Shops that are seen again and again, of which most is read and more is sold: so a visit has one before it that says what sold.
    pub(super) fn is_busy(&mut self, chance: &mut Chance) {
        (self.here, self.learns, self.not_asked, self.timed) = (of(chance, &[0, 1, 1]), of(chance, &[0, 0, 1]), false, true);
        (self.unread, self.no_bar, self.odd, self.covers, self.hides) = (of(chance, &[0, 0, 3, 10]), of(chance, &[0, 0, 5]), 0, 0, 0);
        (self.closes, self.happens, self.turns) = (of(chance, &[4, 10, 20]), of(chance, &[10, 25, 40]), of(chance, &[0, 20, 40]));
        self.busy = true;
        for stall in &mut self.stalls {
            stall.rows.iter_mut().for_each(|row| row.sold = false);
            stall.stocking = chance.percent(20);
        }
    }

    pub(super) fn now(&self) -> f64 {
        self.time + self.ahead
    }

    fn picture(&self, chance: &mut Chance) -> Value {
        if !self.timed || chance.percent(self.odd) { Value::Null } else { json!(self.time) }
    }

    fn stall(&mut self) -> &mut Stall {
        let [own, second, third] = &mut self.stalls;
        match self.here {
            0 => own,
            1 => second,
            _ => third,
        }
    }

    /// Time goes on until the next picture.
    fn passes(&mut self, chance: &mut Chance) {
        self.time += self.goes_by + of(chance, &[0.25, 0.25, 0.25, 0.5, 0.5, 1.0, 1.0, 2.0]);
        if chance.percent(3) {
            self.time += of(chance, &[0.0, 3.0, 9.0, 10.0, 20.0, 30.0, 59.75, 60.0, -0.25, -3.0]);
        }
        if chance.percent(1) {
            self.ahead += of(chance, &[-100.0, -3600.0, 50.0, 0.5, 86_400.0]); // the computer's clock is set
        }
        // What is known beside the shop is learned, lost or another one now
        if chance.percent(self.learns) {
            let at = chance.below(4);
            let new = match at {
                0 => json!(of(chance, &WORLDS)),
                1 => json!(of(chance, &[Some(3), Some(5), None, None, Some(0)])),
                2 => json!(of(chance, &[Some("Market"), Some("Town"), None, Some("")])),
                _ => json!(of(chance, &[Some(CHARACTER), Some(CHARACTER), None, Some("Another"), Some("")])),
            };
            if let Some(known) = self.context.get_mut(at) {
                *known = new;
            }
        }
    }

    /// The next moment: a shop in sight, or none.
    fn goes_on(&mut self, chance: &mut Chance) {
        self.passes(chance);
        if self.away > 0 {
            self.away -= 1;
            self.time += self.pause;
            self.shown = None;
            return;
        }
        if chance.percent(self.closes) {
            // The window closes. The next one comes at once, or after some pictures without one
            self.pause = of(chance, &[0.0, 0.0, 0.5, 1.0, 1.5, 4.0, 20.0, 28.0, 30.0, 100.0, 150.0]);
            self.away = chance.below(4);
            if self.busy {
                (self.pause, self.away) = (of(chance, &[30.0, 70.0, 150.0, 4000.0]), 2 + chance.below(3));
            }
            if chance.percent(45) {
                self.here = of(chance, &[0, 0, 1, 2]);
            }
            let (happens, page, busy) = (of(chance, &[0, 0, 1, 1, 2, 5]), chance.below(3), self.busy);
            let stall = self.stall();
            if busy && !stall.rows.is_empty() && chance.percent(75) {
                let at = chance.below(stall.rows.len() as u64);
                stall.rows.iter_mut().skip(at).take(2).for_each(|row| row.sells(chance));
            } else {
                (0..happens).for_each(|_| stall.happens(chance));
            }
            stall.page = page;
            stall.between.clear();
            stall.number += 1;
            if stall.is_own() && chance.percent(30) {
                stall.stocking = !stall.stocking;
            }
            if self.away > 0 {
                self.away -= 1;
                self.shown = None;
                return;
            }
        }
        let (happens, turns, covers) = (self.happens, self.turns, self.covers);
        let stall = self.stall();
        if chance.percent(happens) {
            stall.happens(chance);
        }
        if stall.is_own() && chance.percent(if stall.stocking { 8 } else { 2 }) {
            stall.stocking = !stall.stocking;
        }
        if chance.percent(turns) {
            stall.page = chance.below(stall.pages() as u64);
        }
        self.no_seller = if self.no_seller > 0 {
            self.no_seller - 1
        } else if chance.percent(covers) {
            1 + chance.below(if covers > 20 { 20 } else { 5 })
        } else {
            0
        };
        self.no_button = if self.no_button > 0 {
            self.no_button - 1
        } else if chance.percent(self.hides) {
            1 + chance.below(25)
        } else {
            0
        };
        self.shown = Some(self.look(chance));
    }

    /// A picture of the shop in sight.
    fn look(&mut self, chance: &mut Chance) -> Shown {
        let (unread, no_bar, odd, not_asked, covers_buy) = (self.unread, self.no_bar, self.odd, self.not_asked, self.covers_buy);
        let (has_seller, has_button) = (self.no_seller == 0, self.no_button == 0);
        let stall = self.stall();
        let pages = stall.pages();
        stall.page = stall.page.min(pages - 1);
        if pages != stall.counted {
            stall.number += i64::from(stall.counted != 0 && chance.percent(50));
            stall.between.clear();
            stall.counted = pages;
        }
        let mut rows: Vec<Value> = stall.rows.iter().skip(ROWS * stall.page).take(ROWS).map(Ware::json).collect();
        for row in &mut rows {
            if chance.percent(unread) {
                *row = Value::Null;
            } else if chance.percent(odd) {
                let (at, to) =
                    of(chance, &[("/6", json!(true)), ("/6", json!(false)), ("/3", json!(8)), ("/5", json!(1)), ("/5", json!(9)), ("/1", Value::Null), ("/2", json!("Use"))]);
                put(row, at, to);
            }
        }
        if chance.percent(odd) {
            match chance.below(3) {
                0 => rows.truncate(chance.below(6)),
                1 => rows.push(Value::Null),
                _ => (0..7).for_each(|_| rows.push(Ware::by(chance, 30).json())),
            }
        }
        let (first, last) = (stall.page == 0, stall.page + 1 == pages);
        let position = if last && !first { 186 } else { (stall.page * 186).checked_div(pages - 1).unwrap_or(0) as i64 };
        let reads = !chance.percent(no_bar);
        if reads && !first && !last && !stall.between.contains(&position) {
            stall.between.push(position);
        }
        let page = match (reads, first, last) {
            (false, ..) => Value::Null,
            (_, true, _) => json!("top"),
            (_, _, true) => json!("bottom"),
            _ => json!(position.to_string()),
        };
        let as_read = |row: &Value| match row.as_array().map(Vec::as_slice) {
            Some([name, id, category, price, per_bundle, count, sold]) => {
                json!({"name": name, "id": id, "category": category, "price": price, "per_bundle": per_bundle, "count": count, "sold": sold})
            }
            _ => Value::Null,
        };
        let mut value = json!({
            "seller": has_seller.then_some(stall.seller), "title": (!chance.percent(5)).then_some(stall.title), "rows": rows.iter().map(as_read).collect::<Vec<_>>(),
            "first_row_visible": reads.then_some(first), "last_row_visible": reads.then_some(last), "scroll_position": reads.then_some(position), "buy_item": !stall.is_own() && !chance.percent(covers_buy),
        });
        if !not_asked && let Some(value) = value.as_object_mut() {
            let button = (if stall.is_own() { has_button } else { chance.percent(odd) }).then_some(!stall.stocking);
            value.insert("own_open".to_owned(), json!(button));
        }
        if chance.percent(odd) {
            let (at, to) = of(chance, &[("/seller", json!("")), ("/title", json!("")), ("/title", Value::Null)]);
            put(&mut value, at, to);
        }
        Shown { value, rows, page }
    }

    fn see(&mut self, chance: &mut Chance) -> Value {
        let value = match &self.shown {
            Some(shown) if !chance.percent(self.odd) => shown.value.clone(),
            _ => Value::Null,
        };
        let [server, channel, map, character] = &self.context;
        let context = json!({"server": server, "channel": channel, "map": map, "character": character});
        let known: Vec<&str> = of(chance, &[vec![], vec!["Scania"], vec!["Bera"], vec!["Scania", "Bera"]]);
        json!({"do": "see", "value": value, "context": context, "now": self.now(), "picture": self.picture(chance), "known": known, "parted": self.parted})
    }

    /// The next step of a run of visits.
    pub(super) fn step(&mut self, chance: &mut Chance, answering: &Answering, is_first: bool) -> Value {
        if is_first {
            return json!({"do": "told", "stocked": if chance.percent(25) { self.some_shops(chance) } else { Vec::new() }, "now": self.now()});
        }
        if let Some(after) = self.after.pop() {
            return after;
        }
        if answering.gave.get("out").is_some() {
            self.checks_look(chance, answering);
            if let Some(after) = self.after.pop() {
                return after;
            }
        }
        let many = answering.before.len() as u64;
        match chance.below(100) {
            0..=2 => {
                self.passes(chance);
                return json!({"do": "still", "now": self.now(), "picture": self.picture(chance)});
            }
            3 | 4 => {
                let began = answering.before.get(chance.below(many.max(1))).and_then(|visit| visit.get("began")).and_then(Json::number);
                let since = began.filter(|_| chance.percent(50)).unwrap_or(self.time - of(chance, &[0.0, 5.0, 60.0]));
                return json!({"do": "place", "server": of(chance, &WORLDS), "channel": whole(chance, 1, 9), "since": since});
            }
            5 => {
                let waiting: Vec<u64> = (0..many).filter(|_| chance.percent(40)).collect();
                return json!({"do": "told_late", "stocked": self.some_shops(chance), "waiting": waiting, "now": self.now()});
            }
            6..=9 if many > 0 => return sold_since(chance, answering),
            _ => {}
        }
        self.goes_on(chance);
        self.see(chance)
    }

    fn some_shops(&self, chance: &mut Chance) -> Vec<Value> {
        (0..1 + chance.below(2)).map(|_| json!([of(chance, &[ME, ME, "Somebody", "Nobody"]), of(chance, &WORLDS)])).collect()
    }

    /// The checks of the open visit get the picture too, and sometimes what the mouse read.
    fn checks_look(&mut self, chance: &mut Chance, answering: &Answering) {
        let Some(open) = answering.gave.get("open").and_then(Json::whole).and_then(|open| usize::try_from(open).ok()) else { return };
        let taken = answering.before.get(open).and_then(|visit| visit.get("taken")).and_then(Json::truth);
        if chance.percent(6) {
            return;
        }
        let (now, odd) = (self.now(), self.odd);
        let here = self.here;
        let (Some(shown), Some(stall)) = (&self.shown, self.stalls.get(here)) else { return };
        let page = if shown.page.is_null() { json!("top") } else { shown.page.clone() };
        let spots: Vec<Value> = (0..shown.rows.len()).map(|row| json!([page, row])).collect();
        if chance.percent(50) {
            self.after.push(json!({"do": "follow", "visit": open, "now": now}));
        }
        if chance.percent(8)
            && let Some((row, spot)) = shown.rows.iter().zip(&spots).nth(chance.below(ROWS as u64)).filter(|(row, _)| !row.is_null())
        {
            let spot = if chance.percent(15) { Value::Null } else { spot.clone() };
            let [name, id, price, bundle, sold] = ["/0", "/1", "/3", "/4", "/6"].map(|at| at_path(row, at).clone());
            let check = json!([name, id, price, bundle, [["STR", whole(chance, 1, 2), 0]], 7, 0, null, null, now, sold, null, spot, false]);
            self.after.push(json!({"do": "add", "visit": open, "check": check}));
        }
        let pages = stall.known_pages();
        self.after.push(json!({
            "do": "look", "visit": open, "rows": shown.rows, "whole": pages == Some(1), "spots": spots, "now": now, "page": shown.page, "pages": pages, "number": stall.number, "followed": !chance.percent(4),
            "taken": taken != Some(false) || chance.percent(odd),
        }));
    }

    /// The next step of a run of looks.
    fn look_step(&mut self, chance: &mut Chance, answering: &Answering) -> Value {
        if let Some(out) = answering.gave.get("out").and_then(Json::whole)
            && chance.percent(70)
        {
            return json!({"do": "stored", "look": out, "number": if chance.percent(10) { None } else { Some(out + 1) }});
        }
        if chance.percent(1) {
            return json!({"do": "end"});
        }
        if !chance.percent(10) {
            self.goes_on(chance); // else a state with the picture of before, and perhaps another shop beside it
        } else if chance.percent(50) {
            self.shown = None;
        }
        let mut step = self.see(chance);
        put(&mut step, "/known", Value::Null);
        step
    }
}

/// A visit against the record of another one of its run, or of itself, whole or with parts left out.
fn sold_since(chance: &mut Chance, answering: &Answering) -> Value {
    let many = answering.before.len() as u64;
    let visit = chance.below(many);
    let other = if visit > 0 && chance.percent(70) { visit - 1 } else { chance.below(many) };
    let said = |name: &str| answering.before.get(other).and_then(|visit: &Object| visit.get(name)).map(plain).unwrap_or_default();
    let (mut rows, mut sight) = (said("rows"), said("sight"));
    match chance.below(10) {
        0 => sight = json!({"places": [], "pages": null}),
        7 if chance.percent(50) => {
            // As an older LeafPeek wrote it
            put(&mut sight, "/places", json!([]));
        }
        1 => put(&mut sight, "/pages", of(chance, &[Value::Null, json!(0), json!(1), json!(2), json!(3)])),
        2 => rows = json!([]),
        3..=6 => {
            // It had more then, of what is for sale now
            let places = sight.pointer_mut("/places").and_then(Value::as_array_mut);
            for place in places.into_iter().flatten() {
                if chance.percent(60) {
                    continue;
                }
                match at_path(place, "/1/3").as_i64() {
                    Some(count) => put(place, "/1/3", json!(count + 2)),
                    None if chance.percent(20) => put(place, "/1", Value::Null),
                    None => {}
                }
                put(place, "/1/4", json!(false));
            }
            for row in rows.as_array_mut().into_iter().flatten().filter(|_| chance.percent(40)) {
                let count = at_path(row, "/0/5").as_i64().unwrap_or(0);
                put(row, "/0/5", json!(count + 2));
                put(row, "/0/6", json!(false));
            }
        }
        _ => {}
    }
    let record = if chance.percent(4) { Value::Null } else { json!({"rows": rows, "sight": sight, "by_places": chance.percent(60)}) };
    json!({"do": "sold since", "visit": visit, "record": record})
}

// --- Functions ---

fn listed(rows: &[Ware], chance: &mut Chance) -> Value {
    rows.iter().map(|row| json!([row.json(), of(chance, &[1, 1, 1, 1, 2, 3, 0])])).collect()
}

/// A shop's rows at two visits: some sold, went, came or have another price.
fn two_lists(chance: &mut Chance) -> Value {
    let kinds = of(chance, &[1, 2, 2, 4, 9]);
    let mut rows: Vec<Ware> = (0..chance.below(7)).map(|_| Ware::by(chance, kinds)).collect();
    // One price for one, in two bundles
    rows.iter_mut().filter(|row| row.per_bundle == 1).for_each(|row| {
        let times = of(chance, &[1, 1, 1, 2, 10]);
        (row.price, row.per_bundle) = (row.price * times, row.per_bundle * times);
    });
    let previous = if chance.percent(5) { Value::Null } else { listed(&rows, chance) };
    let mut stall = Stall { rows: std::mem::take(&mut rows), kinds, stocking: false, ..Stall::new(chance, "Somebody") };
    for _ in 0..chance.below(5) {
        stall.happens(chance);
    }
    let now = listed(&stall.rows, chance);
    let each = |row: &Ware| row.price as f64 / if row.name == STARS { 1 } else { row.per_bundle } as f64;
    let unsure: Vec<Value> = stall.rows.iter().filter(|_| chance.percent(8)).map(|row| json!([row.name, each(row)])).collect();
    json!({"previous": previous, "now": now, "unsure": unsure})
}

fn two_names(chance: &mut Chance) -> Value {
    let all = [Value::Null, json!(""), json!(ME), json!(CHARACTER), json!("HeroII"), json!("Herol"), json!("\u{1f341}")];
    json!({"seller": of(chance, &all), "player": of(chance, &all)})
}

fn one_stock(chance: &mut Chance) -> Value {
    let rows: Vec<Ware> = (0..chance.below(8)).map(|_| Ware::by(chance, 2)).collect();
    let rows = listed(&rows, chance);
    json!({"rows": rows, "name": of(chance, &NAMES), "each": of(chance, &[5.0, 5.0, 7.0, 0.5])})
}
