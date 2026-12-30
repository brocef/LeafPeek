//! Made-up evenings of the whole plugin: a session from its beginning to its end, with fights, deaths, drops, shops and breaks. Between them they hold every kind
//! of event that the plugin asks for.

use types::protocol::send;
use types::{Data, Inventory, Map, Slot, Value};

use super::counting::{WINDOW, gained};
use super::settings;
use crate::played::Run;
use crate::played::messages::{Chance, Shown, Writing};
use crate::played::playing::Of;

const START: f64 = 1_798_000_000.0;
const DATE: &str = "2026-12-22T20:26:40+01:00";
const LATER: &str = "2026-12-23T00:10:02+01:00";
const SIZE: [i64; 2] = [1366, 768];
const FULL_HP: i64 = 850;
/// How much EXP a level needs here.
const LEVEL: i64 = 20_000;
/// A name, its tab and its number.
type Drop = (&'static str, &'static str, i64);
const DROPS: [Drop; 6] = [
    ("Leaf", "etc", 4_000_005),
    ("Tree Branch", "etc", 4_000_003),
    ("Squishy Liquid", "etc", 4_000_004),
    ("Red Potion", "use", 2_000_000),
    ("Orange Potion", "use", 2_000_001),
    ("Bazlud", "equip", 1_332_014),
];
/// Its number, name and street, and whether it is a town.
type Place = (i64, &'static str, &'static str, bool);
const MAPS: [Place; 3] =
    [(100_000_000, "Henesys", "Victoria Road", true), (104_040_000, "Henesys Hunting Ground I", "Victoria Road", false), (103_000_000, "Kerning City", "Victoria Road", true)];

struct Evening {
    writing: Writing,
    now: f64,
    exp: i64,
    level: i64,
    hp: i64,
    mp: i64,
    map: Place,
    /// Since the stint began, as the engine counts them.
    gained: i64,
    lost: i64,
    bags: [(&'static str, Vec<(&'static str, i64)>); 3],
    /// The tab in sight.
    open: Option<usize>,
    shop: Option<&'static str>,
    exp_reads: bool,
    level_reads: bool,
    scale: i64,
}

impl Evening {
    fn new(name: impl Into<String>, web: bool) -> Self {
        let writing = Writing::new(Of::Tracker, name);
        let mut writing = if web { writing.in_a_page() } else { writing };
        writing.beside().date = Some(DATE.to_owned());
        let bags = [("equip", vec![("Bazlud", 1)]), ("use", vec![("Red Potion", 40), ("Orange Potion", 12)]), ("etc", vec![("Leaf", 7)])];
        let (exp, level, hp, mp) = (4_200, 31, FULL_HP, 300);
        Self { writing, now: START, exp, level, hp, mp, map: MAPS[1], gained: 0, lost: 0, bags, open: None, shop: None, exp_reads: true, level_reads: true, scale: 1 }
    }

    /// The next picture, so many seconds after the last.
    fn picture(&mut self, after: f64) {
        self.now += after;
        let mut shown = Shown::at(self.now);
        shown.scale = self.scale;
        let before = self.now - 4.0;
        if self.level_reads {
            shown.set("level", Value::Whole(self.level));
        } else {
            shown.keep("level", Value::Whole(self.level), before);
        }
        let percent = (self.exp * 10_000 / LEVEL) as f64 / 100.0;
        if self.exp_reads {
            shown.set("exp", Value::Whole(self.exp));
            shown.set("exp_percent", Value::Fraction(percent));
        } else {
            shown.keep("exp", Value::Whole(self.exp), before);
            shown.keep("exp_percent", Value::Fraction(percent), before);
        }
        for (name, value) in [("hp", self.hp), ("hp_max", FULL_HP), ("mp", self.mp), ("mp_max", 300)] {
            shown.set(name, Value::Whole(value));
        }
        shown.set("character_name", Value::Text("Hero A".to_owned()));
        let (id, name, street, town) = self.map;
        shown.set("map", Value::Map(Map { id, name: name.to_owned(), street: street.to_owned(), region: "Victoria Island".to_owned(), town }));
        shown.area("level_badge", (22, 734, 40, 14), if self.level_reads { "" } else { "unreadable" });
        shown.area("exp_text", (560, 754, 150, 10), if self.exp_reads { "" } else { "covered" });
        if let Some((tab, things)) = self.open.and_then(|open| self.bags.get(open)) {
            let thing = |(name, count): &(&str, i64)| Slot { name: Some((*name).to_owned()), count: (*tab != "equip").then_some(*count), ..Slot::default() };
            let mut slots: Vec<Slot> = things.iter().map(thing).collect();
            slots.resize(30, Slot { empty: true, ..Slot::default() });
            shown.set("inventory", Value::Inventory(Inventory { tab: Some((*tab).into()), slots, mesos: Some(120_000) }));
            shown.set("inventory_part", Value::Text("whole".to_owned()));
            shown.area("inventory", WINDOW, "");
        }
        if let Some(shop) = self.shop {
            shown.area(shop, (300, 150, 508, 480), "");
        }
        self.writing.picture(shown);
    }

    /// Time passes without a picture: the host still draws.
    fn no_picture(&mut self, after: f64) {
        self.now += after;
        let mut shown = Shown::at(self.now);
        (shown.picture_time, shown.new_picture_time) = (None, None);
        for (name, value) in [("level", self.level), ("exp", self.exp)] {
            shown.keep(name, Value::Whole(value), self.now - after - 1.0);
        }
        self.writing.picture(shown);
    }

    fn event(&mut self, kind: &'static str, data: Vec<(&'static str, Data)>) {
        self.writing.event(kind, self.now, data);
    }

    fn progress(&mut self, amount: Option<i64>, across_gap: bool) {
        self.gained += amount.unwrap_or(0).max(0);
        self.lost -= amount.unwrap_or(0).min(0);
        let (gained, lost) = (self.gained, self.lost);
        let reason: Option<String> = None;
        let mut data = vec![("amount", amount.into()), ("estimated", false.into()), ("reason", reason.into()), ("across_gap", across_gap.into())];
        data.extend([("gained", gained.into()), ("lost", lost.into()), ("net", (gained - lost).into())]);
        self.event("exp_progress", data);
    }

    /// A monster falls. `bonus`: the party's.
    fn fight(&mut self, exp: i64, bonus: bool) {
        self.exp += exp;
        if self.exp >= LEVEL {
            (self.exp, self.level) = (self.exp - LEVEL, self.level + 1);
        }
        self.mp = (self.mp - 12).max(0);
        self.picture(0.5);
        self.event("exp_received", vec![("amount", exp.into()), ("party_bonus", bonus.into())]);
        self.progress(Some(exp), false);
    }

    fn mesos(&mut self, amount: i64) {
        self.event("mesos_gained", vec![("amount", amount.into())]);
    }

    /// A drop is picked up. `told`: whether the game's message was read.
    fn drop(&mut self, (name, tab, id): Drop, told: bool) {
        if let Some((_, things)) = self.bags.iter_mut().find(|(one, _)| *one == tab) {
            match things.iter_mut().find(|(one, _)| *one == name).filter(|_| tab != "equip") {
                Some((_, count)) => *count += 1,
                None => things.push((name, 1)),
            }
        }
        if told {
            let mut data = gained(name, 1, tab);
            data.retain(|(name, _)| !name.starts_with("id"));
            data.extend([("id", Some(id).into()), ("ids", vec![id].into())]);
            self.event("item_gained", data);
        }
    }

    /// Each tab is shown for a moment.
    fn inventory(&mut self) {
        for tab in 0..self.bags.len() {
            self.open = Some(tab);
            (0..4).for_each(|_| self.picture(0.5));
        }
        self.open = None;
        self.picture(0.5);
    }

    fn drinks(&mut self) {
        if let Some((_, potions)) = self.bags[1].1.first_mut().filter(|(_, potions)| *potions > 1) {
            *potions -= 1;
        }
        self.hp = FULL_HP;
        self.picture(0.5);
    }

    /// The fall is seen first; what it cost is known a moment later.
    fn dies(&mut self) {
        let lost = LEVEL / 20;
        (self.hp, self.exp) = (0, (self.exp - lost).max(0));
        self.picture(0.25);
        self.progress(Some(-lost), false);
        self.event("died", vec![("exp_lost", Some(lost).into()), ("across_gap", false.into())]);
        self.picture(1.0);
        self.event("death_updated", vec![("exp_lost", (lost + 1).into())]);
        (self.hp, self.map) = (50, MAPS[0]);
        self.picture(2.0);
    }

    fn sells(&mut self, shop: &'static str) {
        self.shop = Some(shop);
        self.picture(0.5);
        for (_, count) in &mut self.bags[2].1 {
            *count = 1;
        }
        self.picture(1.0);
        self.shop = None;
        self.picture(1.0);
        self.picture(5.0);
    }

    /// The game is out of sight and comes back.
    fn away_from_the_game(&mut self, seconds: f64) {
        self.event("game_window_lost", Vec::new());
        self.no_picture(1.0);
        self.no_picture(seconds);
        self.event("game_window_found", vec![("size", SIZE.to_vec().into())]);
        self.picture(0.5);
    }

    fn capture_pauses(&mut self, seconds: f64) {
        self.event("capture_paused", vec![("reason", "minimized".into())]);
        self.no_picture(1.0);
        self.no_picture(seconds - 1.0);
        self.event("capture_resumed", vec![("reason", "minimized".into()), ("length", seconds.into())]);
        self.picture(0.5);
    }

    fn starts(&mut self) {
        self.writing.hello(settings(true, 2));
        self.event("game_window_found", vec![("size", SIZE.to_vec().into())]);
        self.event("stint_started", vec![("size", SIZE.to_vec().into())]);
        self.picture(0.5);
    }

    fn ends(mut self) -> Run {
        self.writing.message(send::goodbye());
        self.writing.done()
    }
}

/// Every kind of event once at least, in the order in which an evening has them, with a start of LeafPeek in between.
fn with_everything() -> Run {
    let mut one = Evening::new("an evening with every kind of event", false);
    one.starts();
    one.writing.click("Start session");
    one.picture(0.5);
    one.inventory();
    (0..6).for_each(|number| one.fight(90 + number, number % 2 == 1));
    one.mesos(154);
    [DROPS[0], DROPS[1], DROPS[0], DROPS[3]].into_iter().for_each(|drop| one.drop(drop, true));
    one.event("item_not_in_table", vec![("item", "Lwaf".into()), ("count", 1.into()), ("category", "Etc".into())]);
    one.picture(0.5);
    one.drinks();
    one.dies();
    one.away_from_the_game(40.0);
    one.map = MAPS[1];
    one.fight(120, false);
    one.capture_pauses(12.0);
    one.progress(Some(75), true); // what was gained meanwhile
    one.progress(None, true); // a level-up of which nobody knows how much it was
    one.sells("shop");
    one.drop(DROPS[2], false);
    one.inventory();
    one.exp_reads = false;
    (0..4).for_each(|_| one.picture(1.0));
    (one.exp_reads, one.level_reads) = (true, false);
    (0..8).for_each(|_| one.picture(1.0));
    one.level_reads = true;
    one.fight(130, false);
    // Nobody is there for more than two minutes
    (0..14).for_each(|_| one.picture(10.0));
    one.fight(95, false);
    one.writing.click("Pause");
    one.picture(30.0);
    one.writing.click("Resume");
    one.fight(95, false);
    // LeafPeek is started again, and finds what it kept
    one.writing.message(send::goodbye());
    one.writing.beside().date = Some(LATER.to_owned());
    one.now += 600.0;
    one.starts();
    one.writing.click("Resume");
    one.picture(0.5);
    one.fight(200, true);
    one.writing.message(send::settings(settings(false, 5)));
    one.picture(200.0);
    one.drop(DROPS[4], true);
    one.writing.click("End");
    one.picture(0.5);
    one.inventory();
    one.writing.click("Finish");
    one.picture(0.5);
    one.picture(61.0);
    one.writing.click("Clear");
    one.picture(0.5);
    one.ends()
}

/// In a web page at the interface's normal size no inventory is read, and the plugin asks for none; at twice the size it does.
fn in_a_page(scale: i64) -> Run {
    let mut one = Evening::new(format!("an evening in a web page at scale {scale}"), true);
    one.scale = scale;
    one.starts();
    one.writing.click("Start session");
    one.picture(0.5);
    (0..5).for_each(|_| one.fight(90, false));
    one.drop(DROPS[0], true);
    one.picture(1.0);
    one.writing.click("Not now");
    one.picture(1.0);
    one.writing.click("End");
    one.picture(61.0);
    one.ends()
}

/// A long evening in which things happen by chance.
fn long(number: u64) -> Run {
    let (mut chance, mut one) = (Chance(number * 7919 + 17), Evening::new(format!("a long evening by chance {number}"), number % 3 == 0));
    one.scale = 1 + number as i64 % 2;
    one.starts();
    one.writing.click("Start session");
    for _ in 0..240 {
        match chance.below(100) {
            0..=44 => one.fight(60 + chance.below(90) as i64, chance.percent(20)),
            45..=54 => one.mesos(20 + chance.below(300) as i64),
            55..=66 => one.drop(chance.of(&DROPS).unwrap_or(DROPS[0]), chance.percent(85)),
            67..=71 => one.drinks(),
            72 => one.dies(),
            73..=76 => one.inventory(),
            77 => one.sells(if chance.percent(50) { "shop" } else { "player_shop" }),
            78 => one.away_from_the_game(5.0 + chance.below(200) as f64),
            79 => one.capture_pauses(5.0 + chance.below(60) as f64),
            80 => one.map = chance.of(&MAPS).unwrap_or(MAPS[0]),
            81 => one.exp_reads = !one.exp_reads,
            82 => one.level_reads = !one.level_reads,
            83 => {
                let id = chance.of(&["Pause", "Resume", "Resume", "End", "Start session", "Finish", "Clear", "Not now"]).unwrap_or("Pause");
                one.writing.click(id);
            }
            84 => one.picture(125.0),
            85 => one.writing.message(send::settings(settings(chance.percent(70), 1 + chance.below(5) as i64))),
            86 => {
                one.writing.message(send::goodbye());
                one.starts();
                one.writing.click("Resume");
            }
            _ => one.picture(chance.of(&[0.25, 0.5, 1.0, 3.0, 20.0]).unwrap_or(1.0)),
        }
    }
    one.writing.click("End");
    one.picture(0.5);
    one.picture(61.0);
    one.ends()
}

pub fn runs() -> Vec<Run> {
    let mut runs = vec![with_everything(), in_a_page(1), in_a_page(2)];
    runs.extend((1..=6).map(long));
    runs
}
