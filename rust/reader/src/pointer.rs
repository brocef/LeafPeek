//! Where the mouse pointer's hand is over a reader's window, found by its pictures (`templates/pointer-hand/`, one for each form the game draws), so
//! that a count which it partly covers is left unread. Follows `leafpeek/builtin/pointer.py`.
//!
//! Python counts with correlations and Fourier transforms, and asks a slower test where a count is too near a limit to be sure. Here pixels are
//! counted one by one, so every count is exact and one test decides. That gives the same hands.

use std::sync::LazyLock;

use picture::{Area, Bits, Grid, Mask, Pixels, Shape, View, count, dilated, marked};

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
/// A browser's outline pixels in the first, rough test: every channel at most this.
const DARK_LIMIT: u8 = 2 * NEAR_HAND_PICTURE;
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
    own: Part,
    outline: Part,
    white: Shape,
    every: Inside,
    /// Whether something is drawn over the hand. Such a form is not looked for in a browser's pictures: the free form finds that hand too.
    covered: bool,
}

/// Some pixels of a form, and how many of them lie inside an area.
struct Part {
    shape: Shape,
    inside: Inside,
}

/// How many pixels of a part lie above and left of each corner, from which the number in any rectangle follows at once. It takes the place of Python's
/// `_inside`, which counts the pixels inside an area for each place.
struct Inside(Grid<u32>);

impl Inside {
    fn new(mask: &Mask) -> Self {
        let mut sums = Grid::filled(SIZE + 1, SIZE + 1, 0);
        let mut above = vec![0; SIZE + 1];
        for (row, pixels) in mask.view().rows().enumerate() {
            let mut so_far = 0;
            for (sum, pixel) in above.iter_mut().skip(1).zip(pixels) {
                so_far += u32::from(pixel[0] != 0);
                *sum += so_far;
            }
            sums.row_mut(row + 1).copy_from_slice(&above);
        }
        Self(sums)
    }

    /// How many lie inside an area of this height and width with the form at a place, which is counted from `OUT` above and left of the area.
    fn count(&self, (row, column): (usize, usize), (height, width): (usize, usize)) -> u32 {
        let (y0, y1) = shown(row, height);
        let (x0, x1) = shown(column, width);
        let sum = |y: usize, x: usize| self.0.at(y, x).unwrap_or(0);
        sum(y1, x1) + sum(y0, x0) - sum(y0, x1) - sum(y1, x0)
    }
}

/// Which of a form's 32 rows (or columns) lie inside an area so high (or wide), with the form at this place.
fn shown(place: usize, length: usize) -> (usize, usize) {
    let first = OUT.saturating_sub(place);
    (first, (length + OUT).saturating_sub(place).clamp(first, SIZE))
}

struct Forms {
    all: Vec<Form>,
    /// The forms' own colours together.
    colours: Vec<[u8; 3]>,
    /// The fewest pixels that a place must hold for any form to fit there: `Fewest` for areas of 32 x 32 and larger.
    exact: Fewest,
    near: Fewest,
}

static FORMS: LazyLock<Forms> = LazyLock::new(|| {
    let all: Vec<Form> = POINTER_HANDS.iter().map(|(name, picture)| Form::new(name, &picture.with_see_through())).collect();
    let mut colours: Vec<_> = all.iter().flat_map(|form| form.solid.iter().map(|(_, _, colour)| *colour)).filter(is_own).collect();
    colours.sort_unstable();
    colours.dedup();
    let (exact, near) = (Fewest::exact(&all, (SIZE, SIZE)), Fewest::near(&all, (SIZE, SIZE)));
    Forms { all, colours, exact, near }
});

fn is_own(colour: &[u8; 3]) -> bool {
    HAND_CREAMS.contains(colour) || HAND_SHADES.contains(colour)
}

impl Form {
    fn new(name: &'static str, picture: &Pixels<4>) -> Self {
        let part = |is: &dyn Fn(&[u8; 3]) -> bool| marked(picture.view(), |[blue, green, red, solid]| *solid > 0 && is(&[*blue, *green, *red]));
        let counted = |mask: Mask| Part { shape: Shape::new(mask.view()), inside: Inside::new(&mask) };
        let other = |colour: &[u8; 3]| !is_own(colour) && *colour != BLACK && *colour != WHITE;
        let mut solid = Vec::new();
        for (row, pixels) in picture.view().rows().enumerate() {
            solid.extend(pixels.iter().enumerate().filter(|(_, pixel)| pixel[3] > 0).map(|(column, [blue, green, red, _])| (row, column, [*blue, *green, *red])));
        }
        Self {
            name,
            solid,
            own: counted(part(&is_own)),
            outline: counted(part(&|colour| *colour == BLACK)),
            white: Shape::new(part(&|colour| *colour == WHITE).view()),
            every: Inside::new(&part(&|_| true)),
            covered: picture_any(&part(&other)),
        }
    }

    /// The pixels of the form that lie inside the area with the form at this place: each one's colour, and the area's there.
    fn over<'a>(&'a self, area: View<'a>, (row, column): (usize, usize)) -> impl Iterator<Item = ([u8; 3], [u8; 3])> + 'a {
        self.solid.iter().filter_map(move |(down, right, colour)| {
            let (y, x) = ((row + down).checked_sub(OUT)?, (column + right).checked_sub(OUT)?);
            Some((*colour, area.pixel(y, x)?))
        })
    }

    /// The fewest own pixels, and the fewest of the outline, that must fit in a browser's picture: 3/4 less a half of those inside, but at least
    /// `HAND_SEEN`, and 1/4 less a half.
    fn near_limits(&self, at: (usize, usize), size: (usize, usize)) -> (u32, u32) {
        (three_quarters(self.own.inside.count(at, size)).max(HAND_SEEN), self.outline.inside.count(at, size).saturating_sub(2).div_ceil(4))
    }
}

/// The smallest whole number that is at least 0.75 times this one less 0.5.
fn three_quarters(many: u32) -> u32 {
    (3 * many).saturating_sub(2).div_ceil(4)
}

fn picture_any(mask: &Mask) -> bool {
    count(mask.view()) > 0
}

/// For each place of a form over an area, the fewest pixels of one or two masks that any form needs there. It depends only on how much of the
/// 32 x 32 square is cut off, so an area of 32 x 32 has every case, and a larger one repeats the middle one.
struct Fewest {
    size: (usize, usize),
    pixels: Grid<(u16, u16)>,
}

impl Fewest {
    fn made(forms: &[Form], size: (usize, usize), needs: impl Fn(&Form, (usize, usize)) -> Option<(u32, u32)>) -> Self {
        let pixels = Grid::made(size.0 + OUT, size.1 + OUT, |row, column| {
            let needed = forms.iter().filter_map(|form| needs(form, (row, column)));
            needed.fold((u16::MAX, u16::MAX), |least, (one, other)| (least.0.min(one as u16), least.1.min(other as u16)))
        });
        Self { size, pixels }
    }

    /// In the game's own pictures: a form's own pixels that lie inside, where there are enough to tell.
    fn exact(forms: &[Form], size: (usize, usize)) -> Self {
        Self::made(forms, size, |form, at| Some((form.own.inside.count(at, size).max(HAND_SEEN), 0)))
    }

    /// In a browser's: own pixels, and pixels of the outline.
    fn near(forms: &[Form], size: (usize, usize)) -> Self {
        Self::made(forms, size, |form, at| (!form.covered).then(|| form.near_limits(at, size)))
    }

    /// Of `placements` along a larger area, the one along this table's where as much is cut off, at the same end.
    fn place(length: usize, place: usize, placements: usize) -> usize {
        let middle = placements - length - OUT; // how many more places the area has than the table
        place.min(OUT.max(place.saturating_sub(middle)))
    }

    /// The places, row by row, where the masks' squares hold enough. `held` says how many pixels each square holds.
    fn holding(&self, held: &Grid<u16>, other: Option<&Grid<u16>>) -> Vec<(usize, usize)> {
        let (rows, columns) = (held.height(), held.width());
        let mut found = Vec::new();
        for row in 0..rows {
            let needed = self.pixels.row(Self::place(self.size.0, row, rows));
            let (held, other) = (held.row(row), other.map(|other| other.row(row)));
            let enough = |column: usize, (least, less): (u16, u16)| {
                held.get(column).is_some_and(|held| *held >= least) && other.is_none_or(|other| other.get(column).is_some_and(|other| *other >= less))
            };
            let its = |column: usize| needed.get(Self::place(self.size.1, column, columns)).copied().unwrap_or((u16::MAX, u16::MAX));
            found.extend((0..columns).filter(|column| enough(*column, its(*column))).map(|column| (row, column)));
        }
        found
    }
}

/// Where the pointer's hand is over this area, as a mask of its size, or None when it is not. In a browser's pictures it is a pixel wider all round, for
/// the blur. Follows `hand_over`, but for its `dragging`: no item is dragged over an NPC shop.
pub fn hand_over(area: View, context: &Context) -> Result<Option<Mask>, Fault> {
    let found = finds(area, context)?;
    if found.is_empty() {
        return Ok(None);
    }
    let mut mask = Grid::filled(area.height(), area.width(), [0]);
    for placed in found {
        for (row, column, _) in FORMS.all.get(placed.form).into_iter().flat_map(|form| &form.solid) {
            let at = |start: i64, add: usize| usize::try_from(start + add as i64).ok();
            if let (Some(row), Some(column)) = (at(placed.top, *row), at(placed.left, *column))
                && let Some(pixel) = mask.row_mut(row).get_mut(column)
            {
                *pixel = [255];
            }
        }
    }
    let mask = Mask::new(area.height(), area.width(), mask.values().to_vec()).unwrap_or_default();
    Ok(Some(if context.browser { dilated(mask.view(), 3, 3) } else { mask }))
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
    form.own.inside.count((row, column), size) >= HAND_SEEN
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

/// In the game's own pictures: every pixel of the form inside the area has exactly its colour, and at least `HAND_SEEN` of its own are inside.
fn searched_exactly(area: View) -> Vec<Placed> {
    let forms = &*FORMS;
    let mask = marked(area, |pixel| forms.colours.contains(pixel));
    if count(mask.view()) < HAND_SEEN as usize {
        return Vec::new();
    }
    let size = (area.height(), area.width());
    let bits = Bits::new(mask.view(), OUT);
    let places = with_fewest(&forms.exact, size, Fewest::exact, |fewest| fewest.holding(&bits.held(), None));
    let mut found = Vec::new();
    for (number, form) in forms.all.iter().enumerate() {
        let fits = |at: &(usize, usize)| {
            let inside = form.own.inside.count(*at, size);
            inside >= HAND_SEEN && bits.count(&form.own.shape, at.0, at.1) == inside && form.over(area, *at).all(|(its, seen)| its == seen)
        };
        found.extend(places.iter().filter(|at| fits(at)).map(|at| placed(number, *at)));
    }
    found
}

/// In a browser's pictures: enough of the form's pixels are near its colours, and enough of its outline is near black. Of places that overlap only the
/// one with the largest share is kept, since another form fits the blurred hand nearly as well a few pixels away. Follows `_browser_placements`,
/// whose tests are asked in another order.
fn searched_near(area: View) -> Vec<Placed> {
    let forms = &*FORMS;
    let near = |colour: [u8; 3]| marked(area, move |pixel| farthest(*pixel, colour) <= NEAR_HAND_PICTURE);
    let own = marked(area, |pixel| forms.colours.iter().any(|colour| farthest(*pixel, *colour) <= NEAR_HAND_PICTURE));
    if count(own.view()) < HAND_SEEN as usize {
        return Vec::new();
    }
    let size = (area.height(), area.width());
    let bits = |mask: &Mask| Bits::new(mask.view(), OUT);
    let (own, black) = (bits(&own), bits(&near(BLACK)));
    let places = with_fewest(&forms.near, size, Fewest::near, |fewest| fewest.holding(&own.held(), Some(&black.held())));
    if places.is_empty() {
        return Vec::new();
    }
    let dark = bits(&marked(area, |pixel| pixel.iter().all(|value| *value <= DARK_LIMIT)));
    let white = bits(&near(WHITE));
    let mut found = Vec::new();
    for (number, form) in forms.all.iter().enumerate().filter(|(_, form)| !form.covered) {
        for at @ (row, column) in places.iter().copied() {
            let (least, outline) = form.near_limits(at, size);
            let its_own = own.count(&form.own.shape, row, column);
            if its_own < least || black.count(&form.outline.shape, row, column) < outline {
                continue;
            }
            let every = form.every.count(at, size);
            let roughly = its_own + dark.count(&form.outline.shape, row, column) + white.count(&form.white, row, column);
            if roughly < three_quarters(every) {
                continue;
            }
            let hits = form.over(area, at).filter(|(its, seen)| farthest(*its, *seen) <= NEAR_HAND_PICTURE).count() as u32;
            if hits >= three_quarters(every) {
                found.push((hits as f32 / every as f32, form.name, placed(number, at)));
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

/// The table for an area of this size: the one made once, or for an area less than 32 pixels high or wide one of its own.
fn with_fewest<T>(large: &Fewest, (height, width): (usize, usize), make: fn(&[Form], (usize, usize)) -> Fewest, ask: impl Fn(&Fewest) -> T) -> T {
    if height >= SIZE && width >= SIZE { ask(large) } else { ask(&make(&FORMS.all, (height.min(SIZE), width.min(SIZE)))) }
}
