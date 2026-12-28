//! What the overlay keeps clear, and how it is held steady. Follows "keep-out" and "steady" in `leafpeek/host/overlay_layout.py`.

use std::collections::BTreeMap;

use types::Json;

use crate::Ordered;
use crate::{Rect, Size, Sizes};

/// Times, in seconds. An area moves things only once it has been in the view this long.
const SETTLE: f64 = 0.5;
/// A settled area that is gone or replaced is still kept clear this long; sizes shrink after this long; a card goes back to an earlier column only this
/// long after its last move.
pub(crate) const HOLD: f64 = 3.0;
/// The cards move up again only once no minimap has reached as far down as the held one for this long.
const RISE: f64 = 60.0;
/// A rectangle that moved by this many pixels or fewer is the same area.
const SAME: f64 = 2.0;

/// The areas that are more to the layout than their names: the minimap, the whole open minimap, the status bar's band, and the description under
/// the mouse, the only area that dims rather than moves things.
pub const MINIMAP: &str = "minimap";
pub const MINIMAP_PICTURE: &str = "minimap_picture";
pub const STATUS_BAR: &str = "status_bar";
pub const DESCRIPTIONS: &str = "descriptions";

/// The band begins this far above the status bar, or this far above the picture's bottom when that is not found; in interface pixels.
const BAND_MARGIN: f64 = 24.0;
const BAND_UNFOUND: f64 = 55.0;
/// Where the cards' columns begin from the top, in interface pixels; lower under a taller minimap.
pub(crate) const COLUMN_TOP: f64 = 142.0;

#[derive(Debug, Clone, PartialEq)]
pub struct KeepOut {
    pub rect: Rect,
    pub name: String,
    /// It only dims what meets it; every other area moves things.
    pub dims: bool,
    /// Whether it dims what the player dragged onto it. The map's picture does not, since it is not read.
    pub dims_dragged: bool,
}

impl KeepOut {
    pub fn new(rect: Rect, name: &str) -> Self {
        Self { rect, name: name.to_string(), dims: false, dims_dragged: true }
    }
}

/// The view's `areas`, read leniently: an older host sends none, and a wrong entry is left out.
pub fn view_areas(view: &Json) -> BTreeMap<String, Rect> {
    let area = |entry: &Json| {
        let [x, y, width, height] = entry.list()? else { return None };
        Some(Rect::new(finite(x)?, finite(y)?, finite(width)?, finite(height)?))
    };
    let areas = view.get("areas").and_then(Json::object);
    areas.into_iter().flat_map(|areas| areas.iter()).filter_map(|(name, entry)| Some((name.to_string(), area(entry)?))).collect()
}

/// A number of the view, when it is one. Follows `_number`.
pub fn finite(value: &Json) -> Option<f64> {
    value.number().filter(|number| number.is_finite())
}

/// Everything that the overlay keeps clear: the status bar's band across the whole width, and every area (as steadied) with its margin, the minimap's
/// cut at its right edge. `status_bar` is where the view says that the status bar begins; `minimap_picture` is the whole open minimap
/// (`MinimapPicture`), whose lower part no area covers.
pub fn keep_out(status_bar: Option<f64>, sizes: &Sizes, picture: Size, areas: &Ordered<Vec<Rect>>, minimap_right: Option<f64>, minimap_picture: Option<Rect>) -> Vec<KeepOut> {
    let top = status_bar.map_or(picture.1 - BAND_UNFOUND * sizes.u, |top| top - BAND_MARGIN * sizes.u);
    let mut found = vec![KeepOut::new(Rect::new(0.0, top, picture.0, f64::max(picture.1 - top, 0.0)), STATUS_BAR)];
    for (name, rects) in areas.iter() {
        for rect in rects {
            let edge = minimap_right.filter(|&right| name == MINIMAP && rect.x < right && right < rect.right());
            let rect = Rect { width: edge.map_or(rect.width, |right| right - rect.x), ..*rect };
            found.push(KeepOut { dims: name == DESCRIPTIONS, ..KeepOut::new(rect.grown(sizes.margin), name) });
        }
    }
    found.extend(minimap_picture.map(|rect| KeepOut { dims_dragged: false, ..KeepOut::new(rect.grown(sizes.margin), MINIMAP_PICTURE) }));
    found
}

/// What to keep clear for the dock, the notices and the quiet line. The minimap's picture is held as wide as it was for up to a minute, for the
/// cards. These three follow the edge that it has now, so for them it ends there.
pub fn beside_the_minimap(keep: &[KeepOut], minimap_right: Option<f64>, sizes: &Sizes) -> Vec<KeepOut> {
    let mut keep = keep.to_vec();
    if let Some(right) = minimap_right {
        for KeepOut { rect, .. } in keep.iter_mut().filter(|one| one.name == MINIMAP_PICTURE) {
            rect.width = f64::max(0.0, f64::min(rect.width, right + sizes.margin - rect.x));
        }
    }
    keep
}

/// Where the band begins, from what is kept clear.
pub(crate) fn band_of(keep: &[KeepOut], picture: Size) -> f64 {
    keep.iter().find(|one| one.name == STATUS_BAR).map_or(picture.1, |band| band.rect.y)
}

#[derive(Debug, Clone)]
struct Seen {
    rect: Rect,
    first: f64,
    /// When it was first missed from the view, or replaced.
    gone: Option<f64>,
}

/// The areas that move things, steadied. An area counts once it has been in the view for half a second; a settled one that is gone, or replaced by
/// another rectangle under the same name, is held for 3 s more. The minimap's right edge is held with its area.
#[derive(Debug, Clone, Default)]
pub struct Steady {
    seen: Ordered<Vec<Seen>>,
    edge: Option<f64>,
}

impl Steady {
    /// The areas to keep clear now, in the order in which their names came, and the minimap's right edge. The first thing met decides where the dock and
    /// the notices go, so the order counts. That of areas that came together is left to chance in Python; here it is the order of their names.
    pub fn update(&mut self, areas: &BTreeMap<String, Rect>, minimap_right: Option<f64>, now: f64) -> (Ordered<Vec<Rect>>, Option<f64>) {
        for name in areas.keys() {
            self.seen.entry(name);
        }
        for (name, seen) in self.seen.iter_mut() {
            let mut current = areas.get(name).copied();
            seen.retain_mut(|one| {
                if one.gone.is_none() && current.is_some_and(|rect| close(&one.rect, &rect)) {
                    current = None; // the area is still this one
                    return true;
                }
                let gone = *one.gone.get_or_insert(now);
                gone - one.first >= SETTLE && now - gone < HOLD
            });
            seen.extend(current.map(|rect| Seen { rect, first: now, gone: None }));
        }
        self.seen.retain(|seen| !seen.is_empty());
        let settled = |seen: &Vec<Seen>| -> Vec<Rect> { seen.iter().filter(|one| one.gone.unwrap_or(now) - one.first >= SETTLE).map(|one| one.rect).collect() };
        let found = self.seen.iter().map(|(name, seen)| (name.to_owned(), settled(seen))).filter(|(_, rects)| !rects.is_empty()).collect();
        if minimap_right.is_some() && areas.contains_key(MINIMAP) {
            self.edge = minimap_right;
        } else if self.seen.get(MINIMAP).is_none() {
            self.edge = None;
        }
        (found, self.edge)
    }
}

fn close(a: &Rect, b: &Rect) -> bool {
    [(a.x, b.x), (a.y, b.y), (a.width, b.width), (a.height, b.height)].iter().all(|(one, other)| (one - other).abs() <= SAME)
}

/// Sizes that grow at once and shrink only after they have been smaller for a while.
#[derive(Debug, Clone)]
pub(crate) struct Held<K> {
    /// The size held, and since when a smaller one has been asked.
    held: BTreeMap<K, (f64, Option<f64>)>,
}

impl<K> Default for Held<K> {
    fn default() -> Self {
        Self { held: BTreeMap::new() }
    }
}

impl<K: Ord> Held<K> {
    /// What `keep` would give, without keeping it.
    pub(crate) fn see(&self, key: &K, value: f64, now: f64) -> f64 {
        match self.held.get(key) {
            Some(&(held, since)) if value < held && since.is_none_or(|since| now - since < HOLD) => held,
            _ => value,
        }
    }

    pub(crate) fn keep(&mut self, key: K, value: f64, now: f64) -> f64 {
        self.keep_for(key, value, now, HOLD)
    }

    fn keep_for(&mut self, key: K, value: f64, now: f64, hold: f64) -> f64 {
        let entry = self.held.entry(key).or_insert((value, None));
        let since = entry.1.unwrap_or(now);
        *entry = if value >= entry.0 || now - since >= hold { (value, None) } else { (entry.0, Some(since)) };
        entry.0
    }

    /// Drops the size held, so that the next one asked is taken as it is.
    pub(crate) fn forget(&mut self, key: &K) {
        self.held.remove(key);
    }

    pub(crate) fn forget_where(&mut self, which: impl Fn(&K) -> bool) {
        self.held.retain(|key, _| !which(key));
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Edge {
    Right,
    Bottom,
}

/// The open minimap, from its area's top left corner to where it ends on the right and below, held so that the cards do not move at each change of
/// map. It grows at once, and shrinks only after 60 s in which no minimap reached as far. It is dropped 3 s after a minimap last reached the cards'
/// column, and at once when the picture's size or the interface's scale changes, or the minimap is moved up or down, since the held edges are places in
/// the old picture.
#[derive(Debug, Clone, Default)]
pub struct MinimapPicture {
    edges: Held<Edge>,
    /// The picture's size and the scale that the edges are for.
    of: Option<(Size, f64)>,
    rect: Option<Rect>,
    /// The area's top that the edges are for.
    top: f64,
    /// When a minimap last reached the column.
    reached: f64,
}

impl MinimapPicture {
    /// What to keep clear in this picture, from the minimap's area and its two edges there.
    pub fn update(&mut self, area: Option<Rect>, right: Option<f64>, bottom: Option<f64>, sizes: &Sizes, picture: Size, now: f64) -> Option<Rect> {
        if self.of != Some((picture, sizes.u)) {
            self.of = Some((picture, sizes.u));
            self.drop();
        }
        match (area, right, bottom) {
            // One that ends higher than this leaves the column's top where it is.
            (Some(area), Some(right), Some(bottom)) if bottom + sizes.margin + sizes.gap > COLUMN_TOP * sizes.u => {
                // Its left says nothing: it differs from map to map where the minimap is very wide.
                if self.rect.is_some() && (area.y - self.top).abs() > SAME * sizes.u {
                    self.drop();
                }
                if self.rect.is_none() {
                    self.top = area.y;
                }
                self.reached = now;
                let width = self.edges.keep_for(Edge::Right, right, now, RISE) - area.x;
                let height = self.edges.keep_for(Edge::Bottom, bottom, now, RISE) - area.y;
                self.rect = Some(Rect { width, height, ..area });
            }
            _ if now - self.reached >= HOLD => self.drop(),
            _ => {}
        }
        self.rect
    }

    fn drop(&mut self) {
        self.edges = Held::default();
        self.rect = None;
    }
}
