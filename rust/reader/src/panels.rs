//! What a panel of the game is for the analysis: how it is found, and which readers read it. In Python these are the classes of
//! `leafpeek/extend.py`, which anybody can add to while the program runs. Here the panels stand in a fixed list (`analysis::PANELS`).

use std::cell::Cell;

use picture::{LetterError, LetterSet, View};
pub use types::rules::{GroupCheck, Reasons, ValueDefinition};
use types::{Reading, Unread};

use crate::kept::Kept;
use crate::player_shop::Refused;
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
    /// Why the player shop's reader left the seller's name unread, for the log alone (`player_shop::Refusals`).
    pub refused: &'a Cell<Option<Refused>>,
    /// Where a player's shop is, for those that look at it together with another window, or while its coin is hidden.
    pub shop: &'a Cell<ShopPlaces>,
}

/// The corner of a player's shop in this picture and in earlier ones.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ShopPlaces {
    /// Where it was last, while it has been in sight since, or something still shows that it is there (`player_shop::COIN_HIDDEN`). An engine hands it in.
    pub before: Option<PanelPlace>,
    /// What the search in this picture said, once it was made: None within where no shop is found.
    pub now: Option<Option<PanelPlace>>,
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

    /// Whether it is not even looked for while nobody needs it. Of the other panels the place is always asked for, needed or not, as in Python.
    fn only_when_needed(&self) -> bool {
        false
    }

    /// Its values that must agree with each other and are accepted together.
    fn checks(&self) -> &'static [&'static dyn GroupCheck] {
        &[]
    }

    /// What is special about some of its values. One that is not named here is announced with an event at each change.
    fn values(&self) -> &'static [ValueDefinition] {
        &[]
    }

    /// What its search and its readers may say of a part that they could not read. What is not named here is left out, and the log says so once
    /// (`analysis::passed_on`): so a new reader cannot pass on what nobody looked at. Follows `Extension.reasons`.
    fn reasons(&self) -> Reasons {
        Reasons::default()
    }

    /// Where the panel can be in a picture that is black where nothing was sent, when `locate` found it at `found`. Only for a panel whose place
    /// `locate` tells by black parts of the picture. Follows `PanelDefinition._in_a_part`.
    fn in_a_part(&self, _context: &Context, found: PanelPlace) -> Vec<PanelPlace> {
        vec![found]
    }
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
