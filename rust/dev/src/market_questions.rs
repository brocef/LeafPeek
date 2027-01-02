//! `leafpeek-dev market-questions`: questions by chance on single parts of the Market Analyzer, with the answers of the version in Rust. The plugin that is written anew with the plugin kit is held to them where the answer
//! books are thin. The lines have the form of the book `market-visits`. They are written to a file outside the repository and never committed: a question that noticed something becomes a test in `plugins/test/`.

mod checks;
mod hovers;
mod visits;
mod written;

use std::io::BufRead;
use std::path::Path;

use market::proof::{Run, answer};
use reader::tables::items::{self, Category};
use serde_json::{Value, json};
use types::{Json, Object};

use crate::played::Chance;

pub const HELP: &str = "leafpeek-dev market-questions <part> <seed> <how many> <file.jsonl>
    Asks the Market Analyzer so many questions by chance, and writes them with their answers. The part `listed` is a shop's list, where six of ten are steps of the own shop's list; `checks` is checks of
    equipment and price groups, where six of ten are steps of visits that check pieces; `hovers` is the mouse over a shop's list, where six of ten are pictures of it and of what is told of the item
    under the mouse; `visits` is visits to shops and looks at shops without a name, where eight of ten are steps of whole sequences of pictures; `written` is such sequences too, each with all
    tables of the store that they are written into. In plugins/, `LEAFPEEK_MARKET_QUESTIONS=<file> npx
    vitest run test/market-listed.test.ts`, or `test/market-checks.test.ts`, `test/market-hovers.test.ts`, `test/market-visits.test.ts` or `test/market-written.test.ts`, then asks the version in TypeScript the same. Write the file
    outside the repository.
leafpeek-dev market-questions --answer
    Answers questions of that form, one a line on the input, such as one that was made shorter by hand. An answer that stands there already is left out.";

/// True when the file is written, or all is answered.
pub fn run(words: &[String], input: impl BufRead) -> Result<bool, String> {
    if words == ["--answer"] {
        let mut answering = Answering::default();
        for (number, line) in (1..).zip(input.lines()) {
            let line = line.map_err(|error| error.to_string())?;
            let question = Json::parse(&line).and_then(|line| line.object().cloned().ok_or_else(|| "no object".to_owned()));
            println!("{}", question.and_then(|question| answering.answered(question)).map_err(|why| format!("question {number}: {why}"))?);
        }
        return Ok(true);
    }
    let [part, seed, many, file] = words else { return Err(HELP.to_owned()) };
    let (Ok(seed), Ok(many)) = (seed.parse::<u64>(), many.parse::<usize>()) else { return Err(HELP.to_owned()) };
    let text = match part.as_str() {
        "listed" => listed(seed, many)?,
        "checks" => checks::questions(seed, many)?,
        "hovers" => hovers::questions(seed, many)?,
        "visits" => visits::questions(seed, many)?,
        "written" => written::questions(seed, many)?,
        _ => return Err(format!("there are no questions on {part}\n\n{HELP}")),
    };
    std::fs::write(Path::new(file), text).map_err(|error| format!("{file}: {error}"))?;
    println!("{many} questions are in {file}");
    Ok(true)
}

/// The version in Rust while it is asked.
#[derive(Default)]
struct Answering {
    run: Option<Run>,
    /// What its run is of.
    of: String,
    /// What the objects of the run said after the last step: the one that it is of, or each visit and each look that it has shown, and of the own shop's checks the part before this one.
    before: Vec<Object>,
    /// What the last step gave, beside these.
    gave: Object,
}

/// Stands in a question for a number without an end, which JSON does not have.
const ENDLESS: &str = "a number without an end";

impl Answering {
    /// The line with its answer, in the form of the books: after a step only what is another thing than before.
    fn answered(&mut self, mut line: Object) -> Result<String, String> {
        if let Some(of) = line.get("of").and_then(Json::text) {
            (self.run, self.of, self.before, self.gave) = (Some(Run::new(of)?), of.to_owned(), Vec::new(), Object::new());
        } else if let Some(function) = line.get("function").and_then(Json::text) {
            let found = answer(function, line.get("arguments").unwrap_or(&Json::Null))?;
            line.set("answer", found);
        } else {
            let run = self.run.as_mut().ok_or("a step without a run")?;
            line.remove("then");
            let step = Json::from(line);
            let (gave, mut visits) = (run.play(&step)?, Object::new());
            let told: Vec<Object> = (0..).map_while(|number| run.told(number)).collect();
            for (number, now) in told.iter().enumerate() {
                let is_new = |name: &str, value: &Json| self.before.get(number).and_then(|before| before.get(name)) != Some(value);
                let changed: Object = now.iter().filter(|(name, value)| is_new(name, value)).map(|(name, value)| (name, value.clone())).collect();
                visits.set(number.to_string(), changed);
            }
            if let Some(why) = missing(&self.of, &gave, &self.before, &told) {
                return Err(format!("{why}, after {}", step.written()));
            }
            (self.before, self.gave) = (told, gave.clone());
            line = step.object().cloned().unwrap_or_default();
            line.set("then", if matches!(self.of.as_str(), "hovers" | "under" | "written") { gave } else { gave.with("visits", visits) });
        }
        Ok(Json::from(line).written())
    }

    fn write(&mut self, question: &Value, into: &mut String) -> Result<(), String> {
        let question = Json::parse(&question.to_string().replace(&format!("\"{ENDLESS}\""), "Infinity"))?;
        *into += &self.answered(question.object().cloned().unwrap_or_default())?;
        into.push('\n');
        Ok(())
    }

    /// What the object of the run said after the last step.
    fn told(&self) -> Option<Object> {
        self.before.first().cloned()
    }
}

/// What an answer lacks that has to be there, so that no question is asked whose answer is not complete. `gave`: what the step gave; `before` and `told`: what each object said before it, and says now.
fn missing(of: &str, gave: &Object, before: &[Object], told: &[Object]) -> Option<String> {
    match of {
        // These say all with each step, as the books have it
        "hovers" | "under" => return (!told.is_empty()).then(|| "the run says twice what its object is".to_owned()),
        // A run begins with none of them, but each that a step names is there
        "visits" | "looks" | "written" => {
            let list = |name: &str| gave.get(name).and_then(Json::list).unwrap_or_default();
            let ended = list("out").iter().filter_map(|out| out.list()?.first());
            let named = ended.chain(list("found")).chain(gave.get("out")).chain(gave.get("open")).filter_map(Json::whole);
            if let Some(number) = named.max().filter(|number| usize::try_from(*number).map_or(true, |number| number >= told.len())) {
                return Some(format!("the run says nothing of number {number}"));
            }
        }
        _ if told.is_empty() => return Some("the run says nothing of its object".to_owned()),
        _ => {}
    }
    if told.len() < before.len() {
        return Some(format!("the run says nothing of number {} any more", told.len()));
    }
    let gone = before.iter().zip(told).enumerate().find_map(|(number, (before, now))| before.iter().find(|(name, _)| !now.has(name)).map(|(name, _)| (number, name)));
    gone.map(|(number, name)| format!("number {number} has no field {name} any more"))
}

fn listed(seed: u64, many: usize) -> Result<String, String> {
    let (mut chance, mut answering) = (Chance(seed), Answering::default());
    chance.below(1); // neighbouring seeds then differ from the first number on
    let steps = many * 6 / 10;
    let mut found = format!("{}\n", json!({"book": "market-questions", "format": 1, "seed": seed}));
    let (mut asked, mut number) = (0, 0);
    while asked < steps {
        number += 1;
        let length = (10 + chance.below(30)).min(steps - asked);
        answering.write(&json!({"run": format!("listed by chance {seed}, {number}"), "of": "listed"}), &mut found)?;
        let mut shop = Shop::new(&mut chance);
        for _ in 0..length {
            answering.write(&shop.step(&mut chance), &mut found)?;
        }
        asked += length;
    }
    for (_, (name, make)) in (steps..many).zip(FUNCTIONS.iter().cycle()) {
        answering.write(&json!({"function": name, "arguments": make(&mut chance)}), &mut found)?;
    }
    Ok(found)
}

/// Makes what a function is given.
type Make = fn(&mut Chance) -> Value;

/// What is asked, each as often as the others; those on which more depends stand here more than once.
const FUNCTIONS: [(&str, Make); 34] = [
    ("change", two_views),
    ("news", two_views),
    ("confirmed", two_views),
    ("rows_moved_up", moved_up),
    ("rows_moved_up", moved_up),
    ("waiting", waiting),
    ("waiting", waiting),
    ("sold_between", sights),
    ("sold_between", sights),
    ("sold_between", sights),
    ("pair", pair),
    ("pair", pair),
    ("looked_at", pair),
    ("unread_place", one_place),
    ("shows", shown_names),
    ("dates", dates),
    ("dates", dates),
    ("same_shop", dates),
    ("pieces_sold", pieces_sold),
    ("pieces_sold", pieces_sold),
    ("pieces_sold", pieces_sold),
    ("row", one_row),
    ("two_rows", two_rows),
    ("look", look),
    ("counts", counts),
    ("counted", counted),
    ("names", names),
    ("worlds", worlds),
    ("shops", shops),
    ("spot_price", spot_price),
    ("texts", texts),
    ("fields", fields),
    ("divided", two_numbers),
    ("limits", one_number),
];

fn of<T: Clone + Default>(chance: &mut Chance, all: &[T]) -> T {
    chance.of(all).unwrap_or_default()
}

fn whole(chance: &mut Chance, from: i64, to: i64) -> i64 {
    from + chance.below(u64::try_from(to - from + 1).unwrap_or(1)) as i64
}

/// Names of things and of sellers: also some with letters that two languages order otherwise, and some that begin alike.
const NAMES: [&str; 9] = ["Garnet", "Opal", "Opal Ore", "opal", "Café", "\u{e000} Leaf", "\u{1f341} Leaf", "\u{fffd}", "Kumbi Throwing Stars"];
const STARS: &str = "Kumbi Throwing Stars";

fn is_star(name: &str) -> bool {
    name == STARS
}

// --- The own shop's list ---

/// One row of a shop.
#[derive(Clone, Default)]
struct Ware {
    name: &'static str,
    id: Option<i64>,
    category: &'static str,
    price: i64,
    per_bundle: i64,
    count: i64,
    sold: bool,
}

impl Ware {
    /// A shop has few kinds, so that many rows are alike; with one alone, all of them but for their counts.
    fn by(chance: &mut Chance, kinds: u64) -> Self {
        let kind = chance.below(kinds);
        let name = NAMES.get(kind * 4 % NAMES.len()).copied().unwrap_or_default();
        let id = match name {
            STARS => Some(2_070_005),
            "Opal" => None,
            _ => Some(4_010_000 + kind as i64),
        };
        let alone = kinds == 1;
        let category = if is_star(name) {
            "Use"
        } else if alone {
            "Etc"
        } else {
            of(chance, &["Etc", "Etc", "Etc", ""])
        };
        let per_bundle = if is_star(name) {
            of(chance, &[700, 1])
        } else if alone {
            1
        } else {
            of(chance, &[1, 1, 1, 10])
        };
        Self { name, id, category, price: if alone { 5 } else { of(chance, &[5, 5, 5, 7]) }, per_bundle, count: whole(chance, 1, 3), sold: false }
    }

    fn json(&self) -> Value {
        json!([self.name, self.id, self.category, self.price, self.per_bundle, self.count, self.sold])
    }

    /// Something was bought of it.
    fn sells(&mut self, chance: &mut Chance) {
        self.count = (self.count - whole(chance, 1, 3)).max(0);
        if is_star(self.name) || self.count == 0 {
            (self.count, self.sold) = (0, true);
            if is_star(self.name) && chance.percent(50) {
                self.per_bundle = 1;
            }
        }
    }
}

const ROWS: usize = 6;

/// A made-up shop, and how well its pictures read.
struct Shop {
    rows: Vec<Ware>,
    kinds: u64,
    page: usize,
    stocking: bool,
    /// In 100: rows that do not read, pictures whose bar does not, and pictures before which something happened.
    unread: usize,
    no_bar: usize,
    happens: usize,
}

impl Shop {
    fn new(chance: &mut Chance) -> Self {
        let kinds = of(chance, &[1, 2, 4, 9, 30, 30]);
        let many = of(chance, &[1, 3, 5, 6, 7, 8, 11, 12, 13, 14, 17, 18, 24]);
        let rows = (0..many).map(|_| Ware::by(chance, kinds)).collect();
        Self { rows, kinds, page: 0, stocking: chance.percent(70), unread: of(chance, &[0, 0, 5, 20, 50]), no_bar: of(chance, &[0, 3, 10]), happens: of(chance, &[10, 40, 70]) }
    }

    fn pages(&self) -> usize {
        self.rows.len().div_ceil(ROWS).max(1)
    }

    /// Something that happens between two pictures.
    fn happens(&mut self, chance: &mut Chance) {
        let at = chance.below(self.rows.len().max(1) as u64);
        match chance.below(10) {
            0..=2 if self.stocking => {
                for _ in 0..of(chance, &[1, 1, 1, 1, 2, 3, 4, 5]) {
                    if self.rows.len() < 24 {
                        self.rows.push(Ware::by(chance, self.kinds));
                    }
                }
            }
            3..=5 if self.stocking => {
                for _ in 0..of(chance, &[1, 1, 1, 1, 2, 3, 4, 5]) {
                    if self.rows.len() > 1 {
                        self.rows.remove(chance.below(self.rows.len() as u64));
                    }
                }
            }
            6 => self.stocking = !self.stocking,
            8 if self.stocking => {
                let new = Ware::by(chance, self.kinds);
                if let Some(row) = self.rows.get_mut(at) {
                    *row = new; // another one in its place
                }
            }
            7 if self.stocking => self.rows.truncate((self.rows.len() - chance.below(6).min(self.rows.len() - 1)).max(1)),
            _ => {
                if let Some(row) = self.rows.get_mut(at) {
                    if self.stocking { row.count = whole(chance, 1, 3) } else { row.sells(chance) }
                }
            }
        }
    }

    /// The next picture, after something that perhaps happened.
    fn step(&mut self, chance: &mut Chance) -> Value {
        if chance.percent(self.happens) {
            self.happens(chance);
        }
        if chance.percent(35) {
            self.page = chance.below(self.pages() as u64);
        }
        let (rows, page) = self.picture(chance);
        if chance.percent(2) { json!({"do": "forget"}) } else { json!({"do": "take", "rows": rows, "page": page, "stocking": self.stocking}) }
    }

    /// A picture of the page in sight, and where the bar stands.
    fn picture(&mut self, chance: &mut Chance) -> (Value, Value) {
        let pages = self.pages();
        self.page = self.page.min(pages - 1);
        let mut rows: Vec<Value> = self.rows.iter().skip(ROWS * self.page).take(ROWS).map(Ware::json).collect();
        for row in &mut rows {
            if chance.percent(self.unread) {
                *row = Value::Null;
            }
        }
        if chance.percent(self.unread) {
            // Something covers the empty places after them
            rows.resize(rows.len() + chance.below((ROWS - rows.len()) as u64 + 1), Value::Null);
        }
        if chance.percent(2) {
            rows.truncate(chance.below(3)); // the window is cut off below
        }
        let (first, last) = (self.page == 0, self.page + 1 == pages);
        let position = if first {
            0
        } else if last {
            186
        } else {
            (self.page * 186 / (pages - 1)) as i64 + of(chance, &[0, 0, 0, 0, 0, 0, 1, -1, 2, -31, -93, 93])
        };
        let bar = if chance.percent(self.no_bar) { Value::Null } else { json!([first, last, position]) };
        (rows.into(), bar)
    }
}

// --- Pictures ---

/// The rows of a page as a picture reads them.
fn view(chance: &mut Chance, rows: &[Ware], unread: usize) -> Value {
    rows.iter().take(ROWS).map(|row| if chance.percent(unread) { Value::Null } else { row.json() }).collect()
}

/// Two pictures of one shop, with something between them.
fn two(chance: &mut Chance) -> (Vec<Ware>, Vec<Ware>) {
    let mut shop = Shop::new(chance);
    shop.rows.truncate(12);
    let before = shop.rows.clone();
    for _ in 0..of(chance, &[0, 0, 1, 1, 2, 3]) {
        shop.happens(chance);
    }
    (before, shop.rows)
}

/// An empty place, as a list in sight whole has it after its last row.
fn with_end(chance: &mut Chance, view: Value) -> Value {
    let Value::Array(mut rows) = view else { return view };
    if rows.len() < ROWS && chance.percent(60) {
        rows.resize(ROWS, json!(["", null, "", 0, 1, 0, false]));
    }
    rows.into()
}

fn two_views(chance: &mut Chance) -> Value {
    let unread = of(chance, &[0, 20, 40]);
    let (before, now) = two(chance);
    let other = if chance.percent(70) { now.clone() } else { before.clone() };
    let [top, held, now] = [before, other, now].map(|rows| {
        let view = view(chance, &rows, unread);
        with_end(chance, view)
    });
    let top = if chance.percent(10) { Value::Null } else { top };
    json!({"before": top, "top": top, "held": held, "now": now})
}

fn moved_up(chance: &mut Chance) -> Value {
    let unread = of(chance, &[0, 20, 40]);
    let (mut before, _) = two(chance);
    let shown = view(chance, &before, unread);
    let shown = with_end(chance, shown);
    for _ in 0..whole(chance, 0, 3) {
        if before.len() > 1 {
            before.remove(chance.below(before.len() as u64));
        }
    }
    if chance.percent(30) {
        let at = chance.below(before.len() as u64);
        if let Some(row) = before.get_mut(at) {
            row.sells(chance);
        }
    }
    let now = view(chance, &before, unread);
    let several: Vec<Value> =
        (0..chance.below(3)).map(|_| of(chance, &before)).map(|row| json!([row.name, row.price, if is_star(row.name) { 1 } else { row.per_bundle }])).collect();
    json!({"before": shown, "now": now, "several": several})
}

fn waiting(chance: &mut Chance) -> Value {
    let unread = of(chance, &[20, 40, 70]);
    let (before, now) = two(chance);
    let [mut one, mut other, top, mut seen] = [&now, if chance.percent(50) { &now } else { &before }, &before, &now].map(|rows| {
        let view = view(chance, rows, unread);
        with_end(chance, view)
    });
    // Rows that wait should be put together only where there are as many places. What becomes of others is asked too
    if chance.percent(25) {
        return json!({"one": one, "other": other, "top": top, "view": seen, "now": 10.0, "before": 3.0});
    }
    let places = [&one, &other].map(|rows| rows.as_array().map_or(0, Vec::len)).into_iter().min().unwrap_or(0);
    for rows in [&mut one, &mut other] {
        if let Some(rows) = rows.as_array_mut() {
            rows.truncate(places);
        }
    }
    if let Some(rows) = seen.as_array_mut() {
        rows.resize(places, Value::Null);
    }
    json!({"one": one, "other": other, "top": top, "view": seen, "now": of(chance, &[10.0, 12.25]), "before": of(chance, &[3.0, 11.5])})
}

// --- Sights ---

fn place(chance: &mut Chance, row: &Ware, unread: usize) -> Value {
    if chance.percent(unread) {
        return Value::Null;
    }
    let (star, count) = (is_star(row.name), if chance.percent(12) { None } else { Some(row.count) });
    json!([row.name, row.price, if star { 1 } else { row.per_bundle }, count, row.sold, star])
}

/// What a visit knows that saw all of this list.
fn whole_sight(rows: &[Ware]) -> Value {
    let place = |row: &Ware| json!([row.name, row.price, if is_star(row.name) { 1 } else { row.per_bundle }, row.count, row.sold, is_star(row.name)]);
    let places: Vec<Value> = (1..).zip(rows).map(|(number, row)| json!([number, place(row)])).collect();
    json!({"places": places, "pages": rows.len().div_ceil(ROWS).max(1)})
}

/// What a visit knows of this list: some of its pages, whose number can be unknown.
fn sight_of(chance: &mut Chance, rows: &[Ware]) -> Value {
    let unread = of(chance, &[0, 0, 10, 40]);
    sight(chance, rows, unread)
}

/// The same, with so many rows in 100 that do not read.
fn sight(chance: &mut Chance, rows: &[Ware], unread: usize) -> Value {
    let pages = rows.len().div_ceil(ROWS).max(1);
    let known = pages == 1 || chance.percent(60);
    let mut places = Vec::new();
    for page in 0..pages {
        if chance.percent(15) || (!known && page > 0 && page + 1 < pages) {
            continue;
        }
        let its = rows.iter().skip(ROWS * page).take(ROWS);
        let begins = ROWS * if known { page } else { page.min(1) };
        let mut last = begins;
        for (at, row) in its.enumerate() {
            last = begins + at + 1;
            places.push(json!([last, place(chance, row, unread)]));
        }
        if page + 1 == pages && chance.percent(unread) {
            for number in last + 1..=begins + ROWS {
                places.push(json!([number, null]));
            }
        }
    }
    let pages = if known { json!(pages) } else { of(chance, &[Value::Null, Value::Null, json!(0)]) };
    json!({"places": places, "pages": pages})
}

fn sights(chance: &mut Chance) -> Value {
    let unread = of(chance, &[0, 0, 10, 40]);
    let mut shop = Shop::new(chance);
    shop.rows.truncate(18);
    let then = sight(chance, &shop.rows, unread);
    let mostly = of(chance, &[20, 80]);
    for _ in 0..whole(chance, 0, 4) {
        shop.stocking = !chance.percent(mostly);
        shop.happens(chance);
    }
    shop.rows.truncate(18);
    let mut now = if chance.percent(10) { then.clone() } else { sight(chance, &shop.rows, unread) };
    if chance.percent(5) {
        let pages = of(chance, &[json!(1), json!(2), json!(3), Value::Null]);
        if let Some(sight) = now.as_object_mut() {
            sight.insert("pages".to_owned(), pages);
        }
    }
    json!({"then": then, "now": now, "beside": now})
}

// --- The mouse ---

fn pair(chance: &mut Chance) -> Value {
    let (height, pitch) = of(chance, &[(20, 20), (36, 40)]);
    let edges = [0, 1, 3, 4, 5, 10, height - 5, height - 4, height - 3, height - 1, height, height + 1];
    let many = whole(chance, 1, 6);
    let places: Vec<Value> = (0..many)
        .map(|at| {
            let (x, y) = (if chance.percent(10) { 100 } else { 0 }, 10 + at * pitch);
            let name = of(chance, &["Blue Avenger", "Blue Avenger", "Blue Aven...", "Blue Avengers", "Opal"]);
            let name = if chance.percent(12) { Value::Null } else { json!(name) };
            json!([x, y, 90, height, name, of(chance, &[Some(5), Some(5), Some(7), None]), chance.percent(15), !chance.percent(10)])
        })
        .collect();
    let [x, y] = [whole(chance, -1, 91), 10 + whole(chance, 0, many) * pitch + of(chance, &edges)];
    let points = if chance.percent(80) { vec![[x, y], [x, y - 24]] } else { vec![[x, y]] };
    json!({"points": points, "places": places, "name": "Blue Avenger"})
}

fn one_place(chance: &mut Chance) -> Value {
    json!({"place": [0, 10 + 20 * chance.below(6), 90, 20]})
}

fn shown_names(chance: &mut Chance) -> Value {
    let name = of(chance, &["Blue Avenger", "Opal", "...", "", "Opal..."]);
    json!({"name": name, "shown": ["Blue Avenger", "Blue Aven...", "Blue Avengers", "Blue Avex...", "...", "", "Opal", "Opal...", "Op..", "opal"]})
}

// --- Visits of a shop ---

const GAP: f64 = 7.0 * 86_400.0;

fn dates(chance: &mut Chance) -> Value {
    let mut visits = Vec::new();
    let mut time = 1_700_000_000.0;
    let steps = [0.0, 600.0, 86_400.5, GAP - 0.5, GAP, GAP, GAP + 0.5, 3.0 * GAP, 10.0 * GAP, -0.5, -600.0, -GAP, -3.0 * GAP, -10.0 * GAP];
    for number in 1..=whole(chance, 1, 8) {
        time += of(chance, &steps);
        let started = time;
        time += if chance.percent(85) { of(chance, &[0.0, 600.0]) } else { of(chance, &steps) };
        let title = of(chance, &[json!("Made-up wares"), json!("Made-up wares"), json!("Made-up wares"), json!("Made-up wares"), json!("Another"), json!(""), Value::Null]);
        let map = of(chance, &[json!("Hidden Street"), json!("Hidden Street"), json!("Hidden Street"), json!("Henesys"), json!(""), Value::Null]);
        visits.push(json!([number * 2, title, map, started, time]));
    }
    visits.reverse();
    let title = of(chance, &[Value::Null, Value::Null, json!(""), json!("Made-up wares"), json!("Another")]);
    json!({"visits": visits, "now": time + of(chance, &steps), "title": title, "map": of(chance, &[Value::Null, json!(""), json!("Hidden Street"), json!("Henesys")])})
}

fn pieces_sold(chance: &mut Chance) -> Value {
    const PRICED: [(i64, i64); 3] = [(500, 1), (700, 1), (700, 2)];
    let few = whole(chance, 1, 3) as u64;
    let visits: Vec<Value> = (0..whole(chance, 1, 6))
        .map(|_| {
            let last = of(chance, &[0, 1, 4, 5, 6, 6, 7, 8, 12, 14]);
            let mut checks: Vec<(Value, Value)> = Vec::new();
            for _ in 0..chance.below(4) {
                let (price, bundle) = PRICED.get(chance.below(few)).copied().unwrap_or_default();
                let piece = json!([price, bundle, of(chance, &["[]", "[[\"STR\",1,0]]"]), whole(chance, 6, 7), f64::from(chance.below(3) as i32) + 1.0]);
                if !checks.iter().any(|(one, _)| *one == piece) {
                    let slot = json!(whole(chance, 1, last.max(1)));
                    checks.push((piece, slot));
                }
            }
            let mut slots: Vec<Value> = Vec::new();
            for slot in 1..=last {
                if chance.percent(35) {
                    let (price, bundle) = PRICED.get(chance.below(few)).copied().unwrap_or_default();
                    slots.push(json!([slot, price, bundle, chance.percent(40)]));
                }
            }
            let (mut sold, mut places) = (Vec::new(), Vec::new());
            for (price, bundle) in PRICED.iter().take(few as usize) {
                if chance.percent(50) {
                    sold.push(json!([price, bundle, whole(chance, 1, 3)]));
                }
            }
            for (at, (_, slot)) in checks.iter().enumerate() {
                if chance.percent(70) {
                    places.push(json!([at, slot]));
                }
            }
            let checks: Vec<Value> = checks.into_iter().map(|(piece, _)| json!([piece, chance.percent(50), chance.percent(12)])).collect();
            json!({
                "sold": sold, "checks": checks, "last": last, "read": if chance.percent(80) { last } else { (last - 1).max(0) }, "certain": chance.percent(70), "slots": slots, "places": places,
            })
        })
        .collect();
    json!({"visits": visits})
}

// --- Rows, counts, names, worlds and shops ---

fn any_row(chance: &mut Chance) -> Value {
    let id = of(chance, &[None, Some(2_069_999), Some(2_070_000), Some(2_070_005), Some(2_079_999), Some(2_080_000), Some(4_010_000)]);
    let (name, category) = (of(chance, &["Opal", "Garnet"]), of(chance, &["Etc", ""]));
    json!([name, id, category, of(chance, &[1, 5, 1_000_000]), of(chance, &[1, 3, 700]), whole(chance, 0, 2), chance.percent(30)])
}

fn one_row(chance: &mut Chance) -> Value {
    json!({"row": any_row(chance)})
}

/// Two that differ in two fields at most.
fn two_rows(chance: &mut Chance) -> Value {
    let one = any_row(chance);
    let mut other = one.clone();
    for _ in 0..chance.below(3) {
        let (at, new) = (chance.below(7), any_row(chance));
        if let (Some(place), Some(field)) = (other.get_mut(at), new.get(at)) {
            *place = field.clone();
        }
    }
    json!({"one": one, "other": other})
}

/// Something that no such field holds, or that an older LeafPeek left out.
fn damaged(chance: &mut Chance) -> Value {
    of(chance, &[Value::Null, json!("5"), json!(0), json!(-1), json!(5.5), json!(true), json!([]), json!({})])
}

fn look(chance: &mut Chance) -> Value {
    let rows: Vec<Value> = (0..chance.below(8))
        .map(|_| {
            if chance.percent(15) {
                return Value::Null;
            }
            let mut row =
                json!({"name": "Opal", "id": 4_021_000, "category": "Etc", "price": of(chance, &[1, 5]), "per_bundle": 1, "count": whole(chance, 0, 3), "sold": chance.percent(20), "place": null});
            spoil(chance, &mut row, 40);
            row
        })
        .collect();
    let mut truth = || of(chance, &[Value::Null, json!(true), json!(true), json!(false)]);
    let (first, last, open, buy) = (truth(), truth(), truth(), truth());
    let mut value = json!({
        "seller": of(chance, &[Value::Null, json!(""), json!("Somebody")]), "title": of(chance, &[Value::Null, json!("Made-up wares")]), "rows": rows, "first_row_visible": first, "last_row_visible": last,
        "scroll_position": of(chance, &[Value::Null, json!(0), json!(93), json!(186)]), "own_open": open, "buy_item": buy,
    });
    spoil(chance, &mut value, 30);
    json!({"value": value})
}

/// So many times in 100, one of its fields is missing or damaged.
fn spoil(chance: &mut Chance, value: &mut Value, times: usize) {
    if !chance.percent(times) {
        return;
    }
    let Some(fields) = value.as_object_mut() else { return };
    let names: Vec<String> = fields.keys().cloned().collect();
    let name = of(chance, &names);
    if chance.percent(50) {
        fields.remove(&name);
    } else {
        fields.insert(name, damaged(chance));
    }
}

fn sold_items(chance: &mut Chance) -> Vec<Value> {
    (0..chance.below(6)).map(|_| json!([of(chance, &NAMES), of(chance, &[1000.0, 999.5, 1.0 / 3.0, 20_000_000.0]), whole(chance, -1, 4)])).collect()
}

fn counts(chance: &mut Chance) -> Value {
    let text = match chance.below(8) {
        0 => "[[\"Opal\", 1000.0, 3.0]]".to_owned(),
        1 => "[[\"Opal\", 1000.0, 3.5]]".to_owned(),
        2 => "[[\"Opal\", 1000.0]]".to_owned(),
        3 => of(chance, &["[[\"Opal\", \"1000\", 3]]", "[[5, 1000.0, 3]]", "[[\"Opal\", 1000.0, 3, 1]]", "[[\"Opal\", 1e999, 1]]", "[5]", "[null]", "[\"Opal\"]"]).to_owned(),
        4 => "{\"Opal\": 3}".to_owned(),
        5 => "[[\"Opal\", 1000.0, 3]".to_owned(),
        _ => Value::from(sold_items(chance)).to_string(),
    };
    json!({"one": sold_items(chance), "other": sold_items(chance), "text": text})
}

fn counted(chance: &mut Chance) -> Value {
    let steps: Vec<Value> = (0..whole(chance, 3, 12))
        .map(|_| {
            json!([of(chance, &["add", "add", "add", "set", "set", "at least", "retain", "without", "keep", "clear"]), of(chance, &["a", "b", "c", "d"]), whole(chance, 0, 3)])
        })
        .collect();
    json!({"steps": steps})
}

fn of_names(chance: &mut Chance) -> Value {
    let ids = [Value::Null, json!(3), json!(3), json!(7), json!("x"), json!("\u{e000}"), json!("\u{1f341}")];
    (0..chance.below(4))
        .map(|_| {
            let low = of(chance, &ids);
            let high = if low.is_null() {
                Value::Null
            } else if chance.percent(70) {
                low.clone()
            } else {
                of(chance, &[json!(9), json!("y")])
            };
            json!([of(chance, &NAMES), low, high, of(chance, &["", "Etc", "Use"]), of(chance, &[1.0, 2.5, 1_700_000_000.25]), whole(chance, 1, 3), whole(chance, 1, 9)])
        })
        .collect()
}

fn names(chance: &mut Chance) -> Value {
    // No number twice: the newest visits stand in the database by theirs
    let mut numbers: Vec<i64> = (3..3 + whole(chance, 0, 4)).collect();
    if chance.percent(50) {
        numbers.reverse();
    }
    let newest: Vec<Value> = numbers.into_iter().map(|number| json!([number, of_names(chance)])).collect();
    let writes: Vec<Value> = (0..whole(chance, 1, 6)).map(|_| json!([whole(chance, 1, 10), of_names(chance)])).collect();
    json!({"older": of_names(chance), "newest": newest, "visits": whole(chance, 5, 9), "apart": whole(chance, 1, 4), "writes": writes})
}

fn worlds(chance: &mut Chance) -> Value {
    const WORLDS: [&str; 4] = ["Scania", "Bera", "\u{e000}", "\u{1f341}"];
    const SELLERS: [&str; 4] = ["Somebody", "Nobody", "Anybody", "Mybody"];
    let visits: Vec<Value> = (0..chance.below(6)).map(|_| json!([of(chance, &SELLERS), of(chance, &WORLDS), whole(chance, 0, 5)])).collect();
    let asked: Vec<Value> = (0..4)
        .map(|_| {
            let [world, server] = [of(chance, &WORLDS), of(chance, &WORLDS)];
            json!([(!chance.percent(15)).then_some(world), of(chance, &SELLERS), chance.percent(40).then_some(server)])
        })
        .collect();
    json!({"visits": visits, "asked": asked})
}

fn shops(chance: &mut Chance) -> Value {
    let name = [Value::Null, json!(""), json!("Somebody"), json!("Made-up wares")];
    let asked = json!([["seller", "Somebody"], ["title", "Somebody"], ["seller", "Made-up wares"], ["title", "Made-up wares"], ["seller", ""], ["title", ""]]);
    json!({"seller": of(chance, &name), "title": of(chance, &name), "asked": asked})
}

/// A name from the game's table, and prices at each limit, from both sides.
fn spot_price(chance: &mut Chance) -> Value {
    let category = match chance.below(8) {
        0 => Category::Equip,
        1 => Category::Setup,
        2 => Category::Cash,
        3 | 4 => Category::Use,
        _ => Category::Etc,
    };
    let all: Vec<&str> = items::names(category).collect();
    let name = if chance.percent(10) { of(chance, &["Silver Ore", "Kumbi Throwing Stars", "Wares That No Table Has", "Leaf", "Work Gloves"]) } else { of(chance, &all) };
    let from = items::npc_price(name).map_or(100_000.0, |paid| f64::from(paid) * 1000.0);
    json!({"name": name, "prices": [1.0, 99_999.0, 99_999.999, 100_000.0, 100_001.0, from - 1.0, from - 0.001, from, from + 0.5, 2e9]})
}

fn fields(chance: &mut Chance) -> Value {
    let all = [Value::Null, json!(3), json!(3.0), json!(-1.5), json!(900), json!("3"), json!(""), json!("\u{e000}"), json!("\u{1f341}")];
    json!({"fields": (0..5).map(|_| of(chance, &all)).collect::<Vec<_>>()})
}

fn two_numbers(chance: &mut Chance) -> Value {
    json!({"one": whole(chance, -1000, 1_000_000_000), "other": whole(chance, -3, 700)})
}

fn one_number(chance: &mut Chance) -> Value {
    json!({"number": of(chance, &[-1, 0, 1, 2, 10, 11, 59, 60, 61, 999, 1000, 1001])})
}

/// Of which the order is asked.
fn texts(chance: &mut Chance) -> Value {
    const LETTERS: [&str; 12] = ["a", "B", "é", "한", "\u{d7ff}", "\u{e000}", "\u{ffff}", "\u{10000}", "\u{1f341}", "\u{1f3fe}", "\u{1f3ff}", "\u{10ffff}"];
    let texts: Vec<String> = (0..8).map(|_| (0..chance.below(4)).map(|_| of(chance, &LETTERS)).collect()).collect();
    json!({"texts": texts})
}

#[cfg(test)]
mod tests {
    use super::*;

    /// What the version in TypeScript is held to in `npm test` has to be what this one answers.
    #[test]
    fn the_kept_questions_have_the_answers_of_today() -> Result<(), String> {
        let kept = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../plugins/test");
        for (name, least) in [
            ("market-listed-cases.jsonl", 150),
            ("market-checks-cases.jsonl.gz", 400),
            ("market-hovers-cases.jsonl.gz", 700),
            ("market-visits-cases.jsonl.gz", 1000),
            ("market-written-cases.jsonl.gz", 500),
        ] {
            let text = crate::gzip::text(&kept.join(name))?;
            let (mut answering, mut asked) = (Answering::default(), 0);
            for line in text.lines() {
                let line = Json::parse(line)?;
                let again = Json::parse(&answering.answered(line.object().cloned().ok_or("no object")?)?)?;
                assert!(crate::visits::alike(&line, &again), "{}\nis now\n{}", line.written(), again.written());
                asked += 1;
            }
            assert!(asked > least, "{asked}");
        }
        Ok(())
    }

    #[test]
    fn an_answer_that_is_not_complete_is_refused() -> Result<(), String> {
        let object = |text: &str| Json::parse(text)?.object().cloned().ok_or_else(|| text.to_owned());
        let (nothing, one) = (Object::new(), [object(r#"{"seen": 1, "rows": []}"#)?]);
        let named = |of: &str, gave: &str, told: &[Object]| Ok::<_, String>(missing(of, &object(gave)?, &[], told).is_some());
        for gave in [r#"{"out": [[0, true], [1, false]], "open": null}"#, r#"{"out": [], "open": 1}"#, r#"{"found": [1]}"#] {
            assert!(named("visits", gave, &one)?, "{gave}");
        }
        assert!(named("looks", r#"{"out": 1}"#, &one)? && named("looks", r#"{"out": 0}"#, &[])?);
        assert!(!named("visits", r#"{"out": [[0, false]], "open": 0}"#, &one)? && !named("visits", r#"{"out": [], "open": null}"#, &[])?);
        assert!(!named("visits", r#"{"found": [["Opal", null, "Etc", 5.0, 9, null]]}"#, &one)?); // sales, and no numbers
        assert!(named("listed", "{}", &[])? && !named("listed", "{}", &one)? && named("under", "{}", &one)? && !named("under", "{}", &[])?);
        // What was said before is said again
        let fewer = [object(r#"{"seen": 2}"#)?];
        for of in ["visits", "looks", "listed", "checks"] {
            assert!(missing(of, &nothing, &one, &fewer).is_some_and(|why| why.contains("rows")) && missing(of, &nothing, &one, &[]).is_some());
            assert!(missing(of, &nothing, &fewer, &one).is_none());
        }
        Ok(())
    }

    #[test]
    fn a_seed_makes_the_same_questions_again_and_as_many_as_are_asked_for() -> Result<(), String> {
        for ask in [listed, checks::questions, hovers::questions, visits::questions, written::questions] {
            let (one, other) = (ask(5, 1000)?, ask(6, 1000)?);
            assert!(one == ask(5, 1000)? && one != other);
            let answers = |text: &str| text.lines().filter(|line| line.contains("\"then\"") || line.contains("\"answer\"")).count();
            assert_eq!((answers(&one), answers(&other)), (1000, 1000));
        }
        Ok(())
    }
}
