//! The game's window "To sell", which opens when the player lets go of an item over their own shop: where it is, and whether its box "SELL IN A BUNDLE" is
//! ticked. Python has no such reader.
//!
//! The window is found by its title, and where that is nowhere by the words beside the box: the pointer's hand never covers both. The numbers that the player
//! types are not read. The words of the two lines above the box say whether it is ticked, since the game writes others then.
//!
//! In a browser's pictures it is compared nearly. It is looked for there only with the interface at double size, since the shop and the inventory are not read otherwise,
//! and not beside another player's shop, in which nothing can be sold.

use std::sync::LazyLock;

use picture::{Area, Finder, Pixels, ROUGH, View};
use types::{Reading, ToSell, Value};

use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::player_shop::{is_anothers, line_like, shop_in};
use crate::tables::templates;

/// The name of the panel, of its reader and of its value.
pub const NAME: &str = "to_sell";

/// The window's width and height.
pub(crate) const WINDOW: (i64, i64) = (232, 142);
/// From a browser: the mean squared difference under which the title or the words beside the box are near. In 49 real pictures the title had 1.0 and the words 18.1, and
/// nothing else in 545 was under 4,000.
const NEAR: f64 = 100.0;
/// From a browser: how far each pixel of the words that tell the box may be off, in a channel and in brightness. The right ones were at most 14 and 7.6 off there; of the
/// wrong ones at least 114 pixels were more than 8 off in brightness.
const NEAR_WORDS: (u8, f32) = (40, 14.0);
/// How many pieces the file has, one below the other.
const PIECES: usize = 6;
/// Each piece's height and width in the file, and its row and column in the window: the title, the words beside the box, then the words of the two lines
/// for items and for bundles.
const PLACES: [Area; PIECES] = [
    Area { height: 13, width: 42, top: 7, left: 7 },
    Area { height: 14, width: 72, top: 93, left: 25 },
    Area { height: 13, width: 82, top: 33, left: 10 },
    Area { height: 13, width: 64, top: 53, left: 10 },
    Area { height: 13, width: 82, top: 33, left: 10 },
    Area { height: 13, width: 64, top: 53, left: 10 },
];

static WORDS: LazyLock<[Pixels; PIECES]> = LazyLock::new(|| {
    let (file, mut top) = (templates::TO_SELL.colours(), 0);
    PLACES.map(|place| {
        let piece = file.view().cut(Area { top, left: 0, ..place }).copied();
        top += place.height;
        piece
    })
});
/// What the window is found by, each with its place in it.
static FINDERS: LazyLock<Option<[(Finder, Area); 2]>> = LazyLock::new(|| {
    let ([title, beside_the_box, ..], [first, second, ..]) = (&*WORDS, PLACES);
    Some([(Finder::new(title.clone(), None)?, first), (Finder::new(beside_the_box.clone(), None)?, second)])
});

pub struct ToSellWindow;

impl Panel for ToSellWindow {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        if context.browser && (context.start.is_none() || shop_in(context).is_some_and(|shop| is_anothers(shop, context))) {
            return Err(NotFound::because("not_open"));
        }
        for (finder, at) in FINDERS.as_ref().ok_or(Fault("the window's words are of no use"))? {
            let places = if context.browser { finder.near_places(context.whole, NEAR, ROUGH).unwrap_or_default() } else { finder.places(context.whole) };
            match places[..] {
                [] => {}
                [place] => return Ok(PanelPlace { x: place.left as i64 - at.left as i64, y: place.top as i64 - at.top as i64 }),
                _ => break, // the game has one such window at a time, so these are something else
            }
        }
        Err(NotFound::because("not_open"))
    }

    fn only_when_needed(&self) -> bool {
        true
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&ToSellReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet(NAME)] }
    }
}

struct ToSellReader;

impl Reader for ToSellReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: WINDOW.0, height: WINDOW.1, cut: true }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let shows = |piece: usize| WORDS.get(piece).zip(PLACES.get(piece)).is_some_and(|(words, place)| same(area.cut(*place), words.view(), context.browser));
        let bundle = match (shows(2) || shows(3), shows(4) || shows(5)) {
            (true, false) => Some(false),
            (false, true) => Some(true),
            _ => None,
        };
        let (at, whole) = (area.area(), context.whole);
        let room = |end: usize, start: usize, length: i64| (end as i64 - start as i64 - length).max(0);
        let room = (room(whole.width(), at.left, WINDOW.0), room(whole.height(), at.top, WINDOW.1));
        Ok(vec![Reading::of(Value::ToSell(ToSell { bundle, room }))])
    }
}

/// Whether two cut-outs have the same size and the same pixels, or in a browser's pictures nearly the same.
fn same(one: View, other: View, browser: bool) -> bool {
    (one.height(), one.width()) == (other.height(), other.width()) && one.rows().zip(other.rows()).all(|(one, other)| line_like(one, other, NEAR_WORDS, browser))
}
