//! Everything that can be read from one picture: the interface's size, the panels, their values, and what must agree.
//! Follows `analyse` in `leafpeek/engine/analysis.py`, for whole pictures of which every panel is wanted.

use std::cell::Cell;
use std::collections::BTreeMap;

use picture::{Area, LetterSet, Pixels, View};
use types::{Analysis, Place, ReadArea, Reading, Unread, UnreadPart};

use crate::descriptions::DescriptionPanel;
use crate::gain_messages::GainMessages;
use crate::inventory::InventoryWindow;
use crate::kept::Kept;
use crate::minimap::Minimap;
use crate::panels::{AreaSpec, Context, FAILED, NotFound, Panel, PanelPlace, Reader};
use crate::scale::decided_start;
use crate::shop::ShopWindow;
use crate::status_bar::{self, StatusBar};

/// The panels that the trial's answer books compare, which name no others: `rust/books/made.jsonl`.
pub static PANELS: &[&dyn Panel] = &[&StatusBar, &ShopWindow];

/// Every panel, in the order in which Python has their extensions. The order counts: readers of one picture share what they found out.
pub static ALL: &[&dyn Panel] = &[&StatusBar, &GainMessages, &ShopWindow, &InventoryWindow, &DescriptionPanel, &Minimap];

/// How a picture that was sent as differences was made: what its sender said of the interface's size, and which places of it were sent. Follows
/// `Parts` in `leafpeek/frames/parts.py`.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Parts {
    /// The row and the column where the 2 x 2 blocks of a doubled interface begin; None at normal size.
    pub start: Option<(usize, usize)>,
    /// Every other pixel was taken, and not each block's average.
    pub exact: bool,
    /// Where each named panel is, in pixels of the interface; the rest of the picture is black. None: all of it was sent.
    pub places: Option<Vec<(&'static str, Place)>>,
}

/// What the analysis is told besides the picture.
#[derive(Clone, Copy)]
pub struct Asked<'a> {
    /// The picture came through a browser's screen sharing.
    pub browser: bool,
    /// Whose letters the text has that the operating system draws.
    pub letters: LetterSet,
    /// The answers of earlier pictures; None when everything is to be worked out.
    pub kept: Option<&'a Kept>,
    /// The panels to look for: `PANELS`, or some of them.
    pub panels: &'a [&'a dyn Panel],
}

/// Reads one picture. The answers are the same with and without remembered ones.
pub fn analyse(pixels: &Pixels, browser: bool, letters: LetterSet, kept: Option<&Kept>) -> Analysis {
    analyse_in_steps(pixels, &Asked { browser, letters, kept, panels: PANELS }, &mut |_| ())
}

/// The same, and calls `done` after each step with its name, so that somebody with a clock can time them: "size", "search", then the name of
/// each panel after its readers.
pub fn analyse_in_steps(pixels: &Pixels, asked: &Asked, done: &mut dyn FnMut(&'static str)) -> Analysis {
    let decided = decided_start(pixels, asked.panels.iter().any(|panel| panel.name() == status_bar::NAME));
    done("size");
    let size = Size::of(decided.start);
    let whole = decided.pixels.view();
    let pointer = Cell::new(None);
    let context = Context { browser: asked.browser, letters: asked.letters, whole, start: decided.start, kept: asked.kept, pointer: &pointer };
    let places: Vec<(&dyn Panel, Result<PanelPlace, NotFound>)> = asked
        .panels
        .iter()
        .map(|panel| {
            let known = decided.bar.clone().filter(|_| panel.name() == status_bar::NAME);
            (*panel, known.unwrap_or_else(|| panel.locate(&context)))
        })
        .collect();
    done("search");

    let mut found = Analysis { scale: size.scale, readings: BTreeMap::new(), areas: BTreeMap::new(), unread: Vec::new() };
    for (panel, place) in &places {
        if let (Err(missing), Some(reader)) = (place, panel.readers().first()) {
            found.unread.extend(passed_on(reader.name(), &missing.unread, (0, 0), size));
        }
    }
    for (panel, place) in &places {
        for reader in panel.readers() {
            let readings = match place {
                Ok(place) => read(*reader, *place, &context),
                Err(missing) => reader.produces().iter().map(|_| missing.reading()).collect(),
            };
            if let Ok(place) = place {
                let said: Vec<Unread> = readings.iter().flat_map(|reading| reading.unread.iter().cloned()).collect();
                let area = reader.area();
                found.unread.extend(passed_on(reader.name(), &said, (place.x + area.x, place.y + area.y), size));
            }
            found.readings.extend(reader.produces().iter().copied().zip(readings));
        }
        done(panel.name());
    }
    for (panel, _) in &places {
        for check in panel.checks() {
            let values: Vec<_> = check.values.iter().filter_map(|name| found.readings.get(name)?.value.as_ref()).collect();
            if values.len() == check.values.len() && !(check.agrees)(&values) {
                found.readings.extend(check.values.iter().map(|name| (*name, Reading::none("disagree"))));
            }
        }
    }
    for (panel, place) in &places {
        let Ok(place) = place else { continue };
        for reader in panel.readers() {
            let area = reader.area();
            let (width, height) = size_of(*place, area, whole);
            let nothing = reader.produces().iter().filter_map(|name| found.readings.get(name)).find(|reading| reading.value.is_none());
            let (x, y) = size.in_the_picture(place.x + area.x, place.y + area.y);
            let read = ReadArea {
                x,
                y,
                width: size.scale * width,
                height: size.scale * height,
                reason: nothing.map_or("", |reading| reading.reason),
                scale: size.scale,
                down: size.down,
                across: size.across,
                browser: asked.browser,
                exact: decided.exact,
            };
            found.areas.insert(reader.name(), read);
        }
    }
    found
}

/// How the pixels of the interface lie in the picture that was given.
#[derive(Clone, Copy)]
struct Size {
    scale: i64,
    down: i64,
    across: i64,
}

impl Size {
    fn of(start: Option<(usize, usize)>) -> Self {
        start.map_or(Self { scale: 1, down: 0, across: 0 }, |(down, across)| Self { scale: 2, down: down as i64, across: across as i64 })
    }

    fn in_the_picture(self, x: i64, y: i64) -> (i64, i64) {
        (self.scale * x + self.across, self.scale * y + self.down)
    }
}

/// An area's width and height, less what lies beyond the picture's right and lower edge where that is allowed. Follows `_size`.
fn size_of(place: PanelPlace, area: AreaSpec, whole: View) -> (i64, i64) {
    if !area.cut {
        return (area.width, area.height);
    }
    ((whole.width() as i64 - place.x - area.x).min(area.width).max(0), (whole.height() as i64 - place.y - area.y).min(area.height).max(0))
}

/// The readings of one reader, one for each value it gives. A fault in it is no more than the reason `failed`. Follows `_read`.
fn read(reader: &dyn Reader, place: PanelPlace, context: &Context) -> Vec<Reading> {
    let (spec, all) = (reader.area(), reader.produces().len());
    let (width, height) = size_of(place, spec, context.whole);
    let inside = |at: i64, length: i64, end: usize| (at >= 0 && at + length <= end as i64).then_some((at as usize, length as usize));
    let across = inside(place.x + spec.x, width, context.whole.width());
    let down = inside(place.y + spec.y, height, context.whole.height());
    let (Some((left, width)), Some((top, height))) = (across, down) else { return vec![Reading::none("off_screen"); all] };
    let mut found = reader.read(context.whole.cut(Area { top, left, height, width }), context).unwrap_or_default();
    found.resize(all, Reading::none(FAILED));
    found
}

/// What is passed on of unread parts, each once, with their places in the picture's own pixels. `corner`: where the places are counted from, in
/// the interface's pixels. Follows `_unread`.
fn passed_on(reader: &'static str, said: &[Unread], corner: (i64, i64), size: Size) -> Vec<UnreadPart> {
    let mut found: Vec<UnreadPart> = Vec::new();
    for one in said {
        let place = one.place.map(|(x, y, width, height)| {
            let (x, y) = size.in_the_picture(corner.0 + x, corner.1 + y);
            (x, y, size.scale * width, size.scale * height)
        });
        let part = UnreadPart { reader, part: one.part, code: one.code, facts: one.facts.clone(), place };
        if !found.contains(&part) {
            found.push(part);
        }
    }
    found
}
