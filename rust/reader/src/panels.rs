//! What a panel of the game is for the analysis: how it is found, and which readers read it. In Python these are the classes of
//! `leafpeek/extend.py`, which anybody can add to while the program runs. Here the panels stand in a fixed list (`analysis::PANELS`).

use std::cell::Cell;

use picture::{LetterError, LetterSet, View};
use types::{Reading, Unread, Value};

use crate::kept::Kept;
use crate::pointer::Placed;

/// What a reader may know besides its area. Python hides these in variables of the running thread (`from_browser()`, `font_set()`, `_frame()`).
#[derive(Clone, Copy)]
pub struct Context<'a> {
    /// The picture came through a browser's screen sharing, whose colours are near the game's but not exact.
    pub browser: bool,
    /// Whose letters the text has that the operating system draws.
    pub letters: LetterSet,
    /// The whole picture, with the interface at its normal size. A reader's area is a cut-out of it, and `View::area` tells where it lies.
    pub whole: View<'a>,
    /// At double size, the row and the column (0 or 1) where the 2 x 2 blocks of the interface begin; None at normal size.
    pub start: Option<(usize, usize)>,
    /// The answers of earlier pictures; None when every step is to be worked out.
    pub kept: Option<&'a Kept>,
    /// The pointer's hand, once one reader's window showed it whole; the windows read after it take it from here (`pointer::finds`).
    pub pointer: &'a Cell<Option<Placed>>,
}

/// Where a panel's corner is in the picture. It can lie outside, when only a part of the panel is in the picture.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PanelPlace {
    pub x: i64,
    pub y: i64,
}

/// Why a panel cannot be read, with what its search says of unread parts.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NotFound {
    pub reason: &'static str,
    pub unread: Vec<Unread>,
}

impl NotFound {
    pub fn because(reason: &'static str) -> Self {
        Self { reason, unread: Vec::new() }
    }

    /// The reading that every value of the panel then has.
    pub fn reading(&self) -> Reading {
        Reading::none(self.reason).with_unread(self.unread.clone())
    }
}

/// A fault in LeafPeek itself, such as a template that is missing: not a picture that cannot be read. The values then have the reason `failed`,
/// and the other readers go on. The text is for a log.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fault(pub &'static str);

impl From<Fault> for NotFound {
    fn from(_: Fault) -> Self {
        Self::because(FAILED)
    }
}

impl From<LetterError> for Fault {
    fn from(_: LetterError) -> Self {
        Self("letters do not fit the picture")
    }
}

/// The reason of a value whose reader, or whose panel's search, had a fault.
pub const FAILED: &str = "failed";

/// A rectangle relative to its panel's place.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct AreaSpec {
    pub x: i64,
    pub y: i64,
    pub width: i64,
    pub height: i64,
    /// Whether it may end at the picture's right and lower edge, as for a panel whose size varies.
    pub cut: bool,
}

/// A part of the game's interface that can be found in a picture.
pub trait Panel: Sync {
    fn name(&self) -> &'static str;

    /// The place of the panel, or why it cannot be read. `context.whole` is the picture to look in. A `Fault` turns into the reason `failed` with `?`.
    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound>;

    /// The panel's readers, in the order in which they run.
    fn readers(&self) -> &'static [&'static dyn Reader];

    /// Which of its values must agree with each other.
    fn checks(&self) -> &'static [Check] {
        &[]
    }

    /// The values that are accepted together, with the rules that compare pictures with each other. A value of `checks` stands here too.
    fn groups(&self) -> &'static [&'static dyn Group] {
        &[]
    }

    /// What is special about some of its values. One that is not named here is announced with an event at each change.
    fn values(&self) -> &'static [ValueDefinition] {
        &[]
    }

    /// Where the panel can be in a picture that is black where nothing was sent, when `locate` found it at `found`. Only for a panel whose place
    /// `locate` tells by black parts of the picture. Follows `PanelDefinition._in_a_part`.
    fn in_a_part(&self, _context: &Context, found: PanelPlace) -> Vec<PanelPlace> {
        vec![found]
    }
}

/// How changes of one value are accepted. Follows `ValueDefinition` in `leafpeek/extend.py`, but for its two rules on held changes: no value of
/// LeafPeek's own has them, so a value that stands alone is accepted as soon as it is read.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ValueDefinition {
    pub name: &'static str,
    /// It tells characters apart. Only the first value marked so counts.
    pub identity: bool,
    /// It changes many times a minute.
    pub frequent: bool,
    /// Its changes are events; otherwise only helpers and snapshots see it.
    pub announced: bool,
}

impl ValueDefinition {
    pub const fn usual(name: &'static str) -> Self {
        Self { name, identity: false, frequent: false, announced: true }
    }

    /// One whose changes are no events.
    pub const fn quiet(name: &'static str) -> Self {
        Self { announced: false, ..Self::usual(name) }
    }
}

/// What a later reading says of a change that waits.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Resolved {
    Confirm,
    /// The old values were read again.
    Back,
    Undecided,
}

/// Values of one picture that are accepted together, and how they are compared with those accepted before. All values are given in the order of
/// `values`; None is one that is not known. Follows `GroupCheck` in `leafpeek/extend.py`, but for `agrees`, which is a `Check`.
pub trait Group: Sync {
    fn values(&self) -> &'static [&'static str];

    /// They change many times a minute.
    fn frequent(&self) -> bool {
        false
    }

    /// Whether a change must wait for a later reading.
    fn is_unusual(&self, _old: &[Option<Value>], _new: &[Option<Value>]) -> bool {
        false
    }

    /// Confirms a held change that is read again, and drops it when the old values are.
    fn resolve(&self, old: &[Option<Value>], held: &[Option<Value>], later: &[Option<Value>]) -> Resolved {
        if later == held {
            Resolved::Confirm
        } else if later == old {
            Resolved::Back
        } else {
            Resolved::Undecided
        }
    }

    /// All the values, worked out from the accepted ones and those that were read, when some were not. None when that is not certain enough. `old` is
    /// None when nothing of the group is accepted yet. A value in the answer may be None when it is not known; it is then left out of what programs see.
    fn complete(&self, _old: Option<&[Option<Value>]>, _read: &[Option<Value>]) -> Option<Vec<Option<Value>>> {
        None
    }

    /// Whether this may be a different character.
    fn identity_signal(&self, _old: &[Option<Value>], _new: &[Option<Value>]) -> bool {
        false
    }

    /// Whether this looks like the same character, or None when the values do not tell.
    fn continuity(&self, _old: &[Option<Value>], _new: &[Option<Value>]) -> Option<bool> {
        None
    }
}

/// Values of one picture that must agree. When they do not, all of them get the reason `disagree`. It is asked only when all of them were read.
/// Follows `GroupCheck.agrees` in `leafpeek/extend.py`; the rest of that class compares pictures with each other, which is `Group`.
pub struct Check {
    pub values: &'static [&'static str],
    /// The values come in the order of `values`.
    pub agrees: fn(&[&Value]) -> bool,
}

/// Reads one area of a panel.
pub trait Reader: Sync {
    fn name(&self) -> &'static str;

    fn area(&self) -> AreaSpec;

    /// The names of the values it gives.
    fn produces(&self) -> &'static [&'static str];

    /// One reading for each name in `produces`, in that order. One that is missing counts as `failed`.
    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault>;
}
