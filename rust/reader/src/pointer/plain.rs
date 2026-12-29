//! The search for the hand against a plain copy of it, which tries each form at each place and compares pixel by pixel. The plain copy uses nothing that
//! the search itself uses but the forms' pixels and which colours are the hand's own.

use std::cell::Cell;
use std::sync::LazyLock;

use picture::{Area, LetterSet, Pixels, View};

use super::{FORMS, Placed, finds_by, is_own, search_by};
use crate::panels::{Context, Fault};

type Tried = Result<(), Fault>;

/// Numbers by chance, the same in each run (xorshift).
struct Chance(u64);

impl Chance {
    fn below(&mut self, most: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        ((self.0 >> 20) % most.max(1) as u64) as usize
    }

    /// From `first` up to and without `end`.
    fn between(&mut self, first: i64, end: i64) -> i64 {
        first + self.below((end - first).max(1) as usize) as i64
    }
}

/// The colour at each of a form's 32 x 32 places, None where it is see-through.
type Drawn = Vec<Vec<Option<[u8; 3]>>>;

/// Each form, in the order of the forms.
static DRAWN: LazyLock<Vec<Drawn>> = LazyLock::new(|| {
    let colour = |solid: &[(usize, usize, [u8; 3])], row, column| solid.iter().find(|(down, right, _)| (*down, *right) == (row, column)).map(|(_, _, colour)| *colour);
    FORMS.all.iter().map(|form| (0..32).map(|row| (0..32).map(|column| colour(&form.solid, row, column)).collect()).collect()).collect()
});

/// The hand's pixels that lie inside the area, each with the form's colour and the area's.
fn inside(area: View, hand: Placed) -> impl Iterator<Item = ([u8; 3], [u8; 3])> {
    // The hand's rows, or columns, that lie inside a side of this length
    let part = |at: i64, length: usize| (-at).clamp(0, 32) as usize..(length as i64 - at).clamp(0, 32) as usize;
    let columns = part(hand.left, area.width());
    let rows = DRAWN.get(hand.form).map_or(&[][..], |rows| rows.get(part(hand.top, area.height())).unwrap_or(&[]));
    rows.iter().zip(hand.top.max(0) as usize..).flat_map(move |(drawn, row)| {
        let seen = area.row(row).iter().skip(hand.left.max(0) as usize);
        drawn.get(columns.clone()).unwrap_or(&[]).iter().zip(seen).filter_map(|(its, seen)| Some(((*its)?, *seen)))
    })
}

/// How many of the hand's own pixels lie inside the area.
fn own_inside(area: View, hand: Placed) -> usize {
    inside(area, hand).filter(|(its, _)| is_own(its)).count()
}

/// Whether each pixel of the hand that lies inside the area has the form's colour.
fn fits(area: View, hand: Placed) -> bool {
    inside(area, hand).all(|(its, seen)| its == seen)
}

/// Whether the hand is wholly in the picture: its square of 32 x 32, with the see-through pixels, and each pixel as the form has it.
fn whole(picture: View, hand: Placed) -> bool {
    let (bottom, right) = (hand.top + 32, hand.left + 32);
    hand.top >= 0 && hand.left >= 0 && bottom <= picture.height() as i64 && right <= picture.width() as i64 && fits(picture, hand)
}

/// `search`, plainly.
fn plain_search(area: View) -> Vec<Placed> {
    let mut found = Vec::new();
    for form in 0..FORMS.all.len() {
        for top in -31..area.height() as i64 {
            for left in -31..area.width() as i64 {
                let hand = Placed { form, top, left };
                if fits(area, hand) && own_inside(area, hand) >= 8 {
                    found.push(hand);
                }
            }
        }
    }
    found
}

/// `finds`, plainly, for an area whose `plain_search` gave `found`. `known` is the pointer that the windows share.
fn plain_finds(picture: View, area: View, found: &[Placed], known: &mut Option<Placed>) -> Vec<Placed> {
    let (down, right) = (area.area().top as i64, area.area().left as i64);
    if known.is_none() {
        let in_picture = found.iter().map(|hand| Placed { top: hand.top + down, left: hand.left + right, ..*hand });
        let whole: Vec<Placed> = in_picture.filter(|hand| whole(picture, *hand)).collect();
        let [only] = whole[..] else { return found.to_vec() };
        *known = Some(only);
    }
    let here = known.map(|hand| Placed { top: hand.top - down, left: hand.left - right, ..hand });
    here.into_iter().filter(|hand| own_inside(area, *hand) >= 8).collect()
}

const PALE: [u8; 3] = [225, 223, 213];

/// The picture with this form drawn at this place, but for every `without`th of its pixels (0: with all of them).
fn draw(picture: &Pixels, hand: Placed, without: usize) -> Pixels {
    let mut drawn: Vec<Vec<[u8; 3]>> = picture.view().rows().map(<[_]>::to_vec).collect();
    for (number, (down, right, colour)) in FORMS.all.get(hand.form).into_iter().flat_map(|form| &form.solid).enumerate() {
        let (row, column) = (usize::try_from(hand.top + *down as i64), usize::try_from(hand.left + *right as i64));
        if let (Ok(row), Ok(column)) = (row, column)
            && (without == 0 || number % without != 0)
            && let Some(pixel) = drawn.get_mut(row).and_then(|row| row.get_mut(column))
        {
            *pixel = *colour;
        }
    }
    Pixels::new(picture.height(), picture.width(), drawn.concat()).unwrap_or_default()
}

fn plain_ground(height: usize, width: usize, colour: [u8; 3]) -> Pixels {
    Pixels::by_rows(height, width, |_, into| into.fill(colour))
}

/// Asks `search` and `finds` for these areas of the picture, one after the other, as the readers of one picture do: once as they are, and once as if the
/// forms shared no square. Gives how many hands were found.
fn compare(picture: &Pixels, areas: &[Area]) -> Result<usize, Fault> {
    let plainly: Vec<Vec<Placed>> = areas.iter().map(|its| plain_search(picture.view().cut(*its))).collect();
    for shared in [FORMS.shared.as_ref(), None] {
        let (pointer, mut known, way) = (Cell::new(None), None, if shared.is_some() { "by the square" } else { "by counting" });
        let context = Context {
            browser: false,
            letters: LetterSet::Crossover,
            whole: picture.view(),
            start: None,
            kept: None,
            pointer: &pointer,
            refused: &Cell::new(None),
            shop: &Cell::default(),
        };
        for (its, plain) in areas.iter().zip(&plainly) {
            let area = picture.view().cut(*its);
            assert_eq!(&search_by(shared, area, &context)?, plain, "searched {way} in {its:?}");
            assert_eq!(finds_by(shared, area, &context)?, plain_finds(picture.view(), area, plain, &mut known), "found {way} in {its:?}");
            assert_eq!(pointer.get(), known, "the pointer {way} after {its:?}");
        }
    }
    Ok(plainly.iter().map(Vec::len).sum())
}

/// The sides of an area at which the search changes its way, and one on which each strip has its whole length.
const SIDES: [usize; 5] = [1, 31, 32, 33, 63];

#[test]
fn each_form_is_found_as_plainly_inside_an_area_and_over_each_edge_and_corner() -> Tried {
    let (mut chance, mut hands) = (Chance(20_261_229), 0);
    for form in 0..FORMS.all.len() {
        for (number, height) in SIDES.into_iter().enumerate() {
            for part in 0..9 {
                let width = SIDES.get((number + form + part) % SIDES.len()).copied().unwrap_or(1);
                // Over the first edge, between both, or over the last one. In between, a hand is wholly inside where there is room for it
                let mut place = |part: usize, side: usize| match (part, side as i64) {
                    (0, _) => chance.between(-28, 0),
                    (1, side) => chance.between(0, side - 31),
                    (_, side) => chance.between((side - 31).max(0), side),
                };
                let (top, left) = (place(part / 3, height), place(part % 3, width));
                let hand = Placed { form, top: top + 40, left: left + 40 };
                let picture = draw(&plain_ground(height + 80, width + 80, PALE), hand, 0);
                hands += compare(&picture, &[Area { top: 40, left: 40, height, width }])?;
                // The same area in the picture's corner, so that the picture ends where the area does
                let alone = draw(&plain_ground(height, width, PALE), Placed { form, top, left }, 0);
                hands += compare(&alone, &[Area { top: 0, left: 0, height, width }])?;
            }
        }
    }
    assert!(hands > 400, "only {hands} hands");
    Ok(())
}

#[test]
fn hands_wholly_inside_are_found_as_plainly_at_the_outermost_places() -> Tried {
    for form in 0..FORMS.all.len() {
        for (height, width) in [(32, 32), (33, 63), (63, 33)] {
            for (top, left) in [(0, 0), (0, width - 32), (height - 32, 0), (height - 32, width - 32)] {
                let picture = draw(&plain_ground(height, width, PALE), Placed { form, top: top as i64, left: left as i64 }, 0);
                assert!(compare(&picture, &[Area { top: 0, left: 0, height, width }])? > 0);
            }
        }
    }
    Ok(())
}

/// Two hands, one of them at times covered in part, on a ground that at times has one of the hand's own colours: then many places fit along the edges.
#[test]
fn two_hands_and_covered_ones_are_found_as_plainly_in_area_after_area() -> Tried {
    let (mut chance, mut hands, mut one, mut more) = (Chance(4_711), 0, 0, 0);
    let (height, width) = (110, 120);
    for round in 0..90 {
        let ground = match round % 6 {
            0 => crate::slots::HAND_CREAMS.first().copied().unwrap_or(PALE),
            1 => [0; 3],
            _ => PALE,
        };
        let mut hand = || Placed { form: chance.below(FORMS.all.len()), top: chance.between(-6, 84), left: chance.between(-6, 94) };
        let (first, second) = (hand(), hand());
        let picture = draw(&plain_ground(height, width, ground), first, 0);
        let picture = if round % 3 == 0 { picture } else { draw(&picture, second, if round % 3 == 1 { 0 } else { 40 + chance.below(300) }) };
        let mut areas = Vec::new();
        for _ in 0..3 {
            let (top, left) = (chance.below(height - 1), chance.below(width - 1));
            areas.push(Area { top, left, height: 1 + chance.below(70).min(height - top - 1), width: 1 + chance.below(70).min(width - left - 1) });
        }
        if round % 5 == 0 {
            areas.push(Area { top: 0, left: 0, height, width });
        }
        hands += compare(&picture, &areas)?;
        let hands_wholly_in = plain_search(picture.view()).into_iter().filter(|hand| whole(picture.view(), *hand)).count();
        one += usize::from(hands_wholly_in == 1);
        more += usize::from(hands_wholly_in > 1);
    }
    assert!(hands > 100 && one > 10 && more > 8, "{hands} hands, {one} pictures with one whole hand, {more} with more");
    Ok(())
}
