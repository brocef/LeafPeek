//! What the player is told of the item under the mouse in a player's shop: what was read, what is missing, and what to do (`UnderMouse`). The page shows it in
//! its section "Under the mouse", and the overlay's panel has a line while something is missing, or when the row is checked already. `hovers` finds the reasons.
//! Follows `leafpeek/plugins/market_analyzer/under_mouse.py`.
//!
//! The words must be true while the box is open and for `STAYS` seconds after, and also of an item in the player's own inventory, which has no row.

use reader::tables::items;
use types::protocol::{Fact, Unread};

use crate::checks::{Check, kind, needs_hover};
use crate::hovers::{Numbers, OnRows, Why};
use crate::later::Name;
use crate::rows::Row;
use crate::spot::Spot;

/// Seconds that what was said stays after the box has closed.
const STAYS: f64 = 2.0;
/// Letters of a line that the overlay's panel does not cut: what the Mac's font leaves room for; Windows' has room for one more.
pub const LETTERS: usize = 47;
/// Letters shown of a piece's stats on the page: ten of them, as many as an item has, take 175 with three figures and two added to each.
const STATS: usize = 180;
/// Nobody knows which: every line that was found reads, and the one that ends every description is not among them.
const SOME_LINES: &str = "Some lines of its stats";
/// The overlay's words of `Why::Kept`, only once a part did not read: else LeafPeek's own line would say that it does not.
const KEPT_NOW: &str = "Kept for this row";
/// On the page alone: nothing is missing, and the overlay would have it for every potion.
const NO_CHECK: &str = "This item needs no check.";
const NAME_NOT_READ: &str = "Name not read";
const STATS_NOT_READ: &str = "Stats not read";

/// A row and its slot; no row with `Why::CheckedEarlier`, since it has not read.
pub type At = (Option<Row>, Option<Spot>);

/// A part that does not read, by its reader, part and code.
pub type Code = (String, String, String);

/// The one part of which LeafPeek's own line says nothing: the numbers do without it.
fn is_silent((reader, part, code): &Code) -> bool {
    (reader.as_str(), part.as_str(), code.as_str()) == ("descriptions", "stat", "word_unread")
}

/// By the code of an unread box, of which nothing else is known.
const BOX: [(&str, Why); 3] = [("covered", Why::NameCovered), ("no_dot", Why::NoName), ("normal_size", Why::TooSmall)];

/// Whether nothing is missing, whatever does not read now.
fn has_check(why: Option<Why>) -> bool {
    matches!(why, Some(Why::Kept | Why::Checked | Why::CheckedEarlier))
}

/// The words of a reason: the page's two lines, what is and what to do, and the overlay's one.
fn words(why: Why) -> (&'static str, &'static str, &'static str) {
    match why {
        Why::Kept => ("", "", ""), // `UnderMouse::words` makes these
        // Of the row and never of the item: the box can be of the player's own piece
        Why::Checked => ("This row is checked already.", "", "This row is checked already"),
        Why::CheckedEarlier => ("Checked on an earlier visit.", "", "Checked on an earlier visit"),
        Why::RowCovered => ("The shop's row at this place cannot be read now.", "Move the mouse off the list for a moment.", "Move the mouse off the list to read the row"),
        Why::PageUnknown => (
            "The shop's scroll bar could not be read, so the row is not certain.",
            "Move the mouse off the list, then hold it on the right end of the row.",
            "Leave the list, then hold the row's right end",
        ),
        Why::RowUnsure => ("Not sure which of two rows this is.", "Move the mouse up or down within the row.", "Not sure which row: move up or down within it"),
        Why::HoldTheEnd => {
            ("A row further up does not read: another window may lie over the list.", "Hold the mouse on the right end of the row.", "Hold the mouse on the right end of the row")
        }
        Why::RowAbove => {
            ("A row further up does not read: another window may lie over the list.", "If one does, move it off the list.", "A row further up does not read: nothing is kept")
        }
        Why::WindowOver => ("Something lies over the end of a row: it may be another window.", "If it is one, move it off the list.", "Another window may lie over the list"),
        Why::RowUnreadable => ("This row of the shop does not read, so nothing can be kept for it.", "", "This row does not read, so nothing is kept"),
        Why::PageUnreadable => ("The shop's scroll bar does not read, so the row is not certain.", "", "The scroll bar does not read: row not certain"),
        Why::ListChanged => ("The list changed under the mouse.", "Move the mouse off the list for a moment.", "The list changed: move the mouse off it"),
        Why::Edge => (
            "The screen's edge may have moved the details, so the row is not certain.",
            "Move the shop's window further up or to the left.",
            "Near the screen's edge: move the shop away",
        ),
        Why::MouseMoved => ("Hold the mouse still for a moment.", "", "Hold the mouse still for a moment"),
        Why::StatsUnread => ("Its stats did not read, so they are not kept.", "", "Its stats did not read"),
        Why::StatsUnfit => ("Its stats, as read, fit no such item, so they are not kept.", "", "Its stats fit no such item"),
        Why::NameCovered => ("The mouse pointer lies on its name, which does not read.", "Move the mouse a little up or down.", "The pointer hides the name: move up or down"),
        Why::NoName => ("LeafPeek does not find where its name begins, so it reads nothing of it.", "", "Its name was not found"),
        Why::TooSmall => (
            "Item details do not read in a shared picture of the game at this size.",
            "They read from a window at least 1,440 pixels tall, with UI Size Ideal.",
            "Item details do not read at this picture size",
        ),
    }
}

/// Whether it is of the hovered item, by its box.
fn of_first_box(one: &Unread) -> bool {
    one.fact("box") == Some(&Fact::Whole(1))
}

/// What of the hovered item's numbers does not read. The word after Type is no number, and the numbers are kept without it.
pub fn numbers_unread(unread: &[Unread]) -> Vec<&Unread> {
    let is_number = |part: &str| matches!(part, "stat" | "stats" | "requirement" | "jobs");
    unread.iter().filter(|one| one.reader == "descriptions" && is_number(&one.part) && of_first_box(one) && one.code != "word_unread").collect()
}

/// Their codes, each once, in the order in which they first stand there.
fn once<'a>(unread: impl Iterator<Item = &'a Unread>) -> Vec<Code> {
    let mut found = Vec::new();
    for one in unread {
        let code = (one.reader.clone(), one.part.clone(), one.code.clone());
        if !found.contains(&code) {
            found.push(code);
        }
    }
    found
}

/// Of these numbers, those that the sentence made of `not_read` tells of: where some lines of the stats were not found and no other is named, it says that alone.
pub fn codes(unread: &[&Unread]) -> Vec<Code> {
    let some = not_read(unread).first().is_some_and(|first| first == SOME_LINES);
    once(unread.iter().copied().filter(|one| !some || one.code == "no_last_line"))
}

/// All that does not read of the hovered item, whose box is found.
pub fn every_code(unread: &[Unread]) -> Vec<Code> {
    once(unread.iter().filter(|one| one.reader == "descriptions" && one.part != "box" && of_first_box(one)))
}

/// What of the hovered item's numbers does not read, each as the words of a sentence begin with it. The names of stats are LeafPeek's own
/// (`descriptions.LABELS`). It takes what `numbers_unread` gave.
pub fn not_read(unread: &[&Unread]) -> Vec<String> {
    let text = |fact: &Fact| match fact {
        Fact::Whole(number) => number.to_string(),
        Fact::Word(word) => word.clone(),
    };
    let (mut lines, mut others) = (Vec::new(), Vec::new());
    for one in unread {
        match one.part.as_str() {
            "stat" => lines.push(match one.fact("stat") {
                Some(stat) => format!("“{}”", text(stat)),
                None => format!("Line {} of its stats", one.fact("line").map_or_else(|| "?".to_owned(), text)),
            }),
            "stats" => others.push(if one.code == "no_type" { "“Type”" } else { SOME_LINES }.to_owned()),
            "requirement" => {
                let need = match one.fact("need") {
                    Some(Fact::Word(need)) => need.as_str(),
                    _ => "",
                };
                let need = match need {
                    "str" => "STR",
                    "dex" => "DEX",
                    "int" => "INT",
                    "luk" => "LUK",
                    "fame" => "fame",
                    _ => "level",
                };
                others.push(format!("The {need} it needs"));
            }
            _ => others.push("The row of its jobs".to_owned()),
        }
    }
    lines.append(&mut others);
    lines
}

/// Whether the pointer's hand lies on the hovered item's name.
pub fn name_covered(unread: &[Unread]) -> bool {
    unread.iter().any(|one| (one.reader.as_str(), one.part.as_str(), one.code.as_str()) == ("descriptions", "name", "covered") && of_first_box(one))
}

/// Why nothing of the hovered item's box, which is open, can be read; None where none is, as far as the reader says. The worn item's says nothing of the
/// hovered one.
pub fn unread_box(unread: &[Unread]) -> Option<Why> {
    let boxes = unread.iter().filter(|one| one.reader == "descriptions" && one.part == "box" && (one.fact("box").is_none() || of_first_box(one)));
    boxes.filter_map(|one| BOX.iter().find(|(code, _)| *code == one.code)).map(|(_, why)| *why).next()
}

/// A piece's stats and the enhancements left, for the page. Follows `page.stats_text`.
pub fn stats_text(stats: &[(String, i64, i64)], slots: i64) -> String {
    let stat = |(name, total, added): &(String, i64, i64)| if *added == 0 { format!("{name} {total}") } else { format!("{name} {total} ({added:+})") };
    let said = stats.iter().map(stat).collect::<Vec<_>>().join(", ");
    let cut = if said.chars().count() <= STATS { said } else { said.chars().take(STATS - 1).chain(['…']).collect() };
    let comma = if cut.is_empty() { "" } else { ", " };
    format!("{cut}{comma}{slots} enhancement{} left", if slots == 1 { "" } else { "s" })
}

/// The item under the mouse in one new picture.
#[derive(Debug, Clone, PartialEq)]
pub struct Seen {
    pub numbers: Numbers,
    pub rows: OnRows,
    pub why: Option<Why>,
    /// Whether two pictures say so; one alone takes nothing back.
    pub sure: bool,
    /// The row that it belongs to, where that is known.
    pub at: Option<At>,
    /// Whether LeafPeek waits for one of its rows to be read.
    pub waits: bool,
    /// What of its numbers does not read (`not_read`).
    pub parts: Vec<String>,
    /// The same as the reader says it (`codes`).
    pub codes: Vec<Code>,
    /// And all that does not read of it (`every_code`).
    pub every: Vec<Code>,
    /// What the item before was, and its row, where its check was made only now: the row can read later than the stats.
    pub made: Option<(Numbers, At)>,
}

/// Whether every item of this name is known, and none is a piece that needs a check.
fn needs_none(name: Option<&str>) -> bool {
    name.is_some_and(|name| !name.is_empty() && items::all_named(name).next().is_some() && !needs_hover(name))
}

/// Whether both are of one slot, or, where the page of either is not known, of rows that show the same.
fn same_slot(one: Option<&At>, other: Option<&At>) -> bool {
    let (Some((one, one_spot)), Some((other, other_spot))) = (one, other) else { return false };
    if one_spot.is_some() && other_spot.is_some() {
        return one_spot == other_spot;
    }
    one.as_ref().zip(other.as_ref()).is_some_and(|(one, other)| kind(one) == kind(other))
}

/// Whether the mouse, which can be on these rows, is on another one than this slot's. At an edge nothing says so.
fn off(spot: Spot, (rows, page): &OnRows) -> bool {
    !rows.is_empty() && (!rows.contains(&spot.row) || page.is_some_and(|page| page != spot.page))
}

/// Whether both are known, and differ.
fn differ<T: PartialEq>(one: Option<&T>, other: Option<&T>) -> bool {
    one.zip(other).is_some_and(|(one, other)| one != other)
}

/// What spoke against a row's check: the item's name as it read then, the slot, and which check.
pub type Against = (Option<String>, Spot, Name);

/// What is said now. It is told of each new picture, and asked at each drawing.
#[derive(Debug, Clone, Default)]
pub struct UnderMouse {
    /// Until when a check is kept, where that is not for good (`Store::until`).
    pub until: String,
    /// The last one that was under the mouse.
    item: Option<(Numbers, OnRows)>,
    why: Option<Why>,
    /// When its box was first seen closed.
    closed: Option<f64>,
    /// The row that it was said to be kept for, or to be checked.
    at: Option<At>,
    /// What this hover made a check of, until it ends: that row is not "checked already" to the player.
    made: Option<(Numbers, At)>,
    /// Whether a part did not read during that hover, so that the overlay says `KEPT_NOW` until it ends.
    partly: bool,
    /// Once a number of this hover spoke against the row's check, until the hover ends.
    against: Option<Against>,
    /// What did not read, while that is why.
    parts: Vec<String>,
    /// And the same as the reader says it.
    codes: Vec<Code>,
    /// The reason of a box of which nothing reads, and for how many pictures it is open.
    unread_box: Option<(Why, usize)>,
    /// The item before one picture with such a box: it can be the same, and its row can still read.
    before: Option<(Numbers, OnRows)>,
    /// Whether the last one was taken up again from `before`, until the next that reads: nobody knows that the box which did not read was of it.
    again: bool,
    /// Whether the last two pictures with a description read the same name: one alone can be misread. `Seen::sure` asks more, that the box stands still too, and the
    /// box moves with the mouse.
    twice: bool,
}

impl UnderMouse {
    pub fn forget(&mut self) {
        *self = Self { until: std::mem::take(&mut self.until), ..Self::default() };
    }

    /// Takes in a picture with a description. What was said of another item, or of this one over other rows, is gone. `holds`: whether the row that `at` gives
    /// still has the check.
    pub fn see(&mut self, now: f64, seen: Seen, holds: bool) {
        let same = self.item.as_ref().is_some_and(|(numbers, rows)| *numbers == seen.numbers && *rows == seen.rows);
        let was = self.why.filter(|_| same && self.stands(now));
        let before = self.item.as_ref().filter(|_| self.stands(now) && !self.again).and_then(|(numbers, _)| numbers.name.clone());
        if seen.made.is_some() {
            (self.made, self.against) = (seen.made.clone(), None);
        }
        if self.made.is_some() && (self.left(&seen) || !(self.stands(now) || self.unread_box.is_some())) {
            (self.made, self.partly) = (None, false);
        }
        let own = seen.why == Some(Why::Checked) && self.made.as_ref().is_some_and(|(_, made)| same_slot(Some(made), seen.at.as_ref()));
        let why = if own { Some(Why::Kept) } else { seen.why };
        let stays = match why {
            None => match was {
                Some(Why::Kept) => holds,
                // Two pictures that do not find that row any more say more than what was found before
                Some(Why::Checked | Why::CheckedEarlier) => holds && !seen.sure,
                Some(Why::RowCovered) => seen.waits,
                Some(Why::MouseMoved | Why::NameCovered) => false,
                _ => !seen.sure,
            },
            // To move the mouse is what these three ask for
            Some(why) => why == Why::MouseMoved && matches!(was, Some(Why::RowUnsure | Why::PageUnknown | Why::HoldTheEnd)),
        };
        (self.why, self.closed) = (if stays { was } else { why }, None);
        self.at = if has_check(why) {
            seen.at.clone()
        } else if has_check(self.why) {
            self.at.take()
        } else {
            None
        };
        if seen.why == Some(Why::Kept) {
            // The check is this hover's own
            (self.made, self.against) = (seen.at.map(|at| (seen.numbers.clone(), at)), None);
        }
        self.twice = before.is_some() && before == seen.numbers.name;
        self.item = Some((seen.numbers, seen.rows));
        self.again = false;
        (self.parts, self.codes) = (seen.parts, if has_check(self.why) { seen.every } else { seen.codes });
        self.partly = self.partly || (self.why == Some(Why::Kept) && self.codes.iter().any(|code| !is_silent(code)));
        self.unread_box = None;
    }

    /// Whether another item is under the mouse than the one that a check was made of, or the mouse is on another row. What does not read says nothing.
    fn left(&self, seen: &Seen) -> bool {
        let Some((was, (_, spot))) = &self.made else { return false };
        let now = &seen.numbers;
        differ(was.name.as_ref(), now.name.as_ref())
            || differ(was.improved.as_ref(), now.improved.as_ref())
            || differ(was.stats.as_ref(), now.stats.as_ref())
            || differ(was.slots.as_ref(), now.slots.as_ref())
            || spot.is_some_and(|spot| off(spot, &seen.rows))
    }

    /// Before anything is asked of a new picture with a description: forgets what spoke against the row's check, if that hover has ended. `spot`: the row's slot,
    /// where that is certain. Other numbers alone are no other hover: one picture can be misread.
    pub fn follow(&mut self, now: f64, numbers: &Numbers, rows: &OnRows, spot: Option<Spot>) {
        let Some((name, at, _)) = &self.against else { return };
        let ended = !(self.stands(now) || self.unread_box.is_some());
        if ended || differ(name.as_ref(), numbers.name.as_ref()) || spot.is_some_and(|spot| spot != *at) || off(*at, rows) {
            self.against = None;
        }
    }

    /// These numbers of the item under the mouse are not those of the row's check.
    pub fn speaks_against(&mut self, numbers: &Numbers, spot: Spot, check: &Check) {
        self.against = Some((numbers.name.clone(), spot, Name::of(check)));
    }

    /// Whether a number of this hover did so. A check made since is another one.
    pub fn spoke_against(&self, check: Option<&Check>) -> bool {
        self.against.as_ref().zip(check).is_some_and(|((_, _, name), check)| *name == Name::of(check))
    }

    /// Takes in a picture with a box of which nothing reads, not even which item it is of. What was said of another item is gone. As every reason, this one comes
    /// with the second picture, and nothing is said with the first: where a browser sends parts, the box is not looked for in most pictures. It goes with the box.
    pub fn see_box(&mut self, why: Why) {
        let count = self.unread_box.filter(|(before, _)| *before == why).map_or(1, |(_, count)| count + 1);
        let first = self.unread_box.is_none();
        let kept = if first { (self.item.take(), self.made.take(), self.partly) } else { (None, None, false) };
        let against = self.against.take(); // the box is still open, and the next picture that reads says whether the mouse is on another row
        self.forget();
        (self.unread_box, self.against) = (Some((why, count)), against);
        (self.before, self.made, self.partly) = kept;
    }

    /// Takes in a picture without a description. `made`: the row for which the last item's check was made just now, as it could be read; or, with `already`,
    /// which had it before. `holds`: as for `see`.
    pub fn miss(&mut self, now: f64, made: Option<At>, waits: bool, holds: bool, already: bool) {
        self.unread_box = None;
        if made.is_some() && self.item.is_none() {
            self.item = self.before.clone();
            self.again = true;
        }
        let Some((numbers, _)) = &self.item else { return };
        let gone = match self.why {
            Some(Why::MouseMoved | Why::NameCovered | Why::ListChanged) => true,
            Some(Why::RowCovered) => !waits,
            why => has_check(why) && !holds,
        };
        match made {
            Some(made) if already => {
                let own = self.made.as_ref().is_some_and(|(_, own)| same_slot(Some(own), Some(&made)));
                (self.why, self.at) = (Some(if own { Why::Kept } else { Why::Checked }), Some(made));
            }
            Some(made) => {
                (self.made, self.against) = (Some((numbers.clone(), made.clone())), None);
                (self.why, self.at, self.closed) = (Some(Why::Kept), Some(made), Some(now));
            }
            None if gone => (self.why, self.at) = (None, None),
            None => {}
        }
        self.pause(now);
    }

    /// No picture says any more that the box is open.
    pub fn pause(&mut self, now: f64) {
        self.unread_box = None;
        self.closed = self.closed.or(Some(now));
        if self.item.is_none() {
            (self.made, self.partly) = (None, false);
        }
    }

    /// Whether a hover with these numbers that belongs to this slot was the last item's.
    pub fn is_of(&self, numbers: &Numbers, spot: Option<Spot>) -> bool {
        let last = self.item.as_ref().or(self.before.as_ref());
        last.zip(spot).is_some_and(|((own, (rows, page)), spot)| own == numbers && *page == Some(spot.page) && rows.contains(&spot.row))
    }

    /// Whether it was just said of this row that it is kept or checked.
    pub fn told_of(&self, at: &At, now: f64) -> bool {
        has_check(self.why) && self.stands(now) && same_slot(self.at.as_ref(), Some(at))
    }

    /// The last item that was under the mouse.
    pub fn last(&self) -> Option<&(Numbers, OnRows)> {
        self.item.as_ref()
    }

    /// The row that the last item was said to be kept for, or that was said to be checked.
    pub fn at(&self) -> Option<&At> {
        self.at.as_ref()
    }

    /// The reason that was given for it last, also when it is no longer shown.
    pub fn why(&self) -> Option<Why> {
        self.why
    }

    fn stands(&self, now: f64) -> bool {
        self.item.is_some() && self.closed.is_none_or(|closed| now - closed < STAYS)
    }

    /// The name of the item under the mouse, as long as something is said of it. None where it does not read, until a second picture in a row reads the same, and
    /// for an item before a box that did not read.
    pub fn name(&self, now: f64) -> Option<&str> {
        let (numbers, _) = self.item.as_ref().filter(|_| self.stands(now) && !self.again && self.twice)?;
        numbers.name.as_deref().filter(|name| !name.is_empty())
    }

    /// The page's four lines: the name, the stats, what is and what to do, each empty where there is nothing to say; none when no item was under the mouse just
    /// now.
    pub fn lines(&self, now: f64) -> Vec<String> {
        if let Some((why, count)) = self.unread_box {
            let (is, to_do, _) = words(why);
            return if count > 1 { [NAME_NOT_READ, "", is, to_do].map(str::to_owned).into() } else { Vec::new() };
        }
        let Some((numbers, _)) = self.item.as_ref().filter(|_| self.stands(now)) else { return Vec::new() };
        let name = match (&numbers.name, numbers.improved) {
            (None, _) => NAME_NOT_READ.to_owned(),
            (Some(name), Some(improved)) if improved != 0 => format!("{name} (+{improved})"),
            (Some(name), _) => name.clone(),
        };
        let stats = match (&numbers.stats, numbers.slots) {
            (Some(stats), Some(slots)) => stats_text(stats, slots),
            _ if numbers.needs_check() && self.why != Some(Why::StatsUnread) && !has_check(self.why) => STATS_NOT_READ.to_owned(),
            _ => String::new(),
        };
        let (is, to_do) = match self.why {
            Some(why) => self.words(why).0,
            None => (if needs_none(numbers.name.as_deref()) { NO_CHECK } else { "" }.to_owned(), String::new()),
        };
        vec![name, stats, is, to_do]
    }

    /// The words of the reason that is given: the page's two lines, and the overlay's one.
    fn words(&self, why: Why) -> ((String, String), Option<String>) {
        let one = |is: String, on_game: String| ((is, String::new()), Some(on_game));
        if why == Why::Kept {
            let on_game = if self.until.is_empty() { KEPT_NOW.to_owned() } else { format!("Kept{}", self.until) };
            return ((format!("Kept for this row{}.", self.until), String::new()), self.partly.then_some(on_game));
        }
        let Some((first, more)) = self.parts.split_first().filter(|_| why == Why::StatsUnread) else {
            let (is, to_do, on_game) = words(why);
            return ((is.to_owned(), to_do.to_owned()), Some(on_game.to_owned()));
        };
        // Whether a stat reads, and only its numbers do not add up
        let differs = |(_, _, code): &Code| code == "sum_differs";
        let (some, all) = (self.codes.iter().any(differs), !self.codes.is_empty() && self.codes.iter().all(differs));
        let count = more.len();
        if first == SOME_LINES {
            one("Not all lines of its stats read, so they are not kept.".into(), "Not all lines of its stats read".into())
        } else if count > 0 && all {
            one(format!("{first} and {count} more do not add up, so none are kept."), format!("{} lines of its stats do not add up", count + 1))
        } else if count > 0 && some {
            let said = format!("{} of its lines do not read or add up", count + 1);
            one(format!("{said}, so none are kept."), said)
        } else if some {
            let mut letters = first.chars();
            let start: String = letters.next().map(|letter| letter.to_lowercase().collect()).unwrap_or_default();
            one(format!("The numbers of {start}{} do not add up, so none are kept.", letters.as_str()), format!("{first} does not add up"))
        } else if count > 0 {
            one(format!("{first} and {count} more do not read, so none are kept."), format!("{first} and {count} more do not read"))
        } else {
            let they = if first.starts_with("Line") { "they" } else { "its stats" };
            one(format!("{first} does not read, so {they} are not kept."), format!("{first} does not read"))
        }
    }

    /// The overlay's line, or None when there is nothing to say.
    pub fn line(&self, now: f64) -> Option<String> {
        if let Some((why, count)) = self.unread_box {
            return (count > 1).then(|| words(why).2.to_owned());
        }
        let why = self.why.filter(|_| self.stands(now))?;
        let words = self.words(why).1?;
        // The overlay says whose stats, where there is room
        if let (Why::StatsUnread | Why::StatsUnfit, Some(name)) = (why, self.item.as_ref().and_then(|(numbers, _)| numbers.name.as_ref()).filter(|name| !name.is_empty())) {
            let mut letters = words.chars();
            let start: String = letters.next().map(|letter| letter.to_lowercase().collect()).unwrap_or_default();
            let of_it = format!("{name}: {start}{}", letters.as_str());
            if of_it.chars().count() <= LETTERS {
                return Some(of_it);
            }
        }
        Some(words)
    }

    /// The parts of which the overlay's line says that they do not read, so that LeafPeek does not say it too; or, where the row has its check, all that do not
    /// read, since nothing is missing then. None where the line is about something else, such as a row that is covered.
    pub fn tells(&self) -> Vec<Code> {
        let of = |part: &str, code: &str| ("descriptions".to_owned(), part.to_owned(), code.to_owned());
        if let Some((shown, _)) = self.unread_box {
            return BOX.iter().filter(|(_, why)| *why == shown).map(|(code, _)| of("box", code)).collect();
        }
        if self.why == Some(Why::NameCovered) { vec![of("name", "covered")] } else { self.codes.clone() }
    }
}

/// What it keeps, for the comparison with Python's answers.
#[cfg(feature = "proof")]
#[derive(Debug, Clone, Copy)]
pub struct Inside<'a> {
    pub closed: Option<f64>,
    pub made: Option<&'a (Numbers, At)>,
    pub partly: bool,
    pub against: Option<&'a Against>,
    pub unread_box: Option<(Why, usize)>,
    pub before: Option<&'a (Numbers, OnRows)>,
}

#[cfg(feature = "proof")]
impl UnderMouse {
    pub fn inside(&self) -> Inside<'_> {
        let (made, against, before) = (self.made.as_ref(), self.against.as_ref(), self.before.as_ref());
        Inside { closed: self.closed, made, partly: self.partly, against, unread_box: self.unread_box, before }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn numbers(name: &str) -> Numbers {
        Numbers { name: Some(name.to_owned()), improved: Some(0), gender: None, type_shown: None, stats: None, slots: None }
    }

    fn seen(name: &str) -> Seen {
        let (numbers, rows) = (numbers(name), OnRows::default());
        Seen { numbers, rows, why: None, sure: true, at: None, waits: false, parts: Vec::new(), codes: Vec::new(), every: Vec::new(), made: None }
    }

    #[test]
    fn an_item_that_is_taken_up_again_after_a_box_that_did_not_read_has_no_name() {
        let mut under = UnderMouse::default();
        under.see(9.5, seen("Brown Skullcap"), false);
        under.see(10.0, seen("Brown Skullcap"), false);
        assert_eq!(under.name(10.0), Some("Brown Skullcap"));
        under.see_box(Why::NoName);
        assert_eq!(under.name(10.5), None);
        // Its check is made now, so the page says so of it; but the box before could be another item's
        under.miss(11.0, Some((None, None)), false, true, false);
        assert_eq!(under.lines(11.0).first().map(String::as_str), Some("Brown Skullcap"));
        assert_eq!(under.name(11.0), None);
        under.see(11.3, seen("Red Potion"), false);
        assert_eq!(under.name(11.3), None);
        under.see(11.5, seen("Red Potion"), false);
        assert_eq!(under.name(11.5), Some("Red Potion"));
        under.miss(12.0, None, false, false, false);
        assert_eq!((under.name(13.9), under.name(14.0)), (Some("Red Potion"), None));
    }
}
