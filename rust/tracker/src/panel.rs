//! What the tracker's panel shows. Follows `Tracker.rows` from the figures on, with `_buttons`, `_waiting`, `_asks`, `_items` and `_level_unread`, in
//! `main.py`.

use std::collections::BTreeMap;

use types::Json;
use types::protocol::State;

use crate::kit::{Button, Piece, Row};
use crate::looks::{Seen, seen};
use crate::session::Session;
use crate::texts::{duration, grouped, grouped_whole, in_minutes};
use crate::things::Count;
use crate::tracker::{Action, Tracker};

/// Seconds for which the panel asks for the inventory.
const ASK_FOR: f64 = 300.0;
const RED: &str = "#ff5050";
/// EXP is counted from the EXP and its percentage, without the level (design 7.2). While the level is not read, the EXP still waits at times: below
/// 0.5% at the start of a stint or after a level-up, and while a change is held or the character is checked. The panel says so once the EXP has read
/// without being counted for `WAIT` seconds, since the mouse pointer can rest on the level for a moment. The EXP may go unread for `EXP_GAP` seconds
/// meanwhile.
const WAIT: f64 = 5.0;
const EXP_GAP: f64 = 1.0;
/// The readers' names, as in the state's areas.
const LEVEL_AREA: &str = "level_badge";
const EXP_AREA: &str = "exp_text";
/// It is counted, in one lump if need be, once it can be told again.
const WAITS: &str = "EXP waits: level not read";

const ASKS: &str = "Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell.";
const ASKS_AGAIN: &str = "Show equip, use and etc again, so that new drops are checked";
/// On the card each stands on one line with its button, also in a window of 1,280 pixels and with Windows' own letters.
const ASKS_SHORT: &str = "Show your equip, use and etc tabs, each to its end ";
const ASKS_AGAIN_SHORT: &str = "Show equip, use and etc again, to check new drops ";

/// What the panel found out in the drawing just made, for the card. Finding it out a second time would change what the tracker remembers.
#[derive(Debug, Clone, Default)]
pub struct Found {
    /// The line about the level.
    pub unread: Option<&'static str>,
    /// To show the inventory, in the card's words.
    pub request: Vec<Piece>,
    /// Per hour.
    pub exp: Option<f64>,
    pub mesos: Option<f64>,
    /// Seconds.
    pub to_level: Option<f64>,
}

/// The time without a level.
#[derive(Debug, Clone, Default)]
pub struct Unread {
    /// Since when the level is not read, and when the accepted EXP was read then.
    since: Option<(f64, Option<f64>)>,
    /// The last drawing at which the EXP read.
    exp_read: Option<f64>,
}

fn row(text: impl Into<Piece>) -> Row {
    Row { pieces: vec![text.into()], ..Row::default() }
}

fn red(text: &str) -> Row {
    Row { colour: Some(RED), ..row(text) }
}

fn wrapped(text: String) -> Row {
    Row { wrap: true, ..row(text) }
}

/// "equip, use and etc". Follows `_named`.
fn named(tabs: &[&str]) -> String {
    match tabs {
        [] => String::new(),
        [only] => (*only).to_owned(),
        [first @ .., last] => format!("{} and {last}", first.join(", ")),
    }
}

/// A thing's row, once a tab of the inventory was seen. `in_two_tabs`: another row has the same name. Follows `_said`.
fn said(count: &Count, in_two_tabs: bool) -> String {
    let name = if in_two_tabs && !count.tab.is_empty() { format!("{} ({})", count.name, count.tab) } else { count.name.to_string() };
    let gained = grouped(count.gained);
    if count.checked {
        return format!("{name}: {gained} (checked in your bag)");
    }
    if count.used == 0 {
        return format!("{name}: at least {gained}");
    }
    let gained = if count.gained != 0 { format!("at least {gained} gained, ") } else { String::new() };
    format!("{name}: {gained}at least {} used or gone", grouped(count.used))
}

/// How many things in the inventory have no name, so that nobody can tell how many came. Follows `_nameless`.
fn nameless(session: &Session) -> Option<Row> {
    let found: Vec<(&str, i64)> = session.things.bags.iter().map(|(tab, bag)| (tab, bag.unnamed())).filter(|(_, count)| *count != 0).collect();
    let text = match found.as_slice() {
        [] => return None,
        [(tab, 1)] => format!("{tab}: 1 thing has no name here, so its drops count only from messages"),
        [(tab, count)] => format!("{tab}: {count} things have no name here, so their drops count only from messages"),
        several => {
            let said: Vec<String> = several.iter().map(|(tab, count)| format!("{tab} {count}")).collect();
            format!("Things without a name here: {}. Their drops count only from messages", said.join(", "))
        }
    };
    Some(wrapped(text))
}

/// How many items were gained, and "at least " before it where a tab of the inventory was seen and the count is not sure. Follows `_all_items`.
pub(crate) fn all_items(session: &mut Session) -> (&'static str, i64) {
    if !session.things.looked() {
        return ("", session.things.totals().iter().map(|(_, count)| count).sum());
    }
    let counts = session.things.counts();
    // A tab that was not seen whole at the start may have got more, whose messages were missed.
    let sure = counts.iter().all(|count| count.checked) && session.things.bags.iter().all(|(_, bag)| bag.from_the_start());
    (if sure { "" } else { "at least " }, counts.iter().map(|count| count.gained).sum())
}

/// Once a tab of the inventory was seen, each count says how sure it is. Follows `_items`.
fn items(session: &mut Session) -> Vec<Row> {
    let (at_least, total) = all_items(session);
    let mut rows = vec![row(format!("items                   {at_least}{}", grouped(total)))];
    if !session.things.looked() {
        rows.extend(session.things.most_first().iter().map(|(name, count)| row(format!("{:>5} × {name}", grouped(*count)))));
        return rows;
    }
    let counts = session.things.counts();
    let mut names: BTreeMap<&str, usize> = BTreeMap::new();
    for count in counts.iter() {
        *names.entry(&count.name).or_default() += 1;
    }
    rows.extend(counts.iter().map(|count| wrapped(said(count, names.get(&*count.name).is_some_and(|&rows| rows > 1)))));
    rows.extend(nameless(session));
    rows
}

/// How many seconds until the next level. From the EXP and its percentage, since there is no table of the EXP each level needs yet. Follows `_to_level`.
fn to_level(state: &State, per_hour: Option<f64>) -> Option<f64> {
    let per_hour = per_hour.filter(|rate| *rate != 0.0)?;
    let percent = state.value("exp_percent").and_then(Json::number).filter(|percent| *percent != 0.0)?;
    let exp = state.value("exp").and_then(Json::number)?;
    Some((exp * 100.0 / percent - exp) / per_hour * 3600.0)
}

impl Tracker {
    /// The panel. Follows `rows`.
    pub fn rows(&mut self, state: &State, settings: &types::Object) -> Vec<Row> {
        self.take_in(state, settings);
        let notice = (!self.notice.is_empty()).then(|| red(&self.notice));
        let Some(session) = &self.session else {
            self.found = Found::default();
            return [Row { pieces: self.buttons(), ..Row::default() }].into_iter().chain(notice).collect();
        };
        let running = session.running_since.is_some();
        let (exp, mesos) = session.per_hour(self.now);
        let unread = self.level_unread(state, running);
        let (asks, request) = self.asks(running, state.scale);
        let to_level = to_level(state, exp);
        self.found = Found { unread, request, exp, mesos, to_level };
        let (status, waiting) = (self.status(), self.waiting());
        let buttons = Row { pieces: self.buttons(), ..Row::default() };
        let Some(session) = &mut self.session else { return Vec::new() };
        let per_hour = |rate: Option<f64>| rate.filter(|rate| *rate != 0.0).map_or("-".to_owned(), grouped_whole);
        let lost = if session.lost != 0 { format!("   lost {}", grouped(session.lost)) } else { String::new() };
        let mut rows = vec![buttons];
        rows.extend(asks);
        rows.extend(notice);
        rows.push(row(format!("session {status:8}        {}", duration(session.length(self.now)))));
        rows.extend(waiting.map(|waiting| Row { tone: Some("warning"), ..wrapped(waiting) }));
        rows.push(row(format!("EXP gained              {}{lost}", grouped(session.exp()))));
        rows.extend(unread.map(red));
        rows.push(row(format!("EXP per hour            {}", per_hour(exp))));
        rows.push(row(format!("time to level           {}", to_level.map_or("-".to_owned(), duration))));
        rows.push(row(format!("mesos                   {}", grouped(session.mesos))));
        rows.push(row(format!("mesos per hour          {}", per_hour(mesos))));
        rows.extend(items(session));
        rows
    }

    /// Those of the session as it is now, on the panel and on the card. Follows `_buttons`.
    pub(crate) fn buttons(&self) -> Vec<Piece> {
        let start = Button("Start session", Action::Start);
        match &self.session {
            None => vec![start.into()],
            Some(_) if self.ended => vec![start.into(), Button("Clear", Action::Clear).into()],
            Some(session) => {
                let first = if session.running_since.is_some() { Button("Pause", Action::Pause) } else { Button("Resume", Action::Resume) };
                vec![first.into(), Button("End", Action::End).into()]
            }
        }
    }

    /// What the player reads while the session waits for them; None while it does not. Follows `_waiting`.
    pub(crate) fn waiting(&self) -> Option<String> {
        let session = self.session.as_ref().filter(|session| session.waits())?;
        let away = in_minutes(self.now - session.left_out.since()?);
        Some(format!("You seem to be away. The last {away} do not count. It goes on by itself."))
    }

    /// The line that asks the player to show the inventory, if any, for the panel and in the card's shorter words. Follows `_asks`.
    fn asks(&mut self, running: bool, scale: i64) -> (Vec<Row>, Vec<Piece>) {
        if let Some(tabs) = self.still_waits_for() {
            let once_more = vec![format!("Show {} once more, or click ", named(&tabs)).into(), Button("Finish", Action::Finish).into()];
            return (vec![Row { pieces: once_more.clone(), wrap: true, ..Row::default() }], once_more);
        }
        let nothing = (Vec::new(), Vec::new());
        let (Some(since), Some(session)) = (self.asks_since.filter(|_| running), &self.session) else { return nothing };
        // Inside a web page the pictures come from the browser, and at the interface's normal size no inventory is read there
        // (docs/compatibility.md). The scale is 1 also until it is known.
        if session.things.looks.shop_open(self.now) || self.in_a_web_page() && scale == 1 {
            return nothing;
        }
        let tabs: Vec<(&str, Seen)> = session.things.bags.iter().map(|(tab, bag)| (tab, seen(bag))).collect();
        if self.now - since >= ASK_FOR || tabs.iter().all(|(_, seen)| *seen == Seen::All) {
            self.asks_since = None;
            return nothing;
        }
        let said = tabs.iter().filter_map(|(tab, seen)| match seen {
            Seen::All => Some((*tab).to_owned()),
            Seen::NotItsEnd => Some(format!("{tab} (not its end)")),
            Seen::Part => Some(format!("{tab} (only a part)")),
            Seen::Nothing => None,
        });
        let said: Vec<String> = said.collect();
        let not_now = Piece::from(Button("Not now", Action::NotNow));
        let mut second = Vec::new();
        if !said.is_empty() {
            second.push(format!("seen: {}   ", said.join(", ")).into());
        }
        second.push(not_now.clone());
        let (long, short) = if self.asks_again { (ASKS_AGAIN, ASKS_AGAIN_SHORT) } else { (ASKS, ASKS_SHORT) };
        (vec![wrapped(long.to_owned()), Row { pieces: second, wrap: true, ..Row::default() }], vec![short.into(), not_now])
    }

    /// What to say under EXP gained when the EXP waits because the level is not read, or None. That is so while the EXP reads, the level does not, and
    /// the accepted EXP is not refreshed (it is read anew whenever a change is accepted, with or without a level). Called at every drawing of a session,
    /// so that it starts again. Follows `_level_unread`.
    fn level_unread(&mut self, state: &State, running: bool) -> Option<&'static str> {
        let (exp, level) = (state.areas.get(EXP_AREA), state.areas.get(LEVEL_AREA));
        let exp_reads = exp.is_some_and(|area| area.reason.is_empty());
        if exp_reads {
            self.unread.exp_read = Some(state.time);
        }
        // A picture without the EXP (one bad picture, or the status bar not found at all, so neither area) does not end a stretch for `EXP_GAP`
        // seconds; it cannot begin one.
        let gap = !exp_reads && self.unread.since.is_some() && self.unread.exp_read.is_some_and(|read| state.time - read <= EXP_GAP);
        let level_reads = level.is_some_and(|area| area.reason.is_empty());
        if self.ended || !running || level_reads || exp_reads && level.is_none() || !exp_reads && !gap {
            self.unread.since = None;
            return None;
        }
        let read_at = state.values.get("exp").map(|exp| exp.read_at);
        if self.unread.since.is_none_or(|(_, before)| before != read_at) {
            self.unread.since = exp_reads.then_some((state.time, read_at)); // a new stretch, or EXP was counted
        }
        self.unread.since.filter(|(since, _)| state.time - since >= WAIT).map(|_| WAITS)
    }
}

#[cfg(test)]
mod tests {
    use super::{ASKS, ASKS_AGAIN, ASKS_AGAIN_SHORT, ASKS_SHORT, named};
    use crate::looks::TABS;

    #[test]
    fn the_requests_name_the_tabs() {
        for text in [ASKS, ASKS_AGAIN, ASKS_SHORT, ASKS_AGAIN_SHORT] {
            assert!(text.contains(&named(&TABS)), "{text}");
        }
        assert_eq!(named(&["use"]), "use");
    }
}
