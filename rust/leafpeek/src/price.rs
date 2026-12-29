//! `leafpeek price`: what a scrolled piece of equipment would cost on average to make from a clean one, from the Market Analyzer's own scans, and how an
//! asking price compares. Follows `leafpeek/tools/price.py`.
//!
//! It reads the Market Analyzer's database and changes nothing in its folder. The exit code is 0 with a figure; 1 when a price is missing, the item cannot be
//! made or there are too many stats; and 2 for a word that it does not know or cannot use, or no database that it can read.

use std::path::{Path, PathBuf};
use std::rc::Rc;

use market::groups::variation;
use market::prices;
use market::scrolling::Made;
use market::shops::LeftOut;
use market::store::{Closed, Outside, Store};
use market::verdict::{Described, Limits, Used, Verdict, judge, judged, money, range_text};
use python::json::repr_text;
use reader::tables::equipment::{self, Equipment};
use types::ui::format::exact_price;

use crate::arguments::Given;
use crate::around::{Around, Done, Ended, Print};

const DATABASE: &str = "plugin-data/market_analyzer/scans.sqlite3";
/// The short forms of the stats, with the description's names.
const SHORT: [(&str, &str); 14] = [
    ("STR", "STR"),
    ("DEX", "DEX"),
    ("INT", "INT"),
    ("LUK", "LUK"),
    ("HP", "MaxHP"),
    ("MP", "MaxMP"),
    ("WATT", "Weapon Attack"),
    ("MATT", "Magic Attack"),
    ("WDEF", "Weapon Def."),
    ("MDEF", "Magic Def."),
    ("ACC", "Accuracy"),
    ("AVOID", "Evasion"),
    ("SPEED", "Speed"),
    ("JUMP", "Jump"),
];
/// Letters of the names' column in the list of prices.
const WIDTH: usize = 42;
/// More than any stat, price or percentage of the game: a larger number is taken for this one, so that nothing overflows.
const MOST: i64 = 1_000_000_000_000_000;

/// What is wrong with the words; it is printed as an answer, not as an error.
type Named<T> = Result<T, String>;

fn number(found: Option<i128>, default: i64) -> i64 {
    found.map_or(default, |found| found.clamp(-i128::from(MOST), MOST.into()) as i64)
}

fn folded(text: &str) -> String {
    python::case_folded(&text.chars().filter(|letter| *letter != '.' && !python::is_space(*letter)).collect::<String>())
}

/// The description's name for a stat given as the description writes it, in any case and with or without spaces and dots, or by its short form.
fn stat_name(text: &str) -> Option<&'static str> {
    let text = folded(text);
    let short = SHORT.iter().find(|(short, _)| folded(short) == text).map(|(_, name)| *name);
    short.or_else(|| equipment::stat_names().iter().copied().find(|name| folded(name) == text))
}

fn stats(given: &[&str]) -> Named<Vec<(&'static str, i64)>> {
    let one = |text: &&str| {
        let (name, added) = text.trim_matches(python::is_space).rsplit_once('+').filter(|(name, added)| !name.is_empty() && !added.is_empty())?;
        if !added.bytes().all(|digit| digit.is_ascii_digit()) {
            return None;
        }
        Some((stat_name(name)?, added.parse().unwrap_or(MOST).min(MOST)))
    };
    let known = |text: &&str| {
        one(text).ok_or_else(|| {
            let names = equipment::stat_names().iter().map(|name| (*name).to_owned());
            let short = SHORT.iter().filter(|(short, name)| short != name).map(|(short, name)| format!("{short} ({name})"));
            format!("unknown stat {}: give STAT+N with STAT one of {}", repr_text(text), names.chain(short).collect::<Vec<_>>().join(", "))
        })
    };
    given.iter().map(known).collect()
}

fn record(name: &str, id: Option<i128>, gender: Option<&str>) -> Named<&'static Equipment> {
    if let Some(id) = id {
        let found = u32::try_from(id).ok().and_then(equipment::by_id).ok_or(format!("no equipment has the ID {id}"))?;
        return if equipment::named(name) == Some(found.name) { Ok(found) } else { Err(format!("the ID {id} is {}, not {name}", found.name)) };
    }
    let name = equipment::named(name).ok_or_else(|| format!("no equipment is named {} in the item table", repr_text(name)))?;
    let records: Vec<_> = equipment::of(name, gender, None).collect();
    let first = records.first().ok_or_else(|| format!("no {} version of {name}", gender.unwrap_or("None")))?;
    if records.iter().all(|other| first.same_build(other)) {
        return Ok(first);
    }
    let shown = |one: &&Equipment| format!("{} (kind {}{})", one.id, one.kind(), one.gender.map(|gender| format!(", {gender}")).unwrap_or_default());
    Err(format!("several items are named {name}, and they differ: {}. Name one with --id.", records.iter().map(shown).collect::<Vec<_>>().join("; ")))
}

/// A whole number of mesos with separators. A half goes to the even one, as in Python.
fn mesos(price: f64) -> String {
    exact_price(price.round_ties_even() as i64)
}

fn standard(record: &Equipment, stat: &str) -> i64 {
    record.stats.iter().find(|(name, _)| *name == stat).map_or(0, |(_, amount)| *amount)
}

fn list_of_prices(record: &Equipment, used: &[Used], days: i64, out: &Print) {
    out.line(format!("Prices, from the Market Analyzer's scans of the last {days} day{}:", if days == 1 { "" } else { "s" }));
    for (name, price, counted) in used {
        let label = if name == record.name { format!("{name} (clean)") } else { name.clone() };
        let price = match price {
            None if *counted => "no price seen".to_owned(),
            None => "no price seen (not counted)".to_owned(),
            Some(found) => format!("{:>10}  {}", mesos(found.price), found.how),
        };
        out.line(format!("  {label:WIDTH$}{price}"));
    }
}

/// Prints the verdict and gives the exit code. `world`: the one its prices are of, where that has to be said.
fn report(record: &Equipment, found: &Verdict, days: i64, world: Option<&str>, out: &Print) -> i32 {
    let gender = record.gender.map(|gender| format!(" ({gender})")).unwrap_or_default();
    let mut own: Vec<_> = record.stats.to_vec();
    own.sort_unstable();
    let own = own.iter().map(|(stat, amount)| format!("{stat} {amount}")).collect::<Vec<_>>().join(", ");
    let own = if own.is_empty() { "none" } else { &own };
    out.line(format!("{}{gender}: {} slots; standard {own}", record.name, record.slots.unwrap_or_default()));
    let of_world = || {
        if let Some(world) = world {
            out.line(format!("World: {world}, the last one known (each world has its own prices)"));
        }
    };
    let priced = match found {
        Verdict::Unmatched(why) => {
            out.line(format!("Can't price {}: {why}", record.name));
            return 2;
        }
        Verdict::Clean => {
            out.line("Nothing to scroll: every stat given is within what a clean one can have.");
            return 1;
        }
        Verdict::Missing { names, used } => {
            of_world();
            list_of_prices(record, used, days, out);
            out.line("No price seen yet for:");
            names.iter().for_each(|name| out.line(format!("  {name}")));
            return 1;
        }
        Verdict::CannotMake { why, lucky } => {
            of_world();
            out.line(format!("It {why}."));
            if let Some(lucky) = lucky {
                out.line(format!("From a lucky clean one, if clean stats vary as assumed: {} ({})", money(lucky.expected), mesos(lucky.expected)));
            }
            return 1;
        }
        Verdict::TooMany => {
            out.line("Too many stats to work out.");
            return 1;
        }
        Verdict::Priced(priced) => priced,
    };
    let wanted = priced.wanted.iter().map(|(stat, amount)| format!("{stat} +{amount}")).collect::<Vec<_>>().join(", ");
    out.line(format!("Wanted from scrolls, from a clean one of standard stats: {wanted}"));
    of_world();
    list_of_prices(record, &priced.used, days, out);
    let figure = priced.figure.expected;
    out.line(format!("Cost to make from a clean one of standard stats: {} ({})", money(figure), mesos(figure)));
    out.line(format!("First scroll to use: {}", priced.figure.first.as_deref().unwrap_or("None")));
    if let Some(asking) = priced.asking {
        out.line(format!("Asking {}: {}.", mesos(asking), judged(priced)));
    }
    if let Some(spread) = range_text(priced) {
        let full = [&priced.lucky, &priced.unlucky].map(|end| if let Made::Cost(cost) = end { mesos(cost.expected) } else { "-".to_owned() });
        let varies = priced.wanted.iter().map(|(stat, _)| (stat, standard(record, stat))).filter(|(_, amount)| *amount > 0);
        let varies: Vec<_> = varies.map(|(stat, amount)| format!("{} {stat}", variation(amount))).collect();
        let varies = if varies.is_empty() { "no wanted stat varies".to_owned() } else { varies.join(" and ") + " either way" };
        out.line(format!("If clean stats vary as assumed (up to {varies}), from a lucky to an unlucky clean one: {spread}"));
        out.line(format!("({})", full.join(" to ")));
    }
    if priced.chaos_left_out {
        out.line("Chaos scrolls not counted: no price seen.");
    }
    0
}

fn why_closed(closed: &Closed, path: &Path) -> String {
    match closed {
        Closed::Missing(_) => format!("No database: the Market Analyzer has not recorded anything at {}", path.display()),
        Closed::NeedsRecovery(_) => "The Market Analyzer's database needs LeafPeek to open it once after a crash; start LeafPeek, or try again while it runs".to_owned(),
        Closed::NotRollbackMode(_) => "The Market Analyzer's database is in a mode this command does not read (WAL); LeafPeek did not make it so".to_owned(),
        Closed::Damaged(_) => "The Market Analyzer's database is damaged; LeafPeek moves it aside when it next starts".to_owned(),
        Closed::Unreadable(why) => format!("The Market Analyzer's database at {} could not be read: {why}", path.display()),
        Closed::Refused(why) => format!("The Market Analyzer's database at {} could not be read: {why}", path.display()),
    }
}

/// The item, its wanted stats, the slots left, and from when a price is a good or a bad deal.
type Asked = (&'static Equipment, Vec<(&'static str, i64)>, i64, Limits);

/// What can be told from the words alone.
fn asked(given: &Given) -> Named<Asked> {
    let stats = stats(&given.texts("stats").unwrap_or_default())?;
    let limits = Limits { good: number(given.whole("good"), -10), bad: number(given.whole("bad"), 10) };
    if limits.good >= limits.bad {
        return Err(format!("--good ({}) must be below --bad ({})", limits.good, limits.bad));
    }
    let record = record(given.text("name").unwrap_or_default(), given.whole("id"), given.text("gender"))?;
    let slots = record.slots.ok_or_else(|| format!("{}: its slots are not known", record.name))?;
    let left = number(given.whole("slots_left"), 0);
    if (0..=slots).contains(&left) { Ok((record, stats, left, limits)) } else { Err(format!("--slots-left must be from 0 to {slots}")) }
}

pub fn run(given: &Given, around: &Around) -> Done {
    let (record, stats, left, limits) = match asked(given) {
        Ok(asked) => asked,
        Err(why) => {
            around.out.line(why);
            return Ok(2);
        }
    };
    let folder = match given.text("data") {
        Some(folder) => PathBuf::from(folder),
        None => around.data_folder(false)?,
    };
    let (path, now) = (folder.join(DATABASE), (around.now)().seconds);
    let store = match Store::read_only(&path, Outside::new(Rc::new(move || now), around.shelf.files.clone())) {
        Ok(store) => store,
        Err(closed) => {
            around.out.line(why_closed(&closed, &path));
            return Ok(2);
        }
    };
    let failed = |trouble: market::db::Trouble| Ended(format!("The Market Analyzer's database at {} could not be read: {trouble}", path.display()));
    let days = number(given.whole("days"), 7);
    let world = store.newest_world().map_err(failed)?; // each has its own market, and the last shop seen says best on which the player is
    let named = if store.worlds().map_err(failed)?.len() > 1 { world.as_deref() } else { None }; // with one market there is nothing to tell apart
    let wanted: Vec<_> = stats.iter().map(|(stat, added)| ((*stat).to_owned(), standard(record, stat) + added, *added)).collect();
    let described = Described { name: record.name, gender: record.gender, type_shown: None, improved: None, stats: &wanted, enhancements: left, record: Some(record) };
    let found = judge(
        described,
        given.whole("asking").map(|asking| number(Some(asking), 0) as f64),
        |name| Ok(prices::values(&store, name, now, &LeftOut::default(), days, world.as_deref())?.listed),
        |name| prices::low(&store, name, now, &LeftOut::default(), days, world.as_deref()),
        limits,
    );
    Ok(report(record, &found.map_err(failed)?, days, named, &around.out))
}
