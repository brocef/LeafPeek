//! Where the mouse pointer's hand is over a reader's window, found by its pictures (`templates/pointer-hand/`, one for each form the game draws), so
//! that a count which it partly covers is left unread. Follows `leafpeek/builtin/pointer.py`.
//!
//! Python counts with correlations and Fourier transforms, and asks a slower test where a count is too near a limit to be sure. Here pixels are
//! counted one by one, so every count is exact and one test decides. That gives the same hands.

use std::cell::LazyCell;
use std::sync::LazyLock;

use picture::{Area, Bits, Counted, Grid, Mask, Pixels, Shape, Test, View, any, count, dilated, marked, places_holding};
use types::Place;

use crate::kept;
use crate::panels::{Context, Fault};
use crate::slots::{HAND_CREAMS, HAND_SHADES};
use crate::tables::item_pictures::farthest;
use crate::tables::templates::POINTER_HANDS;

/// The side of each form's picture.
pub const SIZE: usize = 32;
/// How far a form's top left may lie outside the area.
const OUT: usize = SIZE - 1;
/// The fewest of a form's own pixels (those in the hand's colours) inside the area for a find.
const HAND_SEEN: u32 = 8;
/// In a browser's pictures a pixel fits when each channel is at most this far from the form's. There 3/4 of a form's pixels must fit, and 1/4 of its
/// black outline: a flat pale area is near enough to the hand's light colours, but has no outline.
const NEAR_HAND_PICTURE: u8 = 24;
const HAND_SHARE: f64 = 0.75;
const OUTLINE_SHARE: f64 = 0.25;
/// A browser's outline pixels in the first, rough test: every channel at most this.
const DARK_LIMIT: u8 = 2 * NEAR_HAND_PICTURE;
/// An item being dragged is drawn beside the hand, which is closed then: so far down and across from the hand's picture. Its place is taken `AROUND`
/// wider on every side.
const DRAGGED: (i64, i64) = (-5, -5);
const AROUND: i64 = 2;
const CARRIES: [&str; 2] = ["closed", "closed-thumb-out"];
/// How many columns left and right of the inventory's window a hand is looked for whose item reaches a slot.
pub const BESIDE: (usize, usize) = (4, 16);
const BLACK: [u8; 3] = [0; 3];
const WHITE: [u8; 3] = [255; 3];

/// A form of the hand at a place, counted from the corner of an area or of the whole picture. It can begin up to 31 pixels outside an area.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Placed {
    /// The form's place in the list of forms.
    form: usize,
    pub top: i64,
    pub left: i64,
}

impl Placed {
    /// The name of the form, such as "open".
    pub fn name(&self) -> &'static str {
        POINTER_HANDS.get(self.form).map_or("", |(name, _)| name)
    }

    /// Whether a pixel of the hand lies in this place (x, y, width, height), counted from the same corner. Follows `_lies_on` of
    /// `leafpeek/builtin/descriptions.py`.
    pub fn lies_on(&self, (x, y, width, height): Place) -> bool {
        FORMS.all.get(self.form).is_some_and(|form| {
            let inside = |(down, right, _): &(usize, usize, [u8; 3])| {
                let (row, column) = (self.top + *down as i64, self.left + *right as i64);
                (y..y + height).contains(&row) && (x..x + width).contains(&column)
            };
            form.solid.iter().any(inside)
        })
    }

    /// Where the form's picture is the hand and not see-through, 32 x 32. Follows `solid`.
    pub fn solid(&self) -> Mask {
        let within = |row: usize, column: usize| FORMS.all.get(self.form).is_some_and(|form| form.solid.iter().any(|(y, x, _)| (*y, *x) == (row, column)));
        Mask::by_rows(SIZE, SIZE, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if within(row, column) { 255 } else { 0 }]))
    }

    fn moved(self, down: i64, right: i64) -> Self {
        Self { top: self.top + down, left: self.left + right, ..self }
    }
}

/// One form of the hand, with the groups of its pixels that the search counts.
struct Form {
    name: &'static str,
    /// The pixels that are not see-through, each with its row, its column and its colour.
    solid: Vec<(usize, usize, [u8; 3])>,
    /// Those in the hand's own colours. Others, such as the greys of the small mouse that the game draws over two forms, are common in the game's
    /// windows, so they count only in the full comparison.
    own: Shape,
    outline: Shape,
    white: Shape,
    every: Shape,
    /// Whether something is drawn over the hand. Such a form is not looked for in a browser's pictures: the free form finds that hand too.
    covered: bool,
}

struct Forms {
    all: Vec<Form>,
    /// The forms' own colours together: exactly, and as near as in a browser's picture.
    own: Colours,
    near_own: Colours,
}

/// A few colours, and how far a pixel may be from each. For each channel and each of its values a number says by its bits which of the colours allow it,
/// so three look-ups tell of all the colours at once. Whole windows are asked, and going through the colours one by one takes several times as long.
struct Colours([[u16; 256]; 3]);

impl Colours {
    /// Of at most 16 colours; the hand has ten.
    fn new(colours: &[[u8; 3]], limit: u8) -> Self {
        let mut allowed = [[0; 256]; 3];
        for (number, colour) in colours.iter().enumerate().take(16) {
            for (channel, wanted) in allowed.iter_mut().zip(colour) {
                for (value, bits) in (0..=u8::MAX).zip(channel) {
                    *bits |= u16::from(value.abs_diff(*wanted) <= limit) << number;
                }
            }
        }
        Self(allowed)
    }

    /// Where the area has one of the colours.
    fn mask(&self, area: View) -> Mask {
        let [blues, greens, reds] = &self.0;
        let allowed = |channel: &[u16; 256], value: u8| channel.get(usize::from(value)).copied().unwrap_or(0);
        marked(area, |[blue, green, red]| allowed(blues, *blue) & allowed(greens, *green) & allowed(reds, *red) != 0)
    }
}

static FORMS: LazyLock<Forms> = LazyLock::new(|| {
    let all: Vec<Form> = POINTER_HANDS.iter().map(|(name, picture)| Form::new(name, &picture.with_see_through())).collect();
    let mut colours: Vec<_> = all.iter().flat_map(|form| form.solid.iter().map(|(_, _, colour)| *colour)).filter(is_own).collect();
    colours.sort_unstable();
    colours.dedup();
    Forms { all, own: Colours::new(&colours, 0), near_own: Colours::new(&colours, NEAR_HAND_PICTURE) }
});

fn is_own(colour: &[u8; 3]) -> bool {
    HAND_CREAMS.contains(colour) || HAND_SHADES.contains(colour)
}

impl Form {
    fn new(name: &'static str, picture: &Pixels<4>) -> Self {
        let part = |is: &dyn Fn(&[u8; 3]) -> bool| Shape::new(marked(picture.view(), |[blue, green, red, solid]| *solid > 0 && is(&[*blue, *green, *red])).view());
        let other = |colour: &[u8; 3]| !is_own(colour) && *colour != BLACK && *colour != WHITE;
        let mut solid = Vec::new();
        for (row, pixels) in picture.view().rows().enumerate() {
            solid.extend(pixels.iter().enumerate().filter(|(_, pixel)| pixel[3] > 0).map(|(column, [blue, green, red, _])| (row, column, [*blue, *green, *red])));
        }
        Self {
            name,
            solid,
            own: part(&is_own),
            outline: part(&|colour| *colour == BLACK),
            white: part(&|colour| *colour == WHITE),
            every: part(&|_| true),
            covered: part(&other).pixels() > 0,
        }
    }

    /// The pixels of the form that lie inside the area with the form at this place: each one's colour, and the area's there.
    fn over<'a>(&'a self, area: View<'a>, (row, column): (usize, usize)) -> impl Iterator<Item = ([u8; 3], [u8; 3])> + 'a {
        self.solid.iter().filter_map(move |(down, right, colour)| {
            let (y, x) = ((row + down).checked_sub(OUT)?, (column + right).checked_sub(OUT)?);
            Some((*colour, area.pixel(y, x)?))
        })
    }
}

/// Where the pointer's hand is over this area, as a mask of its size, or None when it is not. In a browser's pictures it is a pixel wider all round, for
/// the blur. `dragging`: an item can be dragged here, so the place of one beside a closed hand belongs to the mask too, whether or not there is one.
/// Follows `hand_over`.
pub fn hand_over(area: View, dragging: bool, context: &Context) -> Result<Option<Mask>, Fault> {
    Ok(mask_of(&finds(area, context)?, area, dragging, context.browser))
}

/// `hand_over` that searches this area alone, whatever hand another window showed: as Python does it outside of the reading of a picture, for the developers' tools.
pub fn hand_over_alone(area: View, context: &Context) -> Result<Option<Mask>, Fault> {
    Ok(mask_of(&search(area, context)?, area, false, context.browser))
}

/// The same for a window at this place of the picture over whose sides an item can be dragged; the mask is the window's. The item reaches in from a hand
/// that is outside the window but for a few pixels, so the hand is looked for `beside` the window too, so many columns left and right, and so many rows
/// `below` it. `pixels` is `context.whole` or a cut-out of it. Follows `hand_dragging`, whose usual `beside` is `BESIDE`, and `below` 0.
pub fn hand_dragging(pixels: View, window: Area, beside: (usize, usize), below: usize, context: &Context) -> Result<Option<Mask>, Fault> {
    dragged_over(pixels, window, beside, below, |area| Ok(mask_of(&finds(area, context)?, area, true, context.browser)))
}

/// `hand_dragging` that searches this window alone, whatever hand another window showed, and tells none: as Python does it after the readers have run
/// (`leafpeek/engine/learning.py`), where no picture is shared.
pub fn hand_dragging_alone(pixels: View, window: Area, beside: (usize, usize), below: usize, context: &Context) -> Result<Option<Mask>, Fault> {
    dragged_over(pixels, window, beside, below, |area| Ok(mask_of(&search(area, context)?, area, true, context.browser)))
}

fn dragged_over(pixels: View, window: Area, beside: (usize, usize), below: usize, over: impl FnOnce(View) -> Result<Option<Mask>, Fault>) -> Result<Option<Mask>, Fault> {
    let before = beside.0.min(window.left);
    let wider = Area { top: window.top, left: window.left - before, height: window.height + below, width: before + window.width + beside.1 };
    let mask = over(pixels.cut(wider))?;
    let its = mask.map(|mask| mask.view().cut(Area { top: 0, left: before, height: window.height, width: window.width }).copied());
    Ok(its.filter(|mask| any(mask.view())))
}

/// The area's pixels that these hands cover; None without a hand.
fn mask_of(found: &[Placed], area: View, dragging: bool, browser: bool) -> Option<Mask> {
    if found.is_empty() {
        return None;
    }
    let mut mask = Grid::filled(area.height(), area.width(), [0]);
    let mut cover = |row: i64, columns: std::ops::Range<i64>| {
        let Ok(row) = usize::try_from(row) else { return };
        let (from, to) = (columns.start.max(0) as usize, columns.end.max(0) as usize);
        mask.row_mut(row).iter_mut().take(to).skip(from).for_each(|pixel| *pixel = [255]);
    };
    for placed in found {
        for (row, column, _) in FORMS.all.get(placed.form).into_iter().flat_map(|form| &form.solid) {
            let column = placed.left + *column as i64;
            cover(placed.top + *row as i64, column..column + 1);
        }
        if dragging && CARRIES.contains(&placed.name()) {
            let (top, left) = (placed.top + DRAGGED.0 - AROUND, placed.left + DRAGGED.1 - AROUND);
            let side = SIZE as i64 + 2 * AROUND;
            (top..top + side).for_each(|row| cover(row, left..left + side));
        }
    }
    let mask = Mask::new(area.height(), area.width(), mask.values().to_vec()).unwrap_or_default();
    Some(if browser { dilated(mask.view(), 3, 3) } else { mask })
}

/// Each place where a form fits this area.
///
/// The game draws one pointer in a picture. Once one window of a game's own picture is searched, and exactly one of the hands found lies wholly inside
/// the picture with every pixel the form's own, that is taken as the pointer (`context.pointer`): every window from then on, the one searched included,
/// gets that hand where enough of it falls inside, or nothing, and is not searched. So the order in which windows are read can change an answer, as in
/// Python. In a browser's pictures each area is searched alone. Follows `finds`.
pub fn finds(area: View, context: &Context) -> Result<Vec<Placed>, Fault> {
    if context.browser || area.height() == 0 || area.width() == 0 {
        return search(area, context);
    }
    let (down, right) = (area.area().top as i64, area.area().left as i64);
    if context.pointer.get().is_none() {
        let found = search(area, context)?;
        let mut complete = found.iter().map(|placed| placed.moved(down, right)).filter(|placed| whole(context.whole, *placed));
        let (Some(only), None) = (complete.next(), complete.next()) else { return Ok(found) };
        context.pointer.set(Some(only));
    }
    let here = context.pointer.get().map(|placed| placed.moved(-down, -right));
    Ok(here.filter(|placed| seen(*placed, (area.height(), area.width()))).into_iter().collect())
}

/// Whether enough of the hand's own pixels fall inside an area of this size.
fn seen(placed: Placed, size: (usize, usize)) -> bool {
    let at = |start: i64, length: usize| usize::try_from(start + OUT as i64).ok().filter(|place| *place < length + OUT);
    let (Some(row), Some(column), Some(form)) = (at(placed.top, size.0), at(placed.left, size.1), FORMS.all.get(placed.form)) else { return false };
    form.own.inside(size, row, column) >= HAND_SEEN
}

/// Whether the hand lies wholly inside the picture with every one of its pixels exactly the form's colour. Follows `_whole`.
fn whole(picture: View, placed: Placed) -> bool {
    let (Ok(top), Ok(left), Some(form)) = (usize::try_from(placed.top), usize::try_from(placed.left), FORMS.all.get(placed.form)) else { return false };
    let hand = picture.cut(Area { top, left, height: SIZE, width: SIZE });
    (hand.height(), hand.width()) == (SIZE, SIZE) && form.over(hand, (OUT, OUT)).all(|(its, seen)| its == seen)
}

/// Each place where a form fits this area, searched in this area alone. The answers for a few windows are remembered. Follows `search`.
pub fn search(area: View, context: &Context) -> Result<Vec<Placed>, Fault> {
    let work = || Ok(if context.browser { searched_near(area) } else { searched_exactly(area) });
    kept::answer(context, "pointer", 6, |key| _ = key.pixels(area), work)
}

fn placed(form: usize, (row, column): (usize, usize)) -> Placed {
    Placed { form, top: row as i64 - OUT as i64, left: column as i64 - OUT as i64 }
}

/// In the game's own pictures: every pixel of the form inside the area has exactly its colour, and at least `HAND_SEEN` of its own are inside. First
/// come the places where all its own pixels fall on the hand's colours; those are few, and are compared in full.
fn searched_exactly(area: View) -> Vec<Placed> {
    let forms = &*FORMS;
    let mask = forms.own.mask(area);
    if count(mask.view()) < HAND_SEEN as usize {
        return Vec::new();
    }
    let mask = Bits::new(mask.view());
    let held = mask.held();
    let mut found = Vec::new();
    for (number, form) in forms.all.iter().enumerate() {
        let places = places_holding([Test { mask: &mask, held: &held, shape: &form.own, share: 1.0, least: HAND_SEEN }]);
        let places = places.iter().map(|place| (place.row, place.column));
        found.extend(places.filter(|at| form.over(area, *at).all(|(its, seen)| its == seen)).map(|at| placed(number, at)));
    }
    found
}

/// In a browser's pictures: enough of the form's pixels are near its colours, and enough of its outline is near black. Of places that overlap only the
/// one with the largest share is kept, since another form fits the blurred hand nearly as well a few pixels away. Follows `_browser_placements`,
/// whose tests are asked in another order.
fn searched_near(area: View) -> Vec<Placed> {
    let forms = &*FORMS;
    let near = |colour: [u8; 3]| marked(area, move |pixel| farthest(*pixel, colour) <= NEAR_HAND_PICTURE);
    let own = forms.near_own.mask(area);
    if count(own.view()) < HAND_SEEN as usize {
        return Vec::new();
    }
    let size = (area.height(), area.width());
    let (own, black) = (Bits::new(own.view()), Bits::new(near(BLACK).view()));
    let (own_held, black_held) = (own.held(), black.held());
    // Dark and near white pixels, for the second test. Most windows without the pointer never need them
    let rough = LazyCell::new(|| (Bits::new(marked(area, |pixel| pixel.iter().all(|value| *value <= DARK_LIMIT)).view()), Bits::new(near(WHITE).view())));
    let mut found = Vec::new();
    for (number, form) in forms.all.iter().enumerate().filter(|(_, form)| !form.covered) {
        let outline = Test { mask: &black, held: &black_held, shape: &form.outline, share: OUTLINE_SHARE, least: 0 };
        let its_own = Test { mask: &own, held: &own_held, shape: &form.own, share: HAND_SHARE, least: HAND_SEEN };
        for Counted { row, column, counts: [its_own, _] } in places_holding([its_own, outline]) {
            let every = form.every.inside(size, row, column);
            let enough = HAND_SHARE * f64::from(every) - 0.5;
            let roughly = its_own + rough.0.count(&form.outline, row, column) + rough.1.count(&form.white, row, column);
            if f64::from(roughly) < enough {
                continue;
            }
            let hits = form.over(area, (row, column)).filter(|(its, seen)| farthest(*its, *seen) <= NEAR_HAND_PICTURE).count();
            if hits as f64 >= enough {
                found.push((hits as f32 / every as f32, form.name, placed(number, (row, column))));
            }
        }
    }
    best(found)
}

/// Of places whose squares overlap, the one with the largest share, or of equal ones the first by name and place. Follows `_best`.
fn best(mut left: Vec<(f32, &'static str, Placed)>) -> Vec<Placed> {
    left.sort_by(|one, other| other.0.total_cmp(&one.0).then_with(|| (one.1, one.2.top, one.2.left).cmp(&(other.1, other.2.top, other.2.left))));
    let mut found: Vec<Placed> = Vec::new();
    for (_, _, placed) in left {
        let apart = |one: i64, other: i64| one.abs_diff(other) >= SIZE as u64;
        if found.iter().all(|other| apart(placed.top, other.top) || apart(placed.left, other.left)) {
            found.push(placed);
        }
    }
    found
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "pointer:SIZE" => SIZE,
    "pointer:OUT" => OUT,
    "pointer:HAND_SEEN" => HAND_SEEN,
    "pointer:HAND_SHARE" => HAND_SHARE,
    "pointer:NEAR_HAND_PICTURE" => NEAR_HAND_PICTURE,
    "pointer:OUTLINE_SHARE" => OUTLINE_SHARE,
    "pointer:DARK_LIMIT" => DARK_LIMIT,
    "pointer:DRAGGED" => DRAGGED,
    "pointer:AROUND" => AROUND,
    "pointer:CARRIES" => CARRIES,
    "pointer:BESIDE" => BESIDE,
    "pointer:BLACK" => BLACK,
    "pointer:WHITE" => WHITE,
}

#[cfg(test)]
mod plain;

#[cfg(test)]
mod tests {
    use super::*;

    /// A window of one colour with this form over it, cut off at the window's edges.
    fn window(form: &Form, top: i64, left: i64) -> Pixels {
        let ground = [225, 223, 213];
        let colour = |row: i64, column: i64| {
            let its = form.solid.iter().find(|(down, right, _)| (top + *down as i64, left + *right as i64) == (row, column));
            its.map_or(ground, |(_, _, colour)| *colour)
        };
        Pixels::new(60, 70, (0..60).flat_map(|row| (0..70).map(move |column| (row, column))).map(|(row, column)| colour(row, column)).collect()).unwrap_or_default()
    }

    #[test]
    fn each_form_is_found_inside_a_window_and_over_its_edges() {
        for (number, form) in FORMS.all.iter().enumerate() {
            for (top, left) in [(10, 20), (-12, 20), (45, 50), (15, -10)] {
                let (window, hand) = (window(form, top, left), Placed { form: number, top, left });
                assert!(searched_exactly(window.view()).contains(&hand), "{} at {top}, {left}", form.name);
                let near = searched_near(window.view());
                assert!(near.iter().any(|found| (found.top - top).abs() <= 2 && (found.left - left).abs() <= 2), "{} at {top}, {left}: {near:?}", form.name);
            }
        }
    }

    #[test]
    fn of_overlapping_places_the_one_that_fits_best_is_kept() {
        let at = |form, top, left| Placed { form, top, left };
        let found = best(vec![(0.8, "a", at(0, 0, 0)), (0.9, "b", at(1, 5, 5)), (0.8, "c", at(2, 40, 0)), (0.8, "b", at(1, 41, 1))]);
        assert_eq!(found, [at(1, 5, 5), at(1, 41, 1)]);
    }

    /// Python's `test_the_next_window_gets_the_part_of_the_hand_its_own_search_would_find` and `test_two_whole_hands_share_nothing`.
    #[test]
    fn one_whole_hand_is_given_from_window_to_window() -> Result<(), Fault> {
        let form = FORMS.all.iter().find(|form| form.name == "closed").ok_or(Fault("no closed hand"))?;
        let picture = window(form, 10, 20);
        let pointer = std::cell::Cell::new(None);
        let context = Context {
            browser: false,
            letters: picture::LetterSet::Crossover,
            whole: picture.view(),
            start: None,
            kept: None,
            pointer: &pointer,
            refused: &std::cell::Cell::new(None),
            shop: &std::cell::Cell::default(),
        };
        let part = |left: usize, width: usize| picture.view().cut(Area { top: 0, left, height: 60, width });
        // The first window shows no hand, so nothing is known yet; the second one shows it whole
        assert_eq!((finds(part(60, 10), &context)?.len(), pointer.get()), (0, None));
        assert!(finds(part(0, 60), &context)?.iter().any(|hand| (hand.name(), hand.top, hand.left) == ("closed", 10, 20)));
        assert!(pointer.get().is_some());
        assert_eq!(finds(part(30, 40), &context)?.iter().map(|hand| hand.left).collect::<Vec<_>>(), [-10]);
        Ok(())
    }

    /// The square of an item that a closed hand can carry reaches into a window beside it; an open hand carries nothing.
    #[test]
    fn a_closed_hand_beside_a_window_covers_what_its_item_can_reach() -> Result<(), Fault> {
        for (name, covers) in [("closed", true), ("open", false)] {
            let form = FORMS.all.iter().find(|form| form.name == name).ok_or(Fault("no such hand"))?;
            let picture = window(form, 10, 36);
            let context = Context {
                browser: false,
                letters: picture::LetterSet::Crossover,
                whole: picture.view(),
                start: None,
                kept: None,
                pointer: &std::cell::Cell::new(None),
                refused: &std::cell::Cell::new(None),
                shop: &std::cell::Cell::default(),
            };
            let window = Area { top: 0, left: 0, height: 60, width: 34 };
            assert_eq!(hand_dragging(picture.view(), window, BESIDE, 0, &context)?.is_some(), covers, "{name}");
        }
        Ok(())
    }
}
