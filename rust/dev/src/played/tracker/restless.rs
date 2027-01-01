//! Restless evenings by chance, of which the book has none: many short sessions, clicks in the very pictures of a gain and while no picture comes, two characters whose tabs are of other sizes, tabs that need scrolling,
//! things whose name stands in two tabs, what is thrown down and picked up again, and sessions that old versions kept. After what a reviewer's evenings showed on 1 January 2027.

use engine::CaptureReason;
use types::protocol::send;
use types::{GainKind, Json, Object};

use super::chance::{COLUMNS, SIGHT};
use super::evenings::{Drop, Evening};
use super::settings;
use crate::played::Run;
use crate::played::messages::{Bar, Chance, HERO};

const DROPS: [Drop; 12] = [
    ("Leaf", "etc"),
    ("Leaf", "equip"),
    ("Maplemas Wreath", "setup"),
    ("Maplemas Wreath", "equip"),
    ("Oak Window", "setup"),
    ("Inkwell's Blessing", "cash"),
    ("Inkwell's Blessing", "use"),
    ("Red Potion", "use"),
    ("Tree Branch", "etc"),
    ("Squishy Liquid", "etc"),
    ("Bazlud", "equip"),
    ("Moon Bunny's Rice Cake", "use"),
];
/// What fills a tab, so that its top and its end have enough names in common to be joined.
const FILLING: [&str; 14] = [
    "Blue Snail Shell",
    "Snail Shell",
    "Red Snail Shell",
    "Orange Mushroom Cap",
    "Blue Mushroom Cap",
    "Pig's Ribbon",
    "Horny Mushroom Cap",
    "Octopus Leg",
    "Curse Eye Tail",
    "Firewood",
    "Stiff Feather",
    "Jr. Necki Skin",
    "Solid Horn",
    "Lizard's Scale",
];
/// Seconds near the limits of the Tracker's rules: two minutes without a sign of the player, five in which the inventory is asked for, and one for the look after End.
const LONG: [f64; 6] = [59.0, 61.0, 119.0, 121.0, 300.0, 301.0];

/// All that is another one's when another character logs in.
struct Other {
    hero: Bar,
    level: i64,
    exp: i64,
    bags: [(&'static str, Vec<(&'static str, i64)>); 3],
    more_rows: [usize; 3],
}

impl Other {
    fn swaps_with(&mut self, one: &mut Evening) {
        std::mem::swap(&mut self.hero, &mut one.hero);
        std::mem::swap(&mut self.level, &mut one.level);
        std::mem::swap(&mut self.exp, &mut one.exp);
        std::mem::swap(&mut self.bags, &mut one.bags);
        std::mem::swap(&mut self.more_rows, &mut one.more_rows);
    }
}

pub fn restless(number: u64) -> Run {
    let (mut chance, mut one) =
        (Chance(number.wrapping_mul(0x9e37_79b9_7f4a_7c15) ^ 0x77), Evening::new(format!("a restless evening by chance {number}"), number.is_multiple_of(4)));
    one.scale = 1 + chance.below(2) as i64;
    fill(&mut one.bags, &mut one.more_rows, &mut chance);
    let mut other = Other { hero: Bar { name: "Hero B", folded: "HeroB", ..HERO }, level: 18, exp: 900, bags: one.bags.clone(), more_rows: [0; 3] };
    fill(&mut other.bags, &mut other.more_rows, &mut chance);
    if chance.percent(45) {
        let text = kept(&mut chance).written();
        one.lays("current.json", text);
    }
    if chance.percent(20) {
        let line = kept(&mut chance).written().replace("2026-12-20T10", "2026-12-19T10");
        one.lays("sessions.jsonl", line + "\n");
    }
    one.starts();
    // What lies on the ground
    let mut thrown: Option<(Drop, i64)> = None;
    for _ in 0..200 {
        match chance.below(100) {
            0..=15 => one.fight(1 + chance.below(5000) as i64, chance.percent(20)),
            16..=19 => one.mesos(1 + chance.below(3_000_000) as i64),
            20..=31 => {
                let most = if chance.percent(20) { 1500 } else { 2 };
                one.picks_up(chance.of(&DROPS).unwrap_or(("Leaf", "etc")), 1 + chance.below(most) as i64, chance.percent(85));
            }
            32..=34 => one.dies(),
            35..=39 => one.inventory(),
            40..=44 => one.turns(&mut chance),
            45..=46 => one.sells(if chance.percent(50) { "shop" } else { "player_shop" }),
            47 => one.without_a_picture(1.0 + chance.below(200) as f64, CaptureReason::WindowGone),
            48 => one.without_a_picture(1.0 + chance.below(9) as f64, CaptureReason::Minimized),
            49..=50 => one.click_without_a_picture(&mut chance),
            51 => one.exp_reads = !one.exp_reads,
            52 => one.level_reads = !one.level_reads,
            53..=54 => {
                other.swaps_with(&mut one);
                one.pictures(1 + chance.below(5), 0.5);
            }
            55..=63 => one.clicks_around_a_gain(&mut chance),
            64..=70 => one.ends_and_begins(&mut chance),
            71..=73 => {
                one.writing.click_if_drawn("Finish");
                one.pictures(3, 1.0);
                one.writing.click_if_drawn("Start session");
            }
            74 => one.picture(chance.of(&LONG).unwrap_or(59.0)),
            75..=76 => one.writing.message(send::settings(settings(chance.percent(70), 1 + chance.below(5) as i64))),
            77 => {
                one.starts_again();
                one.writing.click_if_drawn("Resume");
            }
            78 => one.scale = 3 - one.scale,
            79..=80 => one.writing.same_picture(one.now + 0.1),
            81 => one.gains(3 * one.hero.need),
            82..=84 => thrown = one.throws_down(&mut chance).or(thrown),
            // Perhaps another character does, whose comparing began anew
            85..=87 => {
                if let Some((thing, count)) = thrown.take() {
                    one.picks_up(thing, count, true);
                    one.pictures(3, 0.5);
                }
            }
            88..=90 => one.begins_with_other_settings(&mut chance),
            _ => one.picture(chance.of(&[0.25, 0.5, 1.0, 3.0, 9.0, 31.0]).unwrap_or(1.0)),
        }
    }
    one.writing.click_if_drawn("End");
    one.picture(0.5);
    one.picture(61.0);
    one.ends()
}

/// Each tab gets some more rows or none, and things in them.
fn fill(bags: &mut [(&'static str, Vec<(&'static str, i64)>); 3], more_rows: &mut [usize; 3], chance: &mut Chance) {
    for ((_, things), rows) in bags.iter_mut().zip(more_rows) {
        *rows = if chance.percent(50) { 1 + chance.below(4) } else { 0 };
        let (first, many) = (chance.below(14), if *rows == 0 { chance.below(6) } else { 8 + chance.below(36) });
        things.extend((0..many).map(|place| (FILLING.get((first + place) % 14).copied().unwrap_or("Firewood"), 1 + chance.below(20) as i64)));
    }
}

/// As old versions wrote one: items without a tab, and seconds below 0 or with a fraction.
fn kept(chance: &mut Chance) -> Json {
    let names = ["Leaf", "Red Potion", "Maplemas Wreath", "Bazlud", "No such thing", "Oak Window", "Squishy Liquid", "Inkwell's Blessing"];
    let item = |place: usize| {
        let mut item = Object::new().with("name", names.get((place * 3) % 8).copied().unwrap_or("Leaf")).with("count", 1 + chance.below(3000) as i64);
        if chance.percent(40) {
            item.set("tab", chance.of(&["etc", "use", "equip", "setup"]).unwrap_or("etc"));
            if chance.percent(60) {
                item.set("used", chance.below(40) as i64);
                item.set("by_messages", chance.below(3000) as i64);
            }
        }
        if chance.percent(50) {
            item.set("game_id", if chance.percent(50) { Json::Null } else { 4_000_000_i64.into() });
        }
        Json::from(item)
    };
    let items: Json = (0..7).map(item).collect();
    let seconds: Json = match chance.below(4) {
        0 => (-5_i64).into(),
        1 => 61.5.into(),
        _ => (chance.below(40_000) as i64).into(),
    };
    let lost = chance.below(3) as i64 * 700;
    let mut kept = Object::new().with("started", "2026-12-20T10:00:00+01:00").with("seconds", seconds).with("exp", 5_000 + lost).with("exp_lost", lost);
    kept.set("mesos", chance.below(9_999_999) as i64);
    kept.set("items", items);
    if chance.percent(30) {
        kept.set("ended", if chance.percent(70) { "2026-12-20T11:00:00+01:00" } else { "" });
    }
    kept.into()
}

impl Evening {
    /// So many at once, of any tab. `told`: whether the game's message was read.
    fn picks_up(&mut self, (name, tab): Drop, count: i64, told: bool) {
        for ((_, things), rows) in self.bags.iter_mut().zip(self.more_rows).filter(|((one, _), _)| *one == tab) {
            let has_room = things.len() < SIGHT + rows * COLUMNS;
            match things.iter_mut().find(|(one, _)| *one == name).filter(|_| tab != "equip") {
                Some((_, its)) => *its += count,
                None if has_room => things.push((name, count)),
                None => {}
            }
        }
        if told {
            let category = match tab {
                "equip" => "Equip",
                "use" => "Use",
                "setup" => "Setup",
                "cash" => "Cash",
                _ => "Etc",
            };
            self.message(GainKind::Item, count, name, category);
        }
    }

    /// The inventory opens, closes, or shows another part of the tab.
    fn turns(&mut self, chance: &mut Chance) {
        match self.open.and_then(|open| self.more_rows.get(open)) {
            Some(rows) if *rows > 0 && chance.percent(60) => self.row = if chance.percent(85) { if self.row == 0 { *rows } else { 0 } } else { chance.below(*rows as u64 + 1) },
            Some(_) if chance.percent(50) => (self.open, self.row) = (None, 0),
            _ => (self.open, self.row) = (Some(chance.below(3)), 0),
        }
        self.pictures(1 + chance.below(4), 0.5);
    }

    /// A whole stack of the tab in sight goes to the ground. Gives what it was.
    fn throws_down(&mut self, chance: &mut Chance) -> Option<(Drop, i64)> {
        self.open.get_or_insert(2);
        self.pictures(3, 0.5);
        let (tab, things) = self.bags.get_mut(self.open?)?;
        if things.is_empty() {
            return None;
        }
        let (name, count) = things.remove(chance.below(things.len() as u64));
        let thrown = ((name, *tab), count);
        self.pictures(3, 0.5);
        Some(thrown)
    }

    fn click_without_a_picture(&mut self, chance: &mut Chance) {
        self.now += 1.0;
        self.writing.no_picture(self.now, CaptureReason::Minimized);
        self.writing.click_if_drawn(chance.of(&["Pause", "Resume", "End", "Start session"]).unwrap_or("Pause"));
        self.now += chance.below(5) as f64;
        self.writing.no_picture(self.now, CaptureReason::Minimized);
        self.now += 1.0;
    }

    fn clicks_around_a_gain(&mut self, chance: &mut Chance) {
        self.gains(1 + chance.below(300) as i64);
        if chance.percent(50) {
            self.picture(0.25);
        }
        for _ in 0..1 + chance.below(2) {
            let id = chance.of(&["Pause", "Resume", "Resume", "End", "Finish", "Not now", "Pause"]).unwrap_or("Pause");
            if chance.percent(80) { self.writing.click_if_drawn(id) } else { self.writing.click_on_nothing(id) }
        }
        self.gains(1 + chance.below(300) as i64);
        self.picture(chance.of(&[0.1, 0.25, 1.9, 2.0, 2.1]).unwrap_or(0.25));
    }

    fn ends_and_begins(&mut self, chance: &mut Chance) {
        self.writing.click_if_drawn("End");
        match chance.below(4) {
            0 => self.inventory(),
            1 => self.fight(77, false),
            2 => self.sells("shop"),
            _ => self.picture(1.0),
        }
        self.writing.click_if_drawn("Finish");
        self.pictures(6, 0.5);
        self.writing.click_if_drawn(if chance.percent(85) { "Start session" } else { "Clear" });
        self.picture(0.25);
    }

    /// The player turns the switch or changes the minutes just after a click on Start, with a silence before and after that. The plugin of the kit may still be saving the session before.
    fn begins_with_other_settings(&mut self, chance: &mut Chance) {
        self.writing.click_if_drawn("End");
        self.writing.click_if_drawn("Finish");
        self.pictures(6, 0.5);
        self.writing.click_if_drawn("Start session");
        for _ in 0..2 + chance.below(3) {
            let apart = chance.of(&[1.0, 2.0, 4.5]).unwrap_or(1.0);
            let silence = chance.of(&[10.0, 59.0, 61.0, 125.0]).unwrap_or(61.0);
            self.pictures((silence / apart) as usize, apart);
            if chance.percent(40) {
                self.fight(1 + chance.below(300) as i64, false);
            }
            self.writing.message(send::settings(settings(chance.percent(70), 1 + chance.below(2) as i64)));
        }
        self.picture(1.0);
    }
}
