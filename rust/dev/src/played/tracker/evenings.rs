//! Made-up evenings of the whole plugin: a session from its beginning to its end, with fights, deaths, drops, shops and breaks. Between them they hold every kind
//! of event that the plugin asks for. The core makes each from what the pictures show: the status bar and the lines of the game's messages.

use engine::CaptureReason;
use types::protocol::send;
use types::{GainKind, GainLine, Inventory, Json, Object, Slot, Value};

use super::chance::{COLUMNS, SIGHT, part};
use super::counting::WINDOW;
use super::settings;
use crate::played::Run;
use crate::played::messages::{Bar, Chance, HERO, Shown, Writing, titled};
use crate::played::playing::Of;

const START: f64 = 1_798_000_000.0;
const DATE: &str = "2026-12-22T20:26:40+01:00";
const LATER: &str = "2026-12-23T00:10:02+01:00";
/// How many lines of messages the game has room for, and how much of its strength one loses in a second.
const LINES: usize = 6;
const FADES: f64 = 0.25;
/// A name and its tab.
pub type Drop = (&'static str, &'static str);
const DROPS: [Drop; 6] = [("Leaf", "etc"), ("Tree Branch", "etc"), ("Squishy Liquid", "etc"), ("Red Potion", "use"), ("Orange Potion", "use"), ("Bazlud", "equip")];
/// A map's street and name.
type Place = (&'static str, &'static str);
const MAPS: [Place; 3] = [("Victoria Road", "Henesys"), ("Victoria Road", "Henesys Hunting Ground I"), ("Victoria Road", "Kerning City")];

pub fn map((street, name): Place) -> Value {
    titled(street, name)
}

pub const FIELD: Place = MAPS[1];

pub struct Evening {
    pub writing: Writing,
    pub now: f64,
    /// The character as they are.
    pub hero: Bar,
    pub level: i64,
    pub exp: i64,
    map: Place,
    pub bags: [(&'static str, Vec<(&'static str, i64)>); 3],
    /// The game's messages, the newest first, with when each came.
    lines: Vec<(f64, GainLine)>,
    /// How many rows each of them has beyond the six that are in sight at once, and how many rows the tab in sight is scrolled down.
    pub more_rows: [usize; 3],
    pub row: usize,
    /// The tab in sight.
    pub open: Option<usize>,
    shop: Option<&'static str>,
    pub exp_reads: bool,
    pub level_reads: bool,
    pub scale: i64,
}

impl Evening {
    pub fn new(name: impl Into<String>, web: bool) -> Self {
        let writing = Writing::new(Of::Tracker, name);
        let mut writing = if web { writing.in_a_page() } else { writing };
        writing.beside().date = Some(DATE.to_owned());
        let bags = [("equip", vec![("Bazlud", 1)]), ("use", vec![("Red Potion", 40), ("Orange Potion", 12)]), ("etc", vec![("Leaf", 7)])];
        let (level, exp, lines) = (31, 4_200, Vec::new());
        Self {
            writing,
            now: START,
            hero: HERO,
            level,
            exp,
            map: MAPS[1],
            bags,
            lines,
            more_rows: [0; 3],
            row: 0,
            open: None,
            shop: None,
            exp_reads: true,
            level_reads: true,
            scale: 1,
        }
    }

    /// The next picture, so many seconds after the last.
    pub fn picture(&mut self, after: f64) {
        self.now += after;
        let mut shown = Shown::at(self.now);
        shown.scale = self.scale;
        shown.bar(&Bar { level: self.level_reads.then_some(self.level), exp: self.exp_reads.then_some(self.exp), ..self.hero.clone() });
        shown.map(map(self.map));
        self.lines.retain(|(since, _)| self.now - since < 3.0);
        let line = |(since, line): &(f64, GainLine)| Some(GainLine { strength: 1.0 - FADES * (self.now - since), ..line.clone() });
        let mut lines: Vec<Option<GainLine>> = self.lines.iter().map(line).collect();
        lines.resize(LINES, None);
        shown.set("gain_lines", Value::Gains(lines));
        shown.set("gain_unread", Value::Places(Vec::new()));
        shown.area("gain_lines", (1100, 600, 260, 84), "");
        if let Some((tab, things)) = self.open.and_then(|open| self.bags.get(open)) {
            let thing = |(name, count): &(&str, i64)| Slot { name: Some((*name).to_owned()), count: (*tab != "equip").then_some(*count), ..Slot::default() };
            let mut slots: Vec<Slot> = things.iter().map(thing).collect();
            let rows = self.open.and_then(|open| self.more_rows.get(open)).copied().unwrap_or(0);
            slots.resize(SIGHT + rows * COLUMNS, Slot { empty: true, ..Slot::default() });
            let row = self.row.min(rows);
            let slots = slots.into_iter().skip(row * COLUMNS).take(SIGHT).collect();
            shown.set("inventory", Value::Inventory(Inventory { tab: Some((*tab).into()), slots, mesos: Some(120_000) }));
            shown.set("inventory_part", part(rows, row));
            shown.area("inventory", WINDOW, "");
        }
        if let Some(shop) = self.shop {
            shown.area(shop, (300, 150, 508, 480), "");
        }
        self.writing.picture(shown);
    }

    pub fn pictures(&mut self, many: usize, apart: f64) {
        (0..many).for_each(|_| self.picture(apart));
    }

    /// The game writes a message, which the next picture shows.
    pub fn message(&mut self, kind: GainKind, amount: i64, item: &str, category: &str) {
        let line = GainLine { kind: kind.into(), amount, item: item.to_owned(), category: category.to_owned(), strength: 1.0, drawn: false };
        self.lines.insert(0, (self.now + 0.25, line));
        self.lines.truncate(LINES);
        self.picture(0.25);
    }

    pub fn gains(&mut self, exp: i64) {
        self.exp += exp;
        while self.exp >= self.hero.need {
            (self.exp, self.level) = (self.exp - self.hero.need, self.level + 1);
        }
    }

    /// A monster falls. `bonus`: the party's.
    pub fn fight(&mut self, exp: i64, bonus: bool) {
        self.gains(exp);
        self.hero.mp.0 = (self.hero.mp.0 - 12).max(0);
        self.message(if bonus { GainKind::PartyExp } else { GainKind::Exp }, exp, "", "");
        self.picture(0.25);
    }

    pub fn mesos(&mut self, amount: i64) {
        self.message(GainKind::Mesos, amount, "", "");
    }

    /// A drop is picked up. `told`: whether the game's message was read.
    fn drop(&mut self, (name, tab): Drop, told: bool) {
        if let Some((_, things)) = self.bags.iter_mut().find(|(one, _)| *one == tab) {
            match things.iter_mut().find(|(one, _)| *one == name).filter(|_| tab != "equip") {
                Some((_, count)) => *count += 1,
                None => things.push((name, 1)),
            }
        }
        if told {
            self.message(
                GainKind::Item,
                1,
                name,
                if tab == "equip" {
                    "Equip"
                } else if tab == "use" {
                    "Use"
                } else {
                    "Etc"
                },
            );
        }
    }

    /// Each tab is shown for a moment, and one that needs scrolling to its end.
    pub fn inventory(&mut self) {
        for (tab, rows) in self.more_rows.into_iter().enumerate() {
            self.open = Some(tab);
            self.pictures(4, 0.5);
            if rows > 0 {
                self.row = rows;
                self.pictures(4, 0.5);
                self.row = 0;
            }
        }
        self.open = None;
        self.picture(0.5);
    }

    fn drinks(&mut self) {
        let [_, (_, potions), _] = &mut self.bags;
        if let Some((_, potions)) = potions.first_mut().filter(|(_, potions)| *potions > 1) {
            *potions -= 1;
        }
        self.hero.hp.0 = self.hero.hp.1;
        self.picture(0.5);
    }

    /// The fall is seen first; that it cost more is known a moment later.
    pub fn dies(&mut self) {
        self.hero.hp.0 = 0;
        for lost in [self.hero.need / 20, 1] {
            self.exp = (self.exp - lost).max(0);
            self.pictures(3, 0.25);
        }
        (self.hero.hp.0, self.map) = (50, MAPS[0]);
        self.pictures(2, 1.0);
    }

    pub fn sells(&mut self, shop: &'static str) {
        self.shop = Some(shop);
        self.picture(0.5);
        let [.., (_, things)] = &mut self.bags;
        things.iter_mut().for_each(|(_, count)| *count = 1);
        self.picture(1.0);
        self.shop = None;
        self.picture(1.0);
        self.picture(5.0);
    }

    /// No picture comes for so long, and then the game is there again.
    pub fn without_a_picture(&mut self, seconds: f64, reason: CaptureReason) {
        for after in [1.0, (seconds - 1.0).max(1.0)] {
            self.now += after;
            self.writing.no_picture(self.now, reason);
        }
        self.lines.clear();
        self.pictures(2, 0.5);
    }

    fn click(&mut self, id: &str) {
        self.writing.click(id);
    }

    pub fn starts(&mut self) {
        self.writing.hello(settings(true, 2));
        self.pictures(2, 0.5);
    }

    /// LeafPeek is ended and started again.
    pub fn starts_again(&mut self) {
        self.writing.message(send::goodbye());
        self.starts();
    }

    pub fn lays(&mut self, name: &str, what: impl Into<Json>) {
        self.writing.beside().laid.set(name, what);
    }

    pub fn ends(mut self) -> Run {
        self.writing.message(send::goodbye());
        self.writing.done()
    }
}

/// Every kind of event once at least, in the order in which an evening has them, with a start of LeafPeek in between.
fn with_everything() -> Run {
    let mut one = Evening::new("an evening with every kind of event", false);
    one.starts();
    one.click("Start session");
    one.picture(0.5);
    one.inventory();
    (0..6).for_each(|number| one.fight(90 + number, number % 2 == 1));
    one.mesos(154);
    [DROPS[0], DROPS[1], DROPS[0], DROPS[3]].into_iter().for_each(|drop| one.drop(drop, true));
    one.message(GainKind::Item, 1, "Lwaf", "Etc"); // no item of this name is known
    one.pictures(2, 0.5);
    one.drinks();
    one.dies();
    one.without_a_picture(40.0, CaptureReason::WindowGone);
    one.map = MAPS[1];
    one.fight(120, false);
    one.gains(75); // meanwhile
    one.without_a_picture(12.0, CaptureReason::Minimized);
    one.gains(2 * one.hero.need); // two levels, and nobody knows how much that was
    one.without_a_picture(5.0, CaptureReason::Minimized);
    one.pictures(2, 0.5);
    one.sells("shop");
    one.drop(DROPS[2], false);
    one.inventory();
    one.exp_reads = false;
    one.pictures(4, 1.0);
    (one.exp_reads, one.level_reads) = (true, false);
    one.pictures(8, 1.0);
    one.level_reads = true;
    one.fight(130, false);
    // Nobody is there for more than two minutes
    one.pictures(32, 4.0);
    one.fight(95, false);
    one.click("Pause");
    one.picture(9.0);
    one.click("Resume");
    one.fight(95, false);
    // LeafPeek is started again, and finds what it kept
    one.writing.message(send::goodbye());
    one.writing.beside().date = Some(LATER.to_owned());
    one.now += 600.0;
    one.starts();
    one.click("Resume");
    one.picture(0.5);
    one.fight(200, true);
    one.writing.message(send::settings(settings(false, 5)));
    one.picture(200.0);
    one.drop(DROPS[4], true);
    one.click("End");
    one.picture(0.5);
    one.inventory();
    one.picture(61.0);
    one.click("Clear");
    one.picture(0.5);
    one.ends()
}

/// In a web page at the interface's normal size no inventory is read, and the plugin asks for none; at twice the size it does.
fn in_a_page(scale: i64) -> Run {
    let mut one = Evening::new(format!("an evening in a web page at scale {scale}"), true);
    one.scale = scale;
    one.starts();
    one.click("Start session");
    one.picture(0.5);
    (0..5).for_each(|_| one.fight(90, false));
    one.drop(DROPS[0], true);
    one.picture(1.0);
    if scale == 2 {
        one.click("Not now");
        // Nobody is there for more than two minutes. Once they are back, they are not asked again
        one.pictures(32, 4.0);
        one.fight(90, false);
    } else {
        one.writing.click_on_nothing("Not now");
    }
    one.picture(1.0);
    one.click("End");
    one.picture(61.0);
    one.ends()
}

/// What stands in a file's or a folder's place.
fn folder() -> Json {
    Object::new().with("folder", true).into()
}

/// The session's file cannot be written: the player is told, it is tried again every 10 seconds, and neither Clear nor a new session drops what is not saved.
fn not_saved() -> Run {
    let mut one = Evening::new("a session that cannot be saved", false);
    one.starts();
    one.click("Start session");
    one.fight(90, false);
    one.click("End");
    one.picture(0.5);
    one.lays("sessions.jsonl", folder());
    one.pictures(3, 1.0);
    for clicked in ["Clear", "Start session"] {
        one.click(clicked);
        one.picture(0.5);
    }
    one.pictures(8, 1.5);
    one.lays("sessions.jsonl", Json::Null);
    one.pictures(3, 1.0);
    one.click("Clear"); // it is tried at once
    one.pictures(12, 1.0);
    one.writing.click_on_nothing("Clear");
    one.picture(0.5);
    // The next one is saved at the click that begins another
    one.click("Start session");
    one.fight(80, false);
    one.click("End");
    one.picture(0.5);
    one.lays("sessions.jsonl", folder());
    one.pictures(3, 1.0);
    one.lays("sessions.jsonl", Json::Null);
    one.click("Start session");
    one.fight(70, false);
    one.click("End");
    one.picture(0.5);
    // The next try comes 10 seconds after the last
    one.lays("sessions.jsonl", folder());
    one.picture(60.0);
    one.lays("sessions.jsonl", Json::Null);
    one.pictures(39, 0.25);
    one.pictures(2, 0.25);
    one.click("Start session");
    one.fight(70, false);
    // The copy for a crash cannot be written, then it can
    one.lays("current.json", folder());
    one.pictures(12, 1.0);
    one.lays("current.json", Json::Null);
    one.pictures(12, 1.0);
    // LeafPeek ends while the last session is not in its file
    one.click("End");
    one.lays("sessions.jsonl", folder());
    one.pictures(3, 1.0);
    one.starts_again();
    one.pictures(2, 1.0);
    one.lays("sessions.jsonl", Json::Null);
    one.pictures(12, 1.0);
    one.ends()
}

/// A kept session that cannot be opened, or read, or moved aside. In the first case it must not be written over.
fn not_opened() -> Run {
    let mut one = Evening::new("a kept session that cannot be opened", false);
    one.lays("current.json", folder());
    one.starts();
    one.click("Start session");
    one.pictures(2, 0.5);
    one.fight(90, false);
    one.pictures(12, 1.0);
    one.click("Pause");
    one.picture(0.5);
    one.click("Resume");
    one.fight(60, false);
    one.click("End");
    one.pictures(4, 1.0);
    one.click("Clear");
    one.picture(0.5);
    for damaged in ["{\"started\": ", "[1, 2]"] {
        one.writing.message(send::goodbye());
        one.lays("current.json", damaged);
        one.starts();
        one.picture(0.5);
    }
    one.click("Start session");
    one.fight(50, false);
    one.click("End");
    one.pictures(4, 1.0);
    one.ends()
}

/// Another character logs in, with another inventory. What the first one threw down is no gain for the second, and the tabs are looked at anew.
fn another_character() -> Run {
    let mut one = Evening::new("another character with another inventory", false);
    let second = Bar { name: "Hero B", folded: "HeroB", ..HERO };
    one.starts();
    one.click("Start session");
    one.picture(0.5);
    one.inventory();
    one.drop(DROPS[0], true);
    one.open = Some(2);
    one.pictures(6, 0.5);
    let leaves = |one: &mut Evening, count| {
        let [.., (_, things)] = &mut one.bags;
        things.iter_mut().filter(|(name, _)| *name == "Leaf").for_each(|(_, leaves)| *leaves = count);
    };
    leaves(&mut one, 3); // five lie on the ground
    one.pictures(6, 0.5);
    one.open = None;
    one.pictures(2, 0.5);
    let first = std::mem::replace(&mut one.hero, second);
    let (level, exp) = std::mem::replace(&mut (one.level, one.exp), (18, 900));
    (one.level, one.exp) = (18, 900);
    leaves(&mut one, 1);
    one.pictures(4, 0.5);
    one.open = Some(2);
    one.pictures(6, 0.5);
    leaves(&mut one, 6);
    one.pictures(6, 0.5);
    one.drop(DROPS[1], true);
    one.pictures(6, 0.5);
    one.open = None;
    one.fight(40, false);
    // The first one again, after End, while the inventory is waited for
    one.click("End");
    one.picture(0.5);
    (one.hero, one.level, one.exp) = (first, level, exp);
    one.pictures(4, 0.5);
    one.inventory();
    one.pictures(8, 1.0);
    // And the second one again, when the session is in its file: nobody is asked for anything any more
    one.hero = Bar { name: "Hero B", folded: "HeroB", ..HERO };
    (one.level, one.exp) = (18, 940);
    one.pictures(8, 1.0);
    one.ends()
}

/// A long evening in which things happen by chance.
pub fn long(number: u64) -> Run {
    let (mut chance, mut one) = (Chance(number * 7919 + 17), Evening::new(format!("a long evening by chance {number}"), number % 3 == 0));
    one.scale = 1 + number as i64 % 2;
    one.starts();
    one.click("Start session");
    for _ in 0..240 {
        match chance.below(100) {
            0..=44 => one.fight(60 + chance.below(90) as i64, chance.percent(20)),
            45..=54 => one.mesos(20 + chance.below(300) as i64),
            55..=66 => one.drop(chance.of(&DROPS).unwrap_or(DROPS[0]), chance.percent(85)),
            67..=71 => one.drinks(),
            72 => one.dies(),
            73..=76 => one.inventory(),
            77 => one.sells(if chance.percent(50) { "shop" } else { "player_shop" }),
            78 => one.without_a_picture(5.0 + chance.below(200) as f64, CaptureReason::WindowGone),
            79 => one.without_a_picture(5.0 + chance.below(60) as f64, CaptureReason::Minimized),
            80 => one.map = chance.of(&MAPS).unwrap_or(MAPS[0]),
            81 => one.exp_reads = !one.exp_reads,
            82 => one.level_reads = !one.level_reads,
            83 => {
                let id = chance.of(&["Pause", "Resume", "Resume", "End", "Start session", "Finish", "Clear", "Not now"]).unwrap_or("Pause");
                one.writing.click_on_nothing(id);
            }
            84 => one.picture(125.0),
            85 => one.writing.message(send::settings(settings(chance.percent(70), 1 + chance.below(5) as i64))),
            86 => {
                one.starts_again();
                one.writing.click_if_drawn("Resume");
            }
            _ => one.picture(chance.of(&[0.25, 0.5, 1.0, 3.0, 9.0]).unwrap_or(1.0)),
        }
    }
    one.writing.click_if_drawn("End");
    one.picture(0.5);
    one.picture(61.0);
    one.ends()
}

pub fn runs() -> Vec<Run> {
    let mut runs = vec![with_everything(), in_a_page(1), in_a_page(2), not_saved(), not_opened(), another_character()];
    runs.extend((1..=6).map(long));
    runs
}
