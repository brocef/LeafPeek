//! Questions by chance on hovers: which row of a shop's list a description belongs to while the list moves under the mouse, what the player is told of the item under the mouse, and what of a description does not read.
//!
//! A made-up shop has many rows that look alike. The mouse goes from row to row, and the box that opens there covers rows, as in the game. Nothing is put in order before it is asked: lists can be of unequal length, and
//! times can be equal, go back or be endless.

use reader::tables::equipment;
use serde_json::{Value, json};

use super::{Answering, ENDLESS, Make, ROWS, of, whole};
use crate::played::Chance;

/// Of ten, more than three are steps of hovers, more than two steps of what is under the mouse, and the others functions.
pub(super) fn questions(seed: u64, many: usize) -> Result<String, String> {
    let (mut chance, mut answering) = (Chance(seed), Answering::default());
    chance.below(1); // neighbouring seeds then differ from the first number on
    let mut found = format!("{}\n", json!({"book": "market-questions", "format": 1, "seed": seed}));
    let mut number = 0;
    for (kind, steps) in [("hovers", many * 36 / 100), ("under", many * 24 / 100)] {
        let mut asked = 0;
        while asked < steps {
            number += 1;
            answering.write(&json!({"run": format!("{kind} by chance {seed}, {number}"), "of": kind}), &mut found)?;
            let length = (4 + chance.below(28)).min(steps - asked);
            let (mut shop, mut item) = (Shop::new(&mut chance), Item::new(&mut chance));
            for _ in 0..length {
                answering.write(&if kind == "hovers" { shop.step(&mut chance) } else { item.step(&mut chance) }, &mut found)?;
            }
            asked += length;
        }
    }
    let functions = many - many * 36 / 100 - many * 24 / 100;
    for (_, (name, make)) in (0..functions).zip(FUNCTIONS.iter().cycle()) {
        answering.write(&json!({"function": name, "arguments": make(&mut chance)}), &mut found)?;
    }
    Ok(found)
}

/// What is asked, each as often as the others; those on which more depends stand here more than once.
const FUNCTIONS: [(&str, Make); 16] = [
    ("numbers", a_value),
    ("numbers", a_value),
    ("numbers", a_value),
    ("agree", a_hover_and_checks),
    ("agree", a_hover_and_checks),
    ("two_sights", two_sights),
    ("two_sights", two_sights),
    ("one_named", looks),
    ("one_named", looks),
    ("stats_text", stats_and_slots),
    ("not_read", parts_unread),
    ("not_read", parts_unread),
    ("codes", parts_unread),
    ("every_code", parts_unread),
    ("unread_box", parts_unread),
    ("name_covered", parts_unread),
];

// --- Pieces ---

/// Some are in the table with two builds, for men and women, or without a number of enhancements, and one is an item without stats too. The last three are no equipment, and have no stats; one of them is no item either.
const PIECES: [&str; 10] =
    ["War Bow", "Work Gloves", "Blue Avenger", "Red Cloth Vest", "Blue Moon", "Hero's Gladius", "Old Gladius", "Garnet", "Red Potion", "\u{1f341} Leaf that no table has"];

/// Names as a row shows them where there is no room for all of it, or as it is misread.
const SHORTENED: [&str; 7] = ["War B...", "Blue...", "Blue Av...", "Red Cloth V...", "Hero's...", "...", ""];

#[derive(Clone, PartialEq)]
struct Ware {
    /// What it is, and what its row shows.
    name: &'static str,
    shown: &'static str,
    price: i64,
    per_bundle: i64,
    count: i64,
    sold: bool,
    improved: i64,
    gender: Option<&'static str>,
    stats: Value,
    slots: i64,
}

impl Ware {
    /// A shop has few kinds, so that many rows are alike.
    fn by(chance: &mut Chance, kinds: u64) -> Self {
        let name = PIECES.get(chance.below(kinds.min(PIECES.len() as u64))).copied().unwrap_or_default();
        let pieces: Vec<_> = equipment::of(name, None, None).collect();
        let piece = chance.of(&pieces);
        let added = of(chance, &[0, 0, 0, 2, 3]);
        let stats: Vec<Value> = piece
            .iter()
            .flat_map(|piece| piece.stats)
            .enumerate()
            .map(|(at, (stat, standard))| if at == 0 { json!([stat, standard + added, added]) } else { json!([stat, standard, 0]) })
            .collect();
        let short = SHORTENED.iter().copied().find(|short| short.strip_suffix("...").is_some_and(|start| !start.is_empty() && name.starts_with(start)));
        Self {
            name,
            shown: short.filter(|_| chance.percent(12)).unwrap_or(name),
            price: of(chance, &[5, 5, 5, 7]),
            per_bundle: of(chance, &[1, 1, 1, 1, 1, 10]),
            count: of(chance, &[1, 1, 3]),
            sold: chance.percent(10),
            improved: i64::from(added != 0),
            gender: piece.and_then(|piece| piece.gender),
            stats: stats.into(),
            slots: piece.and_then(|piece| piece.slots).unwrap_or(7) - i64::from(added != 0),
        }
    }

    fn row(&self) -> Value {
        json!([self.shown, null, "Equip", self.price, self.per_bundle, self.count, self.sold])
    }

    /// As its description reads: all of it, or in part, or wrongly.
    fn numbers(&self, chance: &mut Chance) -> Value {
        let equip = self.stats.as_array().is_some_and(|stats| !stats.is_empty());
        let (mut name, mut improved, mut gender) = (json!(self.name), json!(self.improved), json!(self.gender));
        let (mut stats, mut slots) = if equip { (self.stats.clone(), json!(self.slots)) } else { (Value::Null, Value::Null) };
        match chance.below(20) {
            0 | 1 => stats = Value::Null,
            2 => slots = Value::Null,
            3 => (stats, slots) = (Value::Null, Value::Null),
            4 | 5 => (name, improved, gender) = (Value::Null, Value::Null, Value::Null),
            6 => (name, improved, gender, stats) = (Value::Null, Value::Null, Value::Null, Value::Null),
            7 => slots = json!(self.slots + of(chance, &[1, 9])),
            8 => stats = json!([["Weapon Def.", 1, 0]]),
            9 => gender = of(chance, &[json!("F"), json!("M"), json!("X"), Value::Null]),
            10 => improved = of(chance, &[json!(0), json!(5), Value::Null]),
            11 if chance.percent(40) => name = of(chance, &[json!(""), json!("War Bow"), json!("Warrior Bow")]),
            _ => {}
        }
        let shown = of(chance, &[Value::Null, Value::Null, Value::Null, Value::Null, json!("Bow"), json!("Top"), json!("No type")]);
        json!([name, improved, gender, shown, stats, slots])
    }
}

fn some_wares(chance: &mut Chance) -> (Vec<Ware>, u64) {
    let kinds = of(chance, &[1, 2, 3, 5, 10]);
    let many = of(chance, &[1, 2, 4, 6, 6, 7, 9, 12, 14, 18]);
    ((0..many).map(|_| Ware::by(chance, kinds)).collect(), kinds)
}

// --- A shop with the mouse over it ---

/// Where the rows lie, and where a row's text begins.
const LEFT: f64 = 105.0;
const TOP: f64 = 256.0;
const PITCH: f64 = 40.0;

/// The mouse over the list, and the box that it opens.
#[derive(Clone)]
struct Mouse {
    /// In interface pixels from the list's left and top.
    at: (f64, f64),
    numbers: Value,
    /// Whether the hand is found, and how far the screen's edge has moved the box up and to the left.
    exact: bool,
    edge: Option<(f64, f64)>,
    /// The name of the maker stands above the name.
    maker: bool,
}

impl Mouse {
    /// The box's first line that reads, from the top of the list.
    fn top(&self) -> f64 {
        self.at.1 + 23.0 + if self.maker { 24.0 } else { 0.0 } - self.edge.map_or(0.0, |(_, up)| up)
    }

    fn left(&self) -> f64 {
        self.at.0 - self.edge.map_or(0.0, |(across, _)| across)
    }

    /// Whether the box lies over some of the last ten columns or the text of a row.
    fn covers(&self, row: usize) -> bool {
        let (top, end) = (PITCH * row as f64, PITCH * row as f64 + 33.0);
        let begins = self.top() - if self.maker { 24.0 } else { 0.0 };
        self.left() < 198.0 && begins < end && top < begins + 190.0
    }

    fn sight(&self, chance: &mut Chance, rows: usize) -> Value {
        let (x, y) = (LEFT + self.left(), TOP + self.top() - 23.0);
        let points = if self.exact { json!([[LEFT + self.at.0, TOP + self.at.1]]) } else { json!([[x, y], [x, y - 24.0]]) };
        let many = if chance.percent(3) { chance.below(8) } else { rows };
        let places: Vec<Value> = (0..many).map(|row| json!([LEFT, TOP + PITCH * row as f64, 199.0, 36.0])).collect();
        json!({
            "points": points, "top": TOP + self.top(), "places": places, "numbers": self.numbers, "at_edge": self.edge.is_some(), "exact": self.exact, "place": [LEFT + self.left() - 10.0, TOP + self.top() + 13.0],
        })
    }
}

struct Shop {
    rows: Vec<Ware>,
    kinds: u64,
    page: usize,
    mouse: Option<Mouse>,
    now: f64,
    number: i64,
    /// Whether the bar reads, and for how long it has not.
    bar: bool,
    /// Rows from the top that another window lies over, whole or at their ends.
    window: Option<(usize, usize, bool)>,
    /// A row that never reads, although nothing lies over it.
    dull: Option<usize>,
    /// In 100: rows that do not read, bars that do not, pictures before which something happens, and pictures of which nobody knows which rows are in view.
    unread: usize,
    no_bar: usize,
    happens: usize,
    unknown: usize,
    /// Whether the hand is found in this run's pictures.
    hand: usize,
    /// In 20: pictures before which the mouse does something.
    restless: usize,
}

impl Shop {
    fn new(chance: &mut Chance) -> Self {
        let (rows, kinds) = some_wares(chance);
        Self {
            rows,
            kinds,
            page: 0,
            mouse: None,
            now: 100.0,
            number: 0,
            bar: !chance.percent(15),
            window: if chance.percent(25) { Some((0, whole(chance, 1, 3) as usize, chance.percent(60))) } else { None },
            dull: chance.percent(25).then(|| chance.below(12)),
            unread: of(chance, &[0, 0, 5, 20]),
            no_bar: of(chance, &[0, 5, 20]),
            happens: of(chance, &[5, 20, 45]),
            unknown: of(chance, &[0, 0, 5, 100]),
            hand: of(chance, &[0, 50, 100, 100]),
            restless: of(chance, &[4, 4, 8]),
        }
    }

    fn pages(&self) -> usize {
        self.rows.len().div_ceil(ROWS).max(1)
    }

    fn in_sight(&self) -> Vec<Ware> {
        self.rows.iter().skip(ROWS * self.page).take(ROWS).cloned().collect()
    }

    /// Something that happens in the shop or to its window between two pictures.
    fn happens(&mut self, chance: &mut Chance) {
        let at = ROWS * self.page + chance.below(ROWS as u64);
        match chance.below(14) {
            0 | 1 => self.rows.iter_mut().skip(at).take(1).for_each(|row| row.sold = !row.sold),
            2 | 3 if self.rows.len() > 1 => drop(self.rows.remove(at.min(self.rows.len() - 1))),
            4 => self.rows.iter_mut().skip(at).take(1).for_each(|row| *row = Ware::by(chance, self.kinds)),
            5 => self.rows.push(Ware::by(chance, self.kinds)),
            6..=8 => self.page = chance.below(self.pages() as u64),
            9 => {
                // Another shop, where the box of the last one can stay for a moment
                (self.rows, self.kinds) = some_wares(chance);
                (self.page, self.number) = (0, self.number + 1);
            }
            10 | 11 => self.window = if self.window.is_some() { None } else { Some((chance.below(5), whole(chance, 1, 3) as usize, chance.percent(60))) },
            12 => self.bar = !self.bar,
            _ => self.dull = Some(chance.below(ROWS as u64)),
        }
        self.page = self.page.min(self.pages() - 1);
    }

    /// The mouse on a row of the page, or beside one.
    fn points(&self, chance: &mut Chance) -> Mouse {
        let rows = self.in_sight();
        let row = chance.below(rows.len().max(1) as u64);
        let across = of(chance, &[10.0, 36.0, 36.0, 37.0, 39.0, 40.0, 60.0, 60.0, 60.0, 120.0, 190.0, 191.0, 194.0, 195.0, 198.0, 199.0]);
        let down = of(chance, &[0.0, 3.0, 4.0, 9.0, 10.0, 11.0, 15.0, 15.0, 20.0, 20.0, 31.0, 32.0, 35.0, 36.0, 38.0]);
        let ware = if chance.percent(12) { Ware::by(chance, self.kinds.max(3)) } else { rows.get(row).cloned().unwrap_or_else(|| Ware::by(chance, self.kinds)) };
        Mouse {
            at: (across, PITCH * row as f64 + down),
            numbers: ware.numbers(chance),
            exact: chance.percent(self.hand),
            edge: chance.percent(18).then(|| (of(chance, &[0.0, 30.0, 60.0]), of(chance, &[0.0, 20.0, 45.0, 90.0, 150.0]))),
            maker: chance.percent(20),
        }
    }

    fn moves_the_mouse(&mut self, chance: &mut Chance) {
        let rows = self.in_sight();
        let Some(mouse) = &mut self.mouse else {
            if chance.percent(55) {
                self.mouse = Some(self.points(chance));
            }
            return;
        };
        match chance.below(20) * 8 / self.restless {
            0 | 1 => self.mouse = None,
            2 | 3 => self.mouse = Some(self.points(chance)),
            4 => mouse.at.0 = of(chance, &[60.0, 190.0, 191.0, 195.0]), // on the same row, as to its right end
            5 => mouse.at.1 += of(chance, &[1.0, -1.0, 5.0, -5.0, 40.0, -40.0]),
            6 => {
                // The same box reads otherwise
                let (at, numbers) = (mouse.at.1, rows.get((mouse.at.1.max(0.0) / PITCH) as usize).cloned());
                if let Some(ware) = numbers.filter(|_| at >= 0.0) {
                    mouse.numbers = ware.numbers(chance);
                }
            }
            7 if chance.percent(40) => mouse.exact = !mouse.exact,
            _ => {}
        }
    }

    /// Where the list is, by the kit's `ShopSlots`: while the bar does not read, mostly the page before.
    fn slots(&self, chance: &mut Chance) -> Value {
        let read = self.bar && !chance.percent(self.no_bar);
        let page = if self.page == 0 {
            json!("top")
        } else if self.page + 1 == self.pages() {
            json!("bottom")
        } else {
            json!((self.page * 186 / (self.pages() - 1)).to_string())
        };
        let page = if read || chance.percent(45) { page } else { Value::Null };
        json!([self.number, page, read])
    }

    fn step(&mut self, chance: &mut Chance) -> Value {
        if chance.percent(2) {
            return json!({"do": "forget hovers", "slots": self.slots(chance)});
        }
        if chance.percent(10) {
            return self.ask(chance);
        }
        self.now += of(chance, &[0.25, 0.25, 0.25, 0.25, 0.5, 1.0, 2.5, 3.0, 3.000_000_5, 3.000_002, 0.0, -1.0]);
        if chance.percent(self.happens) {
            self.happens(chance);
        }
        self.moves_the_mouse(chance);
        let wares = self.in_sight();
        let mut length = wares.len();
        // A box covers empty places, and nobody knows that they are empty
        while length < ROWS && self.mouse.as_ref().is_some_and(|mouse| mouse.covers(length)) && chance.percent(40) {
            length += 1;
        }
        let (mut rows, mut in_view, mut plain) = (Vec::new(), Vec::new(), Vec::new());
        for at in 0..length {
            let under_box = self.mouse.as_ref().is_some_and(|mouse| mouse.covers(at));
            let window = self.window.filter(|(first, many, _)| (*first..first + many).contains(&at));
            let is_dull = self.dull == Some(at) || chance.percent(self.unread);
            let hidden = wares.get(at).is_none() || (under_box && chance.percent(85)) || window.is_some_and(|(.., whole)| whole);
            let covered = under_box || window.is_some();
            rows.push(if hidden || is_dull { Value::Null } else { wares.get(at).map_or(Value::Null, Ware::row) });
            if !covered && !(is_dull && chance.percent(10)) {
                in_view.push(at);
            }
            if !covered && (hidden || is_dull) && !chance.percent(10) {
                plain.push(at);
            }
        }
        let mut in_view = if chance.percent(self.unknown) { Value::Null } else { json!(in_view) };
        let mut open = match &self.mouse {
            None => Value::Null,
            Some(_) if chance.percent(4) => json!("not seen"),
            Some(mouse) => mouse.sight(chance, length),
        };
        if chance.percent(3) {
            match chance.below(5) {
                0 => rows.truncate(chance.below(ROWS as u64)),
                1 => rows.push(Value::Null),
                2 => in_view = json!([5, 0, 9]),
                3 => plain = vec![4, 7, 0],
                _ => open = Value::Null,
            }
        }
        if chance.percent(50) {
            plain.reverse(); // the order says nothing
            if let Some(rows) = in_view.as_array_mut() {
                rows.reverse();
            }
        }
        let now = if chance.percent(1) { json!(ENDLESS) } else { json!(self.now) };
        json!({"do": "look over", "now": now, "rows": rows, "open": open, "in_view": in_view, "plain": plain, "slots": self.slots(chance)})
    }

    fn ask(&self, chance: &mut Chance) -> Value {
        let pages = [json!("top"), json!("bottom"), json!("93")];
        let spots: Vec<Value> = (0..3).map(|_| json!([of(chance, &pages), chance.below(6)])).collect();
        let numbers = self.mouse.as_ref().map_or_else(|| json!(["War Bow", 0, null, null, null, null]), |mouse| mouse.numbers.clone());
        let row = self.mouse.as_ref().map_or(0, |mouse| (mouse.at.1.max(0.0) / PITCH) as usize);
        let mut hovers = Vec::new();
        for rows in [json!([row]), json!([row, row + 1]), json!([])] {
            for page in [json!("top"), json!("bottom"), Value::Null] {
                hovers.push(json!([numbers, [rows, page]]));
            }
        }
        json!({"do": "ask hovers", "spots": spots, "hovers": hovers})
    }
}

// --- What is under the mouse ---

const WHYS: [&str; 19] = [
    "kept",
    "checked",
    "checked_earlier",
    "row_covered",
    "page_unknown",
    "row_unsure",
    "hold_the_end",
    "mouse_moved",
    "stats_unread",
    "stats_unfit",
    "name_covered",
    "list_changed",
    "edge",
    "row_above",
    "window_over",
    "row_unreadable",
    "page_unreadable",
    "no_name",
    "too_small",
];

/// Some names have as many letters as the overlay's line has room for, and letters that two languages count otherwise.
const LONG: [&str; 6] = [
    "Nineteen Letters Ab",
    "Twenty Letters Abcde",
    "Twenty Three Letters Ab",
    "Twenty Four Letters Abcd",
    "\u{1f341}\u{1f341}\u{1f341} Twenty Three Abcdef",
    "\u{1f341}\u{1f341}\u{1f341} Twenty Four Abcdefgh",
];

/// An item that stays under the mouse for some pictures, and the few rows and checks that are spoken of.
struct Item {
    wares: Vec<Ware>,
    /// Which one is under the mouse, as it read, and the rows that it can be of.
    which: usize,
    numbers: Value,
    rows: Value,
    at: Value,
    open: bool,
    now: f64,
    /// The time of the last check, by the computer's clock.
    read: f64,
    /// What did not read, so long as the item stays.
    parts: Value,
    codes: Value,
    until: &'static str,
    /// In 100: pictures that read otherwise than the one before.
    changes: usize,
}

impl Item {
    fn new(chance: &mut Chance) -> Self {
        let mut wares: Vec<Ware> = (0..3).map(|_| Ware::by(chance, 10)).collect();
        if chance.percent(30) {
            wares.iter_mut().for_each(|ware| ware.name = of(chance, &LONG));
        }
        let changes = of(chance, &[5, 15, 40]);
        let mut item = Self {
            wares,
            which: 0,
            numbers: Value::Null,
            rows: Value::Null,
            at: Value::Null,
            open: true,
            now: 100.0,
            read: 1_767_300_000.0,
            parts: json!([]),
            codes: json!([]),
            until: of(chance, &["", " until 12 January"]),
            changes,
        };
        item.turns_to(chance, 0);
        item
    }

    fn ware(&self) -> Ware {
        self.wares.get(self.which).or(self.wares.first()).cloned().unwrap_or_else(|| Ware::by(&mut Chance(1), 1))
    }

    fn turns_to(&mut self, chance: &mut Chance, which: usize) {
        self.which = which;
        self.numbers = self.ware().numbers(chance);
        self.rows = self.on_rows(chance);
        self.at = self.place(chance);
        (self.parts, self.codes) = unread_words(chance);
    }

    fn on_rows(&self, chance: &mut Chance) -> Value {
        let rows = of(chance, &[json!([self.which]), json!([self.which]), json!([self.which]), json!([0, 1]), json!([])]);
        json!([rows, of(chance, &[json!("top"), json!("top"), json!("bottom"), Value::Null])])
    }

    fn spot(&self, chance: &mut Chance) -> Value {
        json!([of(chance, &[json!("top"), json!("top"), json!("bottom")]), if chance.percent(85) { self.which } else { chance.below(3) }])
    }

    fn place(&self, chance: &mut Chance) -> Value {
        let row = if chance.percent(10) { Value::Null } else { self.ware().row() };
        json!([row, if chance.percent(25) { Value::Null } else { self.spot(chance) }])
    }

    /// A check as the last hover made it, or one that says something else.
    fn check(&self, chance: &mut Chance) -> Value {
        let ware = self.ware();
        let read = if chance.percent(1) { json!(ENDLESS) } else { json!(self.read + if chance.percent(12) { 1.0 } else { 0.0 }) };
        let slots = if chance.percent(8) { ware.slots + 1 } else { ware.slots };
        json!([ware.name, null, ware.price, ware.per_bundle, ware.stats, slots, ware.improved, ware.gender, null, read, ware.sold, null, null, false])
    }

    fn step(&mut self, chance: &mut Chance) -> Value {
        self.now += of(chance, &[0.25, 0.25, 0.25, 0.25, 0.25, 0.0, 1.75, 2.0, 2.25, -0.5]);
        let (now, until) = (self.now, self.until);
        if chance.percent(25) {
            self.open = !self.open;
        }
        if chance.percent(12) {
            let which = chance.below(3);
            self.turns_to(chance, which);
        } else if chance.percent(self.changes) {
            match chance.below(4) {
                0 => self.numbers = self.ware().numbers(chance),
                1 => self.rows = self.on_rows(chance),
                2 => self.at = self.place(chance),
                _ => (self.parts, self.codes) = unread_words(chance),
            }
        }
        match chance.below(100) {
            0..=9 => {
                let numbers: Vec<Value> = [self.numbers.clone(), self.ware().numbers(chance)].into();
                let (rows, spots, checks) =
                    ([self.at.clone(), self.place(chance)], [self.spot(chance), self.spot(chance), Value::Null], [self.check(chance), self.check(chance), Value::Null]);
                json!({"do": "ask under", "until": until, "now": now, "numbers": numbers, "rows": rows, "spots": spots, "checks": checks})
            }
            10 | 11 => json!({"do": "forget under", "until": until}),
            12..=14 => json!({"do": "pause", "until": until, "now": now}),
            15..=24 => {
                json!({"do": "see box", "until": until, "why": if chance.percent(85) { of(chance, &["no_name", "no_name", "too_small", "name_covered"]) } else { of(chance, &WHYS) }})
            }
            25..=34 => json!({"do": "speaks against", "until": until, "numbers": self.numbers, "spot": self.spot(chance), "check": self.check(chance)}),
            35..=49 => {
                json!({"do": "follow under", "until": until, "now": now, "numbers": self.numbers, "rows": self.rows, "spot": if chance.percent(50) { Value::Null } else { self.spot(chance) }})
            }
            _ if self.open => {
                let why = if chance.percent(25) {
                    Value::Null
                } else if chance.percent(30) {
                    json!("stats_unread")
                } else if chance.percent(60) {
                    json!(WHYS.get(chance.below(10)))
                } else {
                    json!(of(chance, &WHYS))
                };
                let made = if chance.percent(12) { json!([self.ware().numbers(chance), self.place(chance)]) } else { Value::Null };
                let every = if chance.percent(30) { json!([["descriptions", "stat", "word_unread"]]) } else { unread_words(chance).1 };
                let seen = json!({
                    "numbers": self.numbers, "rows": self.rows, "why": why, "sure": chance.percent(60), "at": if chance.percent(20) { Value::Null } else { self.at.clone() }, "waits": chance.percent(50),
                    "parts": self.parts, "codes": self.codes, "every": if chance.percent(40) { json!([]) } else { every }, "made": made,
                });
                json!({"do": "see under", "until": until, "now": now, "holds": chance.percent(60), "seen": seen})
            }
            _ => {
                let made = if chance.percent(35) { self.at.clone() } else { Value::Null };
                json!({"do": "miss", "until": until, "now": now, "made": made, "waits": chance.percent(50), "holds": chance.percent(60), "already": chance.percent(40)})
            }
        }
    }
}

/// Words and codes of what does not read, as `not_read` and `codes` give them; now and then ones that do not go together.
fn unread_words(chance: &mut Chance) -> (Value, Value) {
    const WORDS: [&str; 9] = [
        "Line 4 of its stats",
        "Line 7 of its stats",
        "\u{201c}Weapon Def.\u{201d}",
        "\u{201c}DEX\u{201d}",
        "\u{201c}Type\u{201d}",
        "Some lines of its stats",
        "The level it needs",
        "The row of its jobs",
        "\u{1f341} that no reader has",
    ];
    let words: Vec<&str> = (0..of(chance, &[0, 1, 1, 2, 3])).map(|_| of(chance, &WORDS)).collect();
    let alike = chance.percent(50).then(|| of(chance, &["sum_differs", "sum_differs", "value_unread"]));
    let codes: Vec<Value> = words.iter().map(|_| json!(["descriptions", "stat", alike.unwrap_or_else(|| of(chance, &["sum_differs", "value_unread", "word_unread"]))])).collect();
    (json!(words), if chance.percent(8) { json!([]) } else { json!(codes) })
}

// --- Functions ---

/// Something that no such field holds, or that an older LeafPeek left out.
fn damaged(chance: &mut Chance) -> Value {
    of(chance, &[Value::Null, json!("5"), json!(-1), json!(5.5), json!(true), json!([]), json!({}), json!([{"name": "DEX", "total": 5}]), json!([null]), json!("")])
}

/// What the reader says of a description, and names of rows that it can be of.
fn a_value(chance: &mut Chance) -> Value {
    let ware = Ware::by(chance, 10);
    let numbers = ware.numbers(chance);
    let its = |at: usize| numbers.get(at).cloned().unwrap_or_default();
    let stat = |one: &Value| json!({"name": one.get(0), "total": one.get(1), "added": one.get(2)});
    let stats = its(4).as_array().map(|stats| stats.iter().map(stat).collect::<Vec<_>>());
    let mut value = json!({
        "name": its(0), "improved": its(1), "gender": its(2), "type": its(3), "stats": stats, "enhancements": its(5), "place": [0, 0, 0, 0], "at_edge": false, "mouse": null,
    });
    if chance.percent(25)
        && let Some(fields) = value.as_object_mut()
    {
        let name = of(chance, &["name", "improved", "gender", "type", "stats", "enhancements"]);
        if chance.percent(40) { drop(fields.remove(name)) } else { drop(fields.insert(name.to_owned(), damaged(chance))) }
    }
    if chance.percent(2) {
        value = damaged(chance);
    }
    json!({"value": value, "names": [ware.name, ware.shown, of(chance, &PIECES), of(chance, &SHORTENED)]})
}

/// What a hover reads, and checks that differ from it in one thing at most.
fn a_hover_and_checks(chance: &mut Chance) -> Value {
    let ware = Ware::by(chance, 7);
    let other = Ware::by(chance, 7);
    let check = |ware: &Ware| {
        vec![
            json!(ware.name),
            Value::Null,
            json!(5),
            json!(1),
            ware.stats.clone(),
            json!(ware.slots),
            json!(ware.improved),
            json!(ware.gender),
            Value::Null,
            json!(1.5),
            json!(false),
            Value::Null,
            Value::Null,
            json!(false),
        ]
    };
    let (own, others) = (check(&ware), check(&other));
    let mut checks = vec![json!(own), json!(others)];
    for at in [0, 4, 5, 6, 7] {
        let mut one = own.clone();
        if let Some(field) = one.get_mut(at) {
            *field = match at {
                0 => json!(ware.shown),
                6 => of(chance, &[Value::Null, json!(0), json!(5)]),
                7 => of(chance, &[Value::Null, json!("F"), json!("M")]),
                _ => others.get(at).cloned().unwrap_or_default(),
            };
        }
        checks.push(json!(one));
    }
    json!({"numbers": ware.numbers(chance), "checks": checks})
}

/// Two descriptions over the list that differ in one thing at most.
fn two_sights(chance: &mut Chance) -> Value {
    let mut shop = Shop::new(chance);
    shop.page = 0;
    let mut mouse = shop.points(chance);
    let length = shop.in_sight().len();
    let one = mouse.sight(chance, length);
    let mut other = one.clone();
    match chance.below(9) {
        0 => mouse.numbers = shop.points(chance).numbers,
        1 => put(&mut other, "top", json!(1)),
        2 => put(&mut other, "at_edge", json!(mouse.edge.is_none())),
        3 => put(&mut other, "exact", json!(!mouse.exact)),
        4 => put(&mut other, "place", json!([1, 2])),
        5 => put(&mut other, "points", of(chance, &[json!([]), json!([[1, 2]]), json!([[165.0, 271.0], [165.0, 247.0], [1, 2]])])),
        6 => put(&mut other, "places", json!([])),
        7 => {
            let at = chance.below(6);
            if let Some(field) = mouse.numbers.get_mut(at) {
                *field = Value::Null;
            }
        }
        _ => {}
    }
    put(&mut other, "numbers", mouse.numbers);
    if chance.percent(50) { json!({"one": one, "other": other}) } else { json!({"one": other, "other": one}) }
}

fn put(json: &mut Value, name: &str, new: Value) {
    if let Some(field) = json.get_mut(name) {
        *field = new;
    }
}

/// Pictures of a shop, whose checks are then asked for the one row that a description can be of.
fn looks(chance: &mut Chance) -> Value {
    let (mut rows, kinds) = some_wares(chance);
    rows.truncate(12);
    let own = of(chance, &rows.iter().map(Some).collect::<Vec<_>>()).cloned().unwrap_or_else(|| Ware::by(chance, kinds));
    let pages = rows.len().div_ceil(ROWS);
    let unread = of(chance, &[0, 0, 15]);
    let looks: Vec<Value> = (0..whole(chance, 1, 4))
        .map(|at| {
            let page = at as usize % pages;
            let name = if page == 0 { "top" } else { "bottom" };
            let read: Vec<Value> = rows.iter().skip(ROWS * page).take(ROWS).map(|row| if chance.percent(unread) { Value::Null } else { row.row() }).collect();
            let spots: Vec<Value> = (0..read.len()).map(|row| json!([name, row])).collect();
            json!({
                "rows": read, "whole": pages == 1, "spots": spots, "now": 1_767_300_000 + at, "page": if chance.percent(5) { Value::Null } else { json!(name) }, "pages": pages, "number": 1, "followed": true, "taken": true,
            })
        })
        .collect();
    json!({"looks": looks, "numbers": own.numbers(chance)})
}

/// Lists of stats about as long as the page shows them.
fn stats_and_slots(chance: &mut Chance) -> Value {
    const STATS: [&str; 7] = ["STR", "DEX", "Weapon Def.", "Critical Damage", "Knockback Chance", "\u{1f341}", "Magic Attack"];
    let many = of(chance, &[0, 1, 3, 9, 10, 11, 12]);
    let stats: Vec<Value> = (0..many).map(|_| json!([of(chance, &STATS), whole(chance, -5, 120), of(chance, &[0, 0, 3, -3, 12])])).collect();
    json!({"stats": stats, "slots": whole(chance, -1, 3)})
}

fn parts_unread(chance: &mut Chance) -> Value {
    let many = of(chance, &[0, 1, 1, 2, 3, 5]);
    let unread: Vec<Value> = (0..many)
        .map(|_| {
            let mut facts = serde_json::Map::new();
            if !chance.percent(12) {
                facts.insert("box".to_owned(), of(chance, &[json!(1), json!(1), json!(1), json!(1), json!(2), json!("1")]));
            }
            if chance.percent(60) {
                facts.insert("line".to_owned(), of(chance, &[json!(4), json!(0), json!("x")]));
            }
            if chance.percent(40) {
                facts.insert("stat".to_owned(), of(chance, &[json!("DEX"), json!("Weapon Def."), json!(7), json!("")]));
            }
            if chance.percent(60) {
                facts.insert("need".to_owned(), of(chance, &[json!("str"), json!("dex"), json!("int"), json!("luk"), json!("fame"), json!("level"), json!(3)]));
            }
            let part = of(chance, &["stat", "stat", "stats", "stats", "requirement", "jobs", "name", "box", "box", "type"]);
            let codes: &[&str] = match part {
                "stat" => &["value_unread", "sum_differs", "word_unread"],
                "stats" => &["no_last_line", "no_type", "word_unread"],
                "box" => &["covered", "no_dot", "normal_size", "no_name"],
                _ => &["unread", "covered"],
            };
            json!([of(chance, &["descriptions", "descriptions", "descriptions", "descriptions", "descriptions", "player_shop"]), part, of(chance, codes), facts])
        })
        .collect();
    json!({"unread": unread})
}
