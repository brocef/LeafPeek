//! Where the thumb of a player shop's scroll bar is, also while an item's description lies over it, or the mouse is on it. The thumb is the part of the
//! bar that moves, and the track is what it moves on. Follows `leafpeek/builtin/shop_bar.py`, where the reasons for the numbers stand.
//!
//! A description's box lets the same share of what is behind it through everywhere, so the colour of a pixel behind it can be worked out. Each pixel of
//! the track is asked what it can be: the empty track, or a certain pixel of the thumb, each in plain sight or through the box. It speaks only where it
//! fits one of the two and not the other. All 187 places of the thumb compete, and one is taken only when it is certain: a wrong place is worse than none.

use std::ops::Range;
use std::sync::LazyLock;

use picture::colours::{LIGHT, light_off};
use picture::{Grid, Pixels, View, first_largest};

use crate::kept;
use crate::panels::{Context, Fault};
use crate::tables::item_pictures::farthest;
use crate::tables::templates;

/// The bar with both its arrows, an arrow's height, and the thumb's height.
pub const HEIGHT: usize = 239;
pub const WIDTH: usize = 25;
pub const ARROW: usize = 13;
pub const THUMB: usize = 25;
/// The track's height, and its first row: one line lies between it and each arrow.
pub const TRACK: usize = 211;
const BEGINS: usize = 14;
const PLACES: usize = TRACK - THUMB + 1;
/// The columns in which the thumb is drawn. In the five on each side of it the track shows beside the thumb.
const MIDDLE: Range<usize> = 5..20;
const ACROSS: usize = MIDDLE.end - MIDDLE.start;
const SIDES: [[usize; 5]; 2] = [[0, 1, 2, 3, 4], [20, 21, 22, 23, 24]];

/// A way in which a pixel is seen: the share of it that comes through, and what is added to that (blue, green, red).
type Way = (f64, [f64; 3]);
const PLAIN: Way = (1.0, [0.0; 3]);
/// Through a description's box: its ground, and the light panel behind the item's picture.
const GROUND: Way = (75.0 / 255.0, [57.2, 9.6, 8.1]);
const PANEL: Way = (0.0882, [196.3, 182.4, 182.4]);
const WAYS: [Way; 3] = [PLAIN, GROUND, PANEL];
/// How far a pixel seen through a box may be from the colour worked out, in the game's own pictures. In plain sight it is exact there.
const NEAR_THROUGH: f64 = 1.6;
/// The same in a browser's pictures: in brightness, and in each channel.
const NEAR_SHARED: (f64, f64) = (6.0, 24.0);
const NEAR_SHARED_THROUGH: (f64, f64) = (3.5, 14.0);

/// A pixel of the thumb this near the empty track's colour in each channel tells nothing.
const ALIKE: u8 = 8;
/// At least so many pixels speak for the thumb.
const LEAST: usize = 60;
/// At most one for so many of them speaks for an empty track at the same place.
const AGAINST: usize = 8;
/// At every other place the thumb explains the picture worse by so many pixels, where one that it does not explain counts `WORSE` times.
const AHEAD: i64 = 20;
const WORSE: i64 = 3;
/// Beside the thumb, at least one pixel fits the empty track for so many that speak for the thumb.
const BESIDE: usize = 3;
/// Each of the ten columns there has to fit the track in more than this share of the rows that count: those in which so many of the five pixels on that
/// side are seen in the same way.
const COLUMN: f64 = 0.5;
const ALIKE_IN_A_ROW: usize = 3;
/// An arrow is in sight with so many pixels that fit the blue one and not the grey one, and less than `ARROW_DOUBT` the other way. One grey arrow, by
/// `GREY_SEEN` pixels, refuses every place.
const ARROW_SEEN: usize = 100;
const ARROW_DOUBT: usize = 15;
const GREY_SEEN: usize = 60;

/// A pixel's blue, green and red, and its brightness, which only a browser's pictures are asked for.
type Seen = [f32; 4];

/// The lowest and the highest values that a pixel can have, seen in one way.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Limits {
    low: Seen,
    high: Seen,
}

impl Limits {
    /// Follows `_ranges`, for one pixel.
    fn of(drawn: [u8; 3], way: Way, browser: bool) -> Self {
        let (share, added) = way;
        let [blue, green, red] = drawn.map(f64::from);
        let [more_blue, more_green, more_red] = added;
        let colour = [blue * share + more_blue, green * share + more_green, red * share + more_red];
        let plain = way == PLAIN;
        if !browser {
            let near = if plain { 0.0 } else { NEAR_THROUGH };
            let [[a, b, c], [x, y, z]] = [colour.map(|value| (value - near).ceil() as f32), colour.map(|value| (value + near).floor() as f32)];
            return Self { low: [a, b, c, f32::NEG_INFINITY], high: [x, y, z, f32::INFINITY] };
        }
        let (light, near) = if plain { NEAR_SHARED } else { NEAR_SHARED_THROUGH };
        let [of_blue, of_green, of_red] = LIGHT.map(f64::from);
        let [blue, green, red] = colour;
        let brightness = blue * of_blue + green * of_green + red * of_red;
        let limits = |sign: f64| [blue + sign * near, green + sign * near, red + sign * near, brightness + sign * light].map(|value| value as f32);
        Self { low: limits(-1.0), high: limits(1.0) }
    }

    fn hold(&self, seen: &Seen) -> bool {
        seen.iter().zip(&self.low).zip(&self.high).fold(true, |fits, ((seen, low), high)| fits & (seen >= low) & (seen <= high))
    }
}

/// What a pixel can look like in each way.
fn in_any_way(drawn: [u8; 3], browser: bool) -> [Limits; 3] {
    WAYS.map(|way| Limits::of(drawn, way, browser))
}

/// A known pixel of the thumb.
struct Dot {
    /// Its row, and its column counted from the first of `MIDDLE`.
    down: usize,
    across: usize,
    /// The place of its colour in `Look::colours`.
    colour: usize,
}

/// One look of the thumb.
struct Look {
    /// Its different colours, each with the ways it can be seen. A box is open only while the mouse is on a row, so the two looks under the mouse are
    /// looked for in plain sight alone.
    colours: Vec<Vec<Limits>>,
    dots: Vec<Dot>,
    /// The first so many of the dots tell the thumb from an empty track.
    telling: usize,
}

/// An arrow's pixels in `MIDDLE`, row by row, each as in the blue one and then as in the grey one.
type Arrow = Vec<([Limits; 3], [Limits; 3])>;

/// All that the bar is compared with, for the game's own pictures or for a browser's.
struct Known {
    /// For each column of the empty track, which has the same colours in every row.
    track: Vec<[Limits; 3]>,
    /// The upper one and the lower one.
    arrows: [Arrow; 2],
    looks: [Look; 3],
}

static OWN: LazyLock<Known> = LazyLock::new(|| Known::new(false));
static SHARED: LazyLock<Known> = LazyLock::new(|| Known::new(true));

impl Known {
    fn new(browser: bool) -> Self {
        let empty = templates::PLAYER_SHOP_TRACK.colours();
        let (blue, grey) = (templates::PLAYER_SHOP_ARROWS.colours(), templates::PLAYER_SHOP_ARROWS_GREY.colours());
        let arrow = |first: usize| {
            let middle = |arrows: &Pixels| (first..first + ARROW).flat_map(|row| arrows.view().row(row).get(MIDDLE).unwrap_or(&[]).to_vec()).collect::<Vec<_>>();
            middle(&blue).into_iter().zip(middle(&grey)).map(|(blue, grey)| (in_any_way(blue, browser), in_any_way(grey, browser))).collect()
        };
        let look = |picture: &templates::Picture, ways: &[Way]| Look::new(&picture.with_see_through(), empty.view().row(0), ways, browser);
        Self {
            track: empty.view().row(0).iter().map(|colour| in_any_way(*colour, browser)).collect(),
            arrows: [arrow(0), arrow(ARROW)],
            looks: [look(&templates::PLAYER_SHOP_THUMB, &WAYS), look(&templates::PLAYER_SHOP_THUMB_HELD, &[PLAIN]), look(&templates::PLAYER_SHOP_THUMB_LIT, &[PLAIN])],
        }
    }

    fn of(browser: bool) -> &'static Self {
        if browser { &SHARED } else { &OWN }
    }
}

impl Look {
    /// Follows `_looks`, for one look. `picture`: the thumb, see-through where nothing is known of it. `empty`: the empty track's row.
    fn new(picture: &Pixels<4>, empty: &[[u8; 3]], ways: &[Way], browser: bool) -> Self {
        let (mut kinds, mut dots, mut others): (Vec<[u8; 3]>, Vec<Dot>, Vec<Dot>) = Default::default();
        for (down, row) in picture.view().rows().enumerate() {
            for (across, (&[blue, green, red, solid], behind)) in row.iter().zip(empty).skip(MIDDLE.start).take(ACROSS).enumerate() {
                if solid == 0 {
                    continue;
                }
                let its = [blue, green, red];
                let colour = kinds.iter().position(|kind| *kind == its).unwrap_or(kinds.len());
                if colour == kinds.len() {
                    kinds.push(its);
                }
                let into = if farthest(its, *behind) > ALIKE { &mut dots } else { &mut others };
                into.push(Dot { down, across, colour });
            }
        }
        let telling = dots.len();
        dots.extend(others);
        Self { colours: kinds.iter().map(|kind| ways.iter().map(|way| Limits::of(*kind, *way, browser)).collect()).collect(), dots, telling }
    }
}

/// The bar's colours, with each pixel's brightness beside them. Follows `_measured`. Python works the brightness out as a product of matrices; on a Mac
/// that adds blue, green and red in this order for a bar of this size.
fn measured(bar: View) -> Grid<Seen> {
    Grid::made(bar.height(), bar.width(), |row, column| {
        let pixel = bar.pixel(row, column).unwrap_or_default();
        let [blue, green, red] = pixel.map(f32::from);
        [blue, green, red, light_off(pixel, [0; 3], Some(LIGHT))]
    })
}

/// Whether a blue arrow is in sight, plain or through the box, and no grey one is. Follows `_arrow_in_sight`.
fn arrow_in_sight(seen: &Grid<Seen>, known: &Known) -> bool {
    let counted = |(arrow, first): (&Arrow, usize)| {
        let pixels = (first..first + ARROW).flat_map(|row| seen.row(row).get(MIDDLE).unwrap_or(&[]));
        let (mut for_blue, mut for_grey) = (0, 0);
        for (pixel, (blue, grey)) in pixels.zip(arrow) {
            let fits = |ways: &[Limits; 3]| ways.iter().any(|limits| limits.hold(pixel));
            let (blue, grey) = (fits(blue), fits(grey));
            for_blue += usize::from(blue && !grey);
            for_grey += usize::from(grey && !blue);
        }
        (for_blue, for_grey)
    };
    let counts: Vec<(usize, usize)> = known.arrows.iter().zip([0, HEIGHT - ARROW]).map(counted).collect();
    counts.iter().any(|(blue, grey)| *blue >= ARROW_SEEN && *grey < ARROW_DOUBT) && !counts.iter().any(|(blue, grey)| *grey >= GREY_SEEN && grey > blue)
}

/// The place that the most pixels speak for. The largest one is taken, compared by the fields in their order.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Best {
    /// `pro` - `WORSE` * `con`.
    score: i64,
    /// The pixels there that only the thumb explains, and those that only an empty track explains.
    pro: usize,
    con: usize,
    look: usize,
    at: usize,
}

/// What each pixel of the track can be, and what the 187 places of the thumb make of it. Follows `_Track`.
struct Track<'a> {
    known: &'a Known,
    /// For each pixel, the ways in which it fits the empty track.
    empty: Grid<[bool; 3]>,
    /// Which pixels in `MIDDLE` fit the empty track, in any way.
    bare: Grid<bool>,
    /// For each look and each of its colours, which pixels in `MIDDLE` can have it.
    fits: Vec<Vec<Grid<bool>>>,
}

impl<'a> Track<'a> {
    fn new(seen: &Grid<Seen>, known: &'a Known) -> Self {
        let pixel = |row: usize, column: usize| seen.at(BEGINS + row, column).unwrap_or([f32::NAN; 4]);
        let empty = Grid::made(TRACK, WIDTH, |row, column| known.track.get(column).map_or([false; 3], |ways| ways.map(|limits| limits.hold(&pixel(row, column)))));
        let bare = Grid::made(TRACK, ACROSS, |row, column| empty.at(row, MIDDLE.start + column).is_some_and(|ways| ways.contains(&true)));
        let fits = known.looks.iter().map(|look| {
            let one = |ways: &Vec<Limits>| Grid::made(TRACK, ACROSS, |row, column| ways.iter().any(|limits| limits.hold(&pixel(row, MIDDLE.start + column))));
            look.colours.iter().map(one).collect()
        });
        Self { known, empty, bare, fits: fits.collect() }
    }

    /// For each known pixel of the thumb in this look at this place: whether it can be there, and its row and column in the track.
    fn dots(&self, look: usize, at: usize) -> impl Iterator<Item = (bool, usize, usize)> {
        let (its, fits) = (self.known.looks.get(look), self.fits.get(look));
        its.into_iter().flat_map(|look| &look.dots).map(move |dot| {
            let row = at + dot.down;
            let can = fits.and_then(|fits| fits.get(dot.colour)?.at(row, dot.across)).unwrap_or(false);
            (can, row, dot.across)
        })
    }

    fn is_bare(&self, row: usize, column: usize) -> bool {
        self.bare.at(row, column).unwrap_or(false)
    }

    /// Follows `_Track.best`.
    fn best(&self) -> Option<Best> {
        let of_look = |(number, look): (usize, &Look)| {
            let counted = |at: usize| {
                let (mut pro, mut con) = (0, 0);
                for (can, row, column) in self.dots(number, at).take(look.telling) {
                    let bare = self.is_bare(row, column);
                    pro += usize::from(can && !bare);
                    con += usize::from(bare && !can);
                }
                Best { score: pro as i64 - WORSE * con as i64, pro, con, look: number, at }
            };
            let every: Vec<Best> = (0..PLACES).map(counted).collect();
            // of two alike, the one with more for it, and then the first
            let largest = first_largest(&every.iter().map(|one| one.score * 1000 + one.pro as i64).collect::<Vec<_>>())?;
            every.get(largest).copied()
        };
        self.known.looks.iter().enumerate().filter_map(of_look).max()
    }

    /// How many pixels beside a thumb at this place fit the empty track, in the columns `SIDES` together, in the way that most of their side of the row is
    /// seen; and the least share that any of these columns has of the rows seen on its side. Follows `_Track.beside`.
    fn beside(&self, at: usize) -> (usize, f64) {
        let (mut all, mut least) = (0, f64::INFINITY);
        for side in SIDES {
            let (mut rows, mut fit) = (0_usize, [0_usize; 5]);
            for row in at..at + THUMB {
                let pixels = side.map(|column| self.empty.at(row, column).unwrap_or_default());
                let ways: [[bool; 5]; 3] = [0, 1, 2].map(|way| pixels.map(|pixel| pixel.get(way).copied().unwrap_or(false)));
                let count = |way: &[bool; 5]| way.iter().filter(|fits| **fits).count();
                let most = first_largest(&ways.each_ref().map(count)).and_then(|way| ways.get(way));
                let Some(seen) = most.filter(|way| count(way) >= ALIKE_IN_A_ROW) else { continue };
                rows += 1;
                fit.iter_mut().zip(seen).for_each(|(count, fits)| *count += usize::from(*fits));
            }
            all += fit.iter().sum::<usize>();
            least = fit.iter().map(|count| *count as f64 / rows.max(1) as f64).fold(least, f64::min);
        }
        (all, least)
    }

    /// How much better the thumb at this place explains the whole track than it does at any other place, in any look: the pixels that only this one
    /// explains, less `WORSE` times those that only the other does. Follows `_Track.ahead`.
    fn ahead(&self, best: &Best) -> i64 {
        let mut mine = Grid::made(TRACK, ACROSS, |row, column| self.is_bare(row, column) && !(best.at..best.at + THUMB).contains(&row));
        for (can, row, column) in self.dots(best.look, best.at) {
            if let Some(pixel) = mine.row_mut(row).get_mut(column) {
                *pixel = can;
            }
        }
        let is_mine = |row: usize, column: usize| mine.at(row, column).unwrap_or(false);
        // for each row, how many pixels an empty track explains, and how many of these the best place explains too
        let in_row = |row: usize| (0..ACROSS).filter(|column| self.is_bare(row, *column)).fold((0, 0), |(bare, both), column| (bare + 1, both + i64::from(is_mine(row, column))));
        let rows: Vec<(i64, i64)> = (0..TRACK).map(in_row).collect();
        let sum = |rows: &[(i64, i64)]| rows.iter().fold((0, 0), |(bare, both), row| (bare + row.0, both + row.1));
        let (all_bare, all_both) = sum(&rows);
        let explained = mine.values().iter().filter(|mine| **mine).count() as i64;
        // the same above and below a thumb at each place
        let outside: Vec<(i64, i64)> = rows.windows(THUMB).map(sum).map(|(bare, both)| (all_bare - bare, all_both - both)).collect();
        let mut least = i64::MAX;
        for look in 0..self.known.looks.len() {
            // the same place in another look is no other place
            for (at, (mut theirs, mut common)) in outside.iter().copied().enumerate().filter(|(at, _)| *at != best.at) {
                for (can, row, column) in self.dots(look, at) {
                    theirs += i64::from(can);
                    common += i64::from(can && is_mine(row, column));
                }
                least = least.min(explained - common - WORSE * (theirs - common));
            }
        }
        least
    }
}

/// How far the thumb's top is below the top of its track, 0 to 186, or None when that is not certain. `bar` is the scroll bar with both its arrows, 239
/// rows of 25 pixels. Follows `place`.
pub fn place(bar: View, context: &Context) -> Result<Option<usize>, Fault> {
    if (bar.height(), bar.width()) != (HEIGHT, WIDTH) {
        return Ok(None);
    }
    kept::answer(context, "player shop bar", 12, |key| _ = key.pixels(bar), || Ok(worked_out(bar, context.browser)))
}

fn worked_out(bar: View, browser: bool) -> Option<usize> {
    let (known, seen) = (Known::of(browser), measured(bar));
    if !arrow_in_sight(&seen, known) {
        return None;
    }
    let track = Track::new(&seen, known);
    let best = track.best()?;
    if best.pro < LEAST || best.con * AGAINST > best.pro {
        return None;
    }
    let (beside, share) = track.beside(best.at);
    if share <= COLUMN || beside * BESIDE < best.pro {
        return None;
    }
    (track.ahead(&best) >= AHEAD).then_some(best.at)
}

/// The lowest and highest values that a pixel can have in each way, for the comparison with Python only.
pub fn limits(drawn: [u8; 3], browser: bool) -> [([f32; 4], [f32; 4]); 3] {
    in_any_way(drawn, browser).map(|one| (one.low, one.high))
}

/// What the rule finds on its way, for the comparison with Python only, since the last answer hides how near each step was to its limit: whether an arrow
/// is in sight; then of the best place its row, its look, `pro`, `con`, the pixels beside it, and how far it is ahead; and the least share beside it.
pub fn steps(bar: View, browser: bool) -> Option<(bool, [i64; 6], f64)> {
    if (bar.height(), bar.width()) != (HEIGHT, WIDTH) {
        return None;
    }
    let (known, seen) = (Known::of(browser), measured(bar));
    let track = Track::new(&seen, known);
    let best = track.best()?;
    let (beside, share) = track.beside(best.at);
    Some((arrow_in_sight(&seen, known), [best.at as i64, best.look as i64, best.pro as i64, best.con as i64, beside as i64, track.ahead(&best)], share))
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "shop_bar:HEIGHT" => HEIGHT,
    "shop_bar:WIDTH" => WIDTH,
    "shop_bar:ARROW" => ARROW,
    "shop_bar:THUMB" => THUMB,
    "shop_bar:TRACK" => TRACK,
    "shop_bar:BEGINS" => BEGINS,
    "shop_bar:PLACES" => PLACES,
    "shop_bar:SIDES" => SIDES,
    "shop_bar:PLAIN" => PLAIN,
    "shop_bar:GROUND" => GROUND,
    "shop_bar:PANEL" => PANEL,
    "shop_bar:NEAR_THROUGH" => NEAR_THROUGH,
    "shop_bar:NEAR_SHARED" => NEAR_SHARED,
    "shop_bar:NEAR_SHARED_THROUGH" => NEAR_SHARED_THROUGH,
    "shop_bar:ALIKE" => ALIKE,
    "shop_bar:LEAST" => LEAST,
    "shop_bar:AGAINST" => AGAINST,
    "shop_bar:AHEAD" => AHEAD,
    "shop_bar:WORSE" => WORSE,
    "shop_bar:BESIDE" => BESIDE,
    "shop_bar:COLUMN" => COLUMN,
    "shop_bar:ALIKE_IN_A_ROW" => ALIKE_IN_A_ROW,
    "shop_bar:ARROW_SEEN" => ARROW_SEEN,
    "shop_bar:ARROW_DOUBT" => ARROW_DOUBT,
    "shop_bar:GREY_SEEN" => GREY_SEEN,
}
