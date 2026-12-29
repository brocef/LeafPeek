//! What stands beside the game's window "To sell": the item it is for (`crate::to_sell`), and what is known of its price. The player sets the price in that window,
//! so nothing ever lies on it. Python draws nothing there.

use plugin::{Drawn, Shape, Text, same_name};
use types::protocol::{Area, State};
use types::{FromJson, ToSell};

use super::Analyzer;
use super::known::differs;
use super::labels::{BLACK, CHOICES, Edges, TALL, WHITE, by_choice, shown, wide};
use crate::checks::needs_hover;
use crate::db::Answer;
use crate::groups;
use crate::page::Action;
use crate::prices::{self, FewPrices, GroupPrices};
use crate::store::{Store, asked};
use crate::to_sell::{Following, Item, Picture};

/// Between the window and the lines, in pixels of the interface.
const GAP: f64 = 2.0;

/// Follows the window from picture to picture.
#[derive(Debug, Default)]
pub struct Window {
    following: Following,
    /// The newest picture's time, and where the window was in it: its left, top, right and bottom.
    last: Option<(f64, Option<Edges>)>,
    /// It was at that place in the picture before too.
    still: bool,
}

impl Window {
    pub fn take(&mut self, state: &State) {
        let Some(picture) = Picture::of(state) else {
            *self = Self::default();
            return;
        };
        if self.last.is_some_and(|(time, _)| time == picture.time) {
            return;
        }
        self.following.take(&picture);
        let place = state.areas.get("to_sell").map(|area| (area.x, area.y, area.x + area.width, area.y + area.height));
        self.still = place.is_some() && self.last.is_some_and(|(_, before)| before == place);
        self.last = Some((picture.time, place));
    }

    /// The item of the window, while that is certain and nobody moves the window.
    fn item(&self) -> Option<&Item> {
        self.following.item().filter(|_| self.still)
    }
}

/// One line: its texts, the fullest first, and the group that hides it, as `labels::shown` counts them. The item's name has none: it goes with the last other line.
#[derive(Debug, Clone, PartialEq)]
struct Line {
    texts: Vec<String>,
    of: Option<Of>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Of {
    Values,
    OwnPrices,
}

/// The lines in the first place that has room for all of them, above the window or else below it; none where neither has. Their left edge is the window's, but where
/// the picture ends they all move left.
fn placed(lines: &[Line], window: &Area, room: (i64, i64), text_size: f64) -> Vec<Text> {
    let scale = window.scale as f64;
    let (size, gap) = (10.0 * scale * text_size, GAP * scale);
    let (right, bottom) = (window.x + window.width + room.0 as f64 * scale, window.y + window.height + room.1 as f64 * scale);
    let width = |text: &String| wide(text, false) * size;
    let Some(texts) = lines.iter().map(|line| line.texts.iter().find(|text| width(text) <= right)).collect::<Option<Vec<&String>>>() else { return Vec::new() };
    let height = texts.len() as f64 * TALL * size;
    let (above, below) = (window.y - gap - height, window.y + window.height + gap);
    let top = if above >= 0.0 {
        above
    } else if below + height <= bottom {
        below
    } else {
        return Vec::new();
    };
    let left = texts.iter().map(|text| right - width(text)).fold(window.x, f64::min).max(0.0);
    let line = |(number, text): (usize, &String)| Text {
        colour: BLACK.to_owned(),
        size: size.into(),
        background: Some(WHITE.to_owned()),
        ..Text::new(left, top + number as f64 * TALL * size, text.as_str())
    };
    texts.into_iter().enumerate().map(line).collect()
}

impl Analyzer {
    /// What stands beside the window "To sell" in this picture.
    pub(super) fn beside_the_window(&self, store: &Store, state: &State, days: i64) -> Answer<Vec<Drawn<Action>>> {
        let value = state.values.get("to_sell").filter(|value| value.visible).and_then(|value| ToSell::from_json(&value.value));
        let (Some(item), Some(window), Some(value)) = (self.to_sell.item(), state.areas.get("to_sell"), value) else { return Ok(Vec::new()) };
        let lines = self.lines(store, state, item, value.bundle != Some(false) && !item.whole, days)?;
        Ok(by_choice((0..CHOICES).map(|choice| {
            let [_, values, own_prices, _] = shown(choice);
            let is_shown = |line: &Line| line.of.is_none_or(|of| if of == Of::Values { values } else { own_prices });
            let lines: Vec<Line> = lines.iter().filter(|line| is_shown(line)).cloned().collect();
            if lines.iter().all(|line| line.of.is_none()) {
                return Vec::new();
            }
            placed(&lines, window, value.room, state.text_size).into_iter().map(|text| Drawn::Shape(Shape::Text(text))).collect()
        })))
    }

    /// The item's name, what the market pays and asks, the player's own last price, and what an NPC shop pays. `each`: the item is sold in bundles, and all that is
    /// said is for one.
    fn lines(&self, store: &Store, state: &State, item: &Item, each: bool, days: i64) -> Answer<Vec<Line>> {
        let open = self.visits.open.as_ref().map(|visit| visit.borrow());
        let player = super::player(state);
        // As the shop's own rows have it, or prices kept for one name would be dropped for the other
        let own = open.as_ref().filter(|visit| same_name(Some(&visit.seller), player.as_deref()) == Some(true)).map(|visit| visit.seller.clone()).or(player);
        let mut names = vec![item.title()];
        let mut market = Vec::new();
        if needs_hover(&item.name) {
            if let Some(group) = item.group() {
                names = [groups::named(&group), groups::short(&group)].map(|words| format!("{}: {words}", item.title())).into();
                if let Some(GroupPrices { values, few }) = asked(self.group(store, &group, own.as_deref(), days).map(Some), None)? {
                    market = prices::market_words(&values, &few, Some(self.now()), each);
                }
            }
        } else if !differs(&item.name)
            && let Some(values) = asked(self.market(store, &item.name, own.as_deref(), days).map(Some), None)?
        {
            market = prices::market_words(&values, &FewPrices::default(), None, each);
        }
        // The own shop has no record while it is being stocked, so the last price is that of the shop before
        let stocking = open.is_some_and(|visit| visit.stocking);
        let last = if stocking { asked(self.own(store, &item.name), None)? } else { None };
        let yours = last.map(|last| prices::own_words(&last, self.now(), each)).unwrap_or_default();
        let npc = self.npc(&item.name).filter(|_| item.twice).map(|price| price.beside(each));
        let lines = [(names, None), (market, Some(Of::Values)), (yours, Some(Of::OwnPrices)), (npc.into_iter().collect(), Some(Of::Values))];
        Ok(lines.into_iter().filter(|(texts, _)| !texts.is_empty()).map(|(texts, of)| Line { texts, of }).collect())
    }
}
