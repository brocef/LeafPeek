//! The page's parts before they are cut to the room there is. The host refuses a drawing with too many letters and entries, so each table of an item in full is
//! built with the most lines that it ever has, and shown with fewer where the page has no room for them.

use super::{Part, Row, Section, Table};

/// The most lines of a table in an item in full: of the item opened last, and of the others.
pub type Most = (usize, usize);

/// The page is built with the first pair, and cut to the first with which it has room. 0: not even the item's other parts, but a line that says how to see it.
pub const LINES: [Most; 5] = [(10, 5), (5, 5), (3, 3), (3, 0), (0, 0)];

/// Under a row that is closed, and under one let go of, which can still be open in the browser.
pub const OPENING: &str = "Opening…";
pub const AGAIN: &str = "Fold this row and open it again.";
const NO_ROOM: &str = "No room to show this item: search for it.";
const SEARCH_AGAIN: &str = "No room to show this item: search for it again.";

/// A part of the page that can still be cut.
#[derive(Debug, Clone)]
pub enum Draft {
    Part(Part),
    Lines(Lines),
    Section {
        title: String,
        parts: Vec<Draft>,
        /// How many of the first parts are the item searched for, which stands before the button that ends the search.
        searched: usize,
    },
    /// A table whose rows hold these parts under them.
    Table {
        table: Table,
        details: Vec<Vec<Draft>>,
    },
}

/// A table of an item in full, of which the page may have room for some lines only.
#[derive(Debug, Clone)]
pub struct Lines {
    pub table: Table,
    /// Whether its item is the one opened last.
    pub last: bool,
    /// Its title once lines are left out, with `{}` where it says how many it has.
    pub cut: String,
    /// The places of its lines, the ones to keep longest first; none given: as they stand.
    pub before: Vec<usize>,
}

impl<T: Into<Part>> From<T> for Draft {
    fn from(part: T) -> Self {
        Self::Part(part.into())
    }
}

/// A line that says something, over as many lines as it needs.
pub fn neutral(text: impl Into<String>) -> Row {
    Row::text(text).tone("neutral").wrap()
}

impl Lines {
    /// `table` with at most so many of its rows. `cut`: its title when some are left out. Follows `_in_full`.
    pub fn new(table: Table, most: usize, last: bool, cut: String, before: Vec<usize>) -> Self {
        let whole = Self { table, last, cut, before };
        let kept = whole.kept(most);
        let before = whole.before.iter().filter_map(|at| kept.iter().position(|one| one == at)).collect();
        Self { table: whole.cut(most), before, ..whole }
    }

    /// Which of the lines stay where there is room for so many. Follows `_keep`.
    fn kept(&self, most: usize) -> Vec<usize> {
        let every: Vec<usize> = if self.before.is_empty() { (0..self.table.rows.len()).collect() } else { self.before.clone() };
        let mut kept: Vec<usize> = every.into_iter().take(most).collect();
        kept.sort_unstable();
        kept
    }

    /// With at most so many lines.
    fn cut(&self, most: usize) -> Table {
        let mut table = self.table.clone();
        if table.rows.len() <= most {
            return table;
        }
        table.rows = self.kept(most).iter().filter_map(|at| self.table.rows.get(*at).cloned()).collect();
        table.title = Some(self.cut.replace("{}", &most.to_string()));
        table
    }
}

/// What stands in place of an item in full for which there is no room.
#[derive(Clone, Copy)]
struct NoRoom {
    /// Of the one opened last.
    last: &'static str,
    other: &'static str,
}

/// The parts of an item in full with as many lines as there is room for, or, where that is 0, the line that says so. Follows `_room`.
fn room(parts: &[Draft], most: Most, no_room: NoRoom) -> Vec<Part> {
    let last = parts.iter().find_map(|part| if let Draft::Lines(lines) = part { Some(lines.last) } else { None });
    match last {
        Some(true) if most.0 == 0 => vec![Row::text(no_room.last).tone("neutral").into()],
        Some(false) if most.1 == 0 => vec![Row::text(no_room.other).tone("neutral").into()],
        _ => parts.iter().map(|part| part.cut(most)).collect(),
    }
}

impl Draft {
    /// The part with at most so many lines in each table of an item in full. Follows `_cut`.
    pub fn cut(&self, most: Most) -> Part {
        match self {
            Self::Part(part) => part.clone(),
            Self::Lines(lines) => lines.cut(if lines.last { most.0 } else { most.1 }).into(),
            Self::Section { title, parts, searched } => {
                let (item, others) = parts.split_at_checked(*searched).unwrap_or((&[], parts));
                let mut parts = room(item, most, NoRoom { last: SEARCH_AGAIN, other: SEARCH_AGAIN });
                parts.extend(others.iter().map(|part| part.cut(most)));
                Section::new(title.as_str(), parts).into()
            }
            Self::Table { table, details } => {
                let no_room = NoRoom { last: NO_ROOM, other: if most.0 == 0 { NO_ROOM } else { AGAIN } };
                let mut table = table.clone();
                for (row, detail) in table.rows.iter_mut().zip(details) {
                    row.detail = room(detail, most, no_room);
                }
                table.into()
            }
        }
    }
}
