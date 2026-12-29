//! Everything that can be read from one picture: the interface's size, the panels, their values, and what must agree.
//! Follows `analyse` in `leafpeek/engine/analysis.py`.

use std::borrow::Cow;
use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};
use std::panic::{AssertUnwindSafe, catch_unwind};

use picture::{Area, LetterSet, Pixels, View, every_other};
use types::rules::Reasons;
use types::{Analysis, Place, ReadArea, Reading, Unread, UnreadPart, Values};

use crate::change_channel::ChannelPanel;
use crate::character_info::CharacterInfoWindow;
use crate::descriptions::DescriptionPanel;
use crate::dragged_item::DraggedItemPanel;
use crate::gain_messages::GainMessages;
use crate::inventory::InventoryWindow;
use crate::kept::Kept;
use crate::minimap::Minimap;
use crate::panels::{AreaSpec, Context, FAILED, Fault, NotFound, Panel, PanelPlace, Reader, ShopPlaces};
use crate::player_shop::{PlayerShopWindow, Refused};
use crate::scale::{Decided, decided_start};
use crate::shop::ShopWindow;
use crate::status_bar::{self, StatusBar};
use crate::to_sell::ToSellWindow;

/// The panels that the trial's answer books compare, which name no others: `rust/books/made.jsonl`.
pub static PANELS: &[&dyn Panel] = &[&StatusBar, &ShopWindow];

/// Every panel, in the order in which Python has their extensions (`BUILT_IN_EXTENSIONS`). The order counts: readers of one picture share what they
/// found out. The last three, "To sell", the dragged item and "Character Info", Python does not have.
pub static ALL: &[&dyn Panel] = &[
    &StatusBar,
    &GainMessages,
    &ShopWindow,
    &PlayerShopWindow,
    &InventoryWindow,
    &DescriptionPanel,
    &Minimap,
    &ChannelPanel,
    &ToSellWindow,
    &DraggedItemPanel,
    &CharacterInfoWindow,
];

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
    /// The panels to look for: `ALL`, or some of them.
    pub panels: &'a [&'a dyn Panel],
}

/// What more the analysis can be told, for an engine that follows a stream of pictures. The default is a whole picture of which everything is wanted.
#[derive(Clone, Copy, Default)]
pub struct Wanted<'a> {
    /// How the picture was made, when it was sent in parts: the interface's size is then not searched for, and only the panels it names are looked
    /// for, each in its place.
    pub parts: Option<&'a Parts>,
    /// The names of the panels whose contents somebody needs, None for all. The others are looked for too, but for those that
    /// are `Panel::only_when_needed`, and no reader of theirs runs.
    pub needed: Option<&'a BTreeSet<&'static str>>,
    /// Where a player's shop was in the picture before (`ShopPlaces::before`).
    pub shop_was: Option<PanelPlace>,
}

/// What an engine is told beside the answers.
pub struct Found {
    pub analysis: Analysis,
    /// The values of the panels that were not looked for, since the picture's parts do not name them.
    pub unseen: BTreeSet<&'static str>,
    /// The panels that the parts name and that were not found in their places.
    pub lost: BTreeSet<&'static str>,
    /// The readers that had a fault in LeafPeek itself, and what it was: for a log. Their values have the reason `failed`.
    pub faults: Vec<(&'static str, Fault)>,
    /// The readers that said something of an unread part that their panel does not declare (`Panel::reasons`). It was left out.
    pub undeclared: BTreeSet<&'static str>,
    /// Why the seller's name of an open player shop was left unread, for the log alone.
    pub refused: Option<Refused>,
}

/// The reason of a panel that was found and not read, or not even looked for, since nobody needs what stands in it.
pub const NOT_NEEDED: &str = "not_needed";
/// The reason of a panel that a picture sent in parts does not name.
pub const NOT_LOOKED_FOR: &str = "not_looked_for";

/// Reads one picture. The answers are the same with and without remembered ones.
pub fn analyse(pixels: &Pixels, browser: bool, letters: LetterSet, kept: Option<&Kept>) -> Analysis {
    analyse_in_steps(pixels, &Asked { browser, letters, kept, panels: PANELS }, &mut |_| ())
}

/// The same, and calls `done` after each step with its name, so that somebody with a clock can time them: "size", "search", then the name of
/// each panel after its readers.
pub fn analyse_in_steps(pixels: &Pixels, asked: &Asked, done: &mut dyn FnMut(&'static str)) -> Analysis {
    analyse_wanted(pixels, asked, Wanted::default(), done).analysis
}

/// The same for what an engine needs. Follows `_analyse`.
pub fn analyse_wanted(pixels: &Pixels, asked: &Asked, wanted: Wanted, done: &mut dyn FnMut(&'static str)) -> Found {
    let decided = match wanted.parts {
        Some(parts) => as_sent_in_parts(pixels, parts),
        None => decided_start(pixels, asked.panels.iter().any(|panel| panel.name() == status_bar::NAME)),
    };
    done("size");
    let size = Size::of(decided.start);
    let whole = decided.pixels.view();
    let (pointer, refused) = (Cell::new(None), Cell::new(None));
    let shop = Cell::new(ShopPlaces { before: wanted.shop_was, now: None });
    let context = Context { browser: asked.browser, letters: asked.letters, whole, start: decided.start, kept: asked.kept, pointer: &pointer, refused: &refused, shop: &shop };
    let named = wanted.parts.and_then(|parts| parts.places.as_deref());
    let unnamed = |panel: &dyn Panel| named.is_some_and(|places| !places.iter().any(|(name, _)| *name == panel.name()));
    let unneeded = |panel: &dyn Panel| wanted.needed.is_some_and(|needed| !needed.contains(panel.name()));
    let mut lost = BTreeSet::new();
    let places: Vec<(&dyn Panel, Result<PanelPlace, NotFound>)> = asked
        .panels
        .iter()
        .map(|panel| {
            if unnamed(*panel) {
                return (*panel, Err(NotFound::because(NOT_LOOKED_FOR)));
            }
            if panel.only_when_needed() && unneeded(*panel) {
                return (*panel, Err(NotFound::because(NOT_NEEDED)));
            }
            let known = decided.bar.clone().filter(|_| panel.name() == status_bar::NAME);
            let mut place = known.unwrap_or_else(|| locate(*panel, &context));
            if let Some((_, sent)) = named.and_then(|places| places.iter().find(|(name, _)| *name == panel.name())) {
                place = in_its_part(*panel, place, *sent, &context);
                if place.is_err() {
                    lost.insert(panel.name());
                }
            }
            (*panel, place)
        })
        .collect();
    done("search");

    let mut found = Analysis { scale: size.scale, readings: BTreeMap::new(), areas: BTreeMap::new(), unread: Vec::new() };
    let (mut unseen, mut faults, mut undeclared) = (BTreeSet::new(), Vec::new(), BTreeSet::new());
    for (panel, place) in &places {
        if let (Err(missing), Some(reader), false) = (place, panel.readers().first(), unneeded(*panel)) {
            found.unread.extend(passed_on(reader.name(), &missing.unread, &panel.reasons(), (0, 0), size, &mut undeclared));
        }
    }
    for (panel, place) in &places {
        let (unnamed, left_out) = (unnamed(*panel), unneeded(*panel));
        for reader in panel.readers() {
            let readings = match place {
                Ok(_) if left_out => vec![Reading::none(NOT_NEEDED); reader.produces().len()],
                Ok(place) => read(*reader, *place, &context).unwrap_or_else(|fault| {
                    faults.push((reader.name(), fault));
                    vec![Reading::none(FAILED); reader.produces().len()]
                }),
                Err(missing) => reader.produces().iter().map(|_| missing.reading()).collect(),
            };
            if let Ok(place) = place {
                let said: Vec<Unread> = readings.iter().flat_map(|reading| reading.unread.iter().cloned()).collect();
                let area = reader.area();
                found.unread.extend(passed_on(reader.name(), &said, &panel.reasons(), (place.x + area.x, place.y + area.y), size, &mut undeclared));
            }
            for (name, reading) in reader.produces().iter().copied().zip(readings) {
                if unnamed || left_out {
                    // It takes no value away that another panel gives too, which was looked for or is needed.
                    if unnamed && !found.readings.contains_key(name) {
                        unseen.insert(name);
                    }
                    found.readings.entry(name).or_insert(reading);
                } else {
                    found.readings.insert(name, reading);
                    unseen.remove(name);
                }
            }
        }
        done(panel.name());
    }
    for (panel, _) in &places {
        for check in panel.checks() {
            let read = |name: &&'static str| Some((*name, Some(found.readings.get(name)?.value.clone()?)));
            let values: Option<Vec<_>> = check.values().iter().map(read).collect();
            if values.is_some_and(|values| !check.agrees(&Values(values))) {
                found.readings.extend(check.values().iter().map(|name| (*name, Reading::none("disagree"))));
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
    Found { analysis: found, unseen, lost, faults, undeclared, refused: refused.get() }
}

/// What the readers are given of a picture that was sent in parts. Whoever put it together repeated each pixel of the interface, so every other one is
/// taken, however its sender halved it.
fn as_sent_in_parts<'a>(pixels: &'a Pixels, parts: &Parts) -> Decided<'a> {
    let Some((top, left)) = parts.start else { return Decided { pixels: Cow::Borrowed(pixels), start: None, exact: parts.exact, bar: None } };
    let blocks = |length: usize, start: usize| length.saturating_sub(start) / 2 * 2;
    let area = Area { top, left, height: blocks(pixels.height(), top), width: blocks(pixels.width(), left) };
    Decided { pixels: Cow::Owned(every_other(pixels.view().cut(area))), start: parts.start, exact: parts.exact, bar: None }
}

/// Follows `_locate`: a panel whose search breaks off is `failed`, and the others go on.
pub(crate) fn locate(panel: &dyn Panel, context: &Context) -> Result<PanelPlace, NotFound> {
    catch_unwind(AssertUnwindSafe(|| panel.locate(context))).unwrap_or_else(|_| Err(NotFound::because(FAILED)))
}

/// The panel's place when all that its readers look at lies in the part of the picture that was sent for it. `found` is what the search said, which
/// speaks of a picture that is black beside its parts.
fn in_its_part(panel: &dyn Panel, found: Result<PanelPlace, NotFound>, sent: Place, context: &Context) -> Result<PanelPlace, NotFound> {
    // The panel's own reason, such as `not_open`, would speak of the whole picture.
    let found = found.map_err(|_| NotFound::because("not_in_its_place"))?;
    let fits = |place: &PanelPlace| panel.readers().iter().all(|reader| was_sent(*place, reader.area(), sent, context.whole));
    let mut inside = panel.in_a_part(context, found).into_iter().filter(fits);
    match (inside.next(), inside.next()) {
        (Some(place), None) => Ok(place),
        _ => Err(NotFound::because("moved")),
    }
}

/// Whether an area lies wholly in the part that was sent. What lies off the picture does not count. Follows `_in_its_place`.
fn was_sent(place: PanelPlace, area: AreaSpec, (left, top, width, height): Place, whole: View) -> bool {
    let (x, y) = (place.x + area.x, place.y + area.y);
    x.max(0) >= left && y.max(0) >= top && (x + area.width).min(whole.width() as i64) <= left + width && (y + area.height).min(whole.height() as i64) <= top + height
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

/// The readings of one reader, one for each value it gives. A reader that breaks off ends nothing else. Follows `_read`.
fn read(reader: &dyn Reader, place: PanelPlace, context: &Context) -> Result<Vec<Reading>, Fault> {
    let (spec, all) = (reader.area(), reader.produces().len());
    let (width, height) = size_of(place, spec, context.whole);
    let inside = |at: i64, length: i64, end: usize| (at >= 0 && at + length <= end as i64).then_some((at as usize, length as usize));
    let across = inside(place.x + spec.x, width, context.whole.width());
    let down = inside(place.y + spec.y, height, context.whole.height());
    let (Some((left, width)), Some((top, height))) = (across, down) else { return Ok(vec![Reading::none("off_screen"); all]) };
    let area = context.whole.cut(Area { top, left, height, width });
    let mut found = catch_unwind(AssertUnwindSafe(|| reader.read(area, context))).unwrap_or(Err(Fault("it broke off")))?;
    found.resize(all, Reading::none(FAILED));
    Ok(found)
}

/// What is passed on of unread parts, each once, with their places in the picture's own pixels: all that `reasons` allow. A reader that says something
/// else goes to `undeclared`. `corner`: where the places are counted from, in the interface's pixels. Follows `_unread`.
fn passed_on(reader: &'static str, said: &[Unread], reasons: &Reasons, corner: (i64, i64), size: Size, undeclared: &mut BTreeSet<&'static str>) -> Vec<UnreadPart> {
    let mut found: Vec<UnreadPart> = Vec::new();
    for one in said {
        if !reasons.allow(one) {
            undeclared.insert(reader);
            continue;
        }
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

/// The picture as the readers saw it, with the interface at its normal size: what an area's place, less its block start and divided by its scale,
/// points into. Follows `interface`.
pub fn interface<'a>(pixels: &'a Pixels, area: &ReadArea) -> Cow<'a, Pixels> {
    if area.scale == 1 {
        return Cow::Borrowed(pixels);
    }
    let blocks = pixels.view().cut(Area { top: area.down as usize, left: area.across as usize, height: pixels.height(), width: pixels.width() });
    Cow::Owned(if area.exact { every_other(blocks) } else { picture::halved(blocks) })
}

/// Where an area starts in the picture that `interface` gives for it. Follows `corner`.
pub fn corner(area: &ReadArea) -> (i64, i64) {
    ((area.x - area.across).div_euclid(area.scale), (area.y - area.down).div_euclid(area.scale))
}
