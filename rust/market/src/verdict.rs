//! The verdict on a scrolled piece of equipment's asking price: what it would cost on average to buy a clean one and scroll it to the same stats
//! (`scrolling::cost`), and how far the asking price is from that. Follows the first part of `verdict.py`; `pairing` has the rest, which decides which shop row a
//! description is under.
//!
//! Nothing here knows shops, rows or sellers: the caller gives the item's description and two functions for prices, so the command (`leafpeek price`) and the
//! overlay use it alike.
//!
//! **The figure** is the cost from a clean item of exactly standard stats: each stat's scrolled amount is what the description shows as added, or 0 when that is
//! below 0. **The range**, shown as information only and never judged against, rests on an assumption, the game's long-known drop rule: a stat whose standard is
//! S > 0 can differ on a clean item by up to R = min(ceil(S / 10), 5) either way, and one whose standard is 0 never shows on a clean item.

use std::collections::BTreeSet;

use reader::tables::equipment::{self, Equipment, Scroll};
use reader::tables::items;
use types::ui::format::number_text;

use crate::db::Answer;
use crate::groups::{LEFT_OUT, variation};
use crate::prices::{MarketValue, percent};
use crate::scrolling::{Choice, Cost, Made, cost, reachable};

const NOT_IN_TABLE: &str = "it is not in the equipment table";
const SEVERAL: &str = "several items have this name";
const NO_MATCH: &str = "its stats don't match the item table";
const NO_SLOTS: &str = "its slots are not known";
const UNKNOWN_SCROLLS: &str = "can't be made from a clean one with known scrolls";
const NOT_STANDARD: &str = "can't be made from a clean one of standard stats";
const NO_SCROLL_WORKED: &str = "it shows (+0), but its stats are beyond what a clean one can have";
const SHARED_NAME: &str = "can't be priced, since several items share its name";

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Judgement {
    /// A bad deal.
    More,
    Less,
    About,
}

/// A price that was looked up, and whether it was counted.
pub type Used = (String, Option<MarketValue>, bool);

#[derive(Debug, Clone, PartialEq)]
pub struct Priced {
    /// From a clean one of standard stats.
    pub figure: Cost,
    /// From a clean one that rolled R more on each wanted stat.
    pub lucky: Made,
    /// R less.
    pub unlucky: Made,
    pub clean: MarketValue,
    pub asking: Option<f64>,
    pub percent: Option<i64>,
    /// None without an asking price.
    pub judgement: Option<Judgement>,
    /// A Chaos scroll had no price and was left out, which can only raise the figure.
    pub chaos_left_out: bool,
    /// The figure's target: each stat to add, and how much.
    pub wanted: Vec<(String, i64)>,
    /// The targets of the lucky and the unlucky end, in the order of `wanted`.
    pub ends: (Vec<i64>, Vec<i64>),
    pub used: Vec<Used>,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Verdict {
    Priced(Box<Priced>),
    /// The needed prices not seen in the days that count, sorted.
    Missing {
        names: Vec<String>,
        used: Vec<Used>,
    },
    CannotMake {
        why: &'static str,
        /// The lucky end, as information, when it can be made.
        lucky: Option<Cost>,
    },
    TooMany,
    Unmatched(&'static str),
    Clean,
}

/// What of a stat was scrolled: for the figure, and for the lucky and unlucky ends of the range.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Scrolled {
    pub figure: i64,
    pub lucky: i64,
    pub unlucky: i64,
}

/// The scrolled amount of one stat. One that no scroll can add has 0 in each, and must lie within the variation; beyond it, None: the item can't come from a clean
/// one and the known scrolls.
pub fn scrolled(added: i64, standard: i64, scrollable: bool) -> Option<Scrolled> {
    let r = variation(standard);
    if !scrollable {
        return (-r..=r).contains(&added).then_some(Scrolled { figure: 0, lucky: 0, unlucky: 0 });
    }
    Some(Scrolled { figure: added.max(0), lucky: (added - r).max(0), unlucky: (added + r).max(0) })
}

/// The one piece of equipment that the description names, or why there is none: several records that differ in standard stats, slots or kind are never decided by
/// taking the first.
pub fn item(name: &str, gender: Option<&str>, type_shown: Option<&str>) -> Result<&'static Equipment, &'static str> {
    let mut found = equipment::of(name, gender, equipment::kind_of_type(type_shown));
    let first = found.next().ok_or(NOT_IN_TABLE)?;
    if found.all(|other| first.same_build(other)) { Ok(first) } else { Err(SEVERAL) }
}

/// What a description says of an item.
#[derive(Debug, Clone, Copy)]
pub struct Described<'a> {
    pub name: &'a str,
    pub gender: Option<&'a str>,
    pub type_shown: Option<&'a str>,
    /// Its (+N), or None when it is not known (the command): then only an item with nothing to scroll is clean.
    pub improved: Option<i64>,
    /// Each with its total and what was added.
    pub stats: &'a [(String, i64, i64)],
    pub enhancements: i64,
    /// The piece of equipment, when the caller has decided it (the command's `--id`).
    pub record: Option<&'static Equipment>,
}

/// From so many percent below, and above, the cost to make a price is less, and more.
#[derive(Debug, Clone, Copy)]
pub struct Limits {
    pub good: i64,
    pub bad: i64,
}

fn of(stats: &[(&str, i64)], name: &str) -> i64 {
    stats.iter().find(|(stat, _)| *stat == name).map_or(0, |(_, number)| *number)
}

/// The verdict on one item. `scroll_price` and `clean_price` give an item's price by name, or None when it has not been seen (the plugin leaves the hovered
/// shop's seller out; the command does not).
pub fn judge(
    one: Described,
    asking: Option<f64>,
    scroll_price: impl Fn(&str) -> Answer<Option<MarketValue>>,
    clean_price: impl Fn(&str) -> Answer<Option<MarketValue>>,
    limits: Limits,
) -> Answer<Verdict> {
    let found = match one.record.map_or_else(|| item(one.name, one.gender, one.type_shown), Ok) {
        Ok(found) => found,
        Err(why) => return Ok(Verdict::Unmatched(why)),
    };
    let Some(all_slots) = found.slots else { return Ok(Verdict::Unmatched(NO_SLOTS)) };
    let choices = equipment::scrolls_for(found.kind());
    let mut amounts: Vec<(&str, Scrolled)> = Vec::new();
    let (mut beyond, mut within) = (false, true);
    for (stat, total, added) in one.stats.iter().filter(|(stat, _, added)| !(LEFT_OUT.contains(&stat.as_str()) && *added == 0)) {
        let standard = of(found.stats, stat);
        if total - added != standard || (*added > 0 && !equipment::stat_names().contains(&stat.as_str())) {
            return Ok(Verdict::Unmatched(NO_MATCH));
        }
        within &= added.abs() <= variation(standard);
        match scrolled(*added, standard, choices.iter().any(|scroll| scroll.adds.iter().any(|(adds, _)| adds == stat))) {
            None => beyond = true,
            Some(amount) => match amounts.iter_mut().find(|(one, _)| one == stat) {
                Some((_, kept)) => *kept = amount,
                None => amounts.push((stat, amount)),
            },
        }
    }
    let cannot = |why| Ok(Verdict::CannotMake { why, lucky: None });
    if one.improved == Some(0) {
        // No scroll worked: within the variation it is clean, beyond it scrolling can't explain its stats
        return if within { Ok(Verdict::Clean) } else { cannot(NO_SCROLL_WORKED) };
    }
    if beyond {
        return cannot(UNKNOWN_SCROLLS);
    }
    amounts.retain(|(_, amount)| amount.figure > 0);
    if amounts.is_empty() {
        return Ok(Verdict::Clean); // nothing to scroll: every stat is at or below its standard
    }
    if one.enhancements > all_slots {
        return Ok(Verdict::Unmatched(NO_MATCH));
    }
    if items::several(found.name) {
        // A shop row shows only a name, so the clean price could be another item's (Blue Moon, a top and an earring)
        return cannot(SHARED_NAME);
    }
    let slots = all_slots - one.enhancements;
    let target = |which: fn(&Scrolled) -> i64| -> Vec<i64> { amounts.iter().map(|(_, amount)| which(amount)).collect() };
    let (figure_target, ends) = (target(|one| one.figure), (target(|one| one.lucky), target(|one| one.unlucky)));

    let clean = clean_price(found.name)?;
    let stats: Vec<&str> = amounts.iter().map(|(stat, _)| *stat).collect();
    let mut asked = Asked::new(found.name, clean.clone());
    for scroll in choices {
        asked.look_up(scroll, &stats, &scroll_price)?;
    }
    asked.need_chaos(&figure_target, slots);
    let (Some(clean), true) = (clean, asked.missing.is_empty()) else {
        asked.missing.sort();
        return Ok(Verdict::Missing { names: asked.missing, used: asked.used });
    };
    let figure = match cost(clean.price, &asked.choices, &figure_target, slots)? {
        Made::TooMany => return Ok(Verdict::TooMany),
        figure => figure,
    };
    let end = |wanted: &Vec<i64>| if *wanted == figure_target { Ok(figure.clone()) } else { cost(clean.price, &asked.choices, wanted, slots) };
    let lucky = end(&ends.0)?;
    let Made::Cost(cost) = &figure else {
        let lucky = if let Made::Cost(lucky) = lucky { Some(lucky) } else { None };
        return Ok(Verdict::CannotMake { why: NOT_STANDARD, lucky });
    };
    let unlucky = end(&ends.1)?;
    let percent = asking.map(|asking| percent(asking, cost.expected));
    let judgement = percent.map(|percent| match percent {
        _ if percent >= limits.bad => Judgement::More,
        _ if percent <= limits.good => Judgement::Less,
        _ => Judgement::About,
    });
    Ok(Verdict::Priced(Box::new(Priced {
        figure: cost.clone(),
        lucky,
        unlucky,
        clean,
        asking,
        percent,
        judgement,
        chaos_left_out: asked.chaos_left_out,
        wanted: amounts.iter().map(|(stat, amount)| ((*stat).to_owned(), amount.figure)).collect(),
        ends,
        used: asked.used,
    })))
}

/// The prices that a verdict asked for.
struct Asked {
    used: Vec<Used>,
    missing: Vec<String>,
    /// The scrolls that have a price.
    choices: Vec<Choice>,
    /// Every scroll that adds a wanted stat, priced or not, but the Chaos ones with no price.
    usable: Vec<Choice>,
    unpriced_chaos: Vec<Choice>,
    chaos_left_out: bool,
}

impl Asked {
    fn new(name: &str, clean: Option<MarketValue>) -> Self {
        let missing = if clean.is_none() { vec![name.to_owned()] } else { Vec::new() };
        Self { used: vec![(name.to_owned(), clean, true)], missing, choices: Vec::new(), usable: Vec::new(), unpriced_chaos: Vec::new(), chaos_left_out: false }
    }

    fn look_up(&mut self, scroll: &Scroll, stats: &[&str], price: impl Fn(&str) -> Answer<Option<MarketValue>>) -> Answer<()> {
        let adds: Vec<i64> = stats.iter().map(|stat| of(scroll.adds, stat)).collect();
        if adds.iter().all(|add| *add == 0) {
            return Ok(());
        }
        let price = price(scroll.name)?;
        let name = scroll.name.to_owned();
        let choice = Choice { name: name.clone(), price: price.as_ref().map_or(0.0, |price| price.price), success: scroll.success, destroy: scroll.destroy, adds };
        if price.is_none() && scroll.destroy > 0.0 {
            self.chaos_left_out = true;
            self.used.push((name, None, false));
            self.unpriced_chaos.push(choice);
            return Ok(());
        }
        self.usable.push(choice.clone());
        if price.is_none() {
            self.missing.push(name.clone());
        } else {
            self.choices.push(choice);
        }
        self.used.push((name, price, true));
        Ok(())
    }

    /// A Chaos scroll without a price is left out because it can only lower the figure; but when the target can be made only with one, leaving it out would say the
    /// item can't be made. Then its price is missing like any other scroll's, and is named.
    fn need_chaos(&mut self, target: &[i64], slots: i64) {
        let every = [&self.usable[..], &self.unpriced_chaos].concat();
        if self.unpriced_chaos.is_empty() || reachable(&self.usable, target, slots) || !reachable(&every, target, slots) {
            return;
        }
        let needed: BTreeSet<String> = self.unpriced_chaos.iter().map(|choice| choice.name.clone()).collect();
        for (name, _, counted) in &mut self.used {
            *counted |= needed.contains(name);
        }
        self.missing.extend(needed);
    }
}

/// Mesos as the owner writes them: in full below 10,000 ("9,500"), then thousands ("12k", "676k"), then millions to three figures ("2.16M", "4.00M", "12.3M",
/// "123M"), and from 1,000M the millions rounded to whole ones ("1,234M").
pub fn money(n: f64) -> String {
    let n = (n + 0.5).floor();
    if n < 10_000.0 {
        return number_text(n as i64, 0);
    }
    let thousands = (n / 1000.0 + 0.5).floor();
    if thousands < 1000.0 {
        return format!("{thousands}k");
    }
    let m = n / 1_000_000.0;
    for (decimals, scale, below) in [(2, 100.0, 10.0), (1, 10.0, 100.0), (0, 1.0, 1000.0)] {
        let rounded = (m * scale + 0.5).floor() / scale;
        if rounded < below {
            return format!("{rounded:.decimals$}M");
        }
    }
    format!("{}M", number_text((m + 0.5).floor() as i64, 0))
}

pub fn judged(verdict: &Priced) -> String {
    let percent = verdict.percent.unwrap_or(0);
    match verdict.judgement {
        Some(Judgement::More) => format!("{percent}% more than making one: a bad deal"),
        Some(Judgement::Less) => format!("{}% less than making one", -percent),
        _ => "about the cost to make".to_owned(),
    }
}

/// The text broken between words into lines of at most `width` letters (a longer word stands alone).
fn broken(text: &str, width: usize) -> Vec<String> {
    let mut lines: Vec<String> = Vec::new();
    for word in text.split(' ') {
        match lines.last_mut() {
            Some(line) if python::count(line) + 1 + python::count(word) <= width => *line = format!("{line} {word}"),
            _ => lines.push(word.to_owned()),
        }
    }
    lines
}

/// The overlay's lines beside the description, broken to `width` letters; none when nothing is shown.
pub fn lines(verdict: &Verdict, width: usize) -> Vec<String> {
    let texts = match verdict {
        Verdict::Priced(priced) => {
            let first = format!("Cost to make: {} (clean {})", money(priced.figure.expected), money(priced.clean.price));
            std::iter::once(first).chain(priced.asking.map(|asking| format!("Asking {}: {}", money(asking), judged(priced)))).collect()
        }
        Verdict::Missing { names, .. } => {
            vec![format!("Cost to make: no price seen yet for {} item{}", names.len(), if names.len() == 1 { "" } else { "s" })]
        }
        Verdict::CannotMake { why, .. } => vec![format!("Cost to make: {why}")],
        Verdict::TooMany => vec!["Cost to make: too many stats to work out".to_owned()],
        Verdict::Unmatched(_) | Verdict::Clean => Vec::new(),
    };
    texts.iter().flat_map(|text| broken(text, width)).collect()
}

fn end(found: &Made, which: &str) -> String {
    match found {
        Made::Cost(cost) => money(cost.expected),
        Made::Unreachable => format!("an {which} one could not be made"),
        Made::TooMany => "too many stats to work out".to_owned(),
    }
}

/// The range from a lucky to an unlucky clean one, or None when the variation changes nothing.
pub fn range_text(verdict: &Priced) -> Option<String> {
    let figure = Made::Cost(verdict.figure.clone());
    (verdict.lucky != figure || verdict.unlucky != figure).then(|| format!("{} to {}", end(&verdict.lucky, "lucky"), end(&verdict.unlucky, "unlucky")))
}

/// The panel's row, in words; None for a clean item.
pub fn sentence(name: &str, improved: i64, verdict: &Verdict) -> Option<String> {
    let shown = if improved == 0 { name.to_owned() } else { format!("{name} (+{improved})") };
    Some(match verdict {
        Verdict::Priced(priced) => {
            let stats: String = priced.wanted.iter().map(|(stat, amount)| format!(", {stat} +{amount}")).collect();
            let costs = money(priced.figure.expected);
            let mut text = format!("{shown}{stats}: costs {costs} to make from a clean one of standard stats (clean {})", money(priced.clean.price));
            text += &priced.asking.map_or_else(|| ".".to_owned(), |asking| format!("; asking {}, {}.", money(asking), judged(priced)));
            if let Some(spread) = range_text(priced) {
                text += &format!(" From a lucky to an unlucky clean one, if clean stats vary as assumed: {spread}.");
            }
            text + if priced.chaos_left_out { " (Chaos scrolls not counted: no price seen)" } else { "" }
        }
        Verdict::Missing { names, .. } => {
            let listed = match names.as_slice() {
                [one, two, three, more @ ..] if !more.is_empty() => format!("{one}, {two}, {three} and {} more", more.len()),
                [first @ .., last] if !first.is_empty() => format!("{} and {last}", first.join(", ")),
                _ => names.join(", "),
            };
            format!("{shown}: no price seen yet for {listed}.")
        }
        Verdict::CannotMake { why, lucky } => {
            let would = |lucky: &Cost| format!("; from a lucky clean one, if clean stats vary as assumed, it would cost {}", money(lucky.expected));
            format!("{shown}: {why}{}.", lucky.as_ref().map(would).unwrap_or_default())
        }
        Verdict::TooMany => format!("{shown}: too many stats to work out."),
        Verdict::Unmatched(why) => format!("Can't price {name}: {why}"),
        Verdict::Clean => return None,
    })
}
