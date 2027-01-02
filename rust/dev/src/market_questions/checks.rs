//! Questions by chance on checks of equipment: which row a piece belongs to after rows moved, which checks of earlier visits still count, and which pieces share a price.
//!
//! A made-up shop is looked at in one to four visits, one after the other. What a visit saw is what the next one is given as an earlier one, in the form in which the database gives it (`store/earlier.rs`). Nothing is put in
//! order before it is asked: rows and places can be lists of unequal length, and times can be equal, go back or be endless.

use std::collections::BTreeSet;

use market::proof::answer;
use reader::tables::equipment::{self, Equipment};
use serde_json::{Value, json};
use types::{Json, Object};

use super::{Answering, ENDLESS, Make, NAMES, ROWS, STARS, of, whole};
use crate::played::Chance;

/// Six of ten are steps of runs, the others functions.
pub(super) fn questions(seed: u64, many: usize) -> Result<String, String> {
    let (mut chance, mut answering) = (Chance(seed), Answering::default());
    chance.below(1); // neighbouring seeds then differ from the first number on
    let steps = many * 6 / 10;
    let mut found = format!("{}\n", json!({"book": "market-questions", "format": 1, "seed": seed}));
    let (mut asked, mut number) = (0, 0);
    while asked < steps {
        let mut shop = Shop::new(&mut chance);
        let mut earlier: Vec<Value> = Vec::new();
        for _ in 0..whole(&mut chance, 1, 4) {
            if asked == steps {
                break;
            }
            number += 1;
            answering.write(&json!({"run": format!("checks by chance {seed}, {number}"), "of": "checks"}), &mut found)?;
            let length = (6 + chance.below(40)).min(steps - asked);
            for step in shop.visit(&mut chance, &earlier, length) {
                answering.write(&step, &mut found)?;
            }
            asked += length;
            let told = answering.told().ok_or("the run says nothing of its checks")?;
            earlier.insert(0, saw(&mut chance, &told));
            shop.goes_on(&mut chance);
        }
    }
    for (_, (name, make)) in (steps..many).zip(FUNCTIONS.iter().cycle()) {
        answering.write(&json!({"function": name, "arguments": make(&mut chance)}), &mut found)?;
    }
    Ok(found)
}

/// What is asked, each as often as the others; those on which more depends stand here more than once.
const FUNCTIONS: [(&str, Make); 31] = [
    ("same_page", two_pages),
    ("same_page", two_pages),
    ("moves", moved),
    ("moves", moved),
    ("moves", moved),
    ("moves_in_order", moved),
    ("changed", two_slots),
    ("ways", two_lists),
    ("ways", two_lists),
    ("ways", two_lists),
    ("origins", two_sights),
    ("origins", two_sights),
    ("origins", two_sights),
    ("taken_over", several_visits),
    ("taken_over", several_visits),
    ("taken_over", several_visits),
    ("taken_over", several_visits),
    ("taken_over", several_visits),
    ("two_checks", two_checks),
    ("two_visits", two_visits),
    ("misfit", a_description),
    ("group_of", a_check_read),
    ("group_of", a_check_read),
    ("piece", a_check_read),
    ("average", a_name),
    ("named", one_group),
    ("short", one_group),
    ("full", one_group),
    ("groups", some_groups),
    ("variation", standards),
    ("needing_a_hover", some_names),
];

// --- A shop ---

/// Some are in the table with two builds, for men and women alone, or without a number of enhancements; some are none, and their names have letters that two languages order otherwise.
const PIECES: [&str; 6] = ["War Bow", "Blue Moon", "Work Gloves", "Old Gladius", "Red Cloth Vest", "Blue Avenger"];

/// The number of a kind that is no equipment.
const ONE_STACK: u64 = 102;

/// One row, and the piece behind it.
#[derive(Clone)]
struct Ware {
    name: &'static str,
    id: Option<i64>,
    price: i64,
    per_bundle: i64,
    count: i64,
    sold: bool,
    stats: Value,
    left: i64,
}

impl Ware {
    /// A shop has few kinds, so that many rows are alike. With `ONE_STACK` all rows are of one, and only their counts differ.
    fn by(chance: &mut Chance, kinds: u64) -> Self {
        let alike = kinds == ONE_STACK;
        let kind = if alike { kinds as usize } else { chance.below(kinds) };
        let name = if kind < 2 * PIECES.len() { PIECES.get(kind % PIECES.len()) } else { NAMES.get(kind % NAMES.len()) }.copied().unwrap_or_default();
        let star = name == STARS;
        Self {
            name,
            id: if star { Some(2_070_005) } else { of(chance, &[None, Some(1_452_000)]) },
            price: if alike { 5 } else { of(chance, &[5, 5, 5, 7]) },
            per_bundle: if alike {
                1
            } else if star {
                of(chance, &[700, 1])
            } else {
                of(chance, &[1, 1, 1, 1, 1, 10])
            },
            count: if PIECES.contains(&name) { 1 } else { whole(chance, 1, if alike { 9 } else { 3 }) },
            sold: !alike && chance.percent(10),
            stats: of(chance, &[json!([["STR", 1, 0]]), json!([["STR", 1, 0]]), json!([["STR", 2, 1], ["Accuracy", 3, 0]]), json!([])]),
            left: whole(chance, 6, 7),
        }
    }

    fn row(&self) -> Value {
        json!([self.name, self.id, "Equip", self.price, self.per_bundle, self.count, self.sold])
    }

    fn key(&self) -> Value {
        json!([self.name, self.price, self.per_bundle, self.sold])
    }

    /// As a hover reads it; seldom with other numbers than it has.
    fn check(&self, chance: &mut Chance, read: f64, spot: &Value) -> Value {
        let slots = if chance.percent(8) { self.left - 1 } else { self.left };
        let (improved, gender, shown) =
            (of(chance, &[json!(0), json!(0), Value::Null]), of(chance, &[Value::Null, Value::Null, json!("F")]), of(chance, &[Value::Null, json!("Bow")]));
        json!([self.name, self.id, self.price, self.per_bundle, self.stats, slots, improved, gender, shown, read, self.sold, null, spot, false])
    }

    fn sells(&mut self, chance: &mut Chance) {
        self.count = (self.count - whole(chance, 1, 2)).max(0);
        self.sold = self.count == 0 || self.name == STARS;
    }
}

/// Something that happens in a shop between two pictures.
fn happens(chance: &mut Chance, rows: &mut Vec<Ware>, kinds: u64) {
    let at = chance.below(rows.len().max(1) as u64);
    match chance.below(12) {
        0..=3 => rows.iter_mut().skip(at).take(1).for_each(|row| row.sells(chance)),
        4..=7 if rows.len() > 1 => drop(rows.remove(at)),
        8 | 9 if rows.len() < 30 => rows.push(Ware::by(chance, kinds)),
        10 => rows.iter_mut().skip(at).take(1).for_each(|row| *row = Ware::by(chance, kinds)),
        11 => rows.iter_mut().skip(at).take(1).for_each(|row| row.price = 12 - row.price),
        _ => {}
    }
}

fn some_rows(chance: &mut Chance) -> (Vec<Ware>, u64) {
    let kinds = of(chance, &[1, 2, 4, 9, 30, 30, ONE_STACK]);
    let many = of(chance, &[0, 1, 3, 5, 6, 6, 7, 8, 11, 12, 13, 17, 18, 19, 24, 30]);
    ((0..many).map(|_| Ware::by(chance, kinds)).collect(), kinds)
}

/// The shop, and how well its pictures read.
struct Shop {
    rows: Vec<Ware>,
    kinds: u64,
    /// The page in sight, and how many there were when it was last counted.
    page: usize,
    counted: usize,
    /// The places between the bar's ends that were seen, from which the number of pages follows.
    between: BTreeSet<i64>,
    /// A row that something covers during the whole visit, and the one of the next visit, which the mouse likes until then.
    covered: Option<usize>,
    next: usize,
    /// The page that the bar showed last.
    bar: Value,
    number: i64,
    /// By the computer's clock.
    now: f64,
    /// In 100: rows that do not read, that are misread, bars that do not read, pictures before which something happened, and what fits nothing.
    unread: usize,
    misread: usize,
    no_bar: usize,
    happens: usize,
    turns: usize,
    odd: usize,
    /// And places of the bar that are read a pixel off.
    off: usize,
    /// The list is gone through in order, and each page is seen twice.
    calm: bool,
    still: bool,
}

impl Shop {
    fn new(chance: &mut Chance) -> Self {
        let (mut rows, mut kinds) = some_rows(chance);
        // An ordinary shop: pieces of many prices, of which little changes
        let steady = chance.percent(40);
        if steady {
            kinds = PIECES.len() as u64;
            rows = (0..rows.len().max(2)).map(|_| Ware { price: whole(chance, 5, 40), sold: false, ..Ware::by(chance, kinds) }).collect();
        }
        Self {
            rows,
            kinds,
            page: 0,
            counted: 0,
            between: BTreeSet::new(),
            covered: None,
            next: 0,
            bar: Value::Null,
            number: 0,
            now: 1_767_300_000.0,
            unread: of(chance, &[0, 0, 5, 30]),
            misread: of(chance, &[0, 2, 8]),
            no_bar: of(chance, &[0, 5, 25]),
            happens: if steady { 4 } else { of(chance, &[5, 10, 30, 60]) },
            turns: of(chance, &[15, 40, 40]),
            odd: of(chance, &[0, 0, 3, 15]),
            off: of(chance, &[0, 0, 25]),
            calm: false,
            still: false,
        }
    }

    fn pages(&self) -> usize {
        self.rows.len().div_ceil(ROWS).max(1)
    }

    /// As the kit counts them: a shop of five pages is taken for one of three while only its middle was seen.
    fn fewest_pages(&self) -> Option<i64> {
        let stands = |place: i64, pages: i64| (1..pages - 1).any(|page| (page * 186 - place * (pages - 1)).abs() < pages);
        (3..9).find(|pages| self.between.iter().all(|place| stands(*place, *pages))).filter(|_| !self.between.is_empty())
    }

    /// Until the next visit.
    fn goes_on(&mut self, chance: &mut Chance) {
        for _ in 0..of(chance, &[0, 0, 1, 1, 2, 3, 6]) {
            happens(chance, &mut self.rows, self.kinds);
        }
        self.now += of(chance, &[60.0, 86_400.5, -600.0]);
        (self.page, self.counted, self.between, self.bar) = (chance.below(self.pages() as u64), 0, BTreeSet::new(), Value::Null);
    }

    /// The steps of one visit.
    fn visit(&mut self, chance: &mut Chance, earlier: &[Value], length: usize) -> Vec<Value> {
        let (mut steps, mut parts) = (Vec::new(), 0);
        (self.calm, self.still) = (chance.percent(40), false);
        self.covered = chance.percent(50).then_some(self.next);
        self.next = chance.below(self.rows.len().max(1) as u64);
        let own = chance.percent(40);
        if !earlier.is_empty() {
            steps.push(json!({"do": "earlier", "earlier": earlier, "asked": chance.percent(20)}));
        }
        while steps.len() < length {
            let look = self.look(chance);
            steps.push(look.clone());
            if chance.percent(90) {
                steps.push(json!({"do": "follow", "now": self.now}));
            }
            if chance.percent(55) {
                steps.push(self.hover(chance, &look));
                if chance.percent(90) {
                    steps.push(json!({"do": "follow", "now": self.now}));
                }
            }
            if chance.percent(25) || (self.covered.is_some() && chance.percent(40)) {
                let unread = at_path(&look, "/rows").as_array().and_then(|rows| rows.iter().position(Value::is_null));
                let spot = unread.and_then(|at| at_path(&look, "/spots").get(at)).filter(|_| chance.percent(85)).cloned().filter(|spot| !spot.is_null());
                let spot = spot.unwrap_or_else(|| self.spot(chance));
                steps.push(json!({"do": "seen_then", "spot": spot, "fits": !chance.percent(10)}));
            }
            for _ in 0..if self.calm { 2 } else { 1 } {
                if chance.percent(if self.calm { 40 } else { 15 }) {
                    steps.push(self.ask(chance, parts > 0));
                }
            }
            if !earlier.is_empty() && chance.percent(5) {
                // Asked for anew, and another visit is in the store now, or one less
                let (from, to) = (chance.below(earlier.len() as u64), chance.below(earlier.len() as u64) + 1);
                let some: Vec<Value> = earlier.iter().take(to).skip(from).cloned().collect();
                steps.push(json!({"do": "earlier", "earlier": some, "asked": chance.percent(50)}));
            }
            if chance.percent(2) {
                steps.push(json!({"do": "ask again"}));
            }
            if own && chance.percent(35) {
                self.own_shop(chance, &look, &mut steps, &mut parts);
            }
        }
        steps.truncate(length);
        steps
    }

    /// A place of the page in sight, or any other.
    fn spot(&self, chance: &mut Chance) -> Value {
        let page = if self.bar.is_null() || chance.percent(20) { of(chance, &[json!("top"), json!("bottom"), json!("93"), json!("62")]) } else { self.bar.clone() };
        json!([page, chance.below(6)])
    }

    fn look(&mut self, chance: &mut Chance) -> Value {
        self.now += of(chance, &[0.25, 0.5, 0.5, 1.0, 0.0]);
        if chance.percent(self.happens) {
            happens(chance, &mut self.rows, self.kinds);
        }
        if self.calm {
            // Each page in two pictures, from the last to the first
            self.still = !self.still;
            if !self.still {
                self.page = self.page.checked_sub(1).unwrap_or(self.pages() - 1);
            }
        } else if chance.percent(self.turns) {
            self.page = chance.below(self.pages() as u64);
        }
        let pages = self.pages();
        self.page = self.page.min(pages - 1);
        if pages != self.counted {
            self.number += i64::from(self.counted != 0 && chance.percent(60));
            if chance.percent(70) {
                self.between.clear();
            }
            self.counted = pages;
        }
        let mut rows: Vec<Value> = self.rows.iter().skip(ROWS * self.page).take(ROWS).map(Ware::row).collect();
        for (at, row) in rows.iter_mut().enumerate() {
            if chance.percent(self.unread) || self.covered == Some(ROWS * self.page + at) {
                *row = Value::Null;
            } else if chance.percent(self.misread) {
                let (at, to) = of(chance, &[(6, json!(true)), (6, json!(false)), (3, json!(8)), (5, json!(0))]);
                if let Some(field) = row.get_mut(at) {
                    *field = to;
                }
            }
        }
        let page = if chance.percent(self.no_bar) { Value::Null } else { self.place_of_bar(chance, pages) };
        if !page.is_null() {
            self.bar = page.clone();
        }
        let mut known = if pages == 1 { json!(1) } else { json!(self.fewest_pages()) };
        let mut spots: Vec<Value> = (0..rows.len()).map(|row| if self.bar.is_null() { Value::Null } else { json!([self.bar, row]) }).collect();
        let (mut all, mut number) = (known == json!(1), json!(self.number));
        if chance.percent(self.odd) {
            match chance.below(6) {
                0 => known = of(chance, &[Value::Null, json!(0), json!(1), json!(2), json!(3), json!(4), json!(5)]),
                1 => all = !all,
                2 => number = of(chance, &[Value::Null, json!(0), json!(7)]),
                3 => spots.truncate(chance.below(6)),
                4 => rows.truncate(chance.below(6)),
                _ => rows.push(Value::Null),
            }
        }
        json!({
            "do": "look", "rows": rows, "whole": all, "spots": spots, "now": self.now, "page": page, "pages": known, "number": number, "followed": !chance.percent(6), "taken": !chance.percent(6),
        })
    }

    fn place_of_bar(&mut self, chance: &mut Chance, pages: usize) -> Value {
        if self.page == 0 {
            json!("top")
        } else if self.page + 1 == pages {
            json!("bottom")
        } else {
            let off = if chance.percent(self.odd) {
                of(chance, &[1, -1, 2, -31])
            } else if chance.percent(self.off) {
                of(chance, &[1, -1])
            } else {
                0
            };
            let place = (self.page * 186 / (pages - 1)) as i64 + off;
            self.between.insert(place);
            json!(place.to_string())
        }
    }

    /// The mouse on a row of the picture: a check, or numbers that did not read.
    fn hover(&self, chance: &mut Chance, look: &Value) -> Value {
        let at = if self.next / ROWS == self.page && chance.percent(50) { self.next % ROWS } else { chance.below(ROWS as u64) };
        let (row, spot) = (at_path(look, "/rows").get(at).cloned().unwrap_or_default(), at_path(look, "/spots").get(at).cloned().unwrap_or_default());
        let ware = self.rows.get(ROWS * self.page + at);
        let spot = if chance.percent(12) { Value::Null } else { spot };
        match ware {
            Some(_) if !row.is_null() && chance.percent(20) => json!({"do": "tried", "row": row, "spot": spot}),
            Some(ware) => {
                let read = if chance.percent(1) { json!(ENDLESS) } else { json!(self.now + of(chance, &[0.0, 0.001])) };
                let mut check = ware.check(chance, 0.0, &spot);
                if let Some(time) = check.get_mut(9) {
                    *time = read;
                }
                json!({"do": "add", "check": check})
            }
            None => json!({"do": "follow", "now": self.now}),
        }
    }

    /// Any rows and places, and what an earlier visit's list showed.
    fn ask(&self, chance: &mut Chance, parts: bool) -> Value {
        let rows: Vec<Value> = (0..2).map(|_| self.rows.get(chance.below(self.rows.len().max(1) as u64)).map_or(Value::Null, Ware::row)).collect();
        let spots = [self.spot(chance), self.spot(chance), Value::Null];
        // The other way round: what is gone since was there then
        let mut then = self.rows.clone();
        for _ in 0..of(chance, &[0, 1, 1, 1, 1, 2]) {
            if chance.percent(80) { then.insert(chance.below(then.len().min(15) as u64 + 1), Ware::by(chance, self.kinds)) } else { happens(chance, &mut then, self.kinds) }
        }
        let then: Vec<super::Ware> = then.iter().map(Ware::listed).collect();
        let mut sight = if chance.percent(75) { super::whole_sight(&then) } else { super::sight_of(chance, &then) };
        if chance.percent(25) {
            put(&mut sight, "/pages", of(chance, &[Value::Null, json!(0)]));
        }
        if let Some(places) = sight.pointer_mut("/places").and_then(Value::as_array_mut).filter(|places| !places.is_empty())
            && chance.percent(30)
        {
            let at = chance.below(places.len() as u64);
            if chance.percent(50) { places.truncate(at) } else { places.iter_mut().skip(at).take(1).for_each(|place| put(place, "/1", Value::Null)) }
        }
        let part = parts && chance.percent(40);
        json!({"do": "ask", "rows": rows, "spots": spots, "names": [PIECES[0], PIECES[1], of(chance, &NAMES)], "sight": sight, "part": part})
    }

    /// What the visit of the own shop does with its checks: it is opened, and goes on in a new part when rows were put up (`visits.rs`).
    fn own_shop(&self, chance: &mut Chance, look: &Value, steps: &mut Vec<Value>, parts: &mut usize) {
        let rows = at_path(look, "/rows").clone();
        // Most often the page in sight, which the visit holds; now and then rows for a page that these checks have not seen
        let at_page = if self.bar.is_null() || chance.percent(50) { of(chance, &[json!("top"), json!("top"), json!("bottom")]) } else { self.bar.clone() };
        let held = |chance: &mut Chance| -> Vec<Value> {
            let read = rows.as_array().cloned().unwrap_or_default();
            read.into_iter().enumerate().filter(|(_, row)| !row.is_null()).filter(|_| chance.percent(70)).map(|(at, row)| json!([[at_page, at], row])).collect()
        };
        let part = *parts > 0 && chance.percent(40);
        match chance.below(6) {
            0 => steps.push(json!({"do": "opened", "part": part})),
            1 => steps.push(json!({"do": "together", "part": part})),
            2 => steps.push(json!({"do": "hold", "rows": held(chance), "part": part})),
            _ => {
                let began = self.now - of(chance, &[0.0, 0.5, 2.0, 30.0]);
                *parts += 1;
                steps.push(json!({"do": "next part"}));
                if chance.percent(80) {
                    steps.push(json!({"do": "part from", "began": began, "counts": chance.percent(50)}));
                }
                if chance.percent(40) {
                    let rows = held(chance);
                    steps.push(json!({"do": "hold", "rows": rows, "part": true}));
                    steps.push(json!({"do": "hold", "rows": rows}));
                }
                steps.push(json!({"do": "top now", "rows": rows, "in_place": chance.percent(50)}));
                steps.push(json!({"do": "together"}));
                let mut listed = Vec::new();
                for row in &self.rows {
                    let mut row = row.row();
                    if chance.percent(60) {
                        put(&mut row, "/6", json!(false));
                    }
                    if chance.percent(85) {
                        listed.push(json!([row, 1]));
                    }
                }
                steps.push(json!({"do": "before", "listed": listed, "began": began, "part": true}));
            }
        }
    }
}

impl Ware {
    fn listed(&self) -> super::Ware {
        super::Ware { name: self.name, id: self.id, category: "Equip", price: self.price, per_bundle: self.per_bundle, count: self.count, sold: self.sold }
    }
}

/// What a visit saw, as the database gives it to a later one (`Store::saw`); now and then less.
fn saw(chance: &mut Chance, told: &Object) -> Value {
    let list = |name: &str| -> Vec<Value> { told.get(name).map(plain).and_then(|them| them.as_array().cloned()).unwrap_or_default() };
    let mut slots: Vec<Value> =
        list("slots").into_iter().map(|slot| json!([at_path(&slot, "/0"), key_of(at_path(&slot, "/2")), at_path(&slot, "/1"), at_path(&slot, "/4")])).collect();
    let (held, over): (Vec<Value>, Vec<Value>) = (list("held"), list("over").into_iter().map(|one| at_path(&one, "/1").clone()).collect());
    let mut listings = Vec::new();
    match chance.below(15) {
        0 => slots.retain(|_| chance.percent(60)),
        1 => {
            // From before slots were stored
            listings = slots
                .iter()
                .filter(|slot| !at_path(slot, "/1").is_null())
                .map(|slot| json!([at_path(slot, "/1/0"), at_path(slot, "/1/1"), at_path(slot, "/1/2"), of(chance, &[1, 1, 2])]))
                .collect();
            slots.clear();
        }
        2 => slots.iter_mut().filter(|_| chance.percent(40)).for_each(|slot| put(slot, "/1", Value::Null)),
        3 => slots.iter_mut().for_each(|slot| put(slot, "/1", Value::Null)),
        4 => slots.clear(), // as of a shop that was seen empty
        _ => {}
    }
    let in_slot = |check: &&Value| slots.iter().any(|slot| *at_path(slot, "/3") == **check);
    let mut loose: Vec<Value> = held
        .iter()
        .filter(|check| at_path(check, "/11").is_null() && !in_slot(check))
        .filter(|check| slots.is_empty() || *at_path(check, "/10") == json!(false))
        .cloned()
        .collect();
    loose.iter_mut().for_each(|check| put(check, "/12", Value::Null));
    let ended: Vec<Value> = held.iter().filter(|check| !at_path(check, "/11").is_null()).map(piece_of).collect();
    let sold: Vec<Value> = held.iter().chain(&over).filter(|check| *at_path(check, "/10") == json!(true)).map(piece_of).collect();
    let pages = told.get("pages").map(plain).unwrap_or_default();
    let past_first = slots.iter().any(|slot| at_path(slot, "/0").as_i64() > Some(ROWS as i64) && *at_path(slot, "/2") == json!(true));
    let pages = if pages.is_null() && past_first { json!(0) } else { pages };
    json!({"slots": slots, "loose": loose, "listings": listings, "ended": ended, "sold": sold, "pages": pages, "gives": !chance.percent(10)})
}

/// The same with the other kind of JSON; a number without an end becomes the word for it again.
pub(super) fn plain(json: &Json) -> Value {
    serde_json::from_str(&json.written().replace("Infinity", &format!("\"{ENDLESS}\""))).unwrap_or_default()
}

fn key_of(row: &Value) -> Value {
    if row.is_null() { Value::Null } else { json!([at_path(row, "/0"), at_path(row, "/3"), at_path(row, "/4"), at_path(row, "/6")]) }
}

fn piece_of(check: &Value) -> Value {
    json!([at_path(check, "/0"), at_path(check, "/2"), at_path(check, "/3"), at_path(check, "/9"), at_path(check, "/4"), at_path(check, "/5")])
}

/// What stands at this path of the JSON, or nothing.
pub(super) fn at_path<'a>(json: &'a Value, path: &str) -> &'a Value {
    static NOTHING: Value = Value::Null;
    json.pointer(path).unwrap_or(&NOTHING)
}

/// Puts this at a path that the JSON has.
pub(super) fn put(json: &mut Value, path: &str, new: Value) {
    if let Some(its) = json.pointer_mut(path) {
        *its = new;
    }
}

// --- Functions ---

/// Two lists, with something between them.
fn two(chance: &mut Chance, most: usize) -> (Vec<Ware>, Vec<Ware>) {
    let (mut rows, kinds) = some_rows(chance);
    rows.truncate(most);
    let before = rows.clone();
    for _ in 0..of(chance, &[0, 1, 1, 2, 3, 5]) {
        happens(chance, &mut rows, kinds);
    }
    (before, rows)
}

fn page(chance: &mut Chance, rows: &[Ware], unread: usize) -> Vec<Value> {
    rows.iter().take(ROWS).map(|row| if chance.percent(unread) { Value::Null } else { row.row() }).collect()
}

fn two_pages(chance: &mut Chance) -> Value {
    let unread = of(chance, &[0, 10, 40]);
    let (then, mut now) = two(chance, 12);
    if chance.percent(25) && !now.is_empty() {
        now.remove(0);
    }
    json!({"now": page(chance, &now, unread), "then": page(chance, &then, unread)})
}

fn moved(chance: &mut Chance) -> Value {
    let unread = of(chance, &[0, 10, 40]);
    let most = of(chance, &[6, 6, 9]);
    let (then, now) = two(chance, most);
    let length = then.len().min(ROWS);
    let before: Vec<Value> =
        then.iter().take(ROWS).enumerate().filter(|_| !chance.percent(unread)).map(|(at, row)| json!([at, row.name, row.price, row.per_bundle, row.sold])).collect();
    let mut maybe: Vec<usize> = (0..ROWS + 1).filter(|_| chance.percent(20)).collect();
    if chance.percent(50) {
        maybe.reverse(); // the order in which it was filled says nothing
    }
    json!({"before": before, "length": if chance.percent(5) { chance.below(7) } else { length }, "rows": page(chance, &now, unread), "maybe": maybe})
}

/// What a visit saw of this list, as slots: some pages of it, the last one perhaps without a certain number. `checks`: in 100, rows that were hovered.
fn seen(chance: &mut Chance, rows: &[Ware], checks: usize) -> (Vec<Value>, Value) {
    let (pages, unread) = (rows.len().div_ceil(ROWS), of(chance, &[0, 0, 10, 40]));
    let known = pages < 2 || chance.percent(65);
    let mut slots = Vec::new();
    for page in 0..pages {
        if chance.percent(12) || (!known && page > 0 && page + 1 < pages) {
            continue;
        }
        let begins = ROWS * if known { page } else { page.min(1) };
        for (at, row) in rows.iter().skip(ROWS * page).take(ROWS).enumerate() {
            // A piece has the time of its hover, by which it is known: two of one time are seldom
            let read = 1000.0 + if chance.percent(95) { row.left as f64 + 10.0 * at as f64 + 100.0 * page as f64 } else { 0.0 };
            let (spot, slot) = (json!([if page == 0 { "top" } else { "bottom" }, at]), begins + at + 1);
            let check = if chance.percent(checks) { row.check(chance, read, &spot) } else { Value::Null };
            slots.push(json!([slot, if chance.percent(unread) { Value::Null } else { row.key() }, known || page == 0, check]));
        }
    }
    let counted = if known { json!(pages.max(1)) } else { Value::Null };
    (slots, if chance.percent(8) { of(chance, &[json!(0), json!(1), json!(2), json!(3), Value::Null]) } else { counted })
}

fn total(chance: &mut Chance, rows: &[Ware]) -> Value {
    if chance.percent(70) {
        json!(rows.len())
    } else {
        of(chance, &[Value::Null, Value::Null, json!(0), json!(rows.len() + 1), json!(rows.len() + 6), json!(rows.len().saturating_sub(1)), json!(rows.len() / 2)])
    }
}

fn visit(chance: &mut Chance, rows: &[Ware]) -> Value {
    let checks = of(chance, &[0, 30, 80]);
    let (mut slots, pages) = seen(chance, rows, checks);
    let mut some = |times: usize| -> Vec<Value> {
        let chosen: Vec<&Ware> = rows.iter().filter(|_| chance.percent(times)).collect();
        chosen.into_iter().map(|row| row.check(chance, 1000.0 + row.left as f64, &Value::Null)).collect()
    };
    let (loose, ended, sold) = (some(10), some(4), some(8));
    let pieces = |them: Vec<Value>| -> Vec<Value> { them.iter().map(piece_of).collect() };
    let mut sold = pieces(sold);
    sold.extend(slots.iter().filter(|slot| *at_path(slot, "/3/10") == json!(true)).map(|slot| piece_of(at_path(slot, "/3"))));
    let mut listings = Vec::new();
    if chance.percent(20) {
        slots.clear();
        listings = rows.iter().map(|row| json!([row.name, row.price, row.per_bundle, of(chance, &[1, 1, 2])])).collect();
    }
    json!({"slots": slots, "loose": loose, "listings": listings, "ended": pieces(ended), "sold": sold, "pages": pages, "gives": !chance.percent(8)})
}

fn two_slots(chance: &mut Chance) -> Value {
    let (then, now) = two(chance, 1);
    let mut one = |rows: &[Ware]| -> Value {
        let found = seen(chance, rows, 70).0.first().cloned();
        found.map_or(Value::Null, |slot| json!([at_path(&slot, "/1"), at_path(&slot, "/2"), at_path(&slot, "/3")]))
    };
    json!({"then": one(&then), "now": one(&now)})
}

fn two_lists(chance: &mut Chance) -> Value {
    let (then, now) = two(chance, 24);
    let (before, _) = seen(chance, &then, 20);
    let (after, _) = seen(chance, &now, 20);
    json!({"before": before, "now": after, "total": total(chance, &now), "most": of(chance, &[0, 1, 2, 3, 4, 6, 8])})
}

fn two_sights(chance: &mut Chance) -> Value {
    let (then, now) = two(chance, 24);
    let earlier = visit(chance, &then);
    let (slots, pages) = seen(chance, &now, 20);
    json!({"earlier": earlier, "now": slots, "total": total(chance, &now), "pages": pages})
}

fn several_visits(chance: &mut Chance) -> Value {
    let (mut rows, kinds) = some_rows(chance);
    let mut earlier = Vec::new();
    for _ in 0..whole(chance, 1, 4) {
        earlier.insert(0, if chance.percent(10) { earlier.first().cloned().unwrap_or_else(|| visit(chance, &rows)) } else { visit(chance, &rows) });
        for _ in 0..of(chance, &[0, 0, 1, 1, 2]) {
            happens(chance, &mut rows, kinds);
        }
    }
    let hovered = of(chance, &[0, 15]);
    let (now, pages) = seen(chance, &rows, hovered);
    let own: Vec<Value> = now.iter().filter(|slot| !at_path(slot, "/3").is_null()).map(|slot| piece_of(at_path(slot, "/3"))).collect();
    json!({"earlier": earlier, "now": now, "total": total(chance, &rows), "own": own, "pages": pages})
}

/// Two that differ in one field at most, and one that is the same in other words.
fn two_checks(chance: &mut Chance) -> Value {
    let ware = Ware::by(chance, 12);
    let one = ware.check(chance, 5.5, &json!(["top", 1]));
    let mut other = one.clone();
    let (at, new) = of(
        chance,
        &[
            (0, json!("Opal")),
            (1, json!(7)),
            (2, json!(9)),
            (3, json!(2)),
            (4, json!([["STR", 1, 1]])),
            (4, json!([["DEX", 1, 0]])),
            (4, json!([["STR", 1, 0], ["DEX", 1, 0]])),
            (5, json!(0)),
            (6, json!(3)),
            (7, json!("M")),
            (8, json!("Claw")),
            (9, json!(5.25)),
            (9, json!(ENDLESS)),
            (10, json!(!ware.sold)),
            (11, json!(6.5)),
            (12, Value::Null),
            (12, json!(["93", 1])),
            (12, json!(["top", 2])),
            (13, json!(true)),
            (0, json!(ware.name)),
        ],
    );
    put(&mut other, &format!("/{at}"), new);
    let mut one = one;
    if chance.percent(10) {
        put(&mut one, "/9", json!(ENDLESS));
        put(&mut other, "/9", json!(ENDLESS));
    }
    json!({"one": one, "other": other})
}

/// The same visit twice, or with one thing that differs.
fn two_visits(chance: &mut Chance) -> Value {
    let (rows, _) = some_rows(chance);
    let one = visit(chance, &rows);
    let mut other = one.clone();
    let name = of(chance, &["slots", "loose", "listings", "ended", "sold", "pages", "gives", ""]);
    let new = visit(chance, &rows);
    match (name, other.get_mut(name)) {
        ("gives", Some(its)) => *its = json!(its != &json!(true)),
        (_, Some(Value::Array(its))) if chance.percent(50) => its.reverse(),
        (_, Some(Value::Array(its))) if chance.percent(50) => drop(its.pop()),
        (_, Some(its)) => *its = new.get(name).cloned().unwrap_or_default(),
        _ => {}
    }
    json!({"one": one, "other": other})
}

// --- Price groups ---

fn piece(chance: &mut Chance) -> Option<&'static Equipment> {
    let every = equipment::every();
    if chance.percent(40) { equipment::of(of(chance, &PIECES), None, None).next() } else { every.get(chance.below(every.len() as u64)) }
}

/// The lines of a description: the standard ones, now and then with something added, missing, misread, twice, or under a name that no table has.
fn lines(chance: &mut Chance, piece: &Equipment) -> Vec<Value> {
    let mut lines: Vec<Value> = piece.stats.iter().map(|(name, standard)| json!([name, standard, 0])).collect();
    for _ in 0..of(chance, &[0, 1, 1, 2, 4]) {
        let (at, more) = (chance.below(lines.len().max(1) as u64), whole(chance, -2, 9));
        let name =
            of(chance, &["STR", "Weapon Attack", "Magic Attack", "Accuracy", "Critical Rate", "Speed", "Knockback Chance", "Knockback Chance", "Str", "__proto__", "constructor"]);
        match chance.below(10) {
            0..=3 => lines.iter_mut().skip(at).take(1).for_each(|line| {
                let total = at_path(line, "/1").as_i64().unwrap_or(0) + more;
                put(line, "/1", json!(total));
                put(line, "/2", json!(more));
            }),
            4 | 5 if !piece.stats.iter().any(|(its, _)| *its == name) => lines.push(json!([name, more, more])),
            6 if at < lines.len() => drop(lines.remove(at)),
            7 => lines.iter_mut().skip(at).take(1).for_each(|line| put(line, "/1", json!(more))),
            8 => lines.push(json!([name, more, 0])),
            9 => lines.extend(lines.get(at).cloned().map(|line| json!([at_path(&line, "/0"), at_path(&line, "/1").as_i64().unwrap_or(0) + more, of(chance, &[more, more, 0])]))),
            _ => {}
        }
    }
    lines
}

fn left(chance: &mut Chance, piece: &Equipment) -> i64 {
    (piece.slots.unwrap_or(7) - of(chance, &[0, 0, 1, 5, 7, -1])).max(0)
}

fn a_description(chance: &mut Chance) -> Value {
    let Some(piece) = piece(chance) else { return Value::Null };
    json!({"record": piece.id, "stats": lines(chance, piece), "left": left(chance, piece)})
}

fn a_check_read(chance: &mut Chance) -> Value {
    let Some(piece) = piece(chance) else { return Value::Null };
    let gender = if chance.percent(70) { json!(piece.gender) } else { of(chance, &[Value::Null, json!("F"), json!("M"), json!("X"), json!("")]) };
    let shown = equipment::TYPE_KINDS.iter().find(|(_, kind)| *kind == piece.kind()).map(|(name, _)| *name);
    let shown = if chance.percent(70) { json!(shown) } else { of(chance, &[Value::Null, json!("Ring"), json!("Top"), json!("Earrings"), json!("")]) };
    let name = if chance.percent(4) { "Opal" } else { piece.name };
    json!({"name": name, "check": [name, null, 5, 1, lines(chance, piece), left(chance, piece), null, gender, shown, 1.5, false, null, null, false]})
}

fn a_name(chance: &mut Chance) -> Value {
    let Some(piece) = piece(chance) else { return Value::Null };
    json!({"name": if chance.percent(5) { "Opal" } else { piece.name }, "kind": of(chance, &[Value::Null, json!(piece.kind()), json!(104), json!(103)])})
}

/// A group that a piece can have, or a kind that none has.
fn group(chance: &mut Chance) -> Value {
    for _ in 0..20 {
        let clean = chance.percent(30);
        let asked = if clean { a_name(chance) } else { a_check_read(chance) };
        let found = Json::parse(&asked.to_string()).and_then(|asked| answer(if clean { "average" } else { "group_of" }, &asked)).unwrap_or_default();
        let mut found = plain(&found);
        if !found.is_null() {
            if chance.percent(15) {
                put(&mut found, "/3", json!(whole(chance, 0, 2)));
            }
            if chance.percent(5) {
                put(&mut found, "/1", json!(of(chance, &[104, 190])));
            }
            return found;
        }
    }
    json!(["Work Gloves", 108, [["Weapon Attack", 4]], 1])
}

fn one_group(chance: &mut Chance) -> Value {
    json!({"group": group(chance)})
}

/// Groups of one item and of others, some of them twice.
fn some_groups(chance: &mut Chance) -> Value {
    let mut groups = vec![group(chance), group(chance)];
    for _ in 0..3 {
        let mut next = of(chance, &groups);
        let many = at_path(&next, "/2").as_array().map_or(0, Vec::len);
        if chance.percent(15) {
            put(&mut next, "/1", json!(of(chance, &[103, 104, 108])));
        }
        if chance.percent(15) {
            put(&mut next, "/2/0/0", json!(of(chance, &["Speed", "STR"])));
        }
        if chance.percent(50) && many > 0 {
            let path = format!("/2/{}/1", chance.below(many as u64));
            put(&mut next, &path, json!(whole(chance, 0, 9)));
        } else if chance.percent(50) {
            put(&mut next, "/3", json!(whole(chance, 0, 7)));
        }
        groups.push(next);
    }
    json!({"groups": groups})
}

fn standards(chance: &mut Chance) -> Value {
    json!({"standards": [-20, -1, 0, 1, 10, 11, 40, 41, 50, 51, whole(chance, 2, 120)]})
}

fn some_names(chance: &mut Chance) -> Value {
    let every = equipment::every();
    let mut names = vec![of(chance, &NAMES), of(chance, &PIECES), "", "War bow"];
    names.extend((0..6).filter_map(|_| every.get(chance.below(every.len() as u64))).map(|piece| piece.name));
    json!({"names": names})
}
